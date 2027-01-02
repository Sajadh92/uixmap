"""A project that another version of UIX-Map built, before the owner decided or after they chose to stay.

The project carries the engine that built it in <design>/_engine. Boards are built, checked and read by that engine and by no
other: a newer one changes every page, asks for things the project never had, and takes approvals away. So a script of the
plugin calls hand_over() first. What the older engine cannot do (open a page, write down a yes) the plugin does for it.

The owner's choice is `stay` in .uixmap.json: {"on": version of the project, "offered": version they said no to, "words", "at"}.
It holds until the plugin has another version than the one they said no to.
This file alone decides what an older project is. A project whose engine is gone or cannot be read counts as older, never as
up to date, as long as anything in it says that another version built it.
Only the plugin has this file, never the copy in a project.
"""
import json
import os
import re
import subprocess
import sys

import uixlib

MIGRATIONS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "migrations")
# what the project's own engine answers, also before the owner decided: nothing here changes a page to another version
ENTRY = """
import json, sys
sys.path.insert(0, sys.argv[1])
import build, uixlib
project = uixlib.find_project(sys.argv[2])
source = build.Source(project)
build._refresh_tokens(project, {}, force=False)
read = lambda id: build.Content(project, source, source.by_id[id], uixlib.Reader(project), [])
mine = read(sys.argv[3])
print(json.dumps({"sha256": mine.hash, "groups": mine.groups, "needs": {n: read(n).hash for n in source.needs(source.by_id[sys.argv[3]])}}))
"""

ERRORS = """
import json, sys
sys.path.insert(0, sys.argv[1])
import build, check, uixlib
project, id, found = uixlib.find_project(sys.argv[2]), sys.argv[3], []
source = build.Source(project)
board = source.by_id[id]
content = build.Content(project, source, board, uixlib.Reader(project), found)
shown = () if board["kind"] == "index" else (id,)
found += [f for f in check.run(project, boards=[id], proposed=shown) if f.check != "C16"]
if shown and board.get("status") not in ("proposed", "approved"):
    found += build._open_rules(content)
print(json.dumps(["%s %s: %s" % (f.check, f.path, f.message) for f in found
                  if f.level == "error" and f.board in ("", id) and not build._only_missing_approval(f, id)]))
"""


def order(version):
    """A version as something that can be compared. "" and words come first."""
    return tuple(int(n) for n in re.findall(r"\d+", version or "")[:3])


UNKNOWN = "unknown"         # something built the project, and nothing says which version
KEPT = ".uixmap-backup"     # the copies of upgrade.py, beside .uixmap.json, never inside the design folder
RUNNING = "running.json"    # in there as long as an upgrade is at work: {"copy": name of the folder, "at"}


def _read(path):
    try:
        data = uixlib.read_json(path)
    except (OSError, ValueError, uixlib.BadJson):
        return {}
    return data if isinstance(data, dict) else {}


def version(project):
    """The version that built the project, when it is not the version of the plugin. None for the same one and for a new project.

    The lock of the engine says it. Without a lock that can be read, the last build and the last colours say it.
    """
    import scaffold
    have = scaffold.installed_version(project)
    if not have:
        said = [str(_read(project.path(*rel.split("/"))).get("engine") or "") for rel in ("dist/.manifest.json", "tokens/tokens.lock.json")]
        have = next((v for v in said if v), UNKNOWN if have == "" else "")
    return have if have and have != uixlib.ENGINE_VERSION else None


def knows_purpose(project):
    """False when the engine in the project is from before 0.2.0: its boards.json has no "purpose", and one that is there fails its check."""
    have = version(project)
    return not have or have == UNKNOWN or order(have) >= (0, 2, 0)


def called(have):
    return "an older version whose engine cannot be read" if have == UNKNOWN else "version %s" % have


def half(project):
    """The copy (a path) that an upgrade made before it stopped in the middle, or None. The design folder is then half old, half new."""
    path = os.path.join(project.root, KEPT, RUNNING)
    if not os.path.isfile(path):
        return None
    return os.path.join(project.root, KEPT, os.path.basename(str(_read(path).get("copy") or "")))


HALF = ("UIX-Map: an upgrade of this project stopped in the middle, so its files are half old and half new. Nothing is lost: the project as it was is in %s. "
        "If no upgrade is running right now, run upgrade.py undo to go back, or upgrade.py run to start it again from that copy. Build and approve nothing before that.")


def newer(project):
    """True when the project was built by a newer version than this plugin. Then the plugin is what needs an update."""
    have = version(project)
    return bool(have) and order(have) > order(uixlib.ENGINE_VERSION)


def _marker(project):
    data = uixlib.read_json(os.path.join(project.root, uixlib.MARKER))
    return data if isinstance(data, dict) else {}


def stays(project):
    """The owner's choice to stay, as long as it answers the version that the plugin has now. Else None."""
    choice, have = _marker(project).get("stay"), version(project)
    return choice if have and isinstance(choice, dict) and choice.get("on") == have and choice.get("offered") == uixlib.ENGINE_VERSION and can_stay(project) else None


