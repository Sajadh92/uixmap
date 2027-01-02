#!/usr/bin/env python3
"""Writes the library into the plugin, so that the plugin never has to fetch a part.

  plugins/uixmap/data/library.json   the names of every component and style
  plugins/uixmap/library/            the markup, the CSS and the script of them, as plain text

  python3 site/tools/library_index.py           write it
  python3 site/tools/library_index.py --check   exit 1 when it is not the library of today
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT.parent / "plugins/uixmap"
FILE, FOLDER = PLUGIN / "data/library.json", PLUGIN / "library"
LARGEST = 230 * 1024        # the marketplace holds back a plugin with a file over 256 KiB, or with more than 512 files


def load():
    args, sys.argv = sys.argv, sys.argv[:1]             # build.py reads the command line when it is loaded
    sys.path.insert(0, str(ROOT))
    import build
    sys.argv = args
    parts, wrong = build.groups()
    if wrong:
        sys.exit("\n".join(wrong))
    return parts, build.styles(), build.read(build.LIB / "base.css")


def index(parts, styles):
    names = lambda one: {key: one[key] for key in ("id", "en", "ar")}
    return {"v": 1, "site": "https://uixmap.com",
            "styles": [dict(names(s), idea=s["idea"], fits=s["fits"]) for s in styles],
            "groups": [dict(names(g), kind=g.get("kind", "part"), items=[names(i) for i in g["items"]]) for g in parts]}


def written(data):
    """One line for each component, so that a change of the library is easy to read."""
    line = lambda one: json.dumps(one, ensure_ascii=False)
    groups = ",\n".join('  {"id":%s,"en":%s,"ar":%s,"kind":%s,"items":[\n   %s]}' % (
        *(line(g[key]) for key in ("id", "en", "ar", "kind")), ",\n   ".join(map(line, g["items"]))) for g in data["groups"])
    return '{"v":1,"site":%s,\n "styles":[\n  %s],\n "groups":[\n%s]}\n' % (line(data["site"]), ",\n  ".join(map(line, data["styles"])), groups)


def files(parts, styles, base):
    """{name: text}. Each piece stands below a line of its own, `<!--part kind name-->`; the pieces fill a few files in order."""
    pieces = [("base", "base", base)] + [("style", s["id"], s["css"]) for s in styles]
    for group in parts:
        pieces += [("html", item["id"], item["html"]) for item in group["items"]]
        pieces += [(kind, group["id"], group[kind]) for kind in ("css", "js") if group[kind]]
    found, text, size = {}, [], 0
    for kind, name, body in pieces:
        if "<!--part " in body:
            sys.exit("%s holds the line that parts the pieces." % name)
        piece = "<!--part %s %s-->\n%s\n" % (kind, name, body.rstrip("\n"))
        more = len(piece.encode("utf-8"))
        if text and size + more > LARGEST:
            found["parts-%02d.txt" % (len(found) + 1)], text, size = "".join(text), [], 0
        text.append(piece)
        size += more
    found["parts-%02d.txt" % (len(found) + 1)] = "".join(text)
    return found


if __name__ == "__main__":
    parts, styles, base = load()
    wanted = {FILE: written(index(parts, styles))}
    wanted.update({FOLDER / name: text for name, text in files(parts, styles, base).items()})
    extra = [p for p in FOLDER.glob("*") if p not in wanted]
    if "--check" in sys.argv:
        old = [p.name for p, text in wanted.items() if not p.is_file() or p.read_text(encoding="utf-8") != text] + [p.name for p in extra]
        print("The library in the plugin is %s." % ("old (%s): run python3 site/tools/library_index.py" % ", ".join(old) if old else "up to date"))
        sys.exit(1 if old else 0)
    FOLDER.mkdir(exist_ok=True)
    for path in extra:
        path.unlink()
    for path, text in wanted.items():
        path.write_text(text, encoding="utf-8", newline="\n")
        print("%s: %d KB" % (path.name, len(text.encode("utf-8")) // 1024))
