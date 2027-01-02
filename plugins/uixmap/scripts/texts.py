#!/usr/bin/env python3
"""The texts of the product as a table that travels: texts.py list | csv | read | apply | rename.

Every text key has a short code, T001 and up, in data/text-codes.json. A code never changes and is never given to
another text. The boards show the table with the codes, and copy it as CSV for another person or another model. What comes
back is compared with the texts as they were when the file was made: each cell carries a short check value of its old
text. So a cell that nobody touched stays untouched, and a text that changed on both sides is a question, not a loss.

read writes nothing into the texts. apply writes only what read found, and only while the texts are still the same.
Standard library only.
"""
import argparse
import csv
import io
import json
import os
import re
import sys

sys.dont_write_bytecode = True

import uixlib

CODES, VERSIONS, PLAN = "data/text-codes.json", "versions.json", ".dirty/texts-in.json"
VARIABLE = re.compile(r"\{(\w+)\}")
KEY = re.compile(r"[\w-]+(?:\.[\w-]+)*")
FORMAT = "UIX-Map texts 1"
FORMULA = ("=", "+", "-", "@", "\t", "\r")
ROWS, BYTES = 50000, 20 * 1024 * 1024


class TextsError(Exception):
    """The user can read the message and act on it."""


# ---------------------------------------------------------------- the codes

def read_codes(project):
    """{key: code} as it is on disk."""
    try:
        data = uixlib.read_json(project.path(*CODES.split("/")))
    except FileNotFoundError:
        return {}
    rows = data.get("codes") if isinstance(data, dict) else None
    if not isinstance(rows, dict) or not all(isinstance(c, str) and re.fullmatch(r"T\d+", c) for c in rows.values()):
        raise TextsError('%s must hold {"codes": {"<key>": "T001"}}.' % CODES)
    if len(set(rows.values())) != len(rows):
        raise TextsError("%s gives one code to two texts. Take the file back from your version control." % CODES)
    return rows


def ensure_codes(project, tables):
    """Give a code to every key that has none, in the order of the files. The code of a deleted text stays taken."""
    codes = read_codes(project)
    fresh = [k for k in dict.fromkeys(k for table in tables.values() if isinstance(table, dict) for k in table) if k not in codes]
    if fresh:
        at = max([int(c[1:]) for c in codes.values()] or [0])
        codes = dict(codes, **{key: "T%03d" % n for n, key in enumerate(fresh, at + 1)})
        uixlib.write_json(project.path(*CODES.split("/")), {"v": 1, "codes": codes})
    return codes


def mark(text):
    """The check value of a text: 6 letters, enough to tell whether it is still the same."""
    return uixlib.sha256_bytes(text.replace("\r\n", "\n").strip().encode("utf-8", "replace"))[:6] if isinstance(text, str) and text.strip() else "-"


def limit_of(limits, key):
    """The limit of a key: its own, or the one of the longest prefix that has one."""
    best = None
    for name, row in (limits if isinstance(limits, dict) else {}).items():
        if (key == name.rstrip(".") or key.startswith(name.rstrip(".") + ".")) and (best is None or len(name) > len(best[0])):
            best = (name, row)
    chars = best[1].get("chars") if best and isinstance(best[1], dict) else best[1] if best else None
    return chars if isinstance(chars, int) and not isinstance(chars, bool) else None


def row_of(key, code, tables, langs, limits, where):
    """What a board shows about one text."""
    values = {lang: tables.get(lang, {}).get(key) for lang in langs}
    return {"key": key, "code": code, "values": values, "vars": list(dict.fromkeys(n for v in values.values() if isinstance(v, str) for n in VARIABLE.findall(v))),
            "limit": limit_of(limits, key), "where": where, "marks": " ".join("%s:%s" % (lang, mark(values[lang])) for lang in langs)}


# ---------------------------------------------------------------- the version of a board

def read_versions(project):
    try:
        data = uixlib.read_json(project.path(VERSIONS))
    except (FileNotFoundError, uixlib.BadJson):
        return {}
    rows = data.get("boards") if isinstance(data, dict) else None
    return {k: dict(v) for k, v in rows.items() if isinstance(v, dict) and isinstance(v.get("version"), int)} if isinstance(rows, dict) else {}


