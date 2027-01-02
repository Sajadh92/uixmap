"""P4 task E: a whole product made by the route of the skills (docs/plan/build/p4-base-boards.md, 7.5).

Run: python3 -m unittest discover -s tools/tests/p4 -p 'test_acceptance.py' -v
Look: python3 tools/tests/p4/test_acceptance.py --make <empty folder>  (writes and builds the project)
"""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import p4_helpers as p
from p4_helpers import h

IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".ico", ".svg", ".woff2")


class Dashboard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="uix-p4e-")
        cls.addClassCleanup(shutil.rmtree, cls.tmp, True)
        cls.root = os.path.join(cls.tmp, "whole")
        os.mkdir(cls.root)
        cls.project = p.make_dashboard(cls.root)
        cls.built = h.run("build", "build", "--all", "--project", cls.root)
        cls.boards = h.uixlib.read_json(cls.project.path("boards.json"))["boards"]

    def copy(self):
        """A project of its own for a test that changes something."""
        folder = tempfile.mkdtemp(prefix="copy-", dir=self.tmp)
        shutil.copytree(self.root, folder, dirs_exist_ok=True)
        return h.uixlib.find_project(folder), folder

    def page(self, project, board_id):
        name = "index" if board_id == "shared/00-index" else board_id.replace("/", "--")
        return project.path("dist", name + ".html")

    def text(self, project, board_id):
        with open(self.page(project, board_id), encoding="utf-8") as fh:
            return fh.read()

    def gate(self, folder, *more):
        code, out, err = h.run("baseboards", "check", "--json", "--project", folder, *more)
        try:
            return code, json.loads(out)["findings"]
        except ValueError:
            self.fail("baseboards.py check: %s%s" % (out, err))

    # ---------------------------------------------------------------- the finished project

    def test_every_board_builds(self):
        code, out, err = self.built
        self.assertEqual(code, 0, out + err)
        made = sorted(n for n in os.listdir(self.project.path("dist")) if n.endswith(".html") and not n.startswith("start--"))
        self.assertEqual(made, sorted(os.path.basename(self.page(self.project, b["id"])) for b in self.boards))
        self.assertEqual(len(made), 12)
        for board in self.boards:
            with self.subTest(board=board["id"]):
                self.assertEqual(h.read_data(self.page(self.project, board["id"]))["errors"], [])

    def test_check_finds_no_error(self):
        code, out, err = h.run("check", "--project", self.root)
        self.assertEqual(code, 0, out + err)
        self.assertIn(" 0 errors", out)

    def test_base_boards_have_no_error(self):
        code, found = self.gate(self.root)
        self.assertEqual((code, [f for f in found if f["level"] == "error"]), (0, []))
        self.assertNotIn("B10", [f["check"] for f in found], "every starter of this product is redesigned")

    def test_nothing_is_approved(self):
        self.assertEqual(h.uixlib.read_json(self.project.path("approvals.json"))["approvals"], [])
        self.assertNotIn("approved", [b["status"] for b in self.boards])

    # ---------------------------------------------------------------- starters

    def test_a_new_project_names_every_starter(self):
        folder = tempfile.mkdtemp(prefix="plain-", dir=self.tmp)
        p.make_dashboard(folder, overlay=False)
        found = [f for f in self.gate(folder)[1] if f["check"] == "B10"]
        self.assertEqual({f["level"] for f in found}, {"warning"})
        self.assertEqual({f["path"].split("/")[-2] for f in found}, set(p.starters("components") + p.starters("templates")))

    def test_a_shipped_starter_stops_a_proposed_board(self):
        project, folder = self.copy()

        def propose(data):
            next(b for b in data["boards"] if b["id"] == "panel/06-components")["status"] = "proposed"
        h.edit_json(project.path("boards.json"), propose)
        written = lambda found: {f["check"] for f in found if f["level"] == "error"}
        self.assertEqual(written(self.gate(folder)[1]), {"B16", "B17"}, "the redesigned parts wait only for the text and the list of parts")
        p.ship_again(project, "button")
        code, found = self.gate(folder)
        self.assertEqual(code, 1)
        self.assertEqual({(f["check"], f["path"].split("/")[-2]) for f in found if f["level"] == "error" and f["check"] not in ("B16", "B17")},
                         {("B10", "button")})

    def test_a_shipped_starter_warns_while_boards_are_in_work(self):
        project, folder = self.copy()
        p.ship_again(project, "button")
        code, found = self.gate(folder)
        self.assertEqual(code, 0)
        self.assertEqual([(f["check"], f["level"], "button" in f["path"]) for f in found if f["check"] == "B10"],
                         [("B10", "warning", True)])

    # ---------------------------------------------------------------- languages and themes

    def test_three_languages(self):
        texts = {one: h.uixlib.read_json(self.project.path("data", "strings.%s.json" % one)) for one in p.LANGS}
        for one in p.LANGS:
            self.assertEqual(set(texts[one]), set(texts["en"]), one)
            self.assertEqual([k for k, v in texts[one].items() if k != "v" and not str(v).strip()], [], one)
        holes = lambda text: sorted(re.findall(r"\{\w+\}", str(text)))
        self.assertEqual([(k, one) for k in texts["en"] for one in p.LANGS if holes(texts[one][k]) != holes(texts["en"][k])], [])
        for board in self.boards:
            data = h.read_data(self.page(self.project, board["id"]))
            self.assertEqual({one["id"]: one["dir"] for one in data["langs"]}, {"en": "ltr", "ar": "rtl", "ckb": "rtl"}, board["id"])

    def test_no_long_dash_in_the_texts(self):
        for folder, _, names in os.walk(p.FIXTURE):
            for name in names:
                with open(os.path.join(folder, name), encoding="utf-8") as fh:
                    self.assertNotRegex(fh.read(), "[\u2013\u2014]", os.path.join(folder, name))

    def test_one_colour_reaches_every_board(self):
        project, folder = self.copy()
        before = {b["id"]: self.text(project, b["id"]) for b in self.boards}

        def swap(data):
            data["themes"]["light"]["action"]["bg"]["$value"] = "{color.brand.900}"
        h.edit_json(project.path("tokens", "semantic.json"), swap)
        p.ok("tokens", "build", "--project", folder)
        p.ok("build", "build", "--project", folder)
        same = [i for i, text in before.items() if self.text(project, i) == text]
        self.assertEqual(same, [])

    def test_texts_go_out_as_arb(self):
        out = tempfile.mkdtemp(prefix="arb-", dir=self.tmp)
        p.ok("export", "i18n", "--format", "arb", "--out", out, "--project", self.root)
        files = [n for n in os.listdir(out) if n.endswith(".arb")]
        self.assertEqual(len(files), 3, files)
        for name in files:
            with open(os.path.join(out, name), encoding="utf-8") as fh:
                self.assertTrue(json.load(fh))

    # ---------------------------------------------------------------- the plugin itself

    def test_plugin_file_budget(self):
        files = [os.path.join(d, n) for d, _, names in os.walk(h.PLUGIN) for n in names if "__pycache__" not in d]
        self.assertLess(len(files), 512)
        self.assertEqual([f for f in files if not f.endswith(IMAGES) and os.path.getsize(f) >= 256 * 1024], [])
        self.assertEqual([f for f in files if os.path.basename(f) == ".DS_Store"], [])


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--make":
        p.make_dashboard(os.path.abspath(sys.argv[2]))
        print(p.ok("build", "build", "--all", "--project", os.path.abspath(sys.argv[2])))
    else:
        unittest.main()
