#!/usr/bin/env python3
"""What the owner was shown and what they answered: owner.py show | said | clear.

An approval needs two facts: which things stood in front of the owner, and what the owner then wrote. Both are kept in
one log on this computer, outside the project, and only the hooks write it: the list when Claude stops or asks with a
card, the reply when it arrives. So a plain yes in any wording is enough, and it covers that list and nothing else.

It guards against accidents and the usual ways around, it is no safe: whoever can run programs on this computer can
change the file. Where no hook runs there is no log, and the scripts ask for a sentence that names the thing, as before.
Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.dont_write_bytecode = True

import consent
import uixlib

ROWS, LETTERS, BYTES = 200, 4000, 400000        # what the log keeps: rows, letters of one reply, size of the file
PIN = ".dirty/shown%s.json"                     # the list, from "show" to the end of the turn, one for each session
BETWEEN = 2                                     # replies that may stand between the list and the yes. Then a window asks
ALONE = ("issues", "publish")                   # never on a list with other things
ABOUT = re.compile(r"approv|accept|agree|confirm|\bok\b|\byes\b|list|board|understanding|right\b|وافق|عتم|[أا]قبل|تقبل|قائم[ةه]|لوح|بورد|الفهم|صح|مضبوط|پەسەند|ڕازی|لیست", re.I)      # what a card asked
YES, DOUBT, NO, OFF, UNLISTED = "yes", "doubt", "no", "off", "unlisted"
MACHINE = re.compile(r"\s*<(?!pasted_content|ide_)[a-z][\w-]*[\s>]", re.I)     # a turn that no person typed
PASTED = re.compile(r"<pasted_content[^>]*>.*?</pasted_content[^>]*>|<(ide_\w+)>.*?</\1>", re.S)


class OwnerError(Exception):
    """The user can read the message and act on it."""


# ---------------------------------------------------------------- the log

def log_path(project):
    """The file of this project in the folder of Claude Code. Never a folder that other people can write to."""
    base = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    name = os.path.normcase(os.path.realpath(project.design)).encode("utf-8", "surrogatepass")
    return os.path.join(base, "uixmap", "owner-%s.jsonl" % uixlib.sha256_bytes(name)[:16])


def read(project):
    rows = []
    try:
        with open(log_path(project), encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    rows.append(row)
    except (OSError, UnicodeError):
        pass
    return rows


def add(project, kind, session, **more):
    """One row at the end of the log. False when this computer does not let it be written."""
    path = log_path(project)
    line = json.dumps(dict({"k": kind, "s": str(session or ""), "at": uixlib.now_iso()}, **more), ensure_ascii=False)
    try:
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        uixlib.check_write(path)
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0)
        with open(os.open(path, flags, 0o600), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(line + "\n")
        if os.path.getsize(path) > BYTES or len(read(project)) > ROWS:
            kept, size = [json.dumps(r, ensure_ascii=False) for r in read(project)[-ROWS // 2:]], 0
            for n in range(len(kept) - 1, -1, -1):          # letters of four bytes fill the file long before the rows do
                size += len(kept[n].encode("utf-8", "replace")) + 1
                if size > BYTES // 2 and n < len(kept) - 1:
                    kept = kept[n + 1:]
                    break
            uixlib.write_text(path, "\n".join(kept) + "\n")
            os.chmod(path, 0o600)
    except (OSError, uixlib.UnsafePath):
        return False
    return True


def clear(project):
    try:
        os.unlink(log_path(project))
        return True
    except FileNotFoundError:
        return False


def own_words(data):
    """What the person typed in this prompt, or None: a pasted text and a message of a program are not their words."""
    text = data.get("prompt")
    if not isinstance(text, str) or data.get("source") not in (None, "user", "sdk") or MACHINE.match(text):
        return None
    return PASTED.sub("\n", text).strip() or None


def add_reply(project, session, text, **more):
    """The sha is of the whole reply, so that a cut text can still be told from another one."""
    return add(project, "said", session, text=text[:LETTERS], sha=digest(text), cut=len(text) > LETTERS, **more)


def digest(text):
    return uixlib.sha256_bytes(_same(text).encode("utf-8", "replace"))


def _same(text):
    return " ".join(str(text).split())


# ---------------------------------------------------------------- the list

def _pin_path(project, session):
    return project.path(*(PIN % ("-" + uixlib.sha256_bytes(str(session).encode("utf-8"))[:12] if session else "")).split("/"))


def pin(project, items):
    session = os.environ.get("CLAUDE_CODE_SESSION_ID")
    uixlib.write_json(_pin_path(project, session), {"v": 1, "at": uixlib.now_iso(), "session": session, "items": items})


def take_pin(project, session=None):
    """The list of this turn, taken away so that it counts once. Two sessions in one project never take each other's list."""
    folder = project.path(".dirty")
    for path in [_pin_path(project, session), _pin_path(project, None)] if session else [_pin_path(project, None)]:
        if os.path.lexists(path):
            return _take(path)
    spoken = {r.get("s") for r in read(project)}            # a list of a session whose hooks go by another name
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if re.fullmatch(r"shown-[0-9a-f]{12}\.json", name):
            with_id = None
            try:
                with_id = uixlib.read_json(os.path.join(folder, name)).get("session")
            except (OSError, ValueError, AttributeError, uixlib.BadJson):
                pass
            if with_id not in spoken:
                return _take(os.path.join(folder, name))
    return []


