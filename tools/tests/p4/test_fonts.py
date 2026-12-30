"""A font before it is chosen: its licence, its digits, WOFF2, and the preview that stays on this computer."""
import sys

sys.dont_write_bytecode = True

import os
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h
import test_p1_glyphs as made

import glyphs

DIGITS = [ord(c) for c in "0123456789"]
OFL = "This Font Software is licensed under the SIL Open Font License, Version 1.1."


def names(**said):
    rows, body = b"", b""
    for key, text in sorted(said.items(), key=lambda row: int(row[0][1:])):
        raw = text.encode("utf-16-be")
        rows += struct.pack(">HHHHHH", 3, 1, 0x409, int(key[1:]), len(raw), len(body))
        body += raw
    return struct.pack(">HHH", 0, len(said), 6 + len(rows)) + rows + body


def tables(widths, bits=0, tall=None, **said):
    """Glyph 0, the ten digits as 1 to 10, and from 101 on what a feature puts in their place."""
    count = len(widths)
    out = {"name": names(**(said or {"n1": "Test Sans", "n13": OFL})), "OS/2": struct.pack(">HhHHH", 4, 500, 400, 5, bits),
           "hhea": b"\0" * 34 + struct.pack(">H", count), "hmtx": b"".join(struct.pack(">Hh", w, 0) for w in widths),
           "head": b"\0" * 18 + struct.pack(">H", 1000) + b"\0" * 30 + struct.pack(">HH", 1, 0)}
    if tall:
        glyf = b"".join(struct.pack(">hhhhh", 1, 0, low, 500, high) for low, high in tall)
        out.update(glyf=glyf, loca=struct.pack(">%dL" % (len(tall) + 1), *range(0, 10 * len(tall) + 1, 10)))
    return out


def woff2(ttf):
    """The same tables in a WOFF2 file, none of them transformed. Node packs them."""
    count, listing, body = struct.unpack_from(">H", ttf, 4)[0], b"", b""
    for n in range(count):
        tag, _, start, size = struct.unpack_from(">4sLLL", ttf, 12 + 16 * n)
        listing += bytes([63]) + tag + (bytes([0x80 | size >> 7, size & 0x7F]) if size > 127 else bytes([size]))
        body += ttf[start:start + size]
    code = "const z=require('zlib'),b=[];process.stdin.on('data',d=>b.push(d)).on('end',()=>process.stdout.write(z.brotliCompressSync(Buffer.concat(b))))"
    packed = subprocess.run([shutil.which("node"), "-e", code], input=body, stdout=subprocess.PIPE, check=True).stdout
    return b"wOF2" + ttf[:4] + struct.pack(">LHHLL", 48 + len(listing) + len(packed), count, 0, len(ttf), len(packed)) + b"\0" * 24 + listing + packed


EVEN, ODD = [0] + [600] * 10, [0] + [600, 400] + [600] * 8


