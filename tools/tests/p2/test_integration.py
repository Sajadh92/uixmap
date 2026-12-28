"""Do the parts agree? The board's own serializer with the Python parser, and the approval rule with the engine."""
import json
import os
import shutil
import subprocess
import unittest

from p2_helpers import ROOT, ProjectCase, load, questions, save, understanding

BOARD_DIR = os.path.join(ROOT, "plugins", "uixmap", "templates", "engine", "questions-board")
TEMPLATE = os.path.join(BOARD_DIR, "board.html")
NODE = shutil.which("node")
START, END = "/*UXQ-PURE-START*/", "/*UXQ-PURE-END*/"


class RoundTrip(ProjectCase):
    def setUp(self):
        if not os.path.isfile(TEMPLATE):
            self.skipTest("the board template is not written yet: " + TEMPLATE)
        if not NODE:
            self.skipTest("node is not installed, so the board's script cannot run here")
        super().setUp()
        with open(TEMPLATE, encoding="utf-8") as fh:
            text = fh.read()
        self.pure = text[text.index(START):text.index(END)]

    def serialize(self, data, state):
        code = self.pure + "\nconst x=JSON.parse(require('fs').readFileSync(0,'utf8'));process.stdout.write(UXQ.serialize(x.data,x.state));"
        done = subprocess.run([NODE, "-e", code], input=json.dumps({"data": data, "state": state}).encode("utf-8"),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        return done.stdout.decode("utf-8")

    def test_main_board(self):
        data = self.main_board()
        user = lambda *keys, **more: {"o": list(keys), "t": more.get("t", ""), "by": "user"}
        text = self.serialize(data, {"a": {"A4@merchant": user("simple"), "B2": user("neutral", t="اخضر | غامق\n\n مثل  الشجر\u200f"),
                                           "B3": user("auto"), "C3@merchant": user("desktop"), "C3@shop": user("phone")}})
        code, result, out = self.parse(data, text)
        answers = result["answers"]
        self.assertEqual([p for p in result["problems"] if p["level"] != "info"], [], out)
        self.assertEqual(code, 0)
        self.assertNotIn("C4@merchant", text, "a hidden question is not copied")
        self.assertEqual(answers["C4@merchant"]["status"], "not_asked")
        self.assertIn(answers["C4@shop"]["status"], ("accepted", "unanswered"))
        self.assertEqual(answers["A3@merchant"], {"status": "accepted", "options": ["medium"], "text": ""})
        self.assertEqual(answers["A4@merchant"], {"status": "chosen", "options": ["simple"], "text": ""})
        self.assertEqual(answers["B2"], {"status": "text", "options": [], "text": "اخضر | غامق مثل الشجر"})
        self.assertEqual(answers["B3"]["status"], "auto")
        self.assertEqual(answers["C2"]["status"], "detected")
        self.assertEqual(answers["F1"]["status"], "unanswered")

    def test_understanding_board_asks_only_about_the_chosen_interface(self):
        data = self.new("understanding")
        text = self.serialize(data, {"a": {"U2": {"o": ["merchant"], "t": "", "by": "user"}}})
        self.assertIn("U3@merchant |", text)
        self.assertNotIn("U3@shop |", text)
        self.assertEqual(self.parse(data, text)[0], 0)

    def test_the_real_template_builds(self):
        questions.BOARD_DIR = BOARD_DIR
        out = os.path.join(self.root, "questions.html")
        source = os.path.join(self.root, "q.json")
        save(source, self.main_board())
        self.ok(questions, "build", source, "--project", self.root, "--out", out)
        self.assertGreater(os.path.getsize(out), os.path.getsize(source) // 2)


class Engine(ProjectCase):
    def test_the_engine_accepts_what_status_accepts(self):
        try:
            import uixlib
        except ImportError:
            self.skipTest("scripts/uixlib.py is not written yet")
        project = uixlib.find_project(self.root)
        digest = uixlib.understanding_hash(project, "merchant")
        for words in ("موافق على لوحة التاجر", "merchant", "continue", "merchants"):
            entry = {"id": "understanding/merchant", "kind": "understanding", "sha256": digest, "words": words, "date": "2026-01-01"}
            save(self.path("approvals.json"), {"v": 1, "approvals": [entry]})
            engine = uixlib.approval(project, load(self.path("approvals.json")), entry["id"], digest) is not None
            self.assertEqual(understanding.status(self.design)["merchant"] == "approved", engine, words)


if __name__ == "__main__":
    unittest.main()