def design_of(groups):
    """The hash of the design of a board without the engine: a newer UIX-Map is no new version of the design."""
    return uixlib.sha256_bytes(" ".join(str((groups or {}).get(n)) for n in ("own", "shared", "tokens")).encode("ascii", "replace"))[:16]


def next_versions(known, boards):
    """boards: {id: (hash of the design, version written in boards.json)}. A board gets a new number when it changes after the owner saw it."""
    out = {}
    for name, (sha, written) in boards.items():
        written = written if isinstance(written, int) and not isinstance(written, bool) else 1
        row = known.get(name)
        if not row:
            row = {"version": written, "design": sha, "shown": False}
        elif row.get("design") != sha:
            row = dict(row, version=row["version"] + 1 if row.get("shown") else row["version"], design=sha, shown=False)
        out[name] = dict(row, version=max(row["version"], written))
    return out


def save_versions(project, rows):
    if rows != read_versions(project):
        uixlib.write_json(project.path(VERSIONS), {"v": 1, "boards": {k: rows[k] for k in sorted(rows)}})


def seen(project, ids):
    """The owner is about to see these boards as they are built now."""
    rows = read_versions(project)
    for name in ids:
        if name in rows:
            rows[name]["shown"] = True
    save_versions(project, rows)


# ---------------------------------------------------------------- the project

class Texts:
    def __init__(self, project):
        self.project = project
        config = uixlib.read_json(project.path("board.config.json"))
        self.name = (config.get("project") or {}).get("name") or ""
        self.langs = [row["id"] for row in config.get("langs") or [] if isinstance(row, dict) and row.get("id")]
        self.tables = {}
        for lang in self.langs:
            try:
                table = uixlib.read_json(project.path("data", "strings.%s.json" % lang))
            except FileNotFoundError:
                table = {}
            if not isinstance(table, dict):
                raise TextsError("data/strings.%s.json must hold one JSON object." % lang)
            self.tables[lang] = table
        self.boards = [b for b in uixlib.read_json(project.path("boards.json")).get("boards") or [] if isinstance(b, dict) and b.get("id")]
        try:
            built = uixlib.read_json(project.path("dist/.manifest.json")).get("boards") or {}
        except (FileNotFoundError, uixlib.BadJson, AttributeError):
            built = {}
        self.uses = {name: row.get("texts") or [] for name, row in built.items() if isinstance(row, dict)}
        self.codes, self.versions = read_codes(project), read_versions(project)
        self.limits = {}
        for board in self.boards:
            if board.get("kind") == "texts":
                try:
                    own = uixlib.read_json(project.path("boards", *board["id"].split("/"), "board.json")).get("texts")
                except (FileNotFoundError, uixlib.BadJson, AttributeError):
                    own = None
                if isinstance(own, dict) and isinstance(own.get("limits"), dict):
                    self.limits.update(own["limits"])

    def ready(self):
        if any(key not in self.codes for table in self.tables.values() for key in table) or not self.uses:
            raise TextsError("Some texts have no code yet. Run build.py build --all once.")

    def users(self, key):
        """Boards that show this text. The texts board shows all of them, so it says nothing."""
        kinds = {b["id"]: b.get("kind") for b in self.boards}
        return [name for name, rows in self.uses.items() if kinds.get(name) not in (None, "texts", "index") and any(r["key"] == key for r in rows)]

    def version(self, board):
        return (self.versions.get(board) or {}).get("version", 1)


# ---------------------------------------------------------------- out

def guard(text):
    """A cell that a table program would run as a formula gets a quote mark in front, which it shows as text."""
    return "'" + text if text.startswith(FORMULA) else text


def unguard(text):
    return text[1:] if text.startswith("'") and text[1:].startswith(FORMULA) else text


def head_of(langs):
    return ["code", "board", "version", "name", "where", "limit", "variables"] + list(langs) + ["check"]


