#!/usr/bin/env python3
"""An idea drawn by hand: sketch.py add | read | confirm | draft | choose | list.

<design>/sketches/<id>/sketch.json   what the owner said, what was read in the picture, the two drawings, the choice
<design>/sketches/<id>/picture.*     the picture, without the place, the time and the phone that a photo carries
<design>/sketches/<id>/close.html    the same idea, in the style of this project
<design>/sketches/<id>/better.html   the idea improved, with the reason of each change

A sketch is a start to improve and never a design to copy. Nothing is drawn before the owner confirms what was read.
Standard library only.
"""
import argparse
import json
import os
import re
import struct
import sys

sys.dont_write_bytecode = True

import consent
import look
import uixlib

FOLDER, DRAFTS = "sketches", ("close", "better")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
BYTES = 12 * 1024 * 1024
KINDS = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}
filled, table, rows = look.filled, look.table, look.rows


class SketchError(Exception):
    """The user can read the message and act on it."""


class Refused(SketchError):
    """The owner did not say it: exit 3."""


# ---------------------------------------------------------------- the picture

def kind_of(raw):
    if raw[:3] == b"\xff\xd8\xff":
        return "jpg"
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    if raw[4:8] == b"ftyp" and raw[8:12] in (b"heic", b"heix", b"mif1", b"hevc", b"msf1", b"avif"):
        raise SketchError("This is a HEIC picture of an iPhone, which a browser can not show. Send it as JPEG: a screenshot of the picture is enough.")
    if raw[:5] == b"%PDF-":
        raise SketchError("This is a PDF. Send the page as a picture: PNG or JPEG.")
    raise SketchError("This is no picture that a browser shows. Send a JPEG, PNG or WebP.")


def _turned(block):
    """The orientation (1 to 8) in the EXIF block of a photo."""
    try:
        order = "<" if block[6:8] == b"II" else ">"
        at = 6 + struct.unpack(order + "I", block[10:14])[0]
        for n in range(struct.unpack(order + "H", block[at:at + 2])[0]):
            tag, _, _, value = struct.unpack(order + "HHIH", block[at + 2 + n * 12:at + 12 + n * 12])
            if tag == 0x0112 and 1 <= value <= 8:
                return value
    except struct.error:
        pass
    return 1


