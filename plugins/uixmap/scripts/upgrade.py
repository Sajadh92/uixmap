#!/usr/bin/env python3
"""Bring a project of an older UIX-Map to this version: upgrade.py try | run | list | undo.

try     does the whole upgrade in a copy that is thrown away, and says what would happen. The project is not touched.
run     keeps a copy of the project first, then does it. Nothing that was designed or written is changed.
list    what each board still lacks under the rules of this version.
undo    puts back the copy that `run` kept.

A board that the owner approved stays approved: its design did not change. What only this version asks for is kept in
<design>/upgrade.json and counts as "for later" until the board is opened again. A new mistake is an error as always.
Standard library only.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

import uixlib

KEPT = ".uixmap-backup"             # beside .uixmap.json, never inside the design folder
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


def before(project):
    """What the version in the project says of it: version, approved boards, its errors."""
    import scaffold
    status, checked = _ask(project, "build", "status"), _ask(project, "check")
    return {"version": scaffold.installed_version(project), "asked": status is not None,
            "approved": [b["id"] for b in (status or {}).get("boards") or [] if b.get("effective") == "approved"],
            "stale": [b["id"] for b in (status or {}).get("boards") or [] if b.get("effective") == "stale"],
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


def bring(project):
    """The upgrade itself, on this folder. The report as a dict."""
    import build
    import check
    import scaffold
    old = before(project)
    if old["version"] is None:
        raise UpgradeError("There is no _engine/ in %s, so there is nothing to upgrade. scaffold.py engine installs it." % project.rel(project.design) or project.design)
    scaffold.install_engine(project, True)
    first = build.run_build(project, all=True, discard_edits=True)
    found = [f for f in first.findings if f.level == "error"]
    fresh = [f for f in found if old["checked"] and (f.check, f.path) not in old["errors"] and f.check not in ("C16", "R:run")]
    own = [f for f in found if f not in fresh]
    changed = {}
    for row in (build.call_rules(project, "check")[0] or {}).get("stale") or []:
        changed[row["id"]] = {"h": row["new_h"], "boards": row["boards"]}
    earlier = uixlib.upgrade_of(project)
    uixlib.write_json(project.path(uixlib.UPGRADE), {
        "v": 1, "from": old["version"] or "unknown", "to": uixlib.ENGINE_VERSION, "at": uixlib.now_iso(), "rules": dict(earlier.get("rules") or {}, **changed),
        "later": (earlier.get("later") or []) + [{"check": f.check, "path": f.path, "board": f.board, "message": f.message} for f in fresh]})
    carried = _carry(project, old["approved"], old["version"])
    build.run_build(project, all=True, discard_edits=True)
    now = {b["id"]: b for b in build.status(project)["boards"]}
    lost = [dict(id=id, why=(now.get(id, {}).get("stale") or {}).get("reason") or now.get(id, {}).get("effective") or "gone") for id in old["approved"] if now.get(id, {}).get("effective") != "approved"]
    return {"from": old["version"] or "unknown", "to": uixlib.ENGINE_VERSION, "boards": len(now), "approved": len(old["approved"]), "kept": len(old["approved"]) - len(lost), "carried": carried,
            "lost": lost, "waiting": old["stale"], "asked": old["asked"], "later": len(fresh), "errors": [uixlib.format_finding(f) for f in own],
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
    interfaces = uixlib.read_json(project.path("interfaces.json")).get("interfaces") or []
    if any(not i.get("runs") for i in interfaces):
        whole.append({"what": "runs", "say": "Not said for each interface: is it opened in a browser, installed on the home screen, or an app of a store (`runs`). It decides the bars around a phone. Propose what the understanding says, for a web product \"browser\", and ask for a yes. Guide: understanding.md"})
    if not os.path.isfile(project.path("look", "look.json")):
        whole.append({"what": "look", "say": "The look was never drawn and chosen, so no law says how a new part looks. Guide: look.md"})
    texts = [b["id"] for b in tree if not any(os.path.isfile(project.path("boards", *(b["id"].split("/") + ["text.%s.md" % lang]))) for lang in ("ar", "en"))]
    if texts:
        whole.append({"what": "text", "say": "Drawn boards with no full text for the reader and for the one who builds: %d of %d. Guide: full-text.md" % (len(texts), len(tree)), "boards": texts})
    rules = {}
    for id, row in (uixlib.upgrade_of(project).get("rules") or {}).items():
        for board in row.get("boards") or []:
            rules.setdefault(board, []).append(id)
    return {"project": whole, "boards": boards, "undrawn": undrawn, "rules": rules}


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
    lines = ["For the whole project:"] + ["  - " + one["say"] for one in rest["project"]] if rest["project"] else []
    if rest["project"]:
        lines.append("  The guides are in references/ of the plugin, not in the project.")
    import check
    titles = dict({code: "%s (%s)" % (title, code) for code, _, title in check.CHECKS}, **SAYS)
    for id, mine in rest["boards"].items():
        parts = ["%d %s" % (n, titles.get(c, c)) for c, n in sorted(mine.items())]
        if rest["rules"].get(id):
            parts.append("rules that say it better now, nothing to do: %s" % ", ".join(sorted(rest["rules"][id])))
        lines.append("%s: %s" % (id, "; ".join(parts) or "nothing is missing"))
    if rest["undrawn"]:
        lines.append("not drawn yet, so nothing to bring up: %s" % ", ".join(rest["undrawn"]))
    return lines


# ---------------------------------------------------------------- the copy that is kept

def _copy(source, target):
    shutil.copytree(source, target, symlinks=True, ignore=lambda folder, names: [n for n in names if os.path.abspath(folder) == os.path.abspath(source) and n in LEFT_OUT])


def keep(project, name=None):
    """A copy of the design folder beside the project's marker. git does not see it."""
    folder = os.path.join(project.root, KEPT)
    stamp = "%s-%s" % (uixlib.now_iso().replace(":", "").replace("-", "")[:15], name or "before")
    place, n = os.path.join(folder, stamp), 1
    while os.path.exists(place):
        n += 1
        place = os.path.join(folder, "%s-%d" % (stamp, n))
    os.makedirs(folder, exist_ok=True)
    uixlib.write_text(os.path.join(folder, ".gitignore"), "*\n")
    _copy(project.design, place)
    return place


