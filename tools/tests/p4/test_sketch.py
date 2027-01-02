"""sketch.py: a drawing of the owner, what was read in it, the two drawings, the choice, and its page."""
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import p1_helpers as h

import sketch
import uixlib

PAGE = '<!doctype html><html><head><meta name="viewport" content="width=device-width"><title>T</title></head><body>%s</body></html>'


def photo(turn=6):
    entry = lambda tag, kind, n, value: struct.pack("<HHI", tag, kind, n) + value
    ifd = struct.pack("<H", 2) + entry(0x010F, 2, 4, b"SEC\0") + entry(0x0112, 3, 1, struct.pack("<HH", turn, 0)) + b"\0\0\0\0"
    exif = b"Exif\0\0II*\0\x08\0\0\0" + ifd
    part = lambda sign, body: bytes([0xFF, sign]) + struct.pack(">H", len(body) + 2) + body
    return b"\xff\xd8" + part(0xE1, exif) + part(0xE1, b"http://ns.adobe.com/xap/1.0/\0SECRET") + part(0xED, b"SECRET") + part(0xFE, b"SECRET") + part(0xDB, b"\0" * 65) + part(0xDA, b"\1") + b"DATA\xff\xd9"


READING = {"lead": "Orders of today", "screen": "phone", "flow": ["A press opens it"], "ask": ["Which day?"], "parts": [
    {"box": [10, 10, 60, 9], "is": "Title", "reads": "الطلبات", "sure": True}, {"box": [10, 30, 60, 20], "is": "<b>Row</b>", "sure": False, "ask": "Is it one order?"}]}
DRAFTS = {"close": {"line": "Yours", "changes": []}, "better": {"line": "Ours", "changes": [{"what": "A state", "why": "They ask for it"}]}}


