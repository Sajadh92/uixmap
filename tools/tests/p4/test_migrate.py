"""migrate.py: a finished design comes in: what is read, the list, the order of the work, the comparison and the check."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import p1_helpers as h

import migrate
import uixlib

PAGE = """<!doctype html><html><head><title>Orders</title><style>
.a{color:#0a7d4f;font-family:"Amiri",serif}.b{color:#0a7d4f}.c{border:1px solid #0a7d4f;border-radius:12px;font-size:14px}</style>
<style>@font-face{font-family:"X";src:url(data:font/woff2;base64,#abcdef#abcdef#abcdef)}</style></head>
<body><h1>Orders today</h1><p>Forty orders wait at the counter</p><button>New order</button></body></html>"""
SEEN = {"title": "Orders", "texts": ["Orders today", "Drawn by a script"], "colour": {"#c40f6f": 9, "#ffffff": 1}, "font": {"Amiri": 5}, "size": {}, "corner": {}, "shadow": {}, "names": {}}
PNG = b"\x89PNG\r\n\x1a\n" + b"\0\0\0\0IEND\xaeB`\x82"


class Migrate(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.top = os.path.join(self.tmp, "app")
        os.makedirs(self.top)
        self.project = h.make_min(self.top)
        self.old = os.path.join(self.tmp, "old")
        os.makedirs(self.old)
        self.write("orders.html", PAGE)
        self.write(".env", "SECRET=1")
        self.board = uixlib.read_json(self.project.path("boards.json"))["boards"][-1]["id"]

    def write(self, name, text):
        uixlib.write_text(os.path.join(self.old, name), text)

    def run_it(self, *args):
        return h.run("migrate", *args, "--project", self.top)

    def ok(self, *args):
        code, out, err = self.run_it(*args)
        self.assertEqual(code, 0, out + err)
        return out

    def no(self, *args, code=2):
        got, out, err = self.run_it(*args)
        self.assertEqual(got, code, out + err)
        return out + err

    def given(self, data):
        path = os.path.join(self.tmp, "given.json")
        uixlib.write_json(path, data)
        return path

    def listed(self, **more):
        item = dict({"id": "orders", "name": "Orders", "kind": "screen", "where": ["orders.html:4"], "says": ["Orders today"], "states": [], "move": "move", "to": self.board}, **more)
        return {"lead": "Boards drawn by hand", "items": [item], "look": [{"was": "#0A7D4F", "kind": "colour", "is": "Buttons", "why": "Tried in a test"}]}

    def read(self):
        self.ok("add", "--id", "old", "--kind", "boards", "--place", self.old)
        self.ok("read", "--id", "old")

    def confirmed(self, **more):
        self.read()
        self.ok("found", "--id", "old", "--from", self.given(self.listed(**more)))
        self.ok("confirm", "--id", "old", "--trial", self.board, "--words", "yes, that is right")

    def test_what_is_counted(self):
        before = sorted(os.listdir(self.old))
        self.read()
        facts = uixlib.read_json(self.project.path("migration", "old", "facts.json"))
        self.assertEqual((facts["files"], facts["colour"]["#0a7d4f"]), (1, 3), "a secret file is not read")
        self.assertNotIn("#abcdef", facts["colour"], "a font inside the page is not a colour")
        self.assertIn("Amiri", facts["font"])
        with open(self.project.path("migration", "old", "said.tsv"), encoding="utf-8") as fh:
            self.assertIn("Forty orders wait at the counter", fh.read())
        self.assertEqual(sorted(os.listdir(self.old)), before, "the original is only read")

    def test_a_source_inside_the_design_folder_is_refused(self):
        self.no("add", "--id", "own", "--kind", "boards", "--place", self.project.path("boards"))

    def test_a_page_that_a_script_draws(self):
        self.read()
        self.assertIn("probe.js", self.ok("probe"))
        self.no("seen", "--id", "old", "--name", "orders-default", "--from", self.given({"texts": 4}))
        self.ok("seen", "--id", "old", "--name", "orders-default", "--from", self.given(SEEN))
        self.ok("read", "--id", "old")
        facts = uixlib.read_json(self.project.path("migration", "old", "facts.json"))
        self.assertEqual(facts["colour"], {"#c40f6f": 9, "#ffffff": 1}, "what was on the screen counts more than a style sheet")
        self.assertIn("In no item: seen:orders-default", self.no("found", "--id", "old", "--from", self.given(self.listed())))

    def test_a_list_with_holes_is_refused(self):
        self.read()
        said = self.no("found", "--id", "old", "--from", self.given({"lead": "", "items": [{"id": "A b", "name": "x", "kind": "thing", "where": ["no.html:3"], "move": "leave"}]}))
        for part in ("\"lead\"", "short name", "\"kind\" of", "no such file", "\"why\"", "In no item: orders.html", "nothing says what becomes of #0a7d4f"):
            self.assertIn(part, said)
        self.assertIn("no such line", self.no("found", "--id", "old", "--from", self.given(self.listed(where=["orders.html:900"]))))

    def test_nothing_is_built_before_the_yes(self):
        self.read()
        self.no("confirm", "--id", "old", "--trial", self.board, "--words", "yes")
        self.ok("found", "--id", "old", "--from", self.given(self.listed()))
        self.no("next", "--id", "old", code=3)
        self.no("confirm", "--id", "old", "--trial", "app/99-none", "--words", "yes")
        self.ok("confirm", "--id", "old", "--trial", self.board, "--words", "yes, that is right")
        self.assertIn(self.board, self.ok("next", "--id", "old"))
        self.ok("found", "--id", "old", "--from", self.given(self.listed(name="Orders, renamed")))
        self.no("next", "--id", "old", code=3)

    def test_the_check_says_what_was_lost(self):
        self.confirmed(says=["Orders today, which nobody wrote"], states=["vanished"])
        said = self.no("check", "--id", "old", "--board", self.board, code=1)
        for part in ("Orders today, which nobody wrote", "vanished", "no picture of the original", "Nobody compared"):
            self.assertIn(part, said)
        self.ok("compare", "--id", "old", "--board", self.board, "--from", self.given({"rows": [
            {"item": "orders", "what": "The title and the state vanished", "was": "Orders today, which nobody wrote", "now": "-", "is": "meant", "why": "The owner asked"}]}))
        said = self.run_it("check", "--id", "old", "--board", self.board)[1]
        self.assertNotIn("nobody wrote", said, "a meant difference is no loss")
        self.no("compare", "--id", "old", "--board", self.board, "--from", self.given({"rows": [{"item": "orders", "what": "x", "is": "meant"}]}))
        self.ok("compare", "--id", "old", "--board", self.board, "--from", self.given({"rows": [{"item": "orders", "what": "The amount moved", "is": "fault"}]}))
        self.assertIn("The amount moved", self.no("check", "--id", "old", "--board", self.board, code=1))

    def test_the_look_is_the_same_value(self):
        self.read()
        tokens = migrate._tokens(self.project)
        self.assertIsNotNone(migrate._value(tokens, "brand.600"))
        self.assertIsNotNone(migrate._value(tokens, "text.main"))
        data = self.listed()
        data["look"] = [{"was": "#0a7d4f", "kind": "colour", "is": "Buttons", "to": "brand.600"}, {"was": "14px", "kind": "size", "is": "Text", "to": "no.such"}]
        self.ok("found", "--id", "old", "--from", self.given(data))
        said = self.no("check", "--id", "old", code=1)
        self.assertIn("The original has #0a7d4f", said)
        self.assertIn("no token no.such", said)
        self.assertTrue(migrate._same("size", "1rem", 16) and migrate._same("font", "Amiri", ["Amiri", "serif"]))
        self.assertFalse(migrate._same("corner", "12px", 8))

    def test_the_page_and_the_report(self):
        self.confirmed()
        picture = os.path.join(self.tmp, "p.png")
        with open(picture, "wb") as fh:
            fh.write(PNG)
        self.ok("picture", "--id", "old", "--item", "orders", "--side", "was", "--from", picture)
        self.no("picture", "--id", "old", "--item", "none", "--side", "was", "--from", picture)
        h.edit_json(self.project.path("boards.json"), lambda c: c["boards"].append({"id": "shared/00-index", "interface": "shared", "kind": "index", "title": "All", "needs": [], "status": "wip", "version": 1, "twin": None}))
        h.run("build", "build", "--project", self.top)
        with open(self.project.path("dist", "start--moved-old.html"), encoding="utf-8") as fh:
            page = fh.read()
        for part in ("Your design, moved here", "Orders", "data:image/png", "Tried in a test"):
            self.assertIn(part, page)
        self.write("orders.html", PAGE + " ")
        row = json.loads(self.ok("list", "--json"))
        row = (row.get("sources") if isinstance(row, dict) else row)[0]
        self.assertEqual((row["state"], row["changed"]), ("moving", ["orders.html"]))


if __name__ == "__main__":
    unittest.main()
