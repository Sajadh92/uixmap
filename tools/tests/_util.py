"""Shared helpers for the P3 tests. Python 3.9, standard library only.

The scripts are called the way an agent calls them: as a process, with JSON on stdout.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(ROOT, "plugins", "uixmap")
RULES = os.path.join(PLUGIN, "scripts", "rules.py")
BUILD = os.path.join(ROOT, "tools", "build_rules_data.py")
DATA = os.path.join(PLUGIN, "data")
PROFILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "evals", "profiles.json")
SRC = os.path.join(ROOT, "docs", "plan")

PINNED_VERSION = "2026-12-24"
FACETS = ("part", "job", "pull", "habit", "stakes", "input", "screen", "host",
          "shape", "volume", "people", "lang", "net")
UNDERSTANDING_FACETS = ("pull", "habit", "people", "net")
CONFIG_FACETS = ("input", "screen", "host", "lang")
SCREEN_FACETS = ("part", "job", "stakes", "shape", "volume")
GUARDS = ("CL4 CL18 SP2 MO1 MO8 MO10 FM69 AU19 DT11 DT19 "
          "AX1 AX3 AX4 AX14 AX15 AX20 AX36 AX37").split()

# Interface answers for the temporary projects. Test data only.
DEFAULT_FACETS = {
    "pull": ["duty"], "habit": ["regular"], "people": ["shared", "roles"], "net": ["weak"],
    "input": ["touch", "pointer"], "screen": ["phone", "desktop"], "host": ["web"],
    "lang": ["rtl", "multilang"],
}


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def pinned():
    """True when the built library is the one the pinned numbers were measured on."""
    try:
        return load(os.path.join(DATA, "rules", "index.json"))["version"] == PINNED_VERSION
    except (OSError, ValueError, KeyError):
        return False


def run_raw(*args, cwd=None, stdin=None, script=RULES):
    """Run a script and return (code, stdout bytes, stderr bytes)."""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_ROOT"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if stdin is not None and not isinstance(stdin, bytes):
        stdin = json.dumps(stdin, ensure_ascii=False).encode("utf-8")
    done = subprocess.run([sys.executable, script] + [str(a) for a in args],
                          cwd=cwd or ROOT, env=env, input=stdin if stdin is not None else b"",
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    return done.returncode, done.stdout, done.stderr


def _json(raw):
    try:
        return json.loads(raw.decode("utf-8"))
    except ValueError:
        return None


def run(*args, cwd=None, stdin=None, script=RULES):
    """Run a script and return (code, stdout as JSON or None, stderr as JSON or None)."""
    code, out, err = run_raw(*args, cwd=cwd, stdin=stdin, script=script)
    return code, _json(out), _json(err)


def set_flags(sets):
    """{"part": ["list"], "volume": "unknown", "net": []} -> --set options."""
    flags = []
    for facet, value in sets.items():
        text = value if isinstance(value, str) else ",".join(value)
        flags += ["--set", "%s=%s" % (facet, text)]
    return flags


def match(product, *flags, **sets):
    """Match one test product. Raises when the script fails, so a crash is never a wrong set."""
    code, out, err = run("match", "--profile", PROFILES, "--product", product,
                         *(list(flags) + set_flags(sets)))
    if code != 0 or out is None:
        raise AssertionError("match %s failed with exit %s: %s" % (product, code, err))
    return out


def ids(rows, key="id"):
    return [row[key] for row in rows]


def error_code(err):
    return ((err or {}).get("error") or {}).get("code")


def make_design(tmp, interface, screens, boards, facets=None):
    """Write a minimal project in the shapes of p3-rules.md 3.2. Returns the project folder.

    screens: [{"id": "orders", "part": [...], "job": [...], ...}]
    boards:  [{"id": "m/20-orders", "kind": "screens", "needs": [...], "profile": {...}, "rules": [...]}]
    facets:  answers of the interface, DEFAULT_FACETS when absent; leave a key out to test a missing one.
    """
    facets = DEFAULT_FACETS if facets is None else facets
    design = os.path.join(tmp, "design")
    save(os.path.join(tmp, ".uixmap.json"), {"v": 1, "root": "design"})
    save(os.path.join(design, "board.config.json"), {
        "v": 1, "demo": False, "project": {"id": "test", "name": "Test", "barLang": "en"},
        "answers": {"interfaces": {interface: {f: {"value": facets[f]} for f in CONFIG_FACETS if f in facets}}}})
    save(os.path.join(design, "interfaces.json"), {
        "v": 1, "interfaces": [{"id": interface, "name": interface, "tech": "unknown",
                                "devices": [], "roles": []}]})
    save(os.path.join(design, "understanding", interface + ".profile.json"), {
        "v": 1, "interface": interface,
        "facets": {f: "unknown" if facets[f] == "unknown" else {"tags": facets[f], "evidence": "test"}
                   for f in UNDERSTANDING_FACETS if f in facets},
        "screens": [dict({"evidence": "test"}, **s) for s in screens]})
    save(os.path.join(design, "boards.json"), {"v": 1, "boards": [
        {"id": b["id"], "interface": b["id"].split("/")[0], "kind": b.get("kind", "screens"),
         "title": b["id"], "needs": b.get("needs", []), "status": "wip", "version": 1}
        for b in boards]})
    for b in boards:
        save(os.path.join(design, "boards", *(b["id"].split("/") + ["board.json"])), {
            "v": 1, "id": b["id"], "title": b["id"], "profile": b.get("profile", {}),
            "screens": [], "rules": b.get("rules", [])})
    return tmp