def _take(path):
    try:
        data = uixlib.read_json(path)
    except (OSError, ValueError, uixlib.BadJson):
        data = None
    try:
        uixlib.check_write(path)
        os.unlink(path)
    except (OSError, uixlib.UnsafePath):
        pass
    rows = data.get("items") if isinstance(data, dict) else None
    return [r for r in rows if isinstance(r, dict) and isinstance(r.get("id"), str)] if isinstance(rows, list) else []


def shown_now(project, session):
    """The turn ends or a card comes up: what was pinned is now in front of the owner."""
    items = take_pin(project, session)
    return bool(items) and add(project, "shown", session, items=items)


# ---------------------------------------------------------------- the verdict

class Verdict:
    """state: YES, DOUBT (one window must ask), NO, OFF (no log), UNLISTED. why: in plain words. said: the row of the reply."""

    def __init__(self, state, why="", said=None, items=(), asked=False):
        self.state, self.why, self.said, self.items = state, why, said, list(items)
        self.asked = asked          # YES only because a window asked. The hook then asks again: it cannot know what the window got

    def proof(self):
        """What an approval keeps of the reply: no word of it, only what it takes to find it again."""
        if not self.said:
            return None
        return {"sha256": self.said.get("sha"), "at": self.said.get("at"), "by": self.said.get("by") or "reply"}


def session_of(rows, session=None):
    session = session or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if session and any(r.get("s") == session for r in rows):
        return session
    return next((r.get("s") for r in reversed(rows) if r.get("k") == "said"), None)


def last(project, session=None):
    """(all rows of the session, place of the last reply) or ([], None)."""
    rows = read(project)
    name = session_of(rows, session)
    rows = [r for r in rows if r.get("s") == name]
    at = next((n for n in range(len(rows) - 1, -1, -1) if rows[n].get("k") == "said"), None)
    return rows, at


def _names_of(project, item):
    return [str(n) for n in [item.get("id"), item.get("name")] + uixlib.names_for(project, item.get("id") or "") if n]


def _covers(project, items, text):
    """The things a yes is about: all of the list, or only the ones it names."""
    plain = uixlib._plain(text)
    named = [i for i in items if any(uixlib._names(plain, uixlib._plain(n)) for n in _names_of(project, i))]
    return named or list(items)


def standing(project, session=None):
    """(verdict, items) for the list that stood before the last reply: the things of it that the reply covers."""
    rows, at = last(project, session)
    if at is None:
        return Verdict(OFF, "no reply of the owner is on record here, because the hooks of UIX-Map did not run"), []
    listed = _listed(rows, at)[0]
    if not listed:
        return Verdict(UNLISTED, "nothing was on a list before this reply. Run owner.py show, show it, and ask", rows[at]), []
    items = _covers(project, listed, rows[at].get("text") or "")
    return verdict(project, {i["id"]: i.get("sha") for i in items}, session), items


def _listed(rows, at):
    """(the list that this reply can be about, how many other replies came between)."""
    between = 0
    for row in reversed(rows[:at]):
        if row.get("k") == "shown":
            return row.get("items") or [], between
        between += row.get("k") == "said"
        if between > BETWEEN:
            break
    return [], between