def table_of(name, boards, langs, when):
    """The CSV text. boards: [(id, version, [row_of])]. The page makes the same file with the same bytes: shell/texts.js."""
    out = io.StringIO()
    write = csv.writer(out, lineterminator="\r\n")
    write.writerow([FORMAT, guard(name), "boards: " + "; ".join("%s v%d" % (b, v) for b, v, _ in boards), "languages: " + " ".join(langs), when])
    write.writerow(head_of(langs))
    for board, version, rows in boards:
        for row in rows:
            marks = dict(m.split(":", 1) for m in row["marks"].split(" ") if ":" in m)
            write.writerow([row["code"], board, version, row["key"], guard(", ".join(row["where"])), row["limit"] or "", " ".join("{%s}" % v for v in row["vars"])]
                           + [guard(row["values"].get(lang) or "") for lang in langs] + [" ".join("%s:%s" % (lang, marks.get(lang, "-")) for lang in langs)])
    return out.getvalue()


def make(texts, boards, langs):
    texts.ready()
    known = sorted((b["id"] for b in texts.boards if texts.uses.get(b["id"]) and b.get("kind") not in ("texts", "index") and b.get("status") != "retired"),
                   key=lambda name: (name.split("/")[0] != "shared", name))       # the order of the boards menu
    wrong = [b for b in boards or [] if b not in known]
    if wrong:
        raise TextsError("No built board with texts is called %s. There are: %s." % (", ".join(wrong), ", ".join(known) or "none"))
    wrong = [one for one in langs or [] if one not in texts.langs]
    if wrong:
        raise TextsError("The project has no language %s. It has: %s." % (", ".join(wrong), ", ".join(texts.langs)))
    langs = langs or texts.langs
    rows = [(b, texts.version(b), [row_of(r["key"], texts.codes[r["key"]], texts.tables, texts.langs, texts.limits, r["where"])
                                   for r in texts.uses[b] if r["key"] in texts.codes]) for b in boards or known]
    return table_of(texts.name, rows, langs, uixlib.now_iso())


# ---------------------------------------------------------------- in

def decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16", "replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise TextsError("The file is not saved as UTF-8, so its letters would be lost. Save it as \"CSV UTF-8\" and send it again.") from None


def parse(text, langs):
    """(rows, first line or "", notes). A row is {"code", "board", "version", "name", "check": {lang: mark}, "values": {lang: text}}."""
    lines = [line for line in text.replace("\r\n", "\n").split("\n") if not line.strip().startswith("```")]
    text = "\n".join(lines).strip("\n")
    best = None
    for sign in ",;\t|":
        try:
            rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=sign))
        except csv.Error:
            continue
        for at, row in enumerate(rows[:20]):
            names = [cell.strip().strip("\ufeff").lower() for cell in row]
            if ("code" in names or "name" in names) and any(lang.lower() in names for lang in langs):
                best = best if best and len(best[2]) >= len(names) else (rows, at, names, sign)
                break
    if not best:
        raise TextsError("This is no table of texts: no line holds \"code\" and a language of the project (%s). Send the whole table, with its line of names." % ", ".join(langs))
    rows, at, names, sign = best
    if len(rows) > ROWS:
        raise TextsError("The table has more than %d lines." % ROWS)
    place = {name: n for n, name in enumerate(names) if name}
    first = next((sign.join(r) for r in rows[:at] if r and r[0].strip().startswith("UIX-Map texts")), "")
    known = {"code", "board", "version", "name", "where", "limit", "variables", "check"} | {lang.lower() for lang in langs}
    notes = ["The column \"%s\" is not read." % name for name in names if name and name not in known]
    out = []
    for row in rows[at + 1:]:
        cell = lambda name: row[place[name]].strip() if name in place and place[name] < len(row) else ""
        if not cell("code") and not cell("name"):
            continue
        marks = dict(m.split(":", 1) for m in cell("check").split() if ":" in m)
        out.append({"code": cell("code").upper(), "name": cell("name"), "board": cell("board"), "version": cell("version").lstrip("vV"), "check": marks,
                    "values": {lang: unguard(cell(lang.lower())) for lang in langs if lang.lower() in place}})
    return out, first, notes