def clean(raw, kind):
    """(the picture without what the phone wrote about the owner, how the phone held it). Only the direction stays, or the photo would lie on its side."""
    turn = 1
    if kind == "jpg":
        out, at = [raw[:2]], 2
        while at + 4 <= len(raw) and raw[at] == 0xFF:
            sign = raw[at + 1]
            if sign == 0xDA:
                break
            if sign == 0xFF or 0xD0 <= sign <= 0xD9 or sign == 1:
                at += 1 if sign == 0xFF else 2
                continue
            size = struct.unpack(">H", raw[at + 2:at + 4])[0]
            part = raw[at:at + 2 + size]
            if sign == 0xE1 and part[4:10] == b"Exif\0\0":
                turn = _turned(part[4:])
            elif not (0xE1 <= sign <= 0xEF and sign not in (0xE2, 0xEE) or sign == 0xFE):       # E2 and EE say how the colours are read
                out.append(part)
            at += 2 + size
        if turn != 1:
            exif = b"Exif\0\0MM\0*\0\0\0\x08\0\x01\x01\x12\0\x03\0\0\0\x01" + struct.pack(">HH", turn, 0) + b"\0\0\0\0"
            out.insert(1, b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif)
        return b"".join(out) + raw[at:], turn
    if kind == "png":
        out, at = [raw[:8]], 8
        while at + 12 <= len(raw):
            size, name = struct.unpack(">I4s", raw[at:at + 8])
            if name not in (b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"):
                out.append(raw[at:at + 12 + size])
            at += 12 + size
        return b"".join(out), 1
    out, at = [], 12
    while at + 8 <= len(raw):
        name, size = struct.unpack("<4sI", raw[at:at + 8])
        part = raw[at:at + 8 + size + size % 2]
        if name == b"VP8X":
            part = part[:8] + bytes([part[8] & ~0x0C]) + part[9:]
        if name not in (b"EXIF", b"XMP "):
            out.append(part)
        at += 8 + size + size % 2
    body = b"WEBP" + b"".join(out)
    return b"RIFF" + struct.pack("<I", len(body)) + body, 1


# ---------------------------------------------------------------- the files

def path_of(project, id, *more):
    if not SLUG.fullmatch(id or ""):
        raise SketchError("\"%s\" is no id. Small letters, digits and hyphens, for example orders-list." % id)
    return project.path(FOLDER, id, *more)


def load(project, id):
    path = path_of(project, id, "sketch.json")
    if not os.path.isfile(path):
        raise SketchError("There is no sketch \"%s\". There are: %s." % (id, ", ".join(every(project)) or "none"))
    data = uixlib.read_json(path)
    if not isinstance(data, dict):
        raise SketchError("sketches/%s/sketch.json must hold one JSON object." % id)
    return data


def every(project):
    folder = project.path(FOLDER)
    return sorted(n for n in os.listdir(folder) if SLUG.fullmatch(n) and os.path.isfile(os.path.join(folder, n, "sketch.json"))) if os.path.isdir(folder) else []


def save(project, data):
    uixlib.write_json(path_of(project, data["id"], "sketch.json"), data)
    return data


def state(data):
    """Where a sketch stands: added, read, confirmed, drawn or chosen."""
    return "chosen" if data.get("choice") else "drawn" if data.get("drafts") else "confirmed" if data.get("confirmed") else "read" if data.get("reading") else "added"


def add(project, picture, id, title, board, words):
    if os.path.exists(path_of(project, id)):
        raise SketchError("There is already a sketch \"%s\". Give the new one another id: the old one stays, so that both can be compared." % id)
    if os.path.getsize(picture) > BYTES:
        raise SketchError("The picture is larger than %d MB. Send a smaller one." % (BYTES >> 20))
    _board(project, board)
    with open(picture, "rb") as fh:
        raw = fh.read()
    kind = kind_of(raw)
    raw, turn = clean(raw, kind)
    uixlib.check_write(path_of(project, id, "picture." + kind))        # before the first folder: a link could lead out of the project
    os.makedirs(path_of(project, id))
    with open(path_of(project, id, "picture." + kind), "wb") as fh:
        fh.write(raw)
    return save(project, {"v": 1, "id": id, "title": title or id, "board": board, "picture": "picture." + kind, "turn": turn, "said": words or "", "at": uixlib.now_iso()})


def read(project, id, given):
    """The reading of the picture: parts with their place, the words in it, and what is not sure."""
    data, found = load(project, id), []
    given = table(given)
    if not filled(given.get("lead")):
        found.append("\"lead\" is one sentence: what this screen is for.")
    parts = rows(given.get("parts"))
    if not parts or len(parts) != len(given.get("parts") or []):
        found.append("\"parts\" is a list with every part of the drawing.")
    for n, part in enumerate(parts, 1):
        box = part.get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100 for v in box)
                and box[2] > 0 and box[3] > 0 and box[0] + box[2] <= 100.5 and box[1] + box[3] <= 100.5):
            found.append("Part %d: \"box\" is [left, top, width, height] in percent of the picture." % n)
        if not filled(part.get("is")):
            found.append("Part %d: \"is\" says what it is." % n)
        if part.get("sure") is not True and not filled(part.get("ask")):
            found.append("Part %d: it is not sure, so \"ask\" holds the question for the owner." % n)
    if given.get("screen") not in ("phone", "tablet", "computer", "tv"):
        found.append("\"screen\" is phone, tablet, computer or tv: what the drawing is for.")
    if not isinstance(given.get("ask", []), list) or not isinstance(given.get("flow", []), list):
        found.append("\"ask\" and \"flow\" are lists of sentences.")
    if found:
        raise SketchError("\n".join(found))
    data["reading"] = {k: given[k] for k in ("lead", "screen", "parts", "flow", "ask") if given.get(k)}
    for later in ("confirmed", "drafts", "choice"):             # a new reading is a new start
        data.pop(later, None)
    return save(project, data)


def _said(project, words, names, need_yes, item=None):
    """What is kept of the reply. item: the id on the list of owner.py show, so that a yes to something else confirms nothing here."""
    import owner
    if item and owner.last(project)[1] is not None:
        if words is not None and owner.spoke(project, words)[0] != owner.YES:
            raise Refused("These are not the words of a reply of the owner. Leave --words out: the reply is on record.")
        found = owner.verdict(project, {item: owner.item_of(project, item)["sha"]})
        if found.state != owner.YES:
            raise Refused("This is not confirmed: %s. Show it again: owner.py show --ids %s, and ask" % (found.why, item))
        return {"said": found.proof()}
    now, row = owner.spoke(project, words)
    if now == owner.NO:
        raise Refused("These are not the words of a reply of the owner. Leave --words out: the reply is on record.")
    if now == owner.YES:
        words = row.get("text") or ""
    elif words is None:
        raise SketchError("--words needs the owner's sentence, because no reply is on record here: the hooks of UIX-Map did not run.")
    why = consent.problem(words, names=names, need_yes=need_yes)
    if why:
        raise Refused("This is not a clear answer: %s." % why)
    return {"said": owner.Verdict(owner.YES, "", row).proof()} if row else {"words": words}


def confirm(project, id, words):
    data = load(project, id)
    if not data.get("reading"):
        raise SketchError("Nothing was read yet: sketch.py read --id %s --from <file>." % id)
    data["confirmed"] = dict(_said(project, words, [data.get("title"), id], True, "sketch:" + id), at=uixlib.now_iso())
    return save(project, data)


