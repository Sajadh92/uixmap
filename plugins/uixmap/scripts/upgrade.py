#!/usr/bin/env python3
"""Bring a project of an older UIX-Map to this version: upgrade.py try | run | stay | list | seen | later | finish | undo.

An upgrade has three steps, and this script does only the first one by itself:
  1. the engine and the pages around the design (run)
  2. the content: what the older version wrote is put in order, and what it never asked for is written (list, later)
  3. every page is opened in a browser and looked at (seen)
Until all three are done the upgrade is open. Every answer of this script and of `build.py status` says so.

try     does the whole upgrade in a copy that is thrown away, and says what would happen. The project is not touched.
stay    the owner works on with the version that built the project. They are not asked again for this version. Needs their words.
run     keeps a copy of the project first, then does it. Nothing that was designed or written is changed.
list    what is left of steps 2 and 3, for the project and for each board.
seen    these pages were opened and looked at (id, or "index"). A page that is built again after that has to be looked at again.
later   the owner does not want one part of step 2 now. Needs their words.
finish  closes the upgrade. Refuses while something is left.
undo    puts back the copy that `run` kept, and the owner's choice to stay, if there was one.

`run` writes down that it is at work. If it is killed on the way, every session and every build says so until `undo` or `run`.

A board that the owner approved stays approved: its design did not change. What only this version asks for is kept in
<design>/upgrade.json and counts as "for later" until the board is opened again. A new mistake is an error as always.
Standard library only.
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading

sys.dont_write_bytecode = True

import own
import share
import uixlib

KEPT = own.KEPT
LEFT_OUT = ("dist", ".dirty")       # built again from the sources


class UpgradeError(Exception):
    """The user can read the message and act on it."""


def _ask(project, script, *args):
    """The JSON answer of a script of the engine that is in the project, or None. The old engine knows best what was true before."""
    path = project.path("_engine", script + ".py")
    if not os.path.isfile(path):
        return None
    try:
        done = subprocess.run([sys.executable, "-B", path] + list(args) + ["--project", project.root, "--json"], cwd=project.root,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        data = json.loads(done.stdout.decode("utf-8", "replace"))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None
    return data if isinstance(data, dict) else None


def edited(project):
    """The files of the engine in the project that are not as it was installed. None when no lock can say it."""
    import scaffold
    try:
        lock = uixlib.read_json(project.path("_engine", "engine.lock.json"))["files"]
        return sorted(rel for rel in set(lock) | {r for r in scaffold._files(project.path("_engine")) if r != "engine.lock.json" and "__pycache__" not in r}
                      if lock.get(rel) != _sha(project.path("_engine", *rel.split("/"))))
    except (OSError, KeyError, TypeError, AttributeError, ValueError, uixlib.BadJson):
        return None


def _sha(path):
    return uixlib.sha256_file(path) if os.path.isfile(path) else None


def by_hand(project):
    """The generated files outside the engine that somebody changed, as the checks of the project's own engine know them. Asked in the project itself: a copy has no build record."""
    found = (_ask(project, "check") or {}).get("findings") or []
    return sorted({f["path"] for f in found if f.get("check") == "C16" and f.get("level") == "error" and not f["path"].startswith("_engine/")})


def _only_engine(project, stale):
    """The boards that wait for a new yes for no other reason than a hand in the engine files. The upgrade replaces those files, so the yes holds."""
    import build
    newest, same = build.approvals_of(project), {}
    for id in stale:
        try:
            now, then = own.entry(project, id), newest[id]
        except (KeyError, ValueError, OSError, subprocess.SubprocessError):
            continue
        if all((then.get("groups") or {}).get(g) == (now.get("groups") or {}).get(g) for g in ("own", "shared", "tokens")):
            same[id] = then.get("needs") or {}
    while True:             # what it stands on has to be the same too, as the owner saw it
        bad = [id for id, needs in same.items() if any(n not in same or (newest.get(n) or {}).get("sha256") != sha for n, sha in needs.items())]
        if not bad:
            return list(same)
        for id in bad:
            del same[id]


