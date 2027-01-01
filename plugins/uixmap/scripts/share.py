#!/usr/bin/env python3
"""The one private page (artifact) of a UIX-Map project: what is on it, what changed since, and what to ask the owner.

  share.py list                                    files to send, files to take away, and the page they belong to
  share.py saved --url U --id ID --version V       after the page was created or updated: remember it and what it holds
  share.py quiet --said "<their words>"            the owner does not want to be asked again
  share.py ask                                     ask again

This script sends nothing. Claude does that with its own tool, and only after the owner said yes.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uixlib  # noqa: E402

FILE = "share.json"


def read(project):
    try:
        data = uixlib.read_json(project.path(FILE))
    except (FileNotFoundError, uixlib.BadJson):
        return {}
    return data if isinstance(data, dict) else {}


def pages(project):
    """{file name: hash} of every page that belongs on the private page: all of them, the first pages included."""
    folder = project.path("dist")
    names = sorted(n for n in (os.listdir(folder) if os.path.isdir(folder) else []) if n.endswith(".html") and not n.startswith("."))
    out = {}
    for name in names:
        with open(os.path.join(folder, name), "rb") as page:
            out[name] = uixlib.sha256_bytes(page.read())
    return out


def state(project):
    """{"page", "send", "remove", "total"}. "page" is None as long as the project has no private page."""
    saved, now = read(project), pages(project)
    before = saved.get("files") if isinstance(saved.get("files"), dict) else {}
    page = {k: saved.get(k) for k in ("url", "id", "version", "date")} if saved.get("id") else None
    return {"page": page, "quiet": saved.get("quiet") is not None, "total": len(now),
            "send": [name for name, sha in now.items() if not page or before.get(name) != sha],
            "remove": sorted(set(before) - set(now)) if page else []}


def question(project):
    """The line for `build.py open`: what Claude asks in the message that closes this step. None when there is nothing to ask."""
    now = state(project)
    if now["quiet"] or not now["total"] or not now["send"] + now["remove"]:
        return None
    if not now["page"]:
        return ("ask in the same message: should the boards also go on one private page in Claude (an artifact)? %d pages, all on that one page. "
                "How: references/share.md" % now["total"])
    return ("ask in the same message: should you update their private page? Changed since %s: %d of %d pages. Update that same page, never make a second one: %s"
            % (now["page"]["date"], len(now["send"] + now["remove"]), now["total"], now["page"]["url"]))


def _agreed(project, words):
    try:
        import owner
    except ImportError:             # the copy in a project has no record of replies
        return bool((words or "").strip())
    return bool((words or "").strip()) and owner.spoke(project, words)[0] != owner.NO


def main(argv=None):
    parser = argparse.ArgumentParser(prog="share.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    saved = commands.add_parser("saved")
    for name in ("url", "id", "version"):
        saved.add_argument("--" + name, required=True)
    saved.add_argument("--other-page", action="store_true", help="the old page is gone, and the owner agreed to a new one. Needs --said")
    saved.add_argument("--said", help="what the owner said about the new page")
    commands.add_parser("quiet").add_argument("--said", required=True)
    commands.add_parser("ask")
    for one in commands.choices.values():
        one.add_argument("--project", metavar="DIR")
        one.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        project = uixlib.find_project(args.project)
    except (uixlib.NoProject, uixlib.BadJson) as err:
        print(err, file=sys.stderr)
        return 2
    data = read(project)
    if not data and os.path.exists(project.path(FILE)):     # written over, it would lose which page is theirs
        print("%s cannot be read. It says which private page belongs to this project. Repair it or take it back from git first." % FILE, file=sys.stderr)
        return 2
    if args.command == "list":
        now = state(project)
        if args.json:
            print(json.dumps(now, ensure_ascii=False))
            return 0
        print("page: %s" % (now["page"]["url"] if now["page"] else "none yet. Create one for the whole project, after a yes"))
        for word in ("send", "remove"):
            for name in now[word]:
                print("%s: %s" % (word, name))
        return 0
    if args.command == "saved":
        if data.get("id") and data["id"] != args.id and not args.other_page:
            print("This project already has its private page: %s. Everything goes on that one. Update it, and remove the page you just made if the owner agrees."
                  % data.get("url"), file=sys.stderr)
            return 1
        if args.other_page and not _agreed(project, args.said):
            print("--other-page needs --said with the owner's own reply about a new page.", file=sys.stderr)
            return 2
        data.update(v=1, url=args.url, id=args.id, version=args.version, date=uixlib.now_iso(), files=pages(project))
        data.pop("quiet", None)
    elif args.command == "quiet":
        data.update(v=1, quiet={"said": args.said, "date": uixlib.now_iso()})
    else:
        data.pop("quiet", None)
    uixlib.write_json(project.path(FILE), data)
    print("saved in %s" % FILE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