def draft(project, id, given):
    """Two complete pages, and what the better one changed."""
    data, found, out = load(project, id), [], {}
    if not data.get("confirmed"):
        raise SketchError("The owner has not confirmed what was read. Show start--sketch-%s.html first." % id)
    for name in DRAFTS:
        one, rel = table(table(given).get(name)), "sketches/%s/%s.html" % (id, name)
        source, page = look.text(project, rel), look.Page()
        page.feed(source)
        if not source.strip():
            found.append("%s is missing." % rel)
        for part in ("<title", "viewport"):
            if source.strip() and part not in source.lower():
                found.append("%s has no %s. It must be a complete page of its own." % (rel, part.strip("<")))
        found += ["%s:%d loads \"%s\". Only Google Fonts may come from the network here." % (rel, line, link[:80]) for line, link in page.loads]
        changes = rows(one.get("changes"))
        if not all(filled(c.get("what")) and filled(c.get("why")) for c in changes):
            found.append("%s: each change is {\"what\", \"why\"}." % name)
        if name == "better" and not changes:
            found.append("better: say what changed and why. With no change there is no second drawing.")
        out[name] = {"line": one.get("line") or "", "changes": changes}
    if found:
        raise SketchError("\n".join(found))
    data["drafts"] = out
    data.pop("choice", None)
    return save(project, data)


def _board(project, board):
    if board and board not in {b.get("id") for b in uixlib.read_json(project.path("boards.json")).get("boards") or [] if isinstance(b, dict)}:
        raise SketchError("There is no board \"%s\". Leave --board out: the sketch can wait for its board." % board)


def choose(project, id, which, words, mix, board=None):
    data = load(project, id)
    if not data.get("drafts"):
        raise SketchError("Nothing is drawn yet for \"%s\"." % id)
    _board(project, board)
    data["board"] = board or data.get("board")
    data["choice"] = dict(_said(project, words, [data.get("title"), id, which], False), draft=which, at=uixlib.now_iso(), **({"mix": mix} if mix else {}))
    return save(project, data)


def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true")
    parser = argparse.ArgumentParser(prog="sketch.py", description="Ideas drawn by hand: the picture, what was read in it, two drawings, the choice.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", parents=[common], help="every sketch and where it stands")
    made = {}
    for name, said in (("add", "take a picture into the project"), ("read", "save what was read in it, and check the form"), ("confirm", "the owner says that it was read right"),
                       ("draft", "check the two drawings and save them"), ("choose", "the drawing the owner takes")):
        made[name] = commands.add_parser(name, parents=[common], help=said)
        made[name].add_argument("--id", required=True)
    made["add"].add_argument("--picture", required=True, metavar="FILE")
    made["add"].add_argument("--title")
    for name in ("add", "choose"):
        made[name].add_argument("--board", metavar="ID", help="the board that this drawing is for")
    for name in ("read", "draft"):
        made[name].add_argument("--from", dest="source", required=True, metavar="FILE")
    for name in ("add", "confirm", "choose"):
        made[name].add_argument("--words", help="what the owner wrote, unchanged; for confirm and choose only where the hooks do not run")
    made["choose"].add_argument("--draft", required=True, choices=DRAFTS)
    made["choose"].add_argument("--mix", help="what is taken from the other drawing, in the owner's words")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        project = uixlib.find_project(args.project)
        if args.command == "list":
            data = [dict(id=id, title=one.get("title"), board=one.get("board"), state=state(one)) for id, one in ((id, load(project, id)) for id in every(project))]
            lines = ["%(id)s: %(state)s, %(title)s" % one + (", for %s" % one["board"] if one["board"] else "") for one in data] or ["no sketch"]
        else:
            data = add(project, args.picture, args.id, args.title, args.board, args.words) if args.command == "add" else \
                read(project, args.id, uixlib.read_json(args.source)) if args.command == "read" else \
                confirm(project, args.id, args.words) if args.command == "confirm" else \
                draft(project, args.id, uixlib.read_json(args.source)) if args.command == "draft" else choose(project, args.id, args.draft, args.words, args.mix, args.board)
            lines = ["%s: %s" % (args.id, state(data))]
            if args.command == "add":
                lines.append("picture: %s" % path_of(project, args.id, data["picture"]))
                if data["turn"] != 1:
                    lines.append("The phone was turned when it took the photo. The page shows it upright; your own view of the file may not.")
            lines.append("Next: build.py build writes start--sketch-%s.html and puts it on the index." % args.id)
    except Refused as err:
        print(err, file=sys.stderr)
        return 3
    except (SketchError, look.UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError) as err:
        print(err, file=sys.stderr)
        return 2
    print(json.dumps(data, ensure_ascii=False) if args.json else "\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
