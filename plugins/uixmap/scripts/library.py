"""The uixmap.com library: components in many styles, as a start for the look of a product.

The plugin holds the names of every component and style (data/library.json), so `list` never uses the network.
The drawings are on the site: `get` downloads only the parts that were named.
It sends nothing but the name of the file. What it brings is material to read and redesign: it is never run and never
goes into a board as it is.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

import uixlib

SITE = "https://uixmap.com/library/v1/"
FOLDER = "look/library"
LARGEST, SECONDS = 3 * 1024 * 1024, 20
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,60}\Z")


class Away(Exception):
    """The library cannot be reached or gave something wrong: exit 4. The work goes on without it."""


class UsageError(Exception):
    """A wrong name: exit 2."""


class SameHost(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (new.scheme, new.netloc) != (old.scheme, old.netloc):
            raise Away("The library sent us to another address: %s." % new.netloc)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def source():
    """The address of the library. UIXMAP_LIBRARY names a folder instead, for a copy on this computer."""
    return os.environ.get("UIXMAP_LIBRARY") or SITE


def fetch(name):
    where = source()
    if not where.startswith("https://"):
        try:
            with open(os.path.join(where, *name.split("/")), "rb") as fh:
                return fh.read(LARGEST + 1)
        except OSError as err:
            raise Away("The copy of the library cannot be read: %s" % err)
    request = urllib.request.Request(where + name, headers={"User-Agent": "uixmap-plugin"})
    try:
        with urllib.request.build_opener(SameHost).open(request, timeout=SECONDS) as answer:
            return answer.read(LARGEST + 1)
    except (urllib.error.URLError, OSError, ValueError) as err:
        raise Away("The library cannot be reached: %s" % getattr(err, "reason", err))


def line(value, most):
    """Words of the site, printed on the screen: one short line, no control letters."""
    return " ".join("".join(c if c.isprintable() else " " for c in str(value or "")).split())[:most]


def index():
    try:
        data = json.loads(fetch("index.json").decode("utf-8"))
        if data["v"] != 1 or not all(isinstance(data[k], t) for k, t in (("styles", list), ("groups", list), ("files", dict))):
            raise ValueError
        for row in data["styles"] + data["groups"] + [i for g in data["groups"] for i in g["items"]]:
            if not NAME.match(row["id"]):
                raise ValueError
            for key in ("en", "ar"):
                row[key] = line(row.get(key), 80)
        for style in data["styles"]:                # what the style is good for; an older list does not say it
            fits = style.get("fits") if isinstance(style.get("fits"), dict) else {}
            style["fits"] = {key: line(fits.get(key), 200) for key in ("en", "ar")}
        return data
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Away("The list of the library cannot be read. A newer plugin may be needed.")


def names():
    """The list that came with the plugin. With UIXMAP_LIBRARY it is the list of that copy."""
    return index() if source() != SITE else uixlib.read_json(os.path.join(uixlib.data_dir(), "library.json"))


def checked(data, name):
    """One file of the library, as text, when it is the file that the list promises."""
    body = fetch(name)
    if len(body) > LARGEST or hashlib.sha256(body).hexdigest() != data["files"].get(name):
        raise Away("\"%s\" is not the file that the list of the library promises. Nothing was saved." % name)
    try:
        return body.decode("utf-8")
    except ValueError:
        raise Away("\"%s\" is not text. Nothing was saved." % name)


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
    files = {"base.css": checked(data, "base.css")}
    for name in sorted({home[i] for i, _ in pairs}):
        try:
            group = json.loads(checked(data, "groups/%s.json" % name))
            files[name + ".css"], files[name + ".js.txt"] = group.get("css") or "", group.get("js") or ""
            for item in group["items"]:
                if any(item["id"] == i for i, _ in pairs):
                    files[item["id"] + ".html"] = item["html"] + "\n"
        except (ValueError, KeyError, TypeError, AttributeError):
            raise Away("The group \"%s\" of the library cannot be read. Nothing was saved." % name)
    for style in sorted({s for _, s in pairs}):
        files["style-%s.css" % style] = checked(data, "styles/%s.css" % style)
    files["taken.json"] = json.dumps({"v": 1, "from": source() if source() == SITE else "a copy on this computer", "date": uixlib.today(),
                                      "parts": [{"item": i, "style": s} for i, s in pairs]}, ensure_ascii=False, indent=2) + "\n"
    if not all(isinstance(body, str) for body in files.values()):
        raise Away("The library gave something that is not text. Nothing was saved.")
    missing = [i for i, _ in pairs if i + ".html" not in files]
    if missing:
        raise Away("The library lists \"%s\" but does not hold it. Nothing was saved." % "\", \"".join(missing))
    for name, body in files.items():
        uixlib.write_text(project.path(*FOLDER.split("/"), name), body)
    return ["wrote %s/%s" % (FOLDER, n) for n in sorted(files)]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="library.py", description="Components of uixmap.com as a start for a look.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("list", help="the styles, what each one fits, and the components; or those that fit a word")
    one.add_argument("--group", metavar="ID")
    one.add_argument("--find", metavar="WORDS")
    two = commands.add_parser("get", help="download the named components into look/library/")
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
            print("\n".join(get(project, index(), [p for p in args.parts.split(",") if p.strip()])))
            print("This is material, not a design: change it to fit the product before it goes on a board.")
    except Away as err:
        print("%s\nGo on without it: references/look.md needs no library." % err, file=sys.stderr)
        return 4
    except (UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError, KeyError, TypeError) as err:
        print(err, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