class About(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-font-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def about(self, given, forms=None, pack=lambda raw: raw):
        path = os.path.join(self.tmp, "a.ttf")
        with open(path, "wb") as fh:
            fh.write(pack(made.font(DIGITS, forms, given)))
        return glyphs.about(path)

    def test_the_licence_is_what_the_file_says(self):
        for want, bits, said in (("open", 0, {"n13": OFL}), ("open", 0, {"n14": "https://openfontlicense.org"}), ("unknown", 0, {"n0": "Copyright 2020 A"}),
                                 ("closed", 2, {"n0": "Copyright 2020 A"}), ("closed", 8, {"n13": "Subject to the End User License Agreement."})):
            self.assertEqual(self.about(tables(EVEN, bits, **said))["licence"]["result"], want, said)

    def test_digits_that_stand_in_columns(self):
        level, old = [(0, 0)] + [(0, 700)] * 10, [(0, 0)] + [(0, 500), (0, 700)] * 5
        self.assertEqual(self.about(tables(EVEN, tall=level))["digits"]["0-9"], {"result": "ready", "css": "", "heights": True})
        self.assertEqual(self.about(tables(ODD, tall=level))["digits"]["0-9"]["result"], "no")
        self.assertEqual(self.about(tables(EVEN, tall=old))["digits"]["0-9"]["result"], "no", "same width, but they go up and down")
        self.assertEqual(self.about(tables(EVEN))["digits"]["0-9"], {"result": "ready", "css": "", "heights": None})

    def test_a_feature_of_the_font_helps(self):
        wide, tall = ODD + [600] * 200, [(0, 0)] + [(0, 700)] * 210
        self.assertEqual(self.about(tables(wide, tall=tall), {"tnum": DIGITS})["digits"]["0-9"]["css"], "tabular-nums")
        # Old digits of one width: only the lining ones stand in a column. This is the font of note 16.
        old = [(0, 0)] + [(0, 500), (0, 700)] * 5 + [(0, 700)] * 200
        self.assertEqual(self.about(tables([0] + [600] * 210, tall=old), {"lnum": DIGITS})["digits"]["0-9"]["css"], "lining-nums")

    @unittest.skipUnless(shutil.which("node"), "needs Node")
    def test_woff2(self):
        found = self.about(tables(EVEN), pack=woff2)
        self.assertEqual((found["family"], found["licence"]["result"], found["digits"]["0-9"]["result"]), ("Test Sans", "open", "ready"))
        for pack in (lambda raw: woff2(raw)[:-20], lambda raw: woff2(raw)[:60]):
            self.assertIn("damaged", self.about(tables(EVEN), pack=pack)["problem"])
        with mock.patch("shutil.which", return_value=None), mock.patch.dict(sys.modules, brotli=None):
            path = os.path.join(self.tmp, "b.woff2")
            with open(path, "wb") as fh:
                fh.write(b"wOF2" + b"\0" * 60)
            self.assertIn("Node", glyphs.about(path)["problem"])

    def test_the_command(self):
        self.about(tables(EVEN, 2, n1="Shop Serif"))
        code, out, err = h.run("glyphs", "about", "--font", os.path.join(self.tmp, "a.ttf"))
        self.assertEqual(code, 0, err)
        for part in ("Shop Serif", "closed: ask the owner", "digits 0-9: stand in columns"):
            self.assertIn(part, out)


class InTheProject(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-font-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.project = h.make_demo(self.tmp)
        os.makedirs(self.project.path("vendor/fonts"))
        self.font("Our own")

    def font(self, licence, given=None, forms=None):
        with open(self.project.path("vendor/fonts/Own.ttf"), "wb") as fh:
            fh.write(made.font(DIGITS, forms, given or tables(EVEN, 2, n1="Own Sans", n13="Bought from A")))
        h.edit_json(self.project.path("tokens/type.json"), lambda t: t.update(fonts=[
            {"family": "Own Sans", "file": "vendor/fonts/Own.ttf", "weight": 400, "langs": [], "license": licence}]))

    def warnings(self):
        out = h.run("check", "--project", self.tmp)[1]
        return [line for line in out.split("\n") if "C06" in line and "warning" in line]

    def test_a_licence_that_the_file_does_not_confirm(self):
        self.assertEqual(self.warnings(), [])
        self.font("OFL")
        self.assertIn("Bought from A", " ".join(self.warnings()))

    def test_tabular_digits_alone_are_not_enough(self):
        old = [(0, 0)] + [(0, 500), (0, 700)] * 5 + [(0, 700)] * 200
        self.font("OFL", tables([0] + [600] * 210, tall=old), {"lnum": DIGITS})
        self.assertIn("lining-nums", " ".join(self.warnings()))

    def test_the_preview_shows_the_font_and_stays_here(self):
        name = "app/10-sample"
        self.assertEqual(h.run("build", "preview", "--board", name, "--project", self.tmp)[0], 2, "not built yet")
        h.run("build", "build", "--project", self.tmp)
        with open(self.project.path("dist/app--10-sample.html"), encoding="utf-8") as fh:
            plain = fh.read()
        code, out, err = h.run("build", "preview", "--board", name, "--project", self.tmp)
        self.assertEqual(code, 0, err)
        self.assertIn("never share", out)
        with open(self.project.path("preview/app--10-sample.html"), encoding="utf-8") as fh:
            shown = fh.read()
        self.assertEqual(("data:font/ttf" in plain, "data:font/ttf" in shown), (False, True))
        self.assertIn("Only on this computer", shown)
        with open(self.project.path("preview/.gitignore"), encoding="utf-8") as fh:
            self.assertEqual(fh.read().strip(), "*")
        self.assertNotIn("preview/", " ".join(h.uixlib.iter_source_files(self.project, None)))

    def test_no_preview_when_nothing_is_kept_out(self):
        self.font("OFL", tables(EVEN))
        h.run("build", "build", "--project", self.tmp)
        code, out, err = h.run("build", "preview", "--board", "app/10-sample", "--project", self.tmp)
        self.assertEqual(code, 2)
        self.assertIn("nothing to preview", err)


if __name__ == "__main__":
    unittest.main()
