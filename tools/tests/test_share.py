"""One private page for the whole project, and the question after each finished step."""
import json
import os
import shutil
import tempfile
import unittest

import p1_helpers as h

import build
import share
import uixlib

SKILLS = os.path.join(os.path.dirname(build.__file__), "..", "skills")


class Share(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = h.make_min(self.tmp, config={"demo": False})
        for name in ("index.html", "questions.html", "app--10-sample.html"):
            uixlib.write_text(self.project.path("dist", name), "<p>%s</p>" % name)
        uixlib.write_text(self.project.path("dist", ".hidden.html"), "x")

    def saved(self, id="a1", *more):
        return h.run("share", "saved", "--url", "https://example.test/" + id, "--id", id, "--version", "v1", "--project", self.tmp, *more)

    def asked(self):
        return [line for line in build.open_page(self.project, None, run=lambda *a, **k: None)[0] if line.startswith("ask in the same message")]

    def test_the_first_time_every_page_goes_on_one_page(self):
        now = share.state(self.project)
        self.assertEqual((now["page"], now["send"]), (None, ["app--10-sample.html", "index.html", "questions.html"]))
        self.assertIn("one private page", self.asked()[0])

    def test_then_only_what_changed_goes_to_the_same_page(self):
        self.assertEqual(self.saved()[0], 0)
        self.assertEqual(self.asked(), [])
        uixlib.write_text(self.project.path("dist", "index.html"), "new")
        os.remove(self.project.path("dist", "questions.html"))
        now = share.state(self.project)
        self.assertEqual((now["send"], now["remove"]), (["index.html"], ["questions.html"]))
        self.assertIn("https://example.test/a1", self.asked()[0])

    def test_a_second_page_is_refused(self):
        self.saved()
        code, _, err = self.saved("b2")
        self.assertEqual(code, 1)
        self.assertIn("already has its private page", err)
        self.assertEqual(share.read(self.project)["id"], "a1")
        self.assertEqual(self.saved("b2", "--other-page")[0], 2, "not without the owner's word")
        self.assertEqual(self.saved("b2", "--other-page", "--said", "Test words: yes, a new page")[0], 0)

    def test_a_record_that_cannot_be_read_is_not_written_over(self):
        self.saved()
        uixlib.write_text(self.project.path("share.json"), "{ broken")
        for code, _, err in (self.saved("b2"), h.run("share", "ask", "--project", self.tmp)):
            self.assertEqual(code, 2)
            self.assertIn("cannot be read", err)
        with open(self.project.path("share.json"), encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "{ broken")

    def test_the_owner_can_stop_the_question(self):
        h.run("share", "quiet", "--said", "Test words: stop asking", "--project", self.tmp)
        self.assertEqual(self.asked(), [])
        h.run("share", "ask", "--project", self.tmp)
        self.assertEqual(len(self.asked()), 1)

    def test_boards_that_open_in_claude_are_updated_without_a_question(self):
        h.edit_json(self.project.path("board.config.json"), lambda c: c.setdefault("answers", {}).setdefault("project", {}).update(publish={"value": "artifact"}))
        lines = build.open_page(self.project, None)[0]
        self.assertIn("one private page", lines[0])
        self.assertEqual(self.asked(), [])

    def test_no_text_of_the_plugin_makes_one_page_for_one_board(self):
        for folder, _, names in os.walk(SKILLS):
            for name in names:
                if name.endswith(".md"):
                    with open(os.path.join(folder, name), encoding="utf-8") as fh:
                        self.assertNotRegex(fh.read(), r"(?i)one board as an? (single )?artifact|board as a single artifact", name)


if __name__ == "__main__":
    unittest.main()