def before(project, have):
    """What the version in the project says of it: version, approved boards, its errors."""
    status, checked = _ask(project, "build", "status"), _ask(project, "check")
    boards = [b for b in (status or {}).get("boards") or [] if isinstance(b, dict)]
    stale, hands = [b["id"] for b in boards if b.get("effective") == "stale"], edited(project)
    back = _only_engine(project, [b["id"] for b in boards if b.get("effective") in ("stale", "approved")]) if hands and stale else []
    return {"version": have, "asked": status is not None, "edited": hands,
            "approved": [b["id"] for b in boards if b.get("effective") == "approved" or b["id"] in back],
            "stale": [id for id in stale if id not in back],
            "errors": {(f["check"], f["path"]) for f in (checked or {}).get("findings") or [] if f.get("level") == "error"}, "checked": checked is not None}


def _carry(project, ids, version):
    """The approvals of boards that were approved a moment ago, said again for the way this version counts.

    The version before took the words of the rule library into the fingerprint of a board, so a better sentence in the
    library looked like a changed design. The yes, its words and its date stay. Only the fingerprint is new.
    """
    import build
    source = build.Source(project)
    path = project.path("approvals.json")
    data = uixlib.read_json(path) if os.path.isfile(path) else {}
    rows, kept = data.get("approvals") if isinstance(data, dict) else None, []
    newest = build.approvals_of(project)
    for id in ids:
        if id not in newest or id not in source.by_id:
            continue
        entry, _ = build._entry(project, source, id)
        old = newest[id]
        rows.append(dict(old, sha256=entry["sha256"], groups=entry["groups"], needs=entry["needs"], v=entry["v"],
                         carried={"from": version or "unknown", "sha256": old.get("sha256"), "at": uixlib.now_iso()}))
        kept.append(id)
    if kept:
        uixlib.write_json(path, data)
    return kept


def bring(project, have, hands):
    """The upgrade itself, on this folder. have: the version that built it. hands: from by_hand(). The report as a dict."""
    import build
    import check
    import scaffold
    old = before(project, have)
    scaffold.install_engine(project, True)
    first = build.run_build(project, all=True, discard_edits=True)
    found = [f for f in first.findings if f.level == "error"]
    fresh = [f for f in found if old["checked"] and (f.check, f.path) not in old["errors"] and f.check not in ("C16", "R:run")]
    known = [f for f in found if f not in fresh]
    changed = {}
    for row in (build.call_rules(project, "check")[0] or {}).get("stale") or []:
        changed[row["id"]] = {"h": row["new_h"], "boards": row["boards"]}
    earlier = uixlib.upgrade_of(project)
    uixlib.write_json(project.path(uixlib.UPGRADE), {
        "v": 1, "open": True, "seen": {}, "postponed": {}, "from": old["version"] or "unknown", "to": uixlib.ENGINE_VERSION, "at": uixlib.now_iso(), "rules": dict(earlier.get("rules") or {}, **changed),
        "later": (earlier.get("later") or []) + [{"check": f.check, "path": f.path, "board": f.board, "message": f.message} for f in fresh]})
    carried = _carry(project, old["approved"], old["version"])
    build.run_build(project, all=True, discard_edits=True)
    now = {b["id"]: b for b in build.status(project)["boards"]}
    lost = [dict(id=id, why=(now.get(id, {}).get("stale") or {}).get("reason") or now.get(id, {}).get("effective") or "gone") for id in old["approved"] if now.get(id, {}).get("effective") != "approved"]
    return {"way": own.way(old["version"]), "from": old["version"] or "unknown", "to": uixlib.ENGINE_VERSION, "boards": len(now), "approved": len(old["approved"]), "kept": len(old["approved"]) - len(lost), "carried": carried,
            "lost": lost, "waiting": old["stale"], "edited": old["edited"], "discarded": hands, "asked": old["asked"], "later": len(fresh), "errors": [uixlib.format_finding(f) for f in known],
            "refused": [r["id"] for r in first.refused], "left": left(project)}