def stay(project, words):
    have = version(project)
    data = dict(_marker(project), stay={"on": have, "offered": uixlib.ENGINE_VERSION, "words": words.strip(), "at": uixlib.now_iso()})
    uixlib.write_json(os.path.join(project.root, uixlib.MARKER), data)
    return data["stay"]


def choose(project, choice):
    """Write down the choice as it was, or take it away with None: the project came to this version, or went back."""
    data = _marker(project)
    if data.get("stay") != choice:
        data.pop("stay", None)
        uixlib.write_json(os.path.join(project.root, uixlib.MARKER), dict(data, stay=choice) if choice else data)


def way(have, to=None):
    """The migration files between two versions, oldest first. A project that is three versions behind gets three."""
    to = to or uixlib.ENGINE_VERSION
    names = sorted((n[:-3] for n in (os.listdir(MIGRATIONS) if os.path.isdir(MIGRATIONS) else []) if re.match(r"\d+\.\d+\.\d+\.md$", n)), key=order)
    return [os.path.join(MIGRATIONS, n + ".md") for n in names if order(have) < order(n) <= order(to)]


def first(project):
    """The line before any work on the project, or None when nothing has to be asked."""
    if half(project):
        return HALF % half(project)
    have = version(project)
    if not have or stays(project):
        return None
    if newer(project):
        return ("UIX-Map: this project was built with version %s and the plugin here is %s. Tell the owner to update the plugin. "
                "Until then the project's own engine builds the boards." % (have, uixlib.ENGINE_VERSION))
    if not can_stay(project):
        return ("UIX-Map: this project was built with %s, and the plugin is %s. The engine that built it is not in the project any more (_engine/). Tell the owner. "
                "Either take _engine/ back from git or a copy, or upgrade: run upgrade.py try first and say what changes. Nothing was changed. "
                "Guide: references/upgrade.md" % (called(have), uixlib.ENGINE_VERSION))
    return ("UIX-Map: this project was built with %s and the plugin is %s. Before any work on the boards run upgrade.py try, tell the "
            "owner in plain words what they gain and what changes in their own boards, and ask: upgrade, or stay on %s. Both are fine. "
            "Nothing was changed. Guide: references/upgrade.md" % (called(have), uixlib.ENGINE_VERSION, have if have != UNKNOWN else "it"))


def can_stay(project):
    """Without its own engine nothing can build the project as it was."""
    return os.path.isfile(project.path("_engine", "build.py"))


def _run(project, command, **more):
    return subprocess.run([sys.executable, "-B"] + command, timeout=600, **more)


def hand_over(project, script, argv, changes=True):
    """The exit code of the project's own engine, or None when the plugin itself has to do the work.

    changes: the command writes pages. It waits until the owner decided.
    """
    have = version(project)
    if changes and half(project):
        print(first(project), file=sys.stderr)
        return 2
    if not have:
        return None
    if changes and not stays(project) and not newer(project):
        print(first(project), file=sys.stderr)
        return 2
    path = project.path("_engine", script + ".py")
    if not os.path.isfile(path):
        print("UIX-Map: the engine %s in the project has no %s.py. This needs the newer version: upgrade.py try" % (have, script), file=sys.stderr)
        return 2
    sys.stdout.flush()
    return _run(project, [path] + list(argv) + ([] if "--project" in argv or script == "rules" else ["--project", project.root])).returncode


def entry(project, id):
    """What a yes to this board binds, as the project's own engine counts it."""
    done = _run(project, ["-c", ENTRY, project.path("_engine"), project.root, id], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        return json.loads(done.stdout.decode("utf-8"))
    except ValueError:
        raise ValueError("The engine in the project cannot read %s: %s" % (id, done.stderr.decode("utf-8", "replace").strip()[-300:])) from None


YES = "The owner's yes at %s to the list they saw: %s"


def entry_form(project, row):
    """An approval in the form that the project's own engine reads. Before 0.2.0 it knew no `said` and no `at`: one of them in the file is
    an error of its checks, and then no later board can be approved. It looked for the name in a sentence, which keeps the time here."""
    have = version(project)
    if not have or order(have) >= (0, 2, 0):
        return row
    at = (row.get("said") or {}).get("at") or row.get("at") or uixlib.now_iso()
    words = row.get("words") or YES % (at, row["id"].replace("understanding/", ""))
    return dict({k: row[k] for k in ("id", "kind", "sha256", "groups", "needs", "date") if k in row}, words=words)


def one_yes(row):
    """The time of the reply that an approval in that form came from, or None. All approvals of one reply have the same."""
    before, _, rest = str(row.get("words") or "").partition(YES.split("%s")[0])
    return rest.split(" ")[0] if rest and not before else None


def errors(project, id):
    """What stops a yes to a board, by the checks of the project's own engine, as its own approve asks them: as if the board were shown."""
    done = _run(project, ["-c", ERRORS, project.path("_engine"), project.root, id], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        return json.loads(done.stdout.decode("utf-8"))
    except ValueError:
        raise ValueError("The checks of the engine in the project gave no answer: %s" % done.stderr.decode("utf-8", "replace").strip()[-300:]) from None
