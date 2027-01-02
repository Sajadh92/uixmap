#!/usr/bin/env python3
"""Writes plugins/uixmap/data/library.json: the names of every component and style of the library, for the plugin.

The plugin compares it with what a product needs, without asking the site. The drawings stay on the site.
  python3 site/tools/library_index.py           write it
  python3 site/tools/library_index.py --check   exit 1 when it is not the library of today
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT.parent / "plugins/uixmap/data/library.json"


def index():
    args, sys.argv = sys.argv, sys.argv[:1]             # build.py reads the command line when it is loaded
    sys.path.insert(0, str(ROOT))
    import build
    sys.argv = args
    parts, wrong = build.groups()
    if wrong:
        sys.exit("\n".join(wrong))
    names = lambda one: {key: one[key] for key in ("id", "en", "ar")}
    return {"v": 1, "site": "https://uixmap.com",
            "styles": [dict(names(s), idea=s["idea"], fits=s["fits"]) for s in build.styles()],
            "groups": [dict(names(g), kind=g.get("kind", "part"), items=[names(i) for i in g["items"]]) for g in parts]}


def written(data):
    """One line for each component, so that a change of the library is easy to read."""
    line = lambda one: json.dumps(one, ensure_ascii=False)
    groups = ",\n".join('  {"id":%s,"en":%s,"ar":%s,"kind":%s,"items":[\n   %s]}' % (
        *(line(g[key]) for key in ("id", "en", "ar", "kind")), ",\n   ".join(map(line, g["items"]))) for g in data["groups"])
    return '{"v":1,"site":%s,\n "styles":[\n  %s],\n "groups":[\n%s]}\n' % (line(data["site"]), ",\n  ".join(map(line, data["styles"])), groups)


if __name__ == "__main__":
    text = written(index())
    if "--check" in sys.argv:
        same = FILE.is_file() and FILE.read_text(encoding="utf-8") == text
        print("The list of the library in the plugin is %s." % ("up to date" if same else "old: run python3 site/tools/library_index.py"))
        sys.exit(0 if same else 1)
    FILE.write_text(text, encoding="utf-8")
    print("%s: %d KB" % (FILE.name, len(text.encode("utf-8")) // 1024))