def compare(texts, rows):
    """What the table would change. {"changes", "clashes", "problems", "same", "empty"}"""
    texts.ready()
    by_code = {code: key for key, code in texts.codes.items()}
    every = set().union(*(set(t) for t in texts.tables.values())) if texts.tables else set()
    asked, problems, same, empty, old = {}, [], 0, 0, set()
    shows = {board: {r["key"] for r in shown} for board, shown in texts.uses.items()}
    bare = [r for r in rows if not r["name"] and not r["check"]]
    if bare:            # a table with codes and texts alone: nothing in it says that a column slipped, but texts of other lines do
        held = {lang: {t.strip(): key for key, t in table.items() if isinstance(t, str) and t.strip()} for lang, table in texts.tables.items()}
        slipped = [r for r in bare if any(new and new != (texts.tables[lang].get(by_code.get(r["code"])) or "").strip() and new in held.get(lang, {}) for lang, new in r["values"].items())]
        if len(slipped) > 1 and len(slipped) * 2 > len(bare):
            problems += [{"code": r["code"], "kind": "moved", "why": "Its text belongs to another code. The lines seem to have slipped, and the table has no names to check it. Send the table with its columns \"name\" and \"check\"."} for r in bare]
            rows = [r for r in rows if r not in bare]
    for row in rows:
        key = by_code.get(row["code"]) if row["code"] else row["name"]
        if key not in every:
            problems.append({"code": row["code"] or row["name"], "kind": "unknown", "why": "The project has no text with this code. Nothing is added or deleted by a table."})
            continue
        if row["name"] and row["code"] and row["name"] != key:
            problems.append({"code": row["code"], "key": key, "kind": "moved", "why": "The table calls it \"%s\", but this code is \"%s\". The two columns may have slipped." % (row["name"], key)})
            continue
        if row["board"] in shows and key not in shows[row["board"]] and any(key in keys for keys in shows.values()):
            problems.append({"code": row["code"] or row["name"], "key": key, "kind": "elsewhere", "why": "The table says it is a text of %s, but that board does not show it. It belongs to %s." % (row["board"], ", ".join(b for b in shows if key in shows[b]))})
            continue
        if row["board"] and row["version"].isdigit() and int(row["version"]) < texts.version(row["board"]):
            old.add((row["board"], int(row["version"]), texts.version(row["board"])))
        for lang, new in row["values"].items():
            now = texts.tables[lang].get(key) or ""
            new = new.replace("\r\n", "\n")
            if not new:
                empty += 1
                continue
            base = row["check"].get(lang)
            if new == now.strip() or base and base == mark(new):
                same += 1
                continue
            one = {"code": texts.codes[key], "key": key, "lang": lang, "old": now, "new": new, "base": base}
            before = asked.get((key, lang))
            if before and before["new"] != new:
                before.setdefault("twice", [before["new"]]).append(new)
                continue
            asked[(key, lang)] = one
    changes, clashes = [], []
    for (key, lang), one in asked.items():
        base, now = one.pop("base"), one["old"]
        if one.get("twice"):
            problems.append(dict(one, kind="twice", why="Two lines of the table give two different texts for it. Choose one."))
            continue
        # The names between { } are filled in while the product runs: all of them must be there, and no other.
        need = set(VARIABLE.findall(now)) or set(n for t in texts.tables.values() for n in VARIABLE.findall(t.get(key) or ""))
        have = set(VARIABLE.findall(one["new"]))
        if need != have:
            lost, more = sorted(need - have), sorted(have - need)
            problems.append(dict(one, kind="variable", why=" ".join(filter(None, [
                "It lost {%s}, which the product fills in." % "}, {".join(lost) if lost else "", "The product does not know {%s}." % "}, {".join(more) if more else ""]))))
            continue
        room = limit_of(texts.limits, key)
        if room and len(one["new"]) > room:
            problems.append(dict(one, kind="long", why="It has %d characters, and its place holds %d." % (len(one["new"]), room)))
            continue
        if base and base != mark(now):
            clashes.append(dict(one, why="This text was changed here too, after the table was made."))
            continue
        if not base:
            one["unsure"] = True
        changes.append(one)
    notes = ["The table was made from %s version %d. It is now version %d." % row for row in sorted(old)]
    if any(one.get("unsure") for one in changes):
        notes.append("The column \"check\" is missing, so nobody can tell whether a text was changed here since the table was made.")
    return {"changes": changes, "clashes": clashes, "problems": problems, "same": same, "empty": empty, "notes": notes}