# ---------------------------------------------------------------- what is still missing

SAYS = {"C18": "texts written on the page, with no key and no code", "C19": "a voice card: the dialect of each language", "R:E_UNDECIDED": "safety or access rules with no decision (needed)",
        "R:W_UNDECIDED": "notes about other rules with no decision (advised)", "R:E_PROFILE": "facts about the board that the rules ask for", "R:W_PROFILE": "facts about the board that the rules ask for"}


def left(project):
    """{"project": [what the whole project lacks], "boards": {id: {check: count}}, "undrawn": [id], "rules": {id: [rule whose words changed]}}."""
    import check
    tree = [b for b in uixlib.read_json(project.path("boards.json")).get("boards") or [] if b.get("status") != "retired" and b.get("kind") != "index"]
    found = check.run(project)
    later = {(row["check"], row["path"], row["message"]) for row in uixlib.upgrade_of(project).get("later") or []}
    postponed = uixlib.upgrade_of(project).get("postponed") or {}
    boards, undrawn = {}, [b["id"] for b in tree if b.get("status") == "todo"]
    tree = [b for b in tree if b["id"] not in undrawn]          # what was never drawn lacks everything, so nothing can be said of it
    for board in tree:
        mine = {}
        for f in found:
            if f.board == board["id"] or f.path.startswith("boards/%s/" % board["id"]) or not f.board and (f.check, f.path, f.message) in later and uixlib.concerns(f, board) and _uses(project, board, f.path):
                mine[f.check] = mine.get(f.check, 0) + 1
        boards[board["id"]] = mine
    whole = []
    if not os.path.isfile(project.path("data", "voice.json")):
        whole.append({"what": "voice", "say": "No voice card yet: which dialect each language speaks. If the owner said it before (an answer, a project rule), carry it over and show it once. Guide: texts.md"})
    drawn = len(os.listdir(project.path("components"))) if os.path.isdir(project.path("components")) else 0
    if not os.path.isfile(project.path("components", "parts.json")) and not os.path.isfile(project.path("parts.json")):
        whole.append({"what": "parts", "say": "No list of the parts that this product needs%s. Guide: parts.md" % (", only the %d that are drawn" % drawn if drawn else "")})
    whole += _words(project, tree)
    if uixlib.upgrade_of(project) and own.order(uixlib.upgrade_of(project).get("from")) < (0, 2, 0) and not share.read(project).get("id"):
        whole.append({"what": "old-pages", "say": "The older version made a private page in Claude for each thing (questions, understanding, approval, boards). Ask the owner once whether there are such pages and whether everything should now live on one page of the project. Guide: upgrade.md, old pages"})
    interfaces = uixlib.read_json(project.path("interfaces.json")).get("interfaces") or []
    if any(not i.get("runs") for i in interfaces):
        whole.append({"what": "runs", "say": "Not said for each interface: is it opened in a browser, installed on the home screen, or an app of a store (`runs`). It decides the bars around a phone. Propose what the understanding says, for a web product \"browser\", and ask for a yes. Guide: understanding.md"})
    if not os.path.isfile(project.path("look", "look.json")):
        whole.append({"what": "look", "say": "The look was never drawn and chosen, so no law says how a new part looks. Guide: look.md"})
    texts = [b["id"] for b in tree if not any(os.path.isfile(project.path("boards", *(b["id"].split("/") + ["text.%s.md" % lang]))) for lang in ("ar", "en"))]
    if texts:
        whole.append({"what": "text", "say": "Drawn boards with no full text for the reader and for the one who builds: %d of %d. Guide: full-text.md" % (len(texts), len(tree)), "boards": texts})
    for code, what, say in (("R:E_UNDECIDED", "rules", "Drawn boards with safety or access rules that have no decision: %d of %d. Decide each one, and draw what it asks for. Guide: board-source.md"),
                            ("C18", "keys", "Drawn boards with texts on the page that have no key and no code: %d of %d. Without a code the owner cannot name a text. Guide: texts.md")):
        mine = [id for id in boards if boards[id].get(code)]
        if mine:
            whole.append({"what": what, "say": say % (len(mine), len(tree)), "boards": mine})
    whole = [dict(one, later=postponed[one["what"]]) if one["what"] in postponed else one for one in whole]
    rules = {}
    for id, row in (uixlib.upgrade_of(project).get("rules") or {}).items():
        for board in row.get("boards") or []:
            rules.setdefault(board, []).append(id)
    return {"project": whole, "boards": boards, "undrawn": undrawn, "rules": rules, "look": unseen(project), "open": is_open(project)}


