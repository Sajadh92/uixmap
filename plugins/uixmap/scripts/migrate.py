#!/usr/bin/env python3
"""A design that is there already comes into UIX-Map as it is: migrate.py add | probe | seen | read | found | confirm | next | picture | compare | check | list.

The source is boards made elsewhere, the code of a front end, a Figma file, or pictures of a finished product.
<design>/migration/<id>/source.json   the source, what was found in it, where each thing goes, the owner's yes to that list
<design>/migration/<id>/facts.json    colours, fonts, sizes, corners and shadows of the source, counted
<design>/migration/<id>/said.tsv      each text of its HTML pages, with file and line
<design>/migration/<id>/seen/         what a page showed while it ran: templates/probe.js, one file for each screen and state
<design>/migration/<id>/figma/        what a connector read of a Figma file, one file or more for each node
<design>/migration/<id>/pictures/     the original and the new board, for the page that shows them side by side
<design>/migration/<id>/compare/      what is different on each board, and why

The source is never written to. Nothing is lost in silence: each thing moves, or stands on the list with a reason.
Nothing is improved in silence: an improvement is a proposal. Standard library only.
"""
import argparse
import collections
import glob
import html.parser
import json
import os
import re
import sys

sys.dont_write_bytecode = True

import look
import sketch
import uixlib
import understanding

FOLDER, KINDS = "migration", ("boards", "code", "figma", "pictures")
THINGS = ("screen", "part", "logo", "picture", "flow", "message", "explanation")
MOVES = ("move", "merge", "leave", "later")
LOOKS = ("colour", "font", "size", "space", "corner", "shadow", "motion")
PAGES = (".html", ".htm")
STYLED = PAGES + (".css", ".scss", ".sass", ".less", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".vue", ".svelte", ".astro", ".dart", ".swift", ".kt", ".xml", ".razor", ".cshtml", ".json")
IMAGES = (".png", ".jpg", ".jpeg", ".webp")
SKIP = {"node_modules", "bower_components", "__pycache__", "Pods", "obj", "coverage", "venv"}      # and every folder that starts with a dot
LOCKS = {"package-lock.json", "composer.lock", "pnpm-lock.yaml"}
LARGE = 24 * 1024 * 1024             # a file above this holds no design that a person wrote
OFTEN = 3                           # a colour used less than this is not asked for by name
BATCH = 4
GENERIC = {"inherit", "initial", "unset", "serif", "sans-serif", "monospace", "system-ui", "ui-monospace", "ui-sans-serif", "ui-serif", "cursive", "fantasy", "emoji", "math", "revert"}
filled, table, rows = look.filled, look.table, look.rows


class MigrateError(sketch.SketchError):
    """The user can read the message and act on it."""


# ---------------------------------------------------------------- the source

def path_of(project, id, *more):
    if not sketch.SLUG.fullmatch(id or ""):
        raise MigrateError("\"%s\" is no id. Small letters, digits and hyphens, for example old-boards." % id)
    return project.path(FOLDER, id, *more)


def every(project):
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(glob.escape(project.path(FOLDER)), "*", "source.json")))


def load(project, id):
    path = path_of(project, id, "source.json")
    if not os.path.isfile(path):
        raise MigrateError("There is no source \"%s\". There are: %s." % (id, ", ".join(every(project)) or "none"))
    data = uixlib.read_json(path)
    if not isinstance(data, dict):
        raise MigrateError("%s must hold one JSON object." % path)
    return data


def save(project, data):
    uixlib.write_json(path_of(project, data["id"], "source.json"), data)
    return data


def folder_of(project, data):
    """The folder or file that is read. For a Figma file it is what the connector wrote."""
    return path_of(project, data["id"], "figma") if data["kind"] == "figma" else os.path.normpath(os.path.join(project.root, *data["place"].split("/")))


def files_of(project, data):
    """[(name inside the source, full path)] of what can hold design. No secret, no installed package, nothing of UIX-Map itself."""
    top, own = folder_of(project, data), {os.path.realpath(project.design), os.path.realpath(os.path.join(project.root, ".uixmap-backup"))}
    if data["kind"] == "figma":
        own = set()
    if os.path.isfile(top):
        return [(os.path.basename(top), top)]
    out = []
    for folder, names, files in os.walk(top):
        names[:] = sorted(n for n in names if n not in SKIP and not n.startswith(".") and os.path.realpath(os.path.join(folder, n)) not in own and not os.path.islink(os.path.join(folder, n)))
        for name in sorted(files):
            path, end = os.path.join(folder, name), os.path.splitext(name)[1].lower()
            if end in STYLED + IMAGES and name not in LOCKS and not understanding.is_secret(name) and not os.path.islink(path) and os.path.getsize(path) <= LARGE:
                out.append((os.path.relpath(path, top).replace(os.sep, "/"), path))
    return out