def boards_of(texts, keys):
    """[{"id", "title", "keys", "approved"}] of the boards that show one of these texts."""
    rows, status = [], {b["id"]: b for b in texts.boards}
    for board, shown in texts.uses.items():
        hit = [r["key"] for r in shown if r["key"] in keys]
        if hit and board in status and status[board].get("kind") != "index":
            rows.append({"id": board, "title": status[board].get("title") or board, "keys": len(hit), "approved": status[board].get("status") == "approved"})
    return rows


def read_table(project, raw):
    if len(raw) > BYTES:
        raise TextsError("The file is larger than %d MB." % (BYTES >> 20))
    texts = Texts(project)
    rows, first, notes = parse(decode(raw), texts.langs)
    found = compare(texts, rows)
    found["notes"] = notes + found["notes"]
    found["from"] = first
    found["boards"] = boards_of(texts, {c["key"] for c in found["changes"] + found["clashes"]})
    found["v"] = 1
    found["at"] = uixlib.now_iso()
    uixlib.write_json(project.path(*PLAN.split("/")), found)
    return found


def apply(project, take=(), skip=()):
    """Write what read_table found. take: codes, or code:language, of the clashes where the text of the table wins."""
    try:
        plan = uixlib.read_json(project.path(*PLAN.split("/")))
    except FileNotFoundError:
        raise TextsError("There is nothing to apply. Run texts.py read --from <file> first.") from None
    named = lambda one, names: one["code"] in names or "%s:%s" % (one["code"], one["lang"]) in names
    all_names = {n for one in plan["changes"] + plan["clashes"] for n in (one["code"], "%s:%s" % (one["code"], one["lang"]))}
    wrong = [n for n in list(take) + list(skip) if n not in all_names]
    if wrong:
        raise TextsError("The table changes no text called %s." % ", ".join(wrong))
    chosen = [one for one in plan["changes"] if not named(one, skip)] + [one for one in plan["clashes"] if named(one, take)]
    if not chosen:
        raise TextsError("Nothing is left to change.")
    with uixlib.BuildLock(project):
        texts = Texts(project)
        moved = [one["code"] for one in chosen if (texts.tables.get(one["lang"]) or {}).get(one["key"], "") != one["old"]]
        if moved:
            raise TextsError("These texts changed after the table was read: %s. Read the table again." % ", ".join(dict.fromkeys(moved)))
        for one in chosen:
            texts.tables[one["lang"]][one["key"]] = one["new"]
        for lang in dict.fromkeys(one["lang"] for one in chosen):
            uixlib.write_json(project.path("data", "strings.%s.json" % lang), texts.tables[lang])
    os.unlink(project.path(*PLAN.split("/")))
    return {"changed": [{k: one[k] for k in ("code", "key", "lang")} for one in chosen], "left": [one["code"] for one in plan["clashes"] if not named(one, take)],
            "boards": boards_of(texts, {one["key"] for one in chosen})}


def rename(project, old, new):
    """The key in the code changes, the code of the text stays. The sources that name the key are changed by whoever renames it."""
    if not KEY.fullmatch(new):
        raise TextsError("\"%s\" is not a text key, for example list.title." % new)
    with uixlib.BuildLock(project):
        texts = Texts(project)
        if not any(old in t for t in texts.tables.values()):
            raise TextsError("There is no text \"%s\"." % old)
        if new in texts.codes or any(new in t for t in texts.tables.values()):
            raise TextsError("\"%s\" is taken." % new)
        for lang, table in texts.tables.items():
            if old in table:
                uixlib.write_json(project.path("data", "strings.%s.json" % lang), {new if k == old else k: v for k, v in table.items()})
        if old in texts.codes:
            uixlib.write_json(project.path(*CODES.split("/")), {"v": 1, "codes": {new if k == old else k: v for k, v in texts.codes.items()}})
    return {"code": texts.codes.get(old), "key": new}


# ---------------------------------------------------------------- the command

