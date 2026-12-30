"""glyphs.py with small fonts that are made here, byte by byte."""
import json
import os
import shutil
import struct
import tempfile
import unittest
import zlib

import p1_helpers as helpers

import glyphs
import uixlib

BEH, ALEF, REH = 0x628, 0x627, 0x631
FORMS = {"init": [BEH], "medi": [BEH], "fina": [BEH, ALEF, REH]}


def cmap(codes, form=4):
    """A cmap table: the code points in order get the glyphs 1, 2, 3 ..."""
    codes = sorted(codes)
    if form == 12:
        groups = b"".join(struct.pack(">LLL", c, c, n) for n, c in enumerate(codes, 1))
        table = struct.pack(">HHLLL", 12, 0, 16 + len(groups), 0, len(codes)) + groups
        return struct.pack(">HHHHL", 0, 1, 3, 10, 12) + table
    ends = codes + [0xFFFF]
    deltas = [(n - c) & 0xFFFF for n, c in enumerate(codes, 1)] + [1]
    count = len(ends)
    body = struct.pack(">HHHH", count * 2, 0, 0, 0) + struct.pack(">%dH" % count, *ends) + b"\0\0"
    body += struct.pack(">%dH" % count, *ends) + struct.pack(">%dH" % count, *deltas) + b"\0\0" * count
    return struct.pack(">HHHHL", 0, 1, 3, 1, 12) + struct.pack(">HHH", 4, 6 + len(body), 0) + body


def gsub(codes, forms, extension=False):
    """A GSUB table with script arab and one single-substitution lookup for each form."""
    codes, tags = sorted(codes), sorted(forms)
    features, lookups = b"", b""
    for n, tag in enumerate(tags):
        features += struct.pack(">HHH", 0, 1, n)
        covered = sorted(codes.index(c) + 1 for c in forms[tag])
        single = struct.pack(">HHh", 1, 6, 100) + struct.pack(">HH", 1, len(covered))
        single += struct.pack(">%dH" % len(covered), *covered)
        if extension:
            lookups += struct.pack(">HHHH", 7, 0, 1, 8) + struct.pack(">HHL", 1, 1, 8) + single
        else:
            lookups += struct.pack(">HHHH", 1, 0, 1, 8) + single
        sizes = [0] if n == 0 else sizes
        sizes.append(len(lookups))
    head = 2 + 6 * len(tags)
    feature_list = struct.pack(">H", len(tags))
    feature_list += b"".join(struct.pack(">4sH", t.encode(), head + 6 * n) for n, t in enumerate(tags)) + features
    lookup_list = struct.pack(">H", len(tags))
    lookup_list += b"".join(struct.pack(">H", 2 + 2 * len(tags) + sizes[n]) for n in range(len(tags))) + lookups
    system = struct.pack(">HHH", 0, 0xFFFF, len(tags)) + struct.pack(">%dH" % len(tags), *range(len(tags)))
    scripts = struct.pack(">H4sH", 1, b"arab", 8) + struct.pack(">HH", 4, 0) + system
    at = 10 + len(scripts)
    return struct.pack(">HHHHH", 1, 0, 10, at, at + len(feature_list)) + scripts + feature_list + lookup_list


def font(codes, forms=None, tables=None, form=4, extension=False):
    """The bytes of a TTF with only the tables that glyphs.py reads."""
    parts = {"cmap": cmap(codes, form)}
    if forms:
        parts["GSUB"] = gsub(codes, forms, extension)
    parts.update(tables or {})
    at, listing, body = 12 + 16 * len(parts), b"", b""
    for tag in sorted(parts):
        data = parts[tag]
        listing += struct.pack(">4sLLL", tag.encode(), 0, at + len(body), len(data))
        body += data + b"\0" * (-len(data) % 4)
    return b"\0\1\0\0" + struct.pack(">HHHH", len(parts), 0, 0, 0) + listing + body


def woff(ttf):
    """The same font in a WOFF file with zlib."""
    count = struct.unpack_from(">H", ttf, 4)[0]
    at, listing, body = 44 + 20 * count, b"", b""
    for n in range(count):
        tag, check, start, size = struct.unpack_from(">4sLLL", ttf, 12 + 16 * n)
        raw = ttf[start:start + size]
        packed = min(zlib.compress(raw), raw, key=len)
        listing += struct.pack(">4sLLLL", tag, at + len(body), len(packed), size, check)
        body += packed + b"\0" * (-len(packed) % 4)
    return b"wOFF" + ttf[:4] + struct.pack(">LHH", at + len(body), count, 0) + b"\0" * 28 + listing + body


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        uixlib.write_json(os.path.join(self.tmp, "xx.json"), {
            "v": 1, "lang": "xx", "required": ["0627", "0628", "0631"],
            "joining": {"dual": ["0628"], "right": ["0627", "0631"]}})

    def save(self, data, name="font.ttf"):
        path = os.path.join(self.tmp, name)
        with open(path, "wb") as fh:
            fh.write(data)
        return path

    def check(self, data, lang="xx", name="font.ttf"):
        return glyphs.check_font(self.save(data, name), lang, self.tmp)


