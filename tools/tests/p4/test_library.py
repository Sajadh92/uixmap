"""library.py: the index of the library, the addresses on the site, and that it writes nothing."""
import sys

sys.dont_write_bytecode = True

import io
import os
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

sys.path.insert(0, os.path.join(h.PLUGIN, "scripts"))
import library

SITE = "https://uixmap.com/library/v1/"


class Library(unittest.TestCase):
    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = library.main(list(args))
        return code, out.getvalue() + err.getvalue()

    def test_list(self):
        code, text = self.call("list")
        self.assertEqual((code, "style play (Play)" in text, "button-main" in text, SITE in text), (0, True, True, False))
        self.assertIn("button-main", self.call("list", "--find", "الأساسي")[1])
        self.assertNotIn("button-main", self.call("list", "--find", "calendar")[1])
        self.assertIn("Nothing", self.call("list", "--find", "zebra")[1])

    def test_a_style_is_found_by_what_it_fits(self):
        for word in ("pharmacies", "الصيدليات", "VITALS"):
            text = self.call("list", "--find", word)[1]
            self.assertIn("style vitals", text, word)
            self.assertIn(SITE + "styles/vitals.css", text, word)
        self.assertNotIn("style ", self.call("list", "--group", "buttons")[1])

    def test_it_says_where_to_read_what_it_found(self):
        self.assertTrue(self.call("list", "--group", "buttons")[1].endswith(SITE + "groups/buttons.json\n"))
        self.assertNotIn(SITE, self.call("list", "--find", "zebra")[1])

    def test_every_address_is_a_file_that_the_site_makes(self):
        """site/build.py writes groups/<id>.json and styles/<id>.css from the library of today."""
        root = os.path.dirname(os.path.dirname(h.PLUGIN))
        folder, data = os.path.join(root, "site", "library"), library.names()
        self.assertEqual({s["id"] + ".css" for s in data["styles"]}, set(os.listdir(os.path.join(folder, "styles"))))
        made = set()
        for name in os.listdir(os.path.join(folder, "parts")):
            if name.endswith(".html"):
                with open(os.path.join(folder, "parts", name), encoding="utf-8") as fh:
                    made.add(re.search(r'"id":"([\w-]+)"', fh.read()).group(1))
        self.assertEqual({g["id"] for g in data["groups"]}, made)
        with open(os.path.join(root, "site", "build.py"), encoding="utf-8") as fh:
            build = fh.read()
        for line in ('VERSION = "library/v1"', 'files["styles/%s.css" % s["id"]]', 'files["groups/%s.json" % g["id"]]'):
            self.assertIn(line, build)

    def test_there_is_nothing_to_download(self):
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            library.main(["get", "--parts", "button-main=play"])


if __name__ == "__main__":
    unittest.main()