def told(found):
    lines = ["%d to change, %d changed on both sides, %d with a problem. %d are the same, %d empty cells change nothing."
             % (len(found["changes"]), len(found["clashes"]), len(found["problems"]), found["same"], found["empty"])]
    show = lambda one: ["%s (%s) %s" % (one["code"], one["key"], one["lang"]), "  now: %s" % one["old"], "  new: %s" % one["new"]]
    for title, rows in (("To change", found["changes"]), ("Changed on both sides, the user chooses", found["clashes"])):
        if rows:
            lines += ["", title + ":"] + [line for one in rows for line in show(one)]
    if found["problems"]:
        lines += ["", "Not taken:"]
        for one in found["problems"]:
            lines.append("%s%s: %s" % (one["code"], " " + one["lang"] if one.get("lang") else "", one["why"]))
            lines += ["  new: %s" % text for text in one.get("twice") or ([one["new"]] if one.get("new") else [])]
    if found["boards"]:
        lines += ["", "Boards that show them:"] + ["- %s (%s), %d texts%s" % (b["title"], b["id"], b["keys"], ". It needs a new yes" if b["approved"] else "") for b in found["boards"]]
    return lines + [""] * bool(found["notes"]) + found["notes"]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="texts.py", description="The texts of the product with their codes, out as CSV and back.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("list", help="every text with its code")
    one.add_argument("--board", metavar="ID", help="only the texts of this board")
    two = commands.add_parser("csv", help="write the table, as the button on the boards does")
    two.add_argument("--boards", help="board ids with commas; without it: all")
    two.add_argument("--langs", help="languages with commas; without it: all")
    two.add_argument("--out", metavar="FILE", help="without it the table is printed")
    three = commands.add_parser("read", help="compare a table that came back; changes nothing")
    three.add_argument("--from", dest="source", metavar="FILE|-", required=True)
    four = commands.add_parser("apply", help="write what the last read found, after the user agreed")
    four.add_argument("--take", default="", help="codes, or code:language, with commas: here the table wins over a text that changed on both sides")
    four.add_argument("--skip", default="", help="codes, or code:language, with commas: these stay as they are")
    five = commands.add_parser("rename", help="give a text another key; its code stays")
    five.add_argument("old")
    five.add_argument("new")
    for command in (one, two, three, four, five):
        command.add_argument("--project", metavar="DIR")
        command.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace", **({"newline": ""} if stream is sys.stdout and args.command == "csv" else {}))
    names = lambda text: [n.strip() for n in (text or "").split(",") if n.strip()]
    try:
        project = uixlib.find_project(args.project)
        if args.command == "list":
            texts = Texts(project)
            keys = [r["key"] for r in texts.uses.get(args.board) or []] if args.board else dict.fromkeys(k for t in texts.tables.values() for k in t)
            out = {"texts": [{"code": texts.codes.get(k), "key": k, "values": {lang: t.get(k) for lang, t in texts.tables.items()}} for k in keys]}
            lines = ["%s  %s  %s" % (r["code"] or "no code", r["key"], " | ".join(str(v) for v in r["values"].values())) for r in out["texts"]]
        elif args.command == "csv":
            text = make(Texts(project), names(args.boards), names(args.langs))
            if not args.out:
                sys.stdout.write(text)
                return 0
            path = os.path.abspath(args.out)
            with open(path, "w", encoding="utf-8-sig", newline="") as fh:       # the mark at the start tells a table program that this is UTF-8
                fh.write(text)
            out, lines = {"file": path}, ["wrote %s" % path]
        elif args.command == "read":
            if args.source == "-":
                raw = sys.stdin.buffer.read(BYTES + 1)
            else:
                with open(args.source, "rb") as fh:
                    raw = fh.read(BYTES + 1)
            out = read_table(project, raw)
            lines = told(out) + ["", "Show this to the user. After their yes: texts.py apply"]
        elif args.command == "apply":
            out = apply(project, names(args.take), names(args.skip))
            lines = ["%d texts changed." % len(out["changed"])]
            lines += ["Left as they were: " + ", ".join(out["left"])] if out["left"] else []
            lines += ["Now build and check: " + ", ".join(b["id"] for b in out["boards"])] if out["boards"] else []
            lines += ["A new yes is needed for: " + ", ".join(b["id"] for b in out["boards"] if b["approved"])] if any(b["approved"] for b in out["boards"]) else []
        else:
            out = rename(project, args.old, args.new)
            lines = ["%s is now \"%s\". Change the key in the sources too, then run check.py." % (out["code"] or "The text", out["key"])]
    except (TextsError, uixlib.NoProject, uixlib.BadJson, uixlib.UnsafePath, uixlib.LockHeld, OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False) if args.json else "\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