def prints(project, data):
    return {rel: uixlib.sha256_file(path) for rel, path in files_of(project, data)}


def add(project, id, kind, place, link, title, words):
    if os.path.exists(path_of(project, id, "source.json")):
        raise MigrateError("There is already a source \"%s\"." % id)
    if (kind == "figma") != bool(link) or (kind != "figma") != bool(place):
        raise MigrateError("A Figma file has --link, every other source has --place with its folder or file.")
    data = {"v": 1, "id": id, "kind": kind, "title": title or id, "said": words or "", "at": uixlib.now_iso()}
    if link:
        data["link"] = link
        os.makedirs(path_of(project, id, "figma"), exist_ok=True)
    else:
        full, root = os.path.abspath(os.path.join(project.root, os.path.expanduser(place))), os.path.realpath(project.root)
        real = os.path.realpath(full)
        if not os.path.exists(full):
            raise MigrateError("%s is not there." % place)
        if (real + os.sep).startswith(os.path.realpath(project.design) + os.sep):
            raise MigrateError("%s is inside the design folder of this project. A source stays where it was made." % place)
        if real == root or real.startswith(root + os.sep):
            data["place"] = os.path.relpath(real, root).replace(os.sep, "/")
        else:
            import scaffold
            rel, _ = scaffold.add_source(project, full if os.path.isdir(full) else os.path.dirname(full))
            data["place"] = rel if os.path.isdir(full) else rel + "/" + os.path.basename(full)
        if not files_of(project, data):
            raise MigrateError("Nothing in %s holds a design: no page, no style, no picture." % place)
    os.makedirs(path_of(project, id), exist_ok=True)
    return save(project, data)


# ---------------------------------------------------------------- what can be counted

class Said(html.parser.HTMLParser):
    """The texts of a page that a person reads, with their lines, and its title."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.quiet, self.found, self.title, self.body = [], [], "", False

    def handle_starttag(self, tag, attrs):
        given = {k: v or "" for k, v in attrs}
        self.body = self.body or tag == "body"
        if tag in ("script", "style", "title", "template", "noscript"):
            self.quiet.append(tag)
        self.found += [(self.getpos()[0], given[k]) for k in ("placeholder", "aria-label", "alt", "title") if given.get(k, "").strip()]

    def handle_endtag(self, tag):
        if tag in self.quiet:
            del self.quiet[self.quiet.index(tag):]

    def handle_data(self, data):
        if self.quiet[-1:] == ["title"]:
            self.title += data
        elif not self.quiet and re.search(r"[^\W\d_]", data):
            lead = len(data) - len(data.lstrip())
            self.found.append((self.getpos()[0] + data.count("\n", 0, lead), data))


def plain(text):
    """A text without its spaces, marks of direction and case, to compare."""
    return " ".join(understanding.BIDI_RE.sub("", str(text)).split()).casefold()


def hex_of(text):
    """#rrggbb or #rrggbbaa for a colour as CSS writes it, or None."""
    text = text.strip().lower()
    short = re.fullmatch(r"#([0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})", text)
    if short:
        body = short.group(1)
        body = "".join(c * 2 for c in body) if len(body) < 5 else body
        return "#" + (body[:6] if body[6:] == "ff" else body)
    parts = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)(?:\s*[,/]\s*([\d.]+)(%?))?\s*\)", text)
    if not parts or any(int(n) > 255 for n in parts.group(1, 2, 3)):
        return None
    alpha = 1.0 if parts.group(4) is None else float(parts.group(4)) / (100 if parts.group(5) else 1)
    return "#%02x%02x%02x" % tuple(int(n) for n in parts.group(1, 2, 3)) + ("" if alpha >= 1 else "%02x" % round(alpha * 255))


COLOUR = re.compile(r"(?<![\w&/-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])|rgba?\([^()]{5,40}\)")
INSIDE = re.compile(r"data:[\w/+.-]+(?:;[\w=-]+)*,[^\s\"'()<>]*")
VALUES = {"font": re.compile(r"(?:font-family|fontFamily|--font[\w-]*)[\"']?\s*:\s*([^;{}\n]+)"), "size": re.compile(r"(?:font-size|fontSize)[\"']?\s*:\s*([^;{}\n,]+)"),
          "corner": re.compile(r"(?:border-radius|borderRadius)[\"']?\s*:\s*([^;{}\n,]+)"), "shadow": re.compile(r"(?:box-shadow|boxShadow)[\"']?\s*:\s*([^;{}\n]+)")}