LONG = 300          # letters in one piece. More than this is a wall on a card.


def _arabic(text):
    letters = [c for c in text if c.isalpha()]
    return bool(letters) and sum("\u0600" <= c <= "\u06ff" for c in letters) * 2 > len(letters)


def _words(project, tree):
    """What the older version wrote that does not fit the new pages: one language only, or everything in one piece."""
    try:
        arabic = uixlib.read_json(project.path("board.config.json"))["project"].get("barLang", "en") == "ar"
    except (OSError, KeyError, uixlib.BadJson):
        return []
    other, long = [], []
    for board in tree:
        folder = project.path("boards", *board["id"].split("/"))
        try:
            own = uixlib.read_json(os.path.join(folder, "board.json"))
        except (OSError, uixlib.BadJson):
            own = {}
        said = [line for line in own.get("summary") or [] if isinstance(line, str)]
        lang = "ar" if arabic else "en"
        purpose = (board.get("purposes") if isinstance(board.get("purposes"), dict) else {}).get(lang) or board.get("purpose") or ""
        if any(_arabic(text) != arabic for text in [str(purpose)] + said if any(c.isalpha() for c in text)):
            other.append(board["id"])
        try:
            brand = uixlib.read_json(os.path.join(folder, "brand.json"))
            said += [str((brand.get("story") or {}).get("text") or "")] + [str(one.get("text") or "") for one in brand.get("sections") or []]
        except (OSError, uixlib.BadJson, AttributeError):
            pass
        if any(len(text) > LONG for text in said):
            long.append(board["id"])
    out = []
    if other:
        out.append({"what": "words", "boards": other, "say": "Boards whose short lines (`purpose`, `summary`) are not in the language that the boards speak: %d of %d. "
                    "The writer says them again in that language. The meaning stays. Guide: board-source.md" % (len(other), len(tree))})
    if long:
        out.append({"what": "long", "boards": long, "say": "Boards with a long text in one piece: %d. Cut it into parts with a title each, in `sections` of brand.json or in "
                    "text.<lang>.md. Every sentence stays. Guide: full-text.md" % len(long)})
    return out


# ---------------------------------------------------------------- the three steps

def is_open(project):
    data = uixlib.upgrade_of(project)
    return bool(data) and "open" in data and bool(data["open"])


def pages(project):
    """{id: what was built last} of every page of the project that a reader can open."""
    import build
    manifest = build.read_manifest(project)
    out = {"index": "built"}
    undrawn = {b["id"] for b in uixlib.read_json(project.path("boards.json")).get("boards") or [] if b.get("status") == "todo"}
    out.update({id: row.get("hash") or "" for id, row in (manifest.get("boards") or {}).items() if id not in undrawn and os.path.isfile(project.path("dist", id.replace("/", "--") + ".html"))})
    out.update({name[:-5].replace("--", "/", 1): "built" for name in sorted(os.listdir(project.path("dist"))) if name.startswith("start--") and name.endswith(".html")} if os.path.isdir(project.path("dist")) else {})
    return out


