"""Reading from another repository: the owner allows one folder, evidence may name it, and a copy inside the design never counts."""
import os
import shutil
import sys
import tempfile
import unittest

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "plugins", "uixmap")
sys.path.insert(0, os.path.join(PLUGIN, "scripts"))

import scaffold
import understanding
import uixlib


class SourcesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-sources-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = os.path.join(self.tmp, "app")
        os.mkdir(self.root)
        scaffold.init(self.root, name="Seeds", langs="en")
        for name in ("backend/src/Orders.cs", "backend/.env", "other/a.cs"):
            uixlib.write_text(os.path.join(self.tmp, *name.split("/")), "one\ntwo\n")
        self.project = uixlib.find_project(self.root)

    def problems(self, text):
        return understanding.Evidence(understanding.find_project(self.root)).problems(text)

    def test_evidence_of_an_allowed_folder(self):
        self.assertIn("scaffold.py source", self.problems("../backend/src/Orders.cs:2")[0])
        self.assertEqual(scaffold.add_source(self.project, "../backend"), ("../backend", True))
        self.assertEqual(scaffold.add_source(self.project, os.path.join(self.tmp, "backend")), ("../backend", False))
        self.assertEqual(self.problems("../backend/src/Orders.cs:2"), [])
        self.assertIn("2 lines", self.problems("../backend/src/Orders.cs:9")[0])
        self.assertIn("secret", self.problems("../backend/.env:1")[0])
        for no in ("../other/a.cs:1", "../backend/../other/a.cs:1", "../backend2/a.cs:1", "/etc/hosts:1"):
            self.assertTrue(self.problems(no), no)

    def test_only_one_named_folder_can_be_allowed(self):
        for no in ("..", "../..", "design", ".", "../nothing"):
            with self.subTest(no=no), self.assertRaises(scaffold.UsageError):
                scaffold.add_source(self.project, no)
        self.assertNotIn("sources", uixlib.read_json(os.path.join(self.root, ".uixmap.json")))

    def test_copied_code_is_no_part_of_the_design(self):
        uixlib.write_text(self.project.path("sources", "portal", "main.css"), "a{color:#ff0000}")
        uixlib.write_text(self.project.path("reviews", "x", "old.html"), "<p>")
        self.assertEqual([f for f in uixlib.iter_source_files(self.project, None) if f.startswith(("sources/", "reviews/"))], [])


if __name__ == "__main__":
    unittest.main()