def facts(found):
    """({kind: {value: times}}, pages, [(file, line, text)]) of the files of a source."""
    count, pages, said = {k: collections.Counter() for k in ("colour",) + tuple(VALUES)}, [], []
    for rel, path in found:
        end = os.path.splitext(rel)[1].lower()
        if end in IMAGES:
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            source = INSIDE.sub("data:", fh.read())         # a font or a picture inside the page is no text and no colour
        for match in COLOUR.finditer(source):
            colour = hex_of(match.group())
            # "#add" in a link or "#fff" in a comment of a script is rare; a word such as #added is no match at all
            if colour:
                count["colour"][colour] += 1
        for name, pattern in VALUES.items():
            for match in pattern.finditer(source):
                value = match.group(1).split("!")[0].strip().rstrip(",").strip()
                if name == "font":
                    for one in value.split(","):
                        one = one.strip(" \"'`)\\")
                        if one and one.lower() not in GENERIC and not one.startswith(("var(", "-apple", "$", "{")) and re.fullmatch(r"[\w .+-]{2,40}", one):
                            count["font"][one] += 1
                elif value and "var(" not in value and value not in ("0", "none", "inherit") and len(value) < 120:
                    count[name][value.strip(" \"'")] += 1
        if end in PAGES:
            page = Said()
            page.feed(source)
            if page.body or "<!doctype" in source[:200].lower():
                pages.append({"file": rel, "title": " ".join(page.title.split()), "texts": len(page.found)})
            said += [(rel, line, " ".join(text.split())) for line, text in page.found]
    return {k: dict(v.most_common(80)) for k, v in count.items()}, pages, said


def probe():
    """The script that says what a page shows. It runs in the browser, for a page that a script draws or a product that runs."""
    path = os.path.join(understanding.PLUGIN, "templates", "probe.js")
    if not os.path.isfile(path):
        raise MigrateError("Run migrate.py of the plugin, not the copy in the project.")
    return path


def seen(project, id, name, given):
    data, given = load(project, id), json.loads(given) if isinstance(given, str) else given
    if not sketch.SLUG.fullmatch(name or ""):
        raise MigrateError("--name is a short name of the screen and its state, such as orders-empty.")
    if not isinstance(table(given).get("texts"), list) or not isinstance(given.get("colour"), dict):
        raise MigrateError("This is not what templates/probe.js returns.")
    uixlib.write_json(path_of(project, id, "seen", name + ".json"), given)
    return data


def shown(project, id):
    """{name: what the page showed}."""
    return {os.path.basename(p)[:-len(".json")]: table(uixlib.read_json(p)) for p in sorted(glob.glob(os.path.join(glob.escape(path_of(project, id, "seen")), "*.json")))}


def read(project, id):
    data = load(project, id)
    found, live = files_of(project, data), shown(project, id)
    if not found and not live:
        raise MigrateError("There is nothing to read yet. Save what the Figma connector gives in %s." % path_of(project, id, "figma"))
    counted, pages, said = facts(found)
    if live:                        # what was really on the screen says more than what stands in a style sheet
        counted = {k: collections.Counter() for k in counted}
        for name, one in live.items():
            for kind in counted:
                for value, times in table(one.get(kind)).items():
                    value = hex_of(value) if kind == "colour" else value
                    if value and isinstance(times, int):
                        counted[kind][value] += times
            said += [("seen:" + name, None, str(t)) for t in one.get("texts") or []]
        counted = {k: dict(v.most_common(80)) for k, v in counted.items()}
    kinds = collections.Counter(os.path.splitext(rel)[1].lower() for rel, _ in found)
    out = {"v": 1, "files": len(found), "seen": list(live), "kinds": dict(kinds.most_common()), "pages": pages, "texts": len(said), "pictures": [rel for rel, _ in found if rel.lower().endswith(IMAGES)], **counted}
    uixlib.write_json(path_of(project, id, "facts.json"), out)
    uixlib.write_text(path_of(project, id, "said.tsv"), "".join("%s\t%s\n" % (rel if line is None else "%s:%d" % (rel, line), text) for rel, line, text in said))
    data["files"] = prints(project, data)
    data["read"] = uixlib.now_iso()
    save(project, data)
    return out


# ---------------------------------------------------------------- what was found, and where each thing goes

def _place(project, data, where, names):
    """Why this evidence does not hold, or None."""
    if data["kind"] == "figma" and not str(where).startswith("seen:"):
        node = str(where).replace(":", "-")
        if not re.fullmatch(r"[\w-]+", node) or not any(os.path.splitext(os.path.basename(n))[0].split(".")[0] == node for n in names):
            return "no file figma/%s.* holds what the connector said of this node" % node
        return None
    rel, _, line = str(where).partition(":")
    if rel == "seen":
        return None if os.path.isfile(path_of(project, data["id"], "seen", os.path.basename(line) + ".json")) else "no page was seen under this name"
    if rel not in names:
        return "there is no such file in the source"
    if line:
        first = re.match(r"\d+", line)
        if not first:
            return "after the colon stands a line"
        with open(names[rel], "rb") as fh:
            if not 1 <= int(first.group()) <= fh.read().count(b"\n") + 1:
                return "the file has no such line"
    return None