def verdict(project, wanted, session=None):
    """May these things be approved now? wanted: {id: sha now}."""
    rows, at = last(project, session)
    if at is None:
        return Verdict(OFF, "no reply of the owner is on record here, because the hooks of UIX-Map did not run")
    said = rows[at]
    if any(r.get("k") == "undo" for r in rows[at:]):
        return Verdict(NO, "this reply was taken back; ask again", said)
    listed, between = _listed(rows, at)

    def doubt(why):
        """One window asks. After it the same command goes through."""
        asked = any(r.get("k") == "asked" and set(wanted) <= set(r.get("ids") or []) for r in rows[at:])
        return Verdict(YES if asked else DOUBT, "" if asked else why, said, asked=asked)
    text, by_id = said.get("text") or "", {i["id"]: i for i in listed}
    missing = [i for i in wanted if i not in by_id]
    if missing:         # nobody pinned it, so the reply itself must name it
        names = {i: uixlib.names_for(project, i) for i in wanted}
        plain = uixlib._plain(text)
        if all(names[i] and any(uixlib._names(plain, uixlib._plain(n)) for n in names[i]) for i in wanted):
            if not consent.problem(text, names=[n for rows_ in names.values() for n in rows_]):
                return doubt("they named it, but no list says which version they saw")
        return Verdict(UNLISTED, "%s was not on the list the owner was shown. Run owner.py show, show it, and ask"
                       % ", ".join(missing), said)
    old = [i for i, sha in wanted.items() if by_id[i].get("sha") != sha]
    if old:
        return Verdict(UNLISTED, "%s changed after the owner saw it. Build it, show it again, and ask" % ", ".join(old), said)
    names = [n for i in listed for n in _names_of(project, i)]
    why = consent.reply_problem(text, names)
    if said.get("many"):
        why = why or consent.UNCLEAR
    if why and not why.startswith((consent.UNCLEAR, consent.UNREADABLE, consent.MORE)):
        return Verdict(NO, why.split(";")[0] + ", so it is a wish or a question, not an approval", said)
    outside = [i for i in wanted if i not in [c["id"] for c in _covers(project, listed, text)]]
    if outside:
        return Verdict(NO, "the reply names other things of the list, not %s" % ", ".join(outside), said)
    if why:
        return doubt(why.split(";")[0])
    if between:
        return doubt("something else was said between the list and this reply")
    asks = said.get("asks")
    if asks and not ABOUT.search(asks) and not any(uixlib._names(uixlib._plain(asks), uixlib._plain(n)) for n in names):
        return doubt("the card asked something else: \"%s\"" % asks[:80])
    return Verdict(YES, "", said)


def spoke(project, words, session=None):
    """(state, row): YES when these words are one whole reply of this session, NO when they are not, OFF without a log."""
    rows, at = last(project, session)
    if at is None:
        return OFF, None
    if words is None:
        return YES, rows[at]
    sha = digest(words)
    row = next((r for r in reversed(rows) if r.get("k") == "said" and r.get("sha") == sha), None)
    return (YES, row) if row else (NO, None)


# ---------------------------------------------------------------- what stands on the list

def item_of(project, id):
    """{"id", "sha", "name"} of a thing that can be approved. The sha is what the thing is now."""
    head, _, tail = id.partition(":")
    if head == "issues":
        import backend
        data = backend.read_issues(project)
        if not data.get("issues"):
            raise OwnerError("There is no issue list yet. Run backend.py issues draft.")
        return {"id": "issues:%s" % data.get("list"), "sha": backend.issues_hash(data), "name": "issue list %s" % data.get("list")}
    if head == "publish":
        return {"id": "publish", "sha": "publish", "name": "a link to the boards"}
    if head == "exception":         # exception:<rules>@<where>, as rules.py waiver add names it
        what, _, where = tail.rpartition("@")
        if not what or not where:
            raise OwnerError("Write an exception as exception:CL4@merchant/20-orders, or with @project at the end.")
        check, _, target = what.partition(":")
        what = what if target else ",".join(sorted(r.strip() for r in what.split("+")))
        return {"id": "exception:%s@%s" % (what, where), "sha": "exception", "name": "the exception to %s in %s" % (what, where)}
    if head in ("sketch", "moved"):     # what was read in a drawing, or found in an older design
        import migrate
        import sketch
        data = sketch.load(project, tail) if head == "sketch" else migrate.load(project, tail)
        held = data.get("reading" if head == "sketch" else "found")
        if not held:
            raise OwnerError("Nothing was read yet in \"%s\"." % tail)
        return {"id": id, "sha": digest(json.dumps(held, ensure_ascii=False, sort_keys=True)), "name": data.get("title") or tail}
    if head == "rule":
        import rules
        rule = rules.project_rule(project.design, tail)
        if not rule:
            raise OwnerError("There is no project rule %s." % tail)
        return {"id": id, "sha": rules.rule_sha(rule), "name": rule.get("name") or rule.get("text") or tail}
    import build
    try:
        return build.item_of(project, id)
    except build.BuildError as err:
        raise OwnerError(str(err)) from None


