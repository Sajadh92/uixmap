#!/usr/bin/env python3
"""The reference project of the plugin: build it with the plugin as it is now, and compare how it looks with the kept pictures.

  python3 tools/reference.py compare            before every release: 0 when every board still looks the same
  python3 tools/reference.py keep [name,name]   after you LOOKED at each difference and want it: keep the new pictures
  python3 tools/reference.py build DIR          only build it, to open it or to put it on the site
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins/uixmap"
SOURCE, PICTURES, OUT = PLUGIN / "reference/rafid", PLUGIN / "reference/pictures", ROOT / "tools/.reference"


def build(folder):
    """Build a copy of the project in `folder`. The source in the plugin is never written."""
    folder = Path(folder)
    shutil.copytree(SOURCE, folder, dirs_exist_ok=True)
    for args in (["scaffold.py", "engine", "--project", str(folder)], ["build.py", "build", "--project", str(folder), "--all"]):
        done = subprocess.run([sys.executable, str(PLUGIN / "scripts" / args[0])] + args[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        if done.returncode:
            sys.exit(done.stdout[-3000:])
    return folder / "design/dist"


def main(args):
    if args[:1] == ["build"] and len(args) == 2:
        print(build(args[1]))
        return 0
    if args[:1] not in (["compare"], ["keep"]):
        sys.exit(__doc__)
    if args[0] == "compare" and OUT.exists():
        shutil.rmtree(OUT)
    with tempfile.TemporaryDirectory() as folder:
        dist = build(Path(folder) / "rafid")
        code = subprocess.run(["node", str(ROOT / "tools/reference.js"), str(dist), str(PICTURES), args[0], str(OUT)] + args[1:2]).returncode
    names = {one["name"] + ".webp" for one in json.loads((ROOT / "tools/reference.json").read_text(encoding="utf-8"))["pictures"]}
    old = sorted(one.name for one in PICTURES.glob("*.webp") if one.name not in names)
    if old:
        print("no longer in tools/reference.json:", ", ".join(old))
    if code and args[0] == "compare":
        print("Open the pictures in tools/.reference. A change you did not want is a fault. Keep one you want with: python3 tools/reference.py keep <name>")
    return code or bool(old)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