def attempt(project):
    """The report of an upgrade in a copy that nobody keeps."""
    needed(project)
    stage = tempfile.mkdtemp(prefix="uixmap-try-")
    try:
        name = os.path.basename(project.design)
        _copy(project.design, os.path.join(stage, name))
        marker = uixlib.read_json(os.path.join(project.root, uixlib.MARKER))
        marker["sources"] = [s if os.path.isabs(s) else os.path.abspath(os.path.join(project.root, s)) for s in marker.get("sources") or []]
        uixlib.write_json(os.path.join(stage, uixlib.MARKER), dict(marker, root=name))
        return bring(uixlib.find_project(stage))
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def needed(project):
    """An upgrade of a project that is up to date would only hide new mistakes."""
    import scaffold
    if scaffold.installed_version(project) == uixlib.ENGINE_VERSION:
        raise UpgradeError("The project has %s already. upgrade.py list says what is left to do." % uixlib.ENGINE_VERSION)


def run(project):
    needed(project)
    place = keep(project)
    try:
        return dict(bring(project), backup=place)
    except BaseException:
        _put_back(project, place)       # a half upgrade is worse than none
        raise


def _put_back(project, place):
    """The design folder as the copy has it. The copy stays."""
    stage = tempfile.mkdtemp(prefix=".uixmap-back-", dir=project.root)
    try:
        _copy(place, os.path.join(stage, "new"))
        os.rename(project.design, os.path.join(stage, "old"))
        try:
            os.rename(os.path.join(stage, "new"), project.design)
        except OSError:
            os.rename(os.path.join(stage, "old"), project.design)
            raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def undo(project):
    folder = os.path.join(project.root, KEPT)
    copies = sorted(n for n in os.listdir(folder) if "-before" in n) if os.path.isdir(folder) else []
    if not copies:
        raise UpgradeError("There is no copy to put back in %s." % KEPT)
    after = keep(project, "after")          # what was done since is not lost
    _put_back(project, os.path.join(folder, copies[-1]))
    return {"restored": os.path.join(folder, copies[-1]), "kept": after}


# ---------------------------------------------------------------- command line

def lines_of(data, tried):
    out = ["%s: %s to %s, %d boards" % ("Tried in a copy, nothing was changed" if tried else "Upgraded", data["from"], data["to"], data["boards"])]
    out.append("approvals: %d of %d stay" % (data["kept"], data["approved"]) if data["asked"] else "approvals: the engine in the project gave no answer, so each approved board has to be looked at")
    out += ["  %s waits for a new yes (%s)" % (one["id"], one["why"]) for one in data["lost"]]
    if data["waiting"]:
        out.append("  waited for a new yes before the upgrade too: %s" % ", ".join(data["waiting"]))
    if data["refused"]:
        out.append("not built, because the understanding is not approved: %s" % ", ".join(data["refused"]))
    out.append("for later, asked only by this version: %d" % data["later"])
    out.append("errors that were there before: %d" % len(data["errors"]))
    out += ["  " + line for line in data["errors"][:20]]
    if data.get("backup"):
        out.append("the project as it was: %s" % data["backup"])
    return out + told(data["left"])


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true")
    parser = argparse.ArgumentParser(prog="upgrade.py", description="Bring a project of an older UIX-Map to this version.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, said in (("try", "do it in a copy and say what would happen"), ("run", "keep a copy, then do it"), ("list", "what each board still lacks"), ("undo", "put back the copy that was kept")):
        commands.add_parser(name, parents=[common], help=said)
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
