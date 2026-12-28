#!/usr/bin/env python3
"""Does a font file have the letters of a language, and their joined forms? Reads TTF, OTF and WOFF.

The answer is "full", "missing" or "not checked". A font that cannot be tested is never called full.
Python 3.9 standard library only. No network.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
import struct
import zlib

import uixlib

JOINING = {"dual": ("init", "medi", "fina"), "right": ("fina",)}
MAX_TABLE = 64 * 1024 * 1024        # a WOFF table that claims more than this is damaged


class Font:
    """The tables of one font file. kind: "sfnt", or "unreadable" with a reason."""

    def __init__(self, kind, tables=None, reason=""):
        self.kind, self.tables, self.reason = kind, tables or {}, reason


def _u16(data, at):
    return struct.unpack_from(">H", data, at)[0]


def _u32(data, at):
    return struct.unpack_from(">L", data, at)[0]


def read_font(path):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError as err:
        return Font("unreadable", reason="the file cannot be read (%s)" % (err.strerror or err))
    try:
        return _parse(data)
    except (struct.error, zlib.error, ValueError, IndexError):
        return Font("unreadable", reason="the font file is damaged")


def _parse(data):
    kind, tables = data[:4], {}
    if kind == b"wOF2":
        return Font("unreadable", reason="WOFF2 cannot be read here; use the TTF, OTF or WOFF file")
    if kind == b"ttcf":
        return Font("unreadable", reason="a font collection; use a file with one font")
    if kind == b"wOFF":
        for n in range(_u16(data, 12)):
            tag, at, packed, size, _ = struct.unpack_from(">4sLLLL", data, 44 + 20 * n)
            raw = data[at:at + packed]
            if packed < size:
                if size > MAX_TABLE:
                    raise ValueError("table too large")
                raw = zlib.decompressobj().decompress(raw, size)
            if len(raw) != size:
                raise ValueError("cut table")
            tables[tag.decode("latin-1")] = raw
    elif kind in (b"\0\1\0\0", b"OTTO", b"true"):
        for n in range(_u16(data, 4)):
            tag, _, at, size = struct.unpack_from(">4sLLL", data, 12 + 16 * n)
            if at + size > len(data):
                raise ValueError("cut table")
            tables[tag.decode("latin-1")] = data[at:at + size]
    else:
        return Font("unreadable", reason="not a TTF, OTF or WOFF file")
    return Font("sfnt", tables)


# ---------------------------------------------------------------- cmap

def _cmap(font):
    """code point -> glyph id, from the Unicode subtables of format 4 and 12."""
    data, found = font.tables.get("cmap"), {}
    if not data:
        return found
    for n in range(_u16(data, 2)):
        platform, encoding, at = struct.unpack_from(">HHL", data, 4 + 8 * n)
        if platform != 0 and not (platform == 3 and encoding in (1, 10)):
            continue
        form = _u16(data, at)
        if form == 4:
            found.update(_format4(data, at))
        elif form == 12:
            for g in range(_u32(data, at + 12)):
                first, last, glyph = struct.unpack_from(">LLL", data, at + 16 + 12 * g)
                if last > 0x10FFFF or last < first:
                    raise ValueError("bad cmap group")
                found.update((c, glyph + c - first) for c in range(first, last + 1) if glyph + c - first)
    return found


def _format4(data, at):
    count = _u16(data, at + 6) // 2
    ends, starts = at + 14, at + 16 + 2 * count
    deltas, offsets = starts + 2 * count, starts + 4 * count
    for n in range(count):
        first, last = _u16(data, starts + 2 * n), _u16(data, ends + 2 * n)
        delta, offset = _u16(data, deltas + 2 * n), _u16(data, offsets + 2 * n)
        for code in range(first, last + 1):
            if code == 0xFFFF:
                continue
            glyph = code
            if offset:
                place = offsets + 2 * n + offset + 2 * (code - first)
                glyph = _u16(data, place) if place + 2 <= len(data) else 0
                if not glyph:
                    continue
            glyph = (glyph + delta) & 0xFFFF
            if glyph:
                yield code, glyph


def cmap_codepoints(font):
    return set(_cmap(font))


# ---------------------------------------------------------------- GSUB

def _coverage_order(data, at):
    """The glyphs of a coverage table, in coverage order."""
    form, count = struct.unpack_from(">HH", data, at)
    if form == 1:
        return list(struct.unpack_from(">%dH" % count, data, at + 4))
    glyphs = []
    for n in range(count if form == 2 else 0):
        first, last, _ = struct.unpack_from(">HHH", data, at + 4 + 6 * n)
        glyphs += range(first, last + 1)
    return glyphs


def _coverage(data, at):
    return set(_coverage_order(data, at))


def _covered(data, at):
    """Glyphs that one lookup changes. Contextual lookups of format 3 keep their coverage elsewhere."""
    kind, _, count = struct.unpack_from(">HHH", data, at)
    glyphs = set()
    for n in range(count):
        sub, real = at + _u16(data, at + 6 + 2 * n), kind
        if kind == 7:
            _, real, more = struct.unpack_from(">HHL", data, sub)
            sub += more
        form = _u16(data, sub)
        if real in (1, 2, 3, 4, 8) or (real in (5, 6) and form in (1, 2)):
            glyphs |= _coverage(data, sub + _u16(data, sub + 2))
        elif real == 5 and form == 3:
            glyphs |= _coverage(data, sub + _u16(data, sub + 6))
        elif real == 6 and form == 3:
            before = _u16(data, sub + 2)
            glyphs |= _coverage(data, sub + _u16(data, sub + 6 + 2 * before))
    return glyphs


def _parts(data, at):
    """glyph -> glyphs that one simple lookup puts in its place (types 1 and 2)."""
    kind, _, count = struct.unpack_from(">HHH", data, at)
    found = {}
    for n in range(count):
        sub, real = at + _u16(data, at + 6 + 2 * n), kind
        if kind == 7:
            _, real, more = struct.unpack_from(">HHL", data, sub)
            sub += more
        if real not in (1, 2):
            continue
        form, cover, number = struct.unpack_from(">HHH", data, sub)
        for index, glyph in enumerate(_coverage_order(data, sub + cover)):
            if real == 1:
                new = [(glyph + number) & 0xFFFF if form == 1 else _u16(data, sub + 6 + 2 * index)]
            else:
                place = sub + _u16(data, sub + 6 + 2 * index)
                new = struct.unpack_from(">%dH" % _u16(data, place), data, place + 2)
            found.setdefault(glyph, set()).update(new)
    return found


def joining_coverage(font):
    """{"init", "medi", "fina"} -> code points with that form, or None when GSUB has no script "arab".

    Some fonts first split a letter into a base and its dots (feature ccmp) and join only the base. Such a
    letter counts when one of its parts has the form.
    """
    data = font.tables.get("GSUB")
    if not data:
        return None
    scripts, features, lookups = struct.unpack_from(">HHH", data, 4)
    wanted, found_script = set(), False
    for n in range(_u16(data, scripts)):
        tag, at = struct.unpack_from(">4sH", data, scripts + 2 + 6 * n)
        if tag != b"arab":
            continue
        found_script, script = True, scripts + at
        default, count = struct.unpack_from(">HH", data, script)
        systems = [default] if default else []
        systems += [_u16(data, script + 4 + 6 * m + 4) for m in range(count)]
        for system in systems:
            required, total = struct.unpack_from(">HH", data, script + system + 2)
            wanted.update(struct.unpack_from(">%dH" % total, data, script + system + 6))
            if required != 0xFFFF:
                wanted.add(required)
    if not found_script:
        return None
    glyphs, parts = {"init": set(), "medi": set(), "fina": set()}, {}
    for index in sorted(wanted):
        tag, at = struct.unpack_from(">4sH", data, features + 2 + 6 * index)
        name = tag.decode("latin-1")
        if name not in glyphs and name != "ccmp":
            continue
        _, count = struct.unpack_from(">HH", data, features + at)
        for lookup in struct.unpack_from(">%dH" % count, data, features + at + 4):
            place = lookups + _u16(data, lookups + 2 + 2 * lookup)
            if name == "ccmp":
                for glyph, new in _parts(data, place).items():
                    parts.setdefault(glyph, set()).update(new)
            else:
                glyphs[name] |= _covered(data, place)
    codes = _cmap(font)
    return {name: {c for c, g in codes.items() if g in have or parts.get(g, set()) & have}
            for name, have in glyphs.items()}


# ---------------------------------------------------------------- the check

def _answer(result, missing=(), unjoined=(), reason=""):
    return {"result": result, "missing": sorted(missing), "unjoined": sorted(unjoined), "reason": reason}


def _load_list(path):
    """(required code points, {"dual": set, "right": set}) of a language list."""
    data = uixlib.read_json(path)
    try:
        joining = data.get("joining") or {}
        return ({int(c, 16) for c in data["required"]},
                {kind: {int(c, 16) for c in joining.get(kind, [])} for kind in JOINING})
    except (AttributeError, KeyError, TypeError, ValueError):
        raise uixlib.BadJson(path, 1, "a language list needs \"required\" and \"joining\" with hex code points") from None


def check_font(path, lang, lists_dir=None, list_file=None):
    """{"result": "full"|"missing"|"not checked", "missing": [int], "unjoined": [int], "reason": str}"""
    folder = lists_dir or os.path.join(uixlib.data_dir(), "glyphs")
    listing = list_file or os.path.join(folder, lang + ".json")
    if not os.path.isfile(listing):
        listing = os.path.join(folder, lang.split("-")[0] + ".json")     # "ar-IQ" uses the list of "ar"
    if not os.path.isfile(listing):
        return _answer("not checked", reason="there is no letter list for \"%s\"" % lang)
    required, joining = _load_list(listing)
    font = read_font(path)
    if font.kind == "unreadable":
        return _answer("not checked", reason=font.reason)
    try:
        have = cmap_codepoints(font)
        joins = any(joining.values())
        forms = joining_coverage(font) if joins else None
    except (struct.error, ValueError, IndexError):
        return _answer("not checked", reason="the font file is damaged")
    if not have:
        return _answer("not checked", reason="the font has no Unicode letter table that can be read")
    missing = required - have
    if joins and forms is None:
        if "morx" in font.tables:
            return _answer("missing" if missing else "not checked", missing,
                           reason="joined forms not checked: the font joins letters with a morx table")
        forms = {"init": set(), "medi": set(), "fina": set()}
    unjoined = {letter for kind, letters in joining.items() for letter in letters & have
                if any(letter not in forms[form] for form in JOINING[kind])}
    return _answer("missing" if missing or unjoined else "full", missing, unjoined)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="glyphs.py", description="Check the letters of a font file.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("check", help="does the font have the letters of this language")
    one.add_argument("--font", required=True, metavar="FILE")
    one.add_argument("--lang", required=True)
    one.add_argument("--list", metavar="FILE", help="a letter list to use in place of the shipped one")
    one.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    for path in [args.font] + ([args.list] if args.list else []):
        if not os.path.isfile(path):
            print("glyphs: %s is not there" % path, file=sys.stderr)
            return 2
    try:
        result = check_font(args.font, args.lang, list_file=args.list)
    except uixlib.BadJson as err:
        print("glyphs: %s" % err, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        print("%s for \"%s\": %s%s" % (os.path.basename(args.font), args.lang, result["result"],
                                       " (%s)" % result["reason"] if result["reason"] else ""))
        for title, points in (("missing", result["missing"]), ("no joined form", result["unjoined"])):
            if points:
                print("  %s: %s" % (title, " ".join("U+%04X" % p for p in points)))
    return 1 if result["result"] == "missing" else 0


if __name__ == "__main__":
    sys.exit(main())