def unseen(project):
    seen = uixlib.upgrade_of(project).get("seen") or {}
    return [id for id, made in pages(project).items() if seen.get(id) != made] if is_open(project) else []


def _save(project, **more):
    data = uixlib.upgrade_of(project)
    if not data:
        raise UpgradeError("This project was never upgraded, so there is nothing to write down.")
    data.update(more)
    uixlib.write_json(project.path(uixlib.UPGRADE), data)


def seen(project, ids):
    known = pages(project)
    wrong = [id for id in ids if id not in known]
    if wrong:
        raise UpgradeError("No such page: %s. Known: %s" % (", ".join(wrong), ", ".join(known)))
    _save(project, seen=dict(uixlib.upgrade_of(project).get("seen") or {}, **{id: known[id] for id in ids}))
    return {"look": unseen(project)}


def later(project, what, words):
    asked = [one["what"] for one in left(project)["project"]]
    if what not in asked:
        raise UpgradeError('"%s" is not left to do. Left: %s' % (what, ", ".join(asked) or "nothing"))
    _word(project, words)
    _save(project, postponed=dict(uixlib.upgrade_of(project).get("postponed") or {}, **{what: words.strip()}))
    return {"later": what}


def finish(project):
    rest = left(project)
    waits = [one["what"] for one in rest["project"] if not one.get("later")]
    if waits or rest["look"]:
        raise UpgradeError("The upgrade is not finished. Content: %s. Pages that nobody looked at: %s" % (", ".join(waits) or "done", ", ".join(rest["look"]) or "none"))
    _save(project, open=False, finished=uixlib.now_iso())
    return {"finished": True, "later": [one["what"] for one in rest["project"]]}


def where(rest):
    """The three steps in words, so that nobody takes the first one for the whole."""
    waits, put_off = [one["what"] for one in rest["project"] if not one.get("later")], [one["what"] for one in rest["project"] if one.get("later")]
    if not rest["open"]:
        return ["The upgrade is finished." + (" Put off by the owner: %s" % ", ".join(put_off) if put_off else "")] if put_off else []
    return ["THE UPGRADE IS NOT FINISHED. Do not tell the owner that it is.",
            "  step 1, engine and pages: done",
            "  step 2, the content: %s" % ("%d things are left: %s" % (len(waits), ", ".join(waits)) if waits else "done") + (". Put off by the owner: %s" % ", ".join(put_off) if put_off else ""),
            "  step 3, look at every page in a browser: %s" % ("%d pages are left: %s" % (len(rest["look"]), ", ".join(rest["look"])) if rest["look"] else "done"),
            "  Go on with step 2 now, in this same work. Guide: upgrade.md" if waits else "  Go on with step 3 now." if rest["look"] else "  Now: upgrade.py finish, and show the owner the index."]


def _uses(project, board, path):
    """True when a file of the pages belongs to this board."""
    if not path.startswith("pages/"):
        return True
    try:
        own = uixlib.read_json(project.path("boards", *(board["id"].split("/") + ["board.json"])))
    except (OSError, uixlib.BadJson):
        return False
    return any(path.startswith("pages/%s/" % s.get("page")) for s in own.get("screens") or [])


def told(rest):
    lines = where(rest)
    if rest["project"]:
        lines += ["For the whole project:"] + ["  - %s: %s%s" % (one["what"], one["say"], " PUT OFF: \"%s\"" % one["later"] if one.get("later") else "") for one in rest["project"]]
    if rest["project"]:
        lines.append("  The guides are in references/ of the plugin, not in the project.")
    import check
    titles = dict({code: "%s (%s)" % (title, code) for code, _, title in check.CHECKS}, **SAYS)
    for id, mine in rest["boards"].items():
        parts = ["%d %s" % (n, titles.get(c, c)) for c, n in sorted(mine.items())]
        if rest["rules"].get(id):
            parts.append("rules that say it better now, nothing to do: %s" % ", ".join(sorted(rest["rules"][id])))
        lines.append("%s: %s" % (id, "; ".join(parts) or "nothing of its own is missing"))
    if rest["undrawn"]:
        lines.append("not drawn yet, so nothing to bring up: %s" % ", ".join(rest["undrawn"]))
    return lines


