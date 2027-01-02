"""library.py: the list, the copy of named parts out of the plugin, and what it does when the library is not whole."""
import sys

sys.dont_write_bytecode = True

import io
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

sys.path.insert(0, os.path.join(h.PLUGIN, "scripts"))
import library

class Library(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-lib-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.assertEqual(h.run("scaffold", "init", "--project", self.tmp, "--id", "x", "--name", "X", "--langs", "en")[0], 0)

    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = library.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def got(self):
        folder = os.path.join(self.tmp, "design", "look", "library")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def get(self, parts):
        return self.call("get", "--parts", parts, "--project", self.tmp)

    def read(self, name):
        with open(os.path.join(self.tmp, "design", "look", "library", name), encoding="utf-8") as fh:
            return fh.read()

    def test_list(self):
        code, text = self.call("list")
        self.assertEqual((code, "style play (Play)" in text, "button-main" in text), (0, True, True))
        self.assertIn("button-main", self.call("list", "--find", "الأساسي")[1])
        self.assertNotIn("button-main", self.call("list", "--find", "calendar")[1])
        self.assertIn("Nothing", self.call("list", "--find", "zebra")[1])

    def test_a_style_is_found_by_what_it_fits(self):
        for word in ("pharmacies", "الصيدليات", "VITALS"):
            self.assertIn("style vitals", self.call("list", "--find", word)[1], word)
        self.assertNotIn("style", self.call("list", "--group", "buttons")[1])

    def test_get_only_what_was_named(self):
        self.assertEqual(self.get("button-main=play")[0], 0)
        self.assertEqual(self.got(), ["base.css", "button-main.html", "buttons.css", "buttons.js.txt", "style-play.css", "taken.json"])
        self.assertIn("<button", self.read("button-main.html"))
        self.assertIn("[data-style=play]", self.read("style-play.css"))
        self.assertNotIn("<!--part", "".join(self.read(n) for n in self.got()))

    def test_every_name_of_the_list_has_its_part(self):
        have, data = library.pieces(), library.names()
        for one in data["styles"]:
            self.assertTrue(have[("style", one["id"])].strip(), one["id"])
        items = [i["id"] for g in data["groups"] for i in g["items"]]
        for id in items:
            self.assertTrue(have[("html", id)].strip(), id)
        self.assertEqual(len(items), sum(kind == "html" for kind, _ in have))

    def test_wrong_names(self):
        for parts in ("nothing=play", "button-main=nothing", "button-main", "../../x=play", ","):
            self.assertEqual(self.get(parts)[0], 2, parts)
        self.assertEqual(self.got(), [])

    def test_a_library_that_is_not_whole(self):
        for home in (os.path.join(self.tmp, "nowhere"), self.tmp):
            with mock.patch.object(library, "HOME", home):
                code, text = self.get("button-main=play")
            self.assertEqual(code, 4)
            self.assertIn("Go on without it", text)
            self.assertEqual(self.got(), [])


if __name__ == "__main__":
    unittest.main()