def problems(project, data, given):
    """What is wrong with a list that an agent wrote."""
    out, names, known, ids = [], dict(files_of(project, data)), {}, set()
    items = rows(given.get("items"))
    if not filled(given.get("lead")):
        out.append("\"lead\" is one sentence: what this source is.")
    if not items or len(items) != len(given.get("items") or []):
        out.append("\"items\" is a list with every screen, part, picture and flow of the source.")
    try:
        known = uixlib.read_json(path_of(project, data["id"], "facts.json"))
    except FileNotFoundError:
        out.append("The source was not read yet: migrate.py read --id %s." % data["id"])
    cited = set()
    for n, item in enumerate(items, 1):
        name = item.get("id") if filled(item.get("id")) else "number %d" % n
        if not sketch.SLUG.fullmatch(str(item.get("id") or "")) or name in ids:
            out.append("Item %s: \"id\" is a short name of its own, with small letters, digits and hyphens." % name)
        ids.add(name)
        if not filled(item.get("name")) or item.get("kind") not in THINGS:
            out.append("Item %s: it needs a \"name\", and a \"kind\" of %s." % (name, ", ".join(THINGS)))
        where = item.get("where") if isinstance(item.get("where"), list) else []
        if not where:
            out.append("Item %s: \"where\" names the places in the source, such as orders.html:120." % name)
        for one in where:
            why = _place(project, data, one, names)
            cited.add(str(one).partition(":")[0])
            if why:
                out.append("Item %s: %s: %s." % (name, one, why))
        for key in ("says", "states"):
            if not isinstance(item.get(key, []), list) or not all(isinstance(t, str) for t in item.get(key, [])):
                out.append("Item %s: \"%s\" is a list of texts." % (name, key))
        if item.get("move") not in MOVES:
            out.append("Item %s: \"move\" is %s." % (name, ", ".join(MOVES)))
        elif item["move"] in ("move", "merge") and not re.fullmatch(r"[a-z][a-z0-9-]*/[a-z0-9][a-z0-9-]*", str(item.get("to") or "")):
            out.append("Item %s: \"to\" is the board it goes to, such as shop/20-orders." % name)
        if item.get("move") in ("merge", "leave", "later") and not filled(item.get("why")):
            out.append("Item %s: \"why\" says why it does not simply move." % name)
    for row in rows(given.get("look")):
        if row.get("kind") not in LOOKS or not filled(row.get("was")) or not filled(row.get("to")) and not filled(row.get("why")):
            out.append("look: \"%s\" needs \"was\", a \"kind\" of %s, and \"to\" with the token it becomes, or \"why\" when it becomes none." % (row.get("was"), ", ".join(LOOKS)))
    for row in rows(given.get("unknown")):
        if not filled(row.get("what")) or not filled(row.get("ask")):
            out.append("unknown: each one has \"what\" and \"ask\", the question for the owner.")
    for row in rows(given.get("better")):
        if row.get("item") not in ids or not filled(row.get("what")) or not filled(row.get("why")):
            out.append("better: each proposal has the \"item\" it is about, \"what\" and \"why\".")
    if known:
        # the empty page that a program fills says nothing by itself: there the screens that were seen count
        lost = [p["file"] for p in rows(known.get("pages")) if p["file"] not in cited and (data["kind"] != "code" or p.get("texts"))] + [p for p in known.get("pictures") or [] if data["kind"] == "pictures" and p not in cited]
        cited_seen = {str(w)[5:] for i in items for w in (i.get("where") if isinstance(i.get("where"), list) else []) if str(w).startswith("seen:")}
        lost += ["seen:" + n for n in known.get("seen") or [] if n not in cited_seen]
        if data["kind"] == "figma":         # one node is a frame with its files: each one is a screen or a part
            nodes = {os.path.splitext(os.path.basename(n))[0].split(".")[0] for n in names}
            lost = ["figma/" + n for n in sorted(nodes - {str(w).replace(":", "-") for i in items for w in (i.get("where") if isinstance(i.get("where"), list) else [])})]
        if data["kind"] in ("boards", "pictures", "figma", "code") and lost:
            out.append("In no item: %s. A page that does not move stands on the list with \"leave\" and its reason." % ", ".join(lost[:12]) + (" And %d more." % (len(lost) - 12) if len(lost) > 12 else ""))
        told = {hex_of(str(r["was"])) or plain(r["was"]) for r in rows(given.get("look")) if filled(r.get("was"))}
        total = sum(table(known.get("colour")).values())
        colours = [c for c, times in table(known.get("colour")).items() if times >= max(OFTEN, total / 100) and c not in told]
        fonts = [f for f, times in table(known.get("font")).items() if times >= OFTEN and plain(f) not in told]
        if colours or fonts:
            out.append("look: nothing says what becomes of %s." % ", ".join((colours + fonts)[:20]))
    return out