# ---------------------------------------------------------------- the owner's choice

def _word(project, words):
    """Stops when this is not what the owner said. Without the hooks no reply is on record, and then the sentence alone counts."""
    import owner
    if not (words or "").strip():
        raise UpgradeError("--words needs what the owner said. Without their word nothing is decided.")
    if owner.spoke(project, words)[0] == owner.NO:
        raise UpgradeError("These are not the words of a reply of the owner. Ask them, and give their whole reply in --words.")


def stay(project, words):
    """The owner works on with the version that built the project. Nothing of it is changed, and they are not asked again for this version."""
    needed(project)
    if own.half(project) or not own.can_stay(project):
        raise UpgradeError(own.first(project))
    _word(project, words)
    return dict(own.stay(project, words), stays=True)


# ---------------------------------------------------------------- the copy that is kept

def _copy(source, target, without=LEFT_OUT):
    shutil.copytree(source, target, symlinks=True, ignore=lambda folder, names: [n for n in names if os.path.abspath(folder) == os.path.abspath(source) and n in without])


def _room(project, name):
    """A new name among the copies, beside the project's marker. git does not see the folder."""
    folder = os.path.join(project.root, KEPT)
    stamp = "%s-%s" % (uixlib.now_iso().replace(":", "").replace("-", "")[:15], name)
    place, n = os.path.join(folder, stamp), 1
    while os.path.exists(place):
        n += 1
        place = os.path.join(folder, "%s-%d" % (stamp, n))
    os.makedirs(folder, exist_ok=True)
    uixlib.write_text(os.path.join(folder, ".gitignore"), "*\n")
    return place


def keep(project, name="before"):
    """A copy of the whole design folder, the built pages too, and beside it what the marker said: the owner's choice to stay."""
    place = _room(project, name)
    _copy(project.design, place + ".part", (".dirty",))
    os.rename(place + ".part", place)       # a copy that was cut off never looks like a whole one
    uixlib.write_json(place + ".json", {"v": 1, "stay": own._marker(project).get("stay")})
    return place


def attempt(project):
    """The report of an upgrade in a copy that nobody keeps."""
    have = needed(project)
    if own.half(project):
        raise UpgradeError(own.first(project))
    hands, stage = by_hand(project), tempfile.mkdtemp(prefix="uixmap-try-")
    try:
        name = os.path.basename(project.design)
        _copy(project.design, os.path.join(stage, name))
        marker = uixlib.read_json(os.path.join(project.root, uixlib.MARKER))
        marker["sources"] = [s if os.path.isabs(s) else os.path.abspath(os.path.join(project.root, s)) for s in marker.get("sources") or []]
        uixlib.write_json(os.path.join(stage, uixlib.MARKER), dict(marker, root=name))
        return bring(uixlib.find_project(stage), have, hands)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def needed(project):
    """The version that the project comes from. An upgrade of a project that is up to date would only hide new mistakes."""
    import scaffold
    have = own.version(project)
    if not have and not own.half(project):
        if scaffold.installed_version(project) is None:
            raise UpgradeError("Nothing was built in %s yet, so there is nothing to upgrade. scaffold.py engine installs the engine." % project.design)
        raise UpgradeError("The project has %s already. upgrade.py list says what is left to do." % uixlib.ENGINE_VERSION)
    if own.newer(project):
        raise UpgradeError(own.first(project))
    for folder, names, files in os.walk(project.design):
        for name in names + files:
            path = os.path.join(folder, name)
            if os.path.islink(path) and not uixlib._inside(os.path.realpath(path), os.path.realpath(project.design)):
                raise UpgradeError("%s is a link to a place outside the design folder, so a copy of the folder would not hold it. Put the files themselves there, then run this again." % project.rel(path))
    return have


