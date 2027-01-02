"""The component library of UIX-Map: components in many styles, as a start for the look of a product.

Everything is in the plugin: data/library.json holds the names, the folder library/ holds the markup and the CSS. Nothing is
fetched from anywhere. What `get` copies into the project is material to read and redesign: it is never run and never goes
into a board as it is.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import os
import re

import uixlib

FOLDER = "look/library"
HOME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library")
PART = re.compile(r"<!--part (base|style|html|css|js) ([a-z0-9][a-z0-9-]*)-->\n")


class Missing(Exception):
    """The library is not whole: exit 4. The work goes on without it."""


class UsageError(Exception):
    """A wrong name: exit 2."""


def names():
    return uixlib.read_json(os.path.join(uixlib.data_dir(), "library.json"))


def pieces():
    """{(kind, name): text} of the whole library."""
    found = {}
    try:
        for name in sorted(n for n in os.listdir(HOME) if n.endswith(".txt")):
            with open(os.path.join(HOME, name), encoding="utf-8") as fh:
                cut = PART.split(fh.read())
            found.update({(kind, id): body for kind, id, body in zip(cut[1::3], cut[2::3], cut[3::3])})
    except (OSError, ValueError) as err:
        raise Missing("The library of the plugin cannot be read: %s" % err)
    return found


def show(data, group, find):
    words = (find or "").lower().split()
    lines = []
    for one in [] if group else data["styles"]:
        if all(w in ("%s %s %s %s %s" % (one["id"], one["en"], one["ar"], one["fits"]["en"], one["fits"]["ar"])).lower() for w in words):
            lines.append("style %s (%s)%s" % (one["id"], one["en"], ": " + one["fits"]["en"] if one["fits"]["en"] else ""))
    for one in data["groups"]:
        if group and one["id"] != group:
            continue
        items = [i for i in one["items"] if all(w in ("%s %s %s %s" % (i["id"], i.get("en"), i.get("ar"), one["id"])).lower() for w in words)]
        if items:
            lines.append("%s: %s" % (one["id"], ", ".join(i["id"] for i in items)))
    return lines or ["Nothing in the library fits."]


def get(project, data, wanted):
    """wanted: "item=style" pairs. Writes the markup of each item and the CSS that dresses it under look/library/."""
    home = {i["id"]: g["id"] for g in data["groups"] for i in g["items"]}
    styles, pairs = {s["id"] for s in data["styles"]}, []
    for entry in wanted:
        item, _, style = entry.strip().partition("=")
        if item not in home:
            raise UsageError("There is no component \"%s\" in the library. `library.py list --find <word>` looks for one." % item)
        if style not in styles:
            raise UsageError("There is no style \"%s\". The styles: %s." % (style, ", ".join(sorted(styles))))
        pairs.append((item, style))
    if not pairs:
        raise UsageError("Name at least one part, for example button-main=play.")
    have, files = pieces(), {}
    need = {"base.css": ("base", "base")}
    need.update({item + ".html": ("html", item) for item, _ in pairs})
    need.update({"style-%s.css" % style: ("style", style) for _, style in pairs})
    for file, key in need.items():
        if key not in have:
            raise Missing("\"%s\" is not in the library of this plugin. Nothing was saved." % key[1])
        files[file] = have[key]
    for group in sorted({home[item] for item, _ in pairs}):
        files[group + ".css"], files[group + ".js.txt"] = have.get(("css", group), ""), have.get(("js", group), "")
    for name, body in files.items():
        uixlib.write_text(project.path(*FOLDER.split("/"), name), body)
    uixlib.write_json(project.path(*FOLDER.split("/"), "taken.json"),
                      {"v": 1, "from": "the library of the UIX-Map plugin", "date": uixlib.today(), "parts": [{"item": i, "style": s} for i, s in pairs]})
    return ["wrote %s/%s" % (FOLDER, n) for n in sorted(list(files) + ["taken.json"])]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="library.py", description="Components of the library, as a start for a look.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("list", help="the styles, what each one fits, and the components; or those that fit a word")
    one.add_argument("--group", metavar="ID")
    one.add_argument("--find", metavar="WORDS")
    two = commands.add_parser("get", help="copy the named components from the plugin into look/library/")
    two.add_argument("--parts", required=True, metavar="ITEM=STYLE,...", help="for example button-main=play,calendar=fine")
    two.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        if args.command == "list":
            print("\n".join(show(names(), args.group, args.find)))
        else:
            project = uixlib.find_project(args.project)
            print("\n".join(get(project, names(), [p for p in args.parts.split(",") if p.strip()])))
            print("This is material, not a design: change it to fit the product before it goes on a board.")
    except Missing as err:
        print("%s\nGo on without it: references/look.md needs no library." % err, file=sys.stderr)
        return 4
    except (UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError, KeyError, TypeError) as err:
        print(err, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