def found(project, id, given):
    data = load(project, id)
    given = table(given)
    wrong = problems(project, data, given)
    if wrong:
        raise MigrateError("\n".join(wrong))
    before = data.get("found")
    data["found"] = {k: given[k] for k in ("lead", "items", "look", "unknown", "better") if given.get(k)}
    if before != data["found"]:
        data.pop("confirmed", None)             # the yes was for another list
    return save(project, data)


def confirm(project, id, trial, words):
    data = load(project, id)
    if not data.get("found"):
        raise MigrateError("There is no list yet: migrate.py found --id %s --from <file>." % id)
    if trial not in boards_of(data):
        raise MigrateError("--trial is one of the boards that the list moves something to: %s." % ", ".join(boards_of(data)))
    data["confirmed"] = dict(sketch._said(project, words, [data.get("title"), id], True, "moved:" + id), at=uixlib.now_iso())
    data["trial"] = trial
    return save(project, data)


def moving(data, board=None):
    return [i for i in rows(table(data.get("found")).get("items")) if i.get("move") in ("move", "merge") and board in (None, i.get("to"))]


def boards_of(data):
    return list(dict.fromkeys(i["to"] for i in moving(data)))


# ---------------------------------------------------------------- the work, board by board

def stands(project):
    """{board: approved | proposed | wip | todo | stale | missing}."""
    import build
    return {b["id"]: b["effective"] for b in build.status(project)["boards"]}


def moved(project, id, board, now):
    """Approved, compared, and nothing left to repair. A board that was approved before anything moved to it is not done."""
    seen = compared(project, id, board)
    if now.get(board) != "approved" or not seen or any(r.get("is") == "fault" for r in rows(seen.get("rows"))) or seen.get("sha") != seal(project, board):
        return False                # the comparison is about the board as it is now, not as it was then
    return not any(level == "error" for level, _, _ in check(project, id, board, now))


def turn(project, data):
    """What can be worked on now: the base and the trial first, then small batches."""
    if not data.get("confirmed"):
        raise sketch.Refused("The owner has not said yes to the list. Show start--moved-%s.html first." % data["id"])
    now = stands(project)
    todo = [b for b in boards_of(data) if not moved(project, data["id"], b, now)]
    base = [b for b in todo if b.startswith("shared/")]
    if data["trial"] in todo:
        return {"stage": "trial", "boards": base + [data["trial"]] * (data["trial"] not in base), "waiting": len([b for b in todo if b not in base + [data["trial"]]]), "missing": [b for b in todo if b not in now]}
    rest = base + [b for b in todo if b not in base]
    return {"stage": "batch" if rest else "done", "boards": rest[:BATCH], "waiting": len(rest[BATCH:]), "missing": [b for b in rest if b not in now]}


def stem(board):
    return board.replace("/", "--")


def seal(project, board):
    """What the board is now, so that an old picture of it is seen as old."""
    import build
    try:
        return build._entry(project, build.Source(project), board)[0]["sha256"]
    except build.BuildError as err:
        raise MigrateError(str(err)) from None


def picture(project, id, item, side, path, note):
    data = load(project, id)
    one = next((i for i in rows(table(data.get("found")).get("items")) if i["id"] == item), None)
    if not one:
        raise MigrateError("The list has no item \"%s\"." % item)
    if side == "now" and not one.get("to"):
        raise MigrateError("\"%s\" goes to no board, so there is no new picture of it." % item)
    if os.path.getsize(path) > sketch.BYTES:
        raise MigrateError("The picture is larger than %d MB." % (sketch.BYTES >> 20))
    with open(path, "rb") as fh:
        raw = fh.read()
    kind = sketch.kind_of(raw)
    name = "%s.%s.%s" % (item, side, kind)
    uixlib.check_write(path_of(project, id, "pictures", name))
    os.makedirs(path_of(project, id, "pictures"), exist_ok=True)
    with open(path_of(project, id, "pictures", name), "wb") as fh:
        fh.write(sketch.clean(raw, kind)[0])
    shown = data.setdefault("pictures", {}).setdefault(item, {})
    shown[side] = dict({"file": name, "at": uixlib.now_iso()}, **({"note": note} if note else {}), **({"sha": seal(project, one["to"])} if side == "now" else {}))
    return save(project, data)