def _running(project):
    return os.path.join(project.root, KEPT, own.RUNNING)


def _killed(*_):
    raise SystemExit(143)


def run(project):
    have = needed(project)
    left_over = own.half(project)
    if left_over:                       # begin again from the project as it was, and keep what the stopped one made
        if not os.path.isdir(left_over):
            raise UpgradeError("The copy %s is gone, so this script cannot go back. Take the design folder from git or another copy, and delete %s." % (left_over, _running(project)))
        undo(project, left_over, "stopped")
        have = needed(project)
    place, here = keep(project), threading.current_thread() is threading.main_thread()
    uixlib.write_json(_running(project), {"v": 1, "copy": os.path.basename(place), "at": uixlib.now_iso()})
    signals = [getattr(signal, n) for n in ("SIGTERM", "SIGHUP") if hasattr(signal, n)] if here else []
    then = {s: signal.signal(s, _killed) for s in signals}          # a kill goes the same way back as an error
    try:
        done = dict(bring(project, have, by_hand(project)), backup=place)
        own.choose(project, None)
        os.unlink(_running(project))
        return done
    except BaseException:
        for s in signals:
            signal.signal(s, signal.SIG_IGN)
        made = _put_back(project, place, "failed")      # a half upgrade is worse than none
        os.unlink(_running(project))
        print("UIX-Map upgrade: it did not work, and the project is as it was before. What the upgrade made is in %s." % made, file=sys.stderr)
        raise
    finally:
        for s, old in then.items():
            signal.signal(s, old if old is not None else signal.SIG_DFL)


def _put_back(project, place, name=None):
    """The design folder as the copy has it. The copy stays. name: keep what was there until now under this name, and return where."""
    made = _room(project, name) if name else None
    stage = tempfile.mkdtemp(prefix=".uixmap-back-", dir=project.root)
    try:
        _copy(place, os.path.join(stage, "new"), ())
        os.rename(project.design, os.path.join(stage, "old"))
        try:
            os.rename(os.path.join(stage, "new"), project.design)
        except OSError:
            os.rename(os.path.join(stage, "old"), project.design)
            raise
        if made:
            os.rename(os.path.join(stage, "old"), made)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return made


def undo(project, place=None, name="after"):
    folder = os.path.join(project.root, KEPT)
    copies = sorted(n for n in os.listdir(folder) if "-before" in n and not n.endswith(".part") and os.path.isdir(os.path.join(folder, n))) if os.path.isdir(folder) else []
    place = place or own.half(project) or copies and os.path.join(folder, copies[-1])
    if not place or not os.path.isdir(place):
        raise UpgradeError("There is no copy to put back in %s." % KEPT)
    after = _put_back(project, place, name)     # what was done since is not lost
    own.choose(project, own._read(place + ".json").get("stay"))
    if os.path.isfile(_running(project)):
        os.unlink(_running(project))
    return {"restored": place, "kept": after}


# ---------------------------------------------------------------- command line

def choice(data):
    """What to read and what to ask, after the try."""
    out = ["what changes on the way from %s to %s, for the owner and for you. Read each one, in this order:" % (data["from"], data["to"])]
    out += ["  %s" % path for path in data["way"]] or ["  no migration file, so say that you do not know what changes"]
    return out + ["Now ask the owner one question with two answers. Both are fine, and the choice can change later:",
                  "  upgrade: upgrade.py run. A copy is kept, and upgrade.py undo goes back",
                  "  stay on %s: upgrade.py stay --words \"<what they said>\". The boards go on with the engine in the project" % data["from"]]