def show(project, ids):
    """Pin the list that the owner is about to see. New rules of a board come with it."""
    ids = list(dict.fromkeys(ids))
    if len(ids) > 1 and any(i.partition(":")[0] in ALONE for i in ids):
        raise OwnerError("Opening issues and publishing are asked alone, each in a message of its own.")
    import rules
    of_board = {}
    for board in [i for i in ids if ":" not in i and not i.startswith("understanding/")]:
        for rule in rules.proposed_rules(project.design, board):
            of_board.setdefault("rule:" + rule["id"], board)
    items = [item_of(project, i) for i in ids + [r for r in of_board if r not in ids]]
    items = [dict(i, board=of_board[i["id"]]) if i["id"] in of_board else i for i in items]
    pin(project, items)
    import texts
    texts.seen(project, [i["id"] for i in items])       # a change after this makes a new version of the board
    return items


def main(argv=None):
    parser = argparse.ArgumentParser(prog="owner.py", description="What the owner was shown, and what they answered.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("show", help="pin the list you are about to show; the owner's next yes covers it")
    one.add_argument("--ids", required=True, help="with commas: board ids, understanding/<interface>, rule:<id>, "
                     "exception:<rule>+<rule>@<board or project>, sketch:<id>, moved:<id>; alone: issues, publish")
    one.add_argument("--unseen", metavar="WHY", help="show a board whose pictures nobody looked at, and tell the owner why")
    two = commands.add_parser("said", help="whether the last reply approves the list")
    three = commands.add_parser("clear", help="delete the replies that are kept on this computer for this project")
    for command in (one, two, three):
        command.add_argument("--project", metavar="DIR")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        project = uixlib.find_project(args.project)
        if args.command == "show":
            import gates
            ids = [i.strip() for i in args.ids.split(",") if i.strip()]
            boards = [i for i in ids if i in gates.boards_of(project)]
            for board in boards:
                item_of(project, board)             # a page that is not built comes first: no picture of it helps
            unseen = {i: why for i, why in ((i, gates.not_looked_at(project, i)) for i in boards) if why}
            if unseen and not (args.unseen or "").strip():
                raise OwnerError("%s\nThe owner never gets a board before somebody looked at it: pictures.py take --board <id>, then the "
                                 "reviewers. Where no picture can be taken: --unseen \"<why>\", and tell the owner." % "\n".join("%s: %s." % one for one in unseen.items()))
            left = {i: gates.open_lines(project, i) for i in boards}
            items = show(project, ids)
            for board in boards:
                gates.board_was_shown(project, board)
            out = {"items": items, "unseen": unseen, "open": left}
            lines = ["%d. %s (%s)" % (n, i["name"], i["id"]) for n, i in enumerate(items, 1)]
            lines += ["Tell the owner: nobody looked at pictures of %s. Why: %s" % (i, args.unseen) for i in unseen]
            lines += ["Still open on %s, tell the owner: %s" % (i, text) for i, rows in left.items() for text in rows]
            lines.append("Now show this list to the owner and stop, or ask with one card. A plain yes covers it all.")
        elif args.command == "clear":
            out = {"cleared": clear(project)}
            lines = ["The replies of this project are deleted from this computer." if out["cleared"] else "Nothing was kept."]
        else:
            found, items = standing(project)
            out = {"state": found.state, "why": found.why, "ids": [i["id"] for i in items]}
            lines = ["%s%s" % (found.state, ": " + found.why if found.why else "")] + ["- " + i for i in out["ids"]]
    except (OwnerError, uixlib.NoProject, uixlib.BadJson, uixlib.UnsafePath, OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False) if args.json else "\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