def compare(project, id, board, given):
    """The differences that an agent saw between the original and the new board."""
    data, out = load(project, id), []
    if board not in boards_of(data):
        raise MigrateError("Nothing of \"%s\" goes to the board %s." % (id, board))
    ids, given = {i["id"] for i in moving(data, board)}, table(given)
    if not isinstance(given.get("rows"), list) or len(rows(given["rows"])) != len(given["rows"]):
        raise MigrateError("\"rows\" is a list of differences. An empty list says that you looked and found none.")
    for n, row in enumerate(given["rows"], 1):
        if row.get("item") not in ids or not filled(row.get("what")) or row.get("is") not in ("meant", "fault"):
            out.append("Row %d: it needs the \"item\", \"what\" differs, and \"is\": meant or fault." % n)
        elif row["is"] == "meant" and not filled(row.get("why")):
            out.append("Row %d: a meant difference has a \"why\": the owner said it, or the source could not do it." % n)
    if out:
        raise MigrateError("\n".join(out))
    uixlib.write_json(path_of(project, id, "compare", stem(board) + ".json"), {"v": 1, "board": board, "sha": seal(project, board), "at": uixlib.now_iso(), "rows": given["rows"]})
    return data


def compared(project, id, board):
    try:
        return table(uixlib.read_json(path_of(project, id, "compare", stem(board) + ".json")))
    except FileNotFoundError:
        return {}


def _tokens(project):
    out = {}
    for path in glob.glob(os.path.join(glob.escape(project.path("tokens")), "*.json")):
        for keys, value in look.leaves(table(uixlib.read_json(path))):
            out[".".join(keys)] = value
    return out


def _value(tokens, name):
    """What a token holds in the end. A name may leave out color. or the light theme."""
    get = lambda n: next((tokens[k] for k in (n, "color." + n, "themes.light." + n) if k in tokens), None)
    value = get(name)
    for _ in range(6):
        link = re.fullmatch(r"\{([\w.-]+)\}", str(value or ""))
        if not link:
            break
        value = get(link.group(1))
    return value


def _same(kind, was, now):
    if kind == "colour":
        return hex_of(str(was)) == hex_of(str(now))
    if kind == "font":
        return plain(was) in [plain(str(f).strip(" \"'")) for f in (now if isinstance(now, list) else str(now).split(","))]
    if kind in ("size", "space", "corner"):
        number = lambda v: re.match(r"-?[\d.]+", str(v).strip())
        a, b = number(was), number(now)
        if not a or not b:
            return True             # a formula against a number: the agent compares it
        first = float(a.group()) * (16 if str(was).strip().endswith("rem") else 1)
        second = float(b.group()) * (16 if str(now).strip().endswith("rem") else 1)
        return abs(first - second) < .6
    return True


def check(project, id, board=None, now=None):
    """[(level, board or "", message)]: what the new boards do not hold of the original."""
    import texts
    data, out = load(project, id), []
    if not data.get("found"):
        raise MigrateError("There is no list yet: migrate.py found --id %s --from <file>." % id)
    tokens = _tokens(project)
    for row in rows(data["found"].get("look")) if not board else []:
        if not row.get("to"):
            continue
        now = _value(tokens, row["to"])
        if now is None:
            out.append(("error", "", "There is no token %s, which should hold %s." % (row["to"], row["was"])))
        elif not _same(row["kind"], row["was"], now) and not filled(row.get("why")):
            out.append(("error", "", "The token %s holds %s. The original has %s. Set it, or write \"why\" it changed." % (row["to"], now, row["was"])))
    known, now = texts.Texts(project), now or stands(project)
    for name in [board] if board else [b for b in boards_of(data) if now.get(b, "todo") != "todo"]:
        if name not in now:
            raise MigrateError("There is no board \"%s\"." % name)
        own = table(uixlib.read_json(project.path("boards", *(name.split("/") + ["board.json"]))))
        seen, sealed = compared(project, id, name), seal(project, name)
        told = [plain("%s %s" % (r.get("what"), r.get("was") or "")) for r in rows(seen.get("rows")) if r.get("is") == "meant"]
        said = {plain(t.get(r["key"], "")) for r in known.uses.get(name, []) for t in known.tables.values()} | _written(project, name, own)
        states = {str(s.get("id")) for screen in rows(own.get("screens")) for s in rows(screen.get("states"))}
        for item in moving(data, name):
            lost = [t for t in item.get("says") or [] if plain(t) and plain(t) not in said and not any(plain(t) in one for one in said if len(plain(t)) > 11) and not any(plain(t) in one for one in told)]
            if lost:
                out.append(("error", name, "%s: %d text(s) of the original are not on the board: %s" % (item["id"], len(lost), "; ".join("\"%s\"" % t[:50] for t in lost[:6]))))
            gone = [s for s in item.get("states") or [] if s not in states and not any(plain(s) in one for one in told)] if item["kind"] == "screen" else []
            if gone:
                out.append(("error", name, "%s: the board does not show the state(s) %s of the original." % (item["id"], ", ".join(gone))))
            shown = table(table(data.get("pictures")).get(item["id"]))
            if item["kind"] == "screen" and not shown.get("was"):
                out.append(("warning", name, "%s: there is no picture of the original, so nobody can compare with the eyes." % item["id"]))
            elif item["kind"] == "screen" and table(shown.get("now")).get("sha") != sealed:
                out.append(("warning", name, "%s: there is no picture of the new board as it is now." % item["id"]))
        if not seen:
            out.append(("error", name, "Nobody compared it with the original yet: uixmap-migrator with MODE: compare."))
        elif seen.get("sha") != sealed:
            out.append(("warning", name, "It changed since it was compared with the original."))
        out += [("error", name, "%s: %s" % (r["item"], r["what"])) for r in rows(seen.get("rows")) if r["is"] == "fault"]
    return out