class Fonts(Case):
    letters = [ALEF, BEH, REH]

    def test_full(self):
        want = {"result": "full", "missing": [], "unjoined": [], "reason": ""}
        self.assertEqual(self.check(font(self.letters, FORMS)), want)
        self.assertEqual(self.check(font(self.letters, FORMS, form=12)), want)
        self.assertEqual(self.check(font(self.letters, FORMS, extension=True)), want)

    def test_missing_letter(self):
        result = self.check(font([ALEF, BEH], dict(FORMS, fina=[BEH, ALEF])))
        self.assertEqual((result["result"], result["missing"], result["unjoined"]), ("missing", [REH], []))

    def test_letter_without_a_middle_form(self):
        result = self.check(font(self.letters, dict(FORMS, medi=[REH])))
        self.assertEqual((result["result"], result["missing"], result["unjoined"]), ("missing", [], [BEH]))

    def test_no_joining_table_at_all(self):
        result = self.check(font(self.letters))
        self.assertEqual((result["result"], result["unjoined"]), ("missing", sorted(self.letters)))

    def test_morx_is_not_checked(self):
        result = self.check(font(self.letters, tables={"morx": b"\0" * 8}))
        self.assertEqual(result["result"], "not checked")
        self.assertIn("morx", result["reason"])
        self.assertEqual(self.check(font(self.letters, FORMS, {"morx": b"\0" * 8}))["result"], "full")
        result = self.check(font([ALEF, BEH], tables={"morx": b"\0" * 8}))     # a letter that is not there is certain
        self.assertEqual((result["result"], result["missing"], result["unjoined"]), ("missing", [REH], []))

    def test_a_broken_woff2_is_not_checked(self):
        result = self.check(b"wOF2" + b"\0" * 60)
        self.assertEqual(result["result"], "not checked")
        self.assertIn("damaged", result["reason"])

    def test_woff_reads_like_the_ttf(self):
        for forms in (FORMS, dict(FORMS, medi=[REH])):
            plain = font(self.letters, forms)
            self.assertEqual(self.check(woff(plain), name="font.woff"), self.check(plain))

    def test_unknown_language(self):
        result = self.check(font(self.letters, FORMS), "zz")
        self.assertEqual(result["result"], "not checked")
        self.assertIn('"zz"', result["reason"])

    def test_damaged_files_are_never_full(self):
        whole = font(self.letters, FORMS)
        for data in [b"", b"no font", b"ttcf" + b"\0" * 40] + [whole[:n] for n in range(4, len(whole) - 4, 7)]:
            self.assertNotEqual(self.check(data)["result"], "full")
        self.assertEqual(glyphs.check_font(os.path.join(self.tmp, "gone.ttf"), "xx", self.tmp)["result"], "not checked")


class Lists(Case):
    def test_shipped_lists(self):
        for lang, some in (("ar", "ءةىپچگڤ٩؟"), ("ckb", "پچڕژڤکگڵھۆیێە\u200c"), ("en", "AZaz09~")):
            data = uixlib.read_json(os.path.join(uixlib.data_dir(), "glyphs", lang + ".json"))
            self.assertEqual(data["lang"], lang)
            required = {int(c, 16) for c in data["required"]}
            self.assertEqual(len(required), len(data["required"]))
            self.assertLessEqual({ord(c) for c in some}, required)
            dual, right = (set(data["joining"][k]) for k in ("dual", "right"))
            self.assertFalse(dual & right)
            self.assertLessEqual(dual | right, set(data["required"]))

    def test_latin_needs_no_joining(self):
        data = uixlib.read_json(os.path.join(uixlib.data_dir(), "glyphs", "en.json"))
        path = self.save(font([int(c, 16) for c in data["required"]]))
        self.assertEqual(glyphs.check_font(path, "en")["result"], "full")
        self.assertEqual(glyphs.check_font(path, "en-GB")["result"], "full")
        self.assertEqual(glyphs.check_font(path, "ar")["result"], "missing")


class Cli(Case):
    def test_exit_codes(self):
        path = self.save(font([ALEF, BEH], dict(FORMS, fina=[BEH, ALEF])))
        listing = os.path.join(self.tmp, "xx.json")
        code, out, _ = helpers.run("glyphs", "check", "--font", path, "--lang", "xx", "--list", listing)
        self.assertEqual(code, 1)
        self.assertIn("U+0631", out)
        code, out, _ = helpers.run("glyphs", "check", "--font", path, "--lang", "zz", "--json")
        self.assertEqual((code, json.loads(out)["result"]), (0, "not checked"))
        code, _, err = helpers.run("glyphs", "check", "--font", path + "x", "--lang", "xx")
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