class Sketch(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = h.make_min(self.tmp)
        self.file = os.path.join(self.tmp, "in.jpg")
        self.put(photo())

    def put(self, raw):
        with open(self.file, "wb") as fh:
            fh.write(raw)

    def run_it(self, *args):
        return h.run("sketch", *args, "--project", self.tmp)

    def given(self, data):
        path = os.path.join(self.tmp, "given.json")
        uixlib.write_json(path, data)
        return path

    def added(self, *more):
        code, out, err = self.run_it("add", "--picture", self.file, "--id", "today", "--title", "Today", "--words", "The large button stays", *more)
        self.assertEqual(code, 0, err)
        return out

    def drawn(self):
        self.added()
        self.assertEqual(self.run_it("read", "--id", "today", "--from", self.given(READING))[0], 0)
        self.assertEqual(self.run_it("confirm", "--id", "today", "--words", "yes, that is right")[0], 0)
        for name in sketch.DRAFTS:
            uixlib.write_text(self.project.path("sketches", "today", name + ".html"), PAGE % name)
        code, _, err = self.run_it("draft", "--id", "today", "--from", self.given(DRAFTS))
        self.assertEqual(code, 0, err)

    def test_a_photo_keeps_its_direction_and_nothing_about_the_owner(self):
        self.assertIn("turned", self.added())
        with open(self.project.path("sketches", "today", "picture.jpg"), "rb") as fh:
            raw = fh.read()
        self.assertNotIn(b"SEC", raw)
        self.assertTrue(raw.endswith(b"DATA\xff\xd9"))
        self.assertEqual(sketch.clean(raw, "jpg"), (raw, 6), "cleaning twice changes nothing")
        self.assertEqual(sketch.clean(photo(1), "jpg")[0].count(b"Exif"), 0)

    def test_png_and_webp_are_cleaned_too(self):
        part = lambda name, body: struct.pack(">I", len(body)) + name + body + b"CRC!"
        raw = b"\x89PNG\r\n\x1a\n" + part(b"IHDR", b"1") + part(b"tEXt", b"SECRET") + part(b"IDAT", b"2") + part(b"IEND", b"")
        self.assertEqual(sketch.clean(raw, "png")[0], b"\x89PNG\r\n\x1a\n" + part(b"IHDR", b"1") + part(b"IDAT", b"2") + part(b"IEND", b""))
        part = lambda name, body: name + struct.pack("<I", len(body)) + body + b"\0" * (len(body) % 2)
        body = b"WEBP" + part(b"VP8X", b"\x0c" + b"\0" * 9) + part(b"VP8 ", b"123") + part(b"EXIF", b"SECRET")
        out = sketch.clean(b"RIFF" + struct.pack("<I", len(body)) + body, "webp")[0]
        self.assertNotIn(b"SECRET", out)
        self.assertEqual((struct.unpack("<I", out[4:8])[0], out[20]), (len(out) - 8, 0))

    def test_other_files_are_refused_with_what_to_do(self):
        for raw, word in ((b"\0\0\0\x18ftypheic", "JPEG"), (b"%PDF-1.7", "picture"), (b"hello", "no picture")):
            self.put(raw)
            code, _, err = self.run_it("add", "--picture", self.file, "--id", "today")
            self.assertEqual(code, 2)
            self.assertIn(word, err)
        self.put(photo())
        for args in (("--id", "../out"), ("--id", "today", "--board", "app/none")):
            self.assertEqual(self.run_it("add", "--picture", self.file, *args)[0], 2)
        self.assertFalse(os.path.exists(self.project.path("sketches")))
        self.added()
        self.assertEqual(self.run_it("add", "--picture", self.file, "--id", "today")[0], 2, "the old one stays")

    def test_a_reading_is_checked(self):
        self.added()
        bad = json.loads(json.dumps(READING))
        bad["parts"][0]["box"] = [80, 0, 60, 10]
        bad["parts"][1].pop("ask")
        bad.pop("lead")
        bad.pop("screen")
        code, _, err = self.run_it("read", "--id", "today", "--from", self.given(bad))
        self.assertEqual(code, 2)
        for word in ("Part 1", "Part 2", "lead", "screen"):
            self.assertIn(word, err)

    def test_nothing_is_drawn_before_a_yes(self):
        self.added()
        self.assertEqual(self.run_it("confirm", "--id", "today", "--words", "yes")[0], 2, "nothing was read")
        self.run_it("read", "--id", "today", "--from", self.given(READING))
        self.assertEqual(self.run_it("draft", "--id", "today", "--from", self.given(DRAFTS))[0], 2)
        for words in ("no", "is this the title?"):
            self.assertEqual(self.run_it("confirm", "--id", "today", "--words", words)[0], 3, words)
        self.drawn_again = self.run_it("confirm", "--id", "today", "--words", "موافق")
        self.assertEqual(self.drawn_again[0], 0)

    def test_a_yes_to_something_else_confirms_nothing(self):
        import owner
        self.addCleanup(owner.clear, self.project)
        self.added()
        self.run_it("read", "--id", "today", "--from", self.given(READING))
        owner.add_reply(self.project, "s", "yes")
        code, _, err = self.run_it("confirm", "--id", "today")
        self.assertEqual(code, 3)
        self.assertIn("owner.py show --ids sketch:today", err)
        code, _, err = h.run("owner", "show", "--ids", "sketch:today", "--project", self.tmp)
        self.assertEqual(code, 0, err)
        owner.shown_now(self.project, "s")
        owner.add_reply(self.project, "s", "ok, make it blue")
        self.assertEqual(self.run_it("confirm", "--id", "today")[0], 3)
        h.run("owner", "show", "--ids", "sketch:today", "--project", self.tmp)
        owner.shown_now(self.project, "s")
        owner.add_reply(self.project, "s", "موافق")
        self.assertEqual(self.run_it("confirm", "--id", "today")[0], 0)

    @unittest.skipIf(os.name == "nt", "links")
    def test_nothing_is_written_behind_a_link(self):
        out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, out)
        os.symlink(out, self.project.path("sketches"))
        self.assertEqual(self.run_it("add", "--picture", self.file, "--id", "today")[0], 2)
        self.assertEqual(os.listdir(out), [])

    def test_the_drawings_are_checked(self):
        self.drawn()
        uixlib.write_text(self.project.path("sketches", "today", "close.html"), PAGE % '<img src="https://example.com/a.png">')
        self.assertIn("example.com", self.run_it("draft", "--id", "today", "--from", self.given(DRAFTS))[2])
        same = dict(DRAFTS, better={"line": "", "changes": []})
        self.assertIn("what changed", self.run_it("draft", "--id", "today", "--from", self.given(same))[2])

    def test_a_new_reading_is_a_new_start(self):
        self.drawn()
        self.assertEqual(self.run_it("choose", "--id", "today", "--draft", "better", "--words", "the better one")[0], 0)
        self.assertIn("chosen", self.run_it("list")[1])
        self.run_it("read", "--id", "today", "--from", self.given(READING))
        self.assertIn("today: read", self.run_it("list")[1])

    def test_the_page_and_the_link_of_the_board(self):
        self.drawn()
        h.edit_json(self.project.path("boards.json"), lambda c: c["boards"].append({"id": "shared/00-index", "interface": "shared", "kind": "index", "title": "All", "needs": [], "status": "wip", "version": 1, "twin": None}))
        board = "app/10-sample"
        self.assertEqual(self.run_it("choose", "--id", "today", "--draft", "better", "--board", board, "--words", "the better one")[0], 0)
        _, out, err = h.run("build", "build", "--project", self.tmp)
        self.assertNotIn("sketch", out + err)
        with open(self.project.path("dist", "start--sketch-today.html"), encoding="utf-8") as fh:
            page = fh.read()
        for word in ("data:image/jpeg;base64,", "Orders of today", "Is it one order?", "A state", "The large button stays"):
            self.assertIn(word, page)
        self.assertNotIn("<b>Row</b>", page, "a text of the drawing is never markup")
        with open(self.project.path("dist", board.replace("/", "--") + ".html"), encoding="utf-8") as fh:
            self.assertIn("start--sketch-today.html", fh.read())


if __name__ == "__main__":
    unittest.main()