def _written(project, name, own):
    """What a board says outside the table of texts: its full text, its sample data and its own names."""
    out = set()

    def walk(value):
        if isinstance(value, dict):
            for one in value.values():
                walk(one)
        elif isinstance(value, list):
            for one in value:
                walk(one)
        elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
            out.add(plain(value))
    walk(own)
    places = [project.path("boards", *(name.split("/") + ["*"]))] + [project.path("pages", *str(s.get("page")).split("/"), "*") for s in rows(own.get("screens")) if s.get("page")] + [project.path("data", "fixtures", "*.json")]
    for path in (p for pattern in places for p in glob.glob(pattern)):
        if path.endswith(".json"):
            walk(uixlib.read_json(path))
        elif path.endswith((".md", ".html")):
            with open(path, encoding="utf-8", errors="replace") as fh:
                source = fh.read()
            page = Said()
            page.feed(source if path.endswith(".html") else "")
            out.update(plain(t) for _, t in page.found)
            if path.endswith(".md"):
                out.update(plain(re.sub(r"^[\s#>*-]+", "", line)) for line in source.split("\n"))
    out.discard("")
    return out


def report(project, id):
    """Where a source stands, in numbers."""
    data = load(project, id)
    items, now = rows(table(data.get("found")).get("items")), stands(project)
    then, today = table(data.get("files")), prints(project, data)
    done = {b for b in boards_of(data) if moved(project, id, b, now)}
    state = lambda i: "done" if i.get("to") in done else "made" if now.get(i.get("to"), "todo") not in ("todo", "missing") else "waiting"
    count = collections.Counter(state(i) if i["move"] in ("move", "merge") else i["move"] for i in items)
    return {"id": id, "title": data["title"], "kind": data["kind"], "state": "added" if not then else "read" if not items else "found" if not data.get("confirmed") else "moving" if count["waiting"] + count["made"] else "done",
            "items": len(items), "count": dict(count), "boards": len(boards_of(data)), "trial": data.get("trial"), "unknown": len(rows(table(data.get("found")).get("unknown"))),
            "better": len(rows(table(data.get("found")).get("better"))), "changed": sorted(r for r in set(then) | set(today) if then.get(r) != today.get(r)) if then else []}


# ---------------------------------------------------------------- command line

