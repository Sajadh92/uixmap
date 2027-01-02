"""The component library of UIX-Map: components in many styles, as a start for the look of a product.

The library is on uixmap.com. The plugin holds only its index, data/library.json: the names, and what each style fits. This script
prints them, with the address where each one can be read. It uses no network and writes nothing.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import os

import uixlib


def names():
    return uixlib.read_json(os.path.join(uixlib.data_dir(), "library.json"))


def show(data, group, find):
    words = (find or "").lower().split()
    lines, places = [], []
    for one in [] if group else data["styles"]:
        if all(w in ("%s %s %s %s %s" % (one["id"], one["en"], one["ar"], one["fits"]["en"], one["fits"]["ar"])).lower() for w in words):
            lines.append("style %s (%s)%s" % (one["id"], one["en"], ": " + one["fits"]["en"] if one["fits"]["en"] else ""))
            places.append("styles/%s.css" % one["id"])
    for one in data["groups"]:
        if group and one["id"] != group:
            continue
        items = [i for i in one["items"] if all(w in ("%s %s %s %s" % (i["id"], i.get("en"), i.get("ar"), one["id"])).lower() for w in words)]
        if items:
            lines.append("%s: %s" % (one["id"], ", ".join(i["id"] for i in items)))
            places.append("groups/%s.json" % one["id"])
    if not lines:
        return ["Nothing in the library fits."]
    if group or words:
        lines += ["To read them (references/look.md):"] + ["%s/library/v1/%s" % (data["site"], place) for place in places]
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(prog="library.py", description="The index of the component library on uixmap.com.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("list", help="the styles, what each one fits, and the components; or those that fit a word, with their address")
    one.add_argument("--group", metavar="ID")
    one.add_argument("--find", metavar="WORDS")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        print("\n".join(show(names(), args.group, args.find)))
    except (uixlib.BadJson, OSError, ValueError, KeyError, TypeError) as err:
        print(err, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
