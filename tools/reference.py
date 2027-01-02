#!/usr/bin/env python3
"""The reference project of the plugin: build it with the plugin as it is now, and compare how it looks with the kept pictures.

  python3 tools/reference.py compare            before every release: 0 when every board still looks the same
  python3 tools/reference.py keep [name,name]   after you LOOKED at each difference and want it: keep the new pictures
  python3 tools/reference.py small [name,name]  make the smaller copies for the plugin again; keep does it by itself
  python3 tools/reference.py build DIR          only build it, to open it or to put it on the site
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/uixmap"
SOURCE, PICTURES, OUT, SMALL = ROOT / "site/reference/rivercare", ROOT / "site/reference/pictures", ROOT / "tools/.reference", PLUGIN / "reference/pictures"
NOW = "2027-01-01T08:05:00Z"           # the boards show when they changed: a fixed time, so that a picture differs only when the design does


def build(folder):
    """Build a copy of the project in `folder`. The source is never written."""
    folder = Path(folder)
    shutil.copytree(SOURCE, folder, dirs_exist_ok=True)
    for args in (["scaffold.py", "engine", "--project", str(folder)], ["build.py", "build", "--project", str(folder), "--all"]):
        done = subprocess.run([sys.executable, str(PLUGIN / "scripts" / args[0])] + args[1:], env=dict(os.environ, UIXMAP_NOW=NOW),
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        if done.returncode:
            sys.exit(done.stdout[-3000:])
    return folder / "design/dist"


def small(names=()):
    """The plugin ships smaller copies: Claude compares boards with them, and the marketplace reads every file of a plugin."""
    return subprocess.run(["node", str(ROOT / "tools/reference.js"), "-", str(PICTURES), "small", str(SMALL), *names]).returncode


def main(args):
    if args[:1] == ["build"] and len(args) == 2:
        print(build(args[1]))
        return 0
    if args[:1] == ["small"]:
        return small(args[1:2])
    if args[:1] not in (["compare"], ["keep"]):
        sys.exit(__doc__)
    if args[0] == "compare" and OUT.exists():
        shutil.rmtree(OUT)
    with tempfile.TemporaryDirectory() as folder:
        dist = build(Path(folder) / "rivercare")
        code = subprocess.run(["node", str(ROOT / "tools/reference.js"), str(dist), str(PICTURES), args[0], str(OUT)] + args[1:2]).returncode
    names = {one["name"] + ".webp" for one in json.loads((ROOT / "tools/reference.json").read_text(encoding="utf-8"))["pictures"]}
    old = sorted(one.name for one in PICTURES.glob("*.webp") if one.name not in names)
    if old:
        print("no longer in tools/reference.json:", ", ".join(old))
    if code and args[0] == "compare":
        print("Open the pictures in tools/.reference. A change you did not want is a fault. Keep one you want with: python3 tools/reference.py keep <name>")
    if args[0] == "keep":
        code = code or small(args[1:2])
    return code or bool(old)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
