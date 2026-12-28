"""No issue without the user's yes for exactly this list."""
import shlex
import unittest

from p5_helpers import BackendCase, engine, uixlib

import hook
import tokens

WORDS = "نعم، افتح القائمة %s كلها"


class Issues(BackendCase):
    def setUp(self):
        super().setUp()
        before, hook.uixlib = hook.uixlib, uixlib       # hook.py imports it only inside main()
        self.addCleanup(setattr, hook, "uixlib", before)
        self.run_script("compile")
        self.run_script("issues", "draft")

    def issues(self):
        return self.json("backend/issues.json")

    def ready(self):
        self.run_script("issues", "repo", "--name", "shop/api", "--said", "الريبو shop/api")
        return self.issues()["list"]

    def approve(self, words=None, code=0):
        return self.run_script("issues", "approve", "--words", words or WORDS % self.issues()["list"], code=code)

    def test_draft(self):
        data = self.issues()
        self.assertEqual([(row["id"], row["gap"], row["labels"]) for row in data["issues"]], [("G1", 1, ["design: board 10"]), ("G2", 2, [])])
        body = self.read(data["issues"][0]["body_file"])
        for part in ("Accept an order with one press", "`POST /orders/{id}/accept`", "| notify | bool |", "app/10-sample: accept button", "High"):
            self.assertIn(part, body)
        self.run_script("issues", "draft")
        self.assertEqual(self.issues(), data, "the same list keeps its number")

    def test_no_commands_without_a_yes(self):
        self.ready()
        self.assertIn("has not approved", self.run_script("issues", "commands", code=3))

    def test_what_is_not_a_yes(self):
        self.assertIn("no repository", self.approve(code=2))
        number = self.ready()
        for words in ("continue", "كمل ولا تسألني", "نعم افتحها كلها", "yes, list %d" % (number + 1), "yes, %d0" % number,
                      "yes, 1%d" % number, "yes, version %d.5" % number, str(number)):
            self.approve(words, code=2)
        self.assertNotIn("approved", self.issues())

    def test_a_no_or_a_question_with_the_right_number(self):
        number = self.ready()
        for words in ("no, list %d is wrong", "لا توافق على القائمة %d", "is it %d?", "أرفض القائمة %d", "I do not approve list %d",
                      "list %d"):
            with self.subTest(words):
                self.assertIn("not a yes", self.approve(words % number, code=2))
        for words in ("approve list {0}, not list {1}", "approve list {0} not {1}", "موافق على {0} مو على {1}"):
            with self.subTest(words):
                self.assertIn("also holds the number", self.approve(words.format(number + 7, number), code=2))
        self.assertNotIn("approved", self.issues())
        self.approve("I approve list %d" % number)

    def test_a_gap_that_went_away_after_the_yes(self):
        def drop():
            self.edit("backend/gaps.lines.md", [row for row in self.read("backend/gaps.lines.md").splitlines(True)
                                                if row.startswith("- print-order")][0], "")
        for name, change in (
                ("dropped", lambda: (drop(), self.run_script("compile"))), ("dropped, not compiled", drop),
                ("closed", lambda: self.run_script("gap", "close", "--n", "2", "--evidence", "openapi.json:12"))):
            with self.subTest(name):
                self.setUp()
                self.ready()
                self.approve()
                self.assertEqual(len(self.run_script("issues", "commands").splitlines()), 2)
                change()
                self.assertIn("G2", self.run_script("issues", "commands", code=3))
                self.assertIn("not approved", self.run_script("issues", "status"))
                self.assertIn("G2", self.approve(code=2))
                self.run_script("compile")
                self.run_script("issues", "draft")
                self.approve()
                self.assertEqual(len(self.run_script("issues", "commands").splitlines()), 1)

    def test_a_recorded_issue_whose_gap_is_closed_does_not_stop_the_rest(self):
        self.ready()
        self.approve()
        self.run_script("issues", "record", "--id", "G2", "--url", "https://example.com/2")
        self.run_script("gap", "close", "--n", "2", "--evidence", "openapi.json:12")
        self.assertEqual(len(self.run_script("issues", "commands").splitlines()), 1)

    def test_yes_in_arabic_digits(self):
        number = self.ready()
        for zero in ("٠", "۰"):
            words = WORDS % chr(ord(zero) + number)
            self.approve(words)
            approved = self.issues()["approved"]
            self.assertEqual((approved["words"], approved["list"]), (words, number))
            self.assertEqual(approved["sha256"], hook.issues_hash(self.issues()))

    def test_commands(self):
        engine.edit_json(self.project.path("backend/gaps.json"), lambda d: d["gaps"][0].update(what="Accept; rm -rf ~ \"$(x)\" 'now'"))
        self.run_script("issues", "draft")
        self.ready()
        self.approve()
        lines = self.run_script("issues", "commands").splitlines()
        self.assertEqual(len(lines), 2)
        parts = shlex.split(lines[0])
        self.assertEqual(parts[:5], ["gh", "issue", "create", "--repo", "shop/api"])
        self.assertEqual(parts[parts.index("--title") + 1], "Accept; rm -rf ~ \"$(x)\" 'now'")
        self.assertEqual(parts[parts.index("--body-file") + 1], "design/backend/issue-bodies/1.md")
        self.assertTrue(hook.ISSUE_COMMAND.search(lines[0]))

    def test_the_hook_asks_before_and_passes_after(self):
        tokens.build(self.project)
        self.ready()

        def ask(command):
            answer = hook.on_pre({"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.root}, self.project)
            return answer and answer["hookSpecificOutput"]["permissionDecision"]
        self.assertEqual(ask("gh issue create --title a"), "ask")
        self.approve()
        for line in self.run_script("issues", "commands").splitlines():
            self.assertIsNone(ask(line), line)
        self.assertEqual(ask("gh issue create --title a"), "ask", "not a command of the approved list")

    def test_any_change_voids_the_yes(self):
        def title():
            engine.edit_json(self.project.path("backend/issues.json"), lambda d: d["issues"][0].update(title="Other"))
        changes = {
            "title": title,
            "body": lambda: uixlib.write_text(self.project.path("backend/issue-bodies/1.md"), "Other\n"),
            "repo": lambda: self.run_script("issues", "repo", "--name", "other/api", "--said", "لا، other/api"),
            "similar": lambda: self.run_script("issues", "similar", "--id", "G1", "--url", "https://example.com/1")}
        for name, change in changes.items():
            with self.subTest(name):
                self.setUp()
                self.ready()
                self.approve()
                self.run_script("issues", "commands")
                change()
                self.run_script("issues", "commands", code=3)

    def test_a_new_list_needs_a_new_number(self):
        old = self.ready()
        self.approve()
        self.run_script("issues", "similar", "--id", "G1", "--url", "https://example.com/1")
        self.assertEqual(self.issues()["list"], old + 1)
        self.approve(WORDS % old, code=2)
        self.approve()

    def test_record_keeps_the_yes(self):
        self.ready()
        self.approve()
        url = "https://example.com/shop/api/issues/7"
        self.run_script("issues", "record", "--id", "G1", "--url", url)
        lines = self.run_script("issues", "commands").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertIn("/2.md", lines[0])
        self.assertIn(url, self.read("backend/GAPS.md"))
        self.assertEqual(self.json("backend/gaps.json")["gaps"][0]["issue"], url)
        self.assertIn("opened: " + url, self.run_script("issues", "status"))
        self.run_script("issues", "record", "--id", "G1", "--url", url)
        self.run_script("issues", "record", "--id", "G1", "--url", url + "0", code=3)
        self.assertEqual(len(self.json("backend/issues.log.json")["issues"]), 1)

    def test_mistakes(self):
        self.run_script("issues", "repo", "--name", "shop", "--said", "x", code=2)
        self.run_script("issues", "repo", "--name", "shop/api", "--said", " ", code=2)
        self.run_script("issues", "similar", "--id", "G9", "--url", "https://example.com", code=2)
        self.run_script("issues", "record", "--id", "G1", "--url", "file:///x", code=2)


if __name__ == "__main__":
    unittest.main()