def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true")
    parser = argparse.ArgumentParser(prog="migrate.py", description="Bring a finished design into UIX-Map as it is.")
    commands, made = parser.add_subparsers(dest="command", required=True), {}
    for name, said in (("add", "name a source"), ("probe", "where the script is that says what a running page shows"), ("seen", "keep what a running page showed"), ("read", "count what is in it"), ("found", "check the list of what was found and save it"), ("confirm", "the owner says yes to the list"),
                       ("next", "the boards to work on now"), ("picture", "keep a picture of the original or of the new board"), ("compare", "save what differs on one board"),
                       ("check", "what the new boards do not hold of the original"), ("list", "every source and where it stands")):
        made[name] = commands.add_parser(name, parents=[common], help=said)
        if name not in ("list", "probe"):
            made[name].add_argument("--id", required=True)
    made["add"].add_argument("--kind", required=True, choices=KINDS)
    made["add"].add_argument("--place", metavar="PATH", help="the folder or file. It is only read")
    made["add"].add_argument("--link", metavar="URL", help="the address of a Figma file")
    made["add"].add_argument("--title")
    for name in ("add", "confirm"):
        made[name].add_argument("--words", help="what the owner wrote, unchanged; for confirm only where the hooks do not run")
    for name in ("seen", "found", "compare", "picture"):
        made[name].add_argument("--from", dest="source", required=True, metavar="FILE")
    made["seen"].add_argument("--name", required=True, help="the screen and its state, such as orders-empty")
    made["confirm"].add_argument("--trial", required=True, metavar="BOARD", help="the one board that is moved first")
    made["compare"].add_argument("--board", required=True, metavar="ID")
    made["check"].add_argument("--board", metavar="ID")
    made["picture"].add_argument("--item", required=True)
    made["picture"].add_argument("--side", required=True, choices=("was", "now"))
    made["picture"].add_argument("--note", help="which state, device and language it shows")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    import build
    import scaffold
    import texts
    code = 0
    try:
        if args.command == "probe":
            data = {"file": probe()}
            print(json.dumps(data) if args.json else data["file"])
            return 0
        project = uixlib.find_project(args.project)
        page = "Next: build.py build writes start--moved-%s.html and puts it on the index." % getattr(args, "id", "")
        if args.command == "list":
            data = [report(project, id) for id in every(project)]
            lines = []
            for one in data:
                lines.append("%(id)s (%(kind)s): %(state)s, %(items)d things for %(boards)d boards" % one + "".join(", %d %s" % (n, k) for k, n in sorted(one["count"].items())))
                lines += ["  not known: %d, proposals: %d" % (one["unknown"], one["better"])] if one["unknown"] or one["better"] else []
                lines += ["  the source changed since it was read: %s" % ", ".join(one["changed"][:8])] if one["changed"] else []
            lines = lines or ["no source"]
        elif args.command == "add":
            data = add(project, args.id, args.kind, args.place, args.link, args.title, args.words)
            lines = ["%s: added. %s" % (args.id, "Save what the connector gives in %s, then migrate.py read." % path_of(project, args.id, "figma") if args.kind == "figma" else "Next: migrate.py read --id %s" % args.id)]
        elif args.command == "seen":
            data = seen(project, args.id, args.name, uixlib.read_json(args.source))
            lines = ["%s: kept. When all are kept: migrate.py read --id %s" % (args.name, args.id)]
        elif args.command == "read":
            data = read(project, args.id)
            lines = ["%d files, %d pages, %d texts, %d pictures" % (data["files"], len(data["pages"]), data["texts"], len(data["pictures"]))]
            lines += ["%s: %s" % (k, ", ".join("%s x%d" % row for row in list(data[k].items())[:10])) for k in ("colour",) + tuple(VALUES) if data[k]]
            lines.append("Counted from %d pages that ran." % len(data["seen"]) if data["seen"] else "Not counted: what a script draws while the page runs. For that, open it in a browser: migrate.py probe.")
        elif args.command == "found":
            data = found(project, args.id, uixlib.read_json(args.source))
            lines = ["%s: %d things for %d boards, %d not known, %d proposals" % (args.id, len(data["found"]["items"]), len(boards_of(data)), len(data["found"].get("unknown") or []), len(data["found"].get("better") or [])), page]
        elif args.command == "confirm":
            data = confirm(project, args.id, args.trial, args.words)
            lines = ["%s: the list is confirmed, the trial is %s" % (args.id, args.trial)]
        elif args.command == "next":
            data = turn(project, load(project, args.id))
            lines = [{"trial": "The base and the trial. The other boards wait for the owner's yes to them.", "batch": "The next batch:", "done": "Everything on the list is moved and approved."}[data["stage"]]]
            lines += ["  " + b + (" (not in boards.json yet)" if b in data["missing"] else "") for b in data["boards"]] + (["after that: %d" % data["waiting"]] if data["waiting"] else [])
        elif args.command == "picture":
            data = picture(project, args.id, args.item, args.side, args.source, args.note)
            lines = ["%s: %s kept" % (args.item, args.side), page]
        elif args.command == "compare":
            data = compare(project, args.id, args.board, uixlib.read_json(args.source))
            lines = ["%s: saved" % args.board, page]
        else:
            data = [{"level": a, "board": b, "message": c} for a, b, c in check(project, args.id, args.board)]
            lines = ["%s: %s%s" % (one["level"], one["board"] + ": " if one["board"] else "", one["message"]) for one in data] or ["Everything on the list that was moved is there."]
            code = 1 if any(one["level"] == "error" for one in data) else 0
    except sketch.Refused as err:
        print(err, file=sys.stderr)
        return 3
    except (sketch.SketchError, look.UsageError, scaffold.UsageError, texts.TextsError, build.BuildError, uixlib.NoProject, uixlib.BadJson, uixlib.LockHeld, OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False) if args.json else "\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