def lines_of(data, tried):
    out = ["%s: %s to %s, %d boards" % ("Tried in a copy, nothing was changed" if tried else "Step 1 of 3 is done", data["from"], data["to"], data["boards"])]
    out.append("approvals: %d of %d stay" % (data["kept"], data["approved"]) if data["asked"] else "approvals: the engine in the project gave no answer, so each approved board has to be looked at")
    out += ["  %s waits for a new yes (%s)" % (one["id"], one["why"]) for one in data["lost"]]
    if data["waiting"]:
        out.append("  waited for a new yes before the upgrade too: %s" % ", ".join(data["waiting"]))
    if data["refused"]:
        out.append("not built, because the understanding is not approved: %s" % ", ".join(data["refused"]))
    if data["edited"]:
        out.append("the engine in the project was changed by hand. It is replaced, so these changes go (the copy keeps them). Tell the owner: %s" % ", ".join("_engine/" + n for n in data["edited"]))
    elif data["edited"] is None:
        out.append("the engine in the project has no list of its files, so nobody can say whether it was changed by hand")
    if data["discarded"]:
        out.append("generated files that were changed by hand are written anew, so these changes go (the copy keeps them). Put them in the sources if the owner wants them: %s" % ", ".join(data["discarded"]))
    out.append("for later, asked only by this version: %d" % data["later"])
    out.append("errors that were there before: %d" % len(data["errors"]))
    out += ["  " + line for line in data["errors"][:20]]
    if data.get("backup"):
        out.append("the project as it was: %s" % data["backup"])
    return out + (told(data["left"])[len(where(data["left"])):] + choice(data) if tried else told(data["left"]))


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true")
    parser = argparse.ArgumentParser(prog="upgrade.py", description="Bring a project of an older UIX-Map to this version.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, said in (("try", "do it in a copy and say what would happen"), ("stay", "the owner stays on the version of the project"), ("run", "keep a copy, then do it"), ("list", "what is left of steps 2 and 3"),
                       ("seen", "these pages were looked at in a browser"), ("later", "the owner puts off one part of step 2"), ("finish", "close the upgrade when nothing is left"), ("undo", "put back the copy that was kept")):
        one = commands.add_parser(name, parents=[common], help=said)
        if name == "seen":
            one.add_argument("ids", nargs="+", metavar="ID")
        elif name == "stay":
            one.add_argument("--words", required=True, help="what the owner said")
        elif name == "later":
            one.add_argument("what")
            one.add_argument("--words", required=True, help="what the owner said")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        project = uixlib.find_project(args.project)
        if args.command == "try":
            data = attempt(project)
            lines = lines_of(data, True)
        elif args.command == "run":
            data = run(project)
            lines = lines_of(data, False)
        elif args.command == "seen":
            data = seen(project, args.ids)
            lines = ["written down. Pages still to look at: %s" % (", ".join(data["look"]) or "none")]
        elif args.command == "later":
            data = later(project, args.what, args.words)
            lines = ["put off: %s" % args.what]
        elif args.command == "stay":
            data = stay(project, args.words)
            lines = ["The project stays on %s. Nothing was changed. The owner is asked again only when a version after %s comes, or when they ask." % (data["on"], data["offered"]),
                     "Work as usual: the scripts of the plugin hand over to the engine in the project."]
        elif args.command == "finish":
            data = finish(project)
            lines = ["The upgrade is finished." + (" Put off by the owner: %s" % ", ".join(data["later"]) if data["later"] else "")]
        elif args.command == "undo":
            data = undo(project)
            lines = ["put back: %s" % data["restored"], "what was there until now: %s" % data["kept"], "Next: build.py build --all"]
        else:
            data = left(project)
            lines = told(data)
    except Exception as err:
        import build
        import scaffold
        known = (UpgradeError, uixlib.NoProject, uixlib.BadJson, uixlib.LockHeld, build.BuildError, scaffold.UsageError, scaffold.Refused, OSError, ValueError)
        if not isinstance(err, known):
            raise
        print("UIX-Map upgrade: %s" % err, file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False) if args.json else "\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
