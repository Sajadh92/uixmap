"""upgrade.py: an older project comes to this version, keeps its approvals, and can go back."""
import json
import os
import re
import shutil
import tempfile
import unittest

import p1_helpers as h

import uixlib

BOARD = "app/10-sample"
PAGE = "pages/app/sample-list/page.html"


class Upgrade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """A project of a version that knew no C18, with one approved board and one text written on its page."""
        cls.first = os.path.realpath(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.first)
        project = h.make_min(cls.first, config={"demo": False})
        h.understanding(project)
        h.edit_text(project.path(PAGE), lambda s: s.replace("</main>", "<p>Written here</p></main>"))
        cls.check(h.run("scaffold", "engine", "--project", cls.first))
        engine = project.path("_engine")
        for name, old, new in (("uixlib.py", r'ENGINE_VERSION = "[\d.]+"', 'ENGINE_VERSION = "0.1.0"'), ("check.py", r'\("C18", c18, "[^"]+"\), ', "")):
            path = os.path.join(engine, name)
            with open(path, encoding="utf-8") as fh:
                text, n = re.subn(old, new, fh.read())
            assert n == 1, name
            uixlib.write_text(path, text)
        h.edit_json(os.path.join(engine, "engine.lock.json"), lambda lock: lock.update(
            engine="0.1.0", files={rel: uixlib.sha256_file(os.path.join(engine, *rel.split("/"))) for rel in lock["files"]}))
        cls.check(h.run("build", "approve", "--id", "understanding/app", "--words", "Test words: I approve app", "--project", cls.first))
        h.edit_json(project.path("approvals.json"), lambda d: d["approvals"].append(
            {"id": BOARD, "kind": "board", "v": 1, "sha256": "0" * 64, "groups": {}, "needs": {}, "words": "Test words: I approve " + BOARD, "date": "2026-05-01", "at": "2026-05-01T10:00:00Z"}))
        import build
        source = build.Source(project)
        entry, _ = build._entry(project, source, BOARD)
        h.edit_json(project.path("approvals.json"), lambda d: d["approvals"][-1].update(sha256=entry["sha256"], groups=entry["groups"], needs=entry["needs"], v=2))
        h.edit_json(project.path("boards.json"), lambda d: d["boards"][0].update(status="approved"))

    @staticmethod
    def check(result):
        if result[0]:
            raise AssertionError(result[1] + result[2])

    def setUp(self):
        self.tmp = os.path.join(os.path.realpath(tempfile.mkdtemp()), "p")
        self.addCleanup(shutil.rmtree, os.path.dirname(self.tmp))
        shutil.copytree(self.first, self.tmp)
        self.project = uixlib.find_project(self.tmp)

    def run_it(self, name, code=0):
        got, out, err = h.run("upgrade", name, "--json", "--project", self.tmp)
        self.assertEqual(got, code, out + err)
        return json.loads(out) if out.strip() else err

    def files(self):
        out = {}
        for folder, _, names in os.walk(self.project.design):
            for name in names:
                path = os.path.join(folder, name)
                if "__pycache__" not in path and os.sep + "dist" + os.sep not in path:
                    out[os.path.relpath(path, self.project.design)] = uixlib.sha256_file(path)
        return out

    def say(self, name, *args):
        return h.run(name, *args, "--project", self.tmp)

    def test_nothing_is_built_before_the_owner_decided(self):
        """The plugin once built an older project with the new engine: 28 errors and a lost approval."""
        before = self.files()
        code, _, err = self.say("build", "build", "--all")
        self.assertEqual(code, 2)
        self.assertIn("upgrade, or stay on 0.1.0", err)
        self.assertEqual(before, self.files())
        code, out, err = self.say("build", "status", "--json")
        self.assertEqual(code, 0, err)
        self.assertEqual("approved", {b["id"]: b["effective"] for b in json.loads(out)["boards"]}[BOARD], "looking is allowed, with the engine of the project")

    def test_staying_is_a_real_choice(self):
        import own
        self.assertEqual(self.say("upgrade", "stay", "--words", " ")[0], 2, "only with the owner's words")
        code, out, err = self.say("upgrade", "stay", "--words", "Stay on the old one")
        self.assertEqual(code, 0, err)
        h.edit_text(self.project.path(PAGE), lambda s: s.replace("Written here", "Written again"))
        code, out, err = self.say("build", "build", "--all")
        self.assertNotIn("upgrade.py try", out + err)
        self.assertEqual("0.1.0", uixlib.read_json(self.project.path("_engine", "engine.lock.json"))["engine"])
        self.assertEqual("0.1.0", uixlib.read_json(self.project.path("dist", ".manifest.json"))["engine"], "built by the engine of the project")
        self.assertIsNone(own.first(self.project), "no second question for this version")
        now = uixlib.ENGINE_VERSION
        try:
            uixlib.ENGINE_VERSION = "9.9.9"
            self.assertIn("plugin is 9.9.9", own.first(self.project), "a later version is a new question")
        finally:
            uixlib.ENGINE_VERSION = now

    def test_the_choice_can_change(self):
        import own
        self.say("upgrade", "stay", "--words", "Stay")
        self.run_it("run")
        self.assertNotIn("stay", uixlib.read_json(os.path.join(self.tmp, uixlib.MARKER)))
        self.assertIsNone(own.version(self.project))

    def test_a_session_starts_with_the_offer(self):
        event = {"session_id": "s", "cwd": self.tmp, "hook_event_name": "SessionStart"}
        said = lambda: h.run("hook", "session", stdin=event, env={"CLAUDE_PROJECT_DIR": self.tmp})[1]
        self.assertIn("upgrade, or stay on 0.1.0", said())
        self.say("upgrade", "stay", "--words", "Stay")
        self.assertIn("stays on version 0.1.0", said())
        self.assertNotIn("upgrade, or stay", said())

    def test_a_project_of_a_newer_version_is_not_taken_back(self):
        h.edit_json(self.project.path("_engine", "engine.lock.json"), lambda lock: lock.update(engine="9.0.0"))
        code, _, err = self.say("upgrade", "run")
        self.assertEqual(code, 2)
        self.assertIn("update the plugin", err)

    def test_an_approval_has_the_form_that_the_engine_of_the_project_reads(self):
        import own
        row = {"id": BOARD, "kind": "board", "sha256": "a", "said": {"sha256": "x", "at": "2026-05-01T10:00:00Z"}, "at": "2026-05-01T10:00:01Z", "date": "2026-05-01"}
        old = own.entry_form(self.project, row)
        self.assertEqual({"id", "kind", "sha256", "date", "words"}, set(old))
        self.assertIn(BOARD, old["words"])
        self.assertEqual("2026-05-01T10:00:00Z", own.one_yes(old))
        self.assertIsNone(own.one_yes({"words": "I approve it"}))

    def test_the_way_to_this_version_is_written(self):
        """A version without its migration file is not released."""
        import own
        have = [os.path.basename(p)[:-3] for p in own.way("0.0.1")]
        self.assertEqual(uixlib.ENGINE_VERSION, have[-1], "write migrations/%s.md" % uixlib.ENGINE_VERSION)
        self.assertEqual([], own.way(uixlib.ENGINE_VERSION))
        self.assertEqual(have[-1:], [os.path.basename(p)[:-3] for p in own.way("0.1.0", uixlib.ENGINE_VERSION)][-1:])
        for path in own.way("0.0.1"):
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("version: %s" % os.path.basename(path)[:-3], text)
            for part in ("What the owner gains", "What changes by itself", "What touches the owner's own work", "What the owner is asked", "What stays as it is", "If they stay on"):
                self.assertRegex(text, r"(?m)^## %s" % part, path)
        with open(os.path.join(h.PLUGIN, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            plugin = json.load(fh)["version"]
        self.assertEqual(plugin.split(".")[:2], uixlib.ENGINE_VERSION.split(".")[:2], "a plugin version with another structure needs another engine version")

    def test_trying_names_the_way_and_the_two_answers(self):
        code, out, err = self.say("upgrade", "try")
        self.assertEqual(code, 0, err)
        for words in ("migrations", "upgrade.py run", "upgrade.py stay", "old-pages"):
            self.assertIn(words, out)

    def test_trying_changes_nothing(self):
        before = self.files()
        said = self.run_it("try")
        self.assertEqual((said["from"], said["to"], said["approved"], said["kept"]), ("0.1.0", uixlib.ENGINE_VERSION, 1, 1), said)
        self.assertGreaterEqual(said["later"], 1)
        self.assertEqual(self.files(), before)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".uixmap-backup")))

    def test_the_yes_stays_and_new_demands_wait(self):
        before = self.files()
        said = self.run_it("run")
        self.assertEqual((said["lost"], said["kept"]), ([], 1))
        entry = uixlib.read_json(self.project.path("approvals.json"))["approvals"][-1]
        self.assertEqual((entry["words"], entry["date"], entry["carried"]["from"]), ("Test words: I approve " + BOARD, "2026-05-01", "0.1.0"))
        after = self.files()
        changed = {rel for rel in before if after.get(rel) != before[rel] and not rel.startswith("_engine")}
        self.assertLessEqual(changed, {"approvals.json", os.path.join("tokens", "tokens.css"), os.path.join("tokens", "tokens.lock.json")}, "nothing that was designed or written")
        import check
        rows = [f for f in check.run(self.project) if f.check == "C18"]
        self.assertEqual([f.level for f in rows], ["warning"])
        h.edit_text(self.project.path(PAGE), lambda s: s.replace("</main>", "<p>New one</p>\n<p>Written here</p></main>"))
        rows = sorted((f.level, "New one" in f.message) for f in check.run(self.project) if f.check == "C18")
        self.assertEqual(rows, [("error", False), ("error", True), ("warning", False)], "a mistake made again is an error")
        self.assertIn("already", self.run_it("run", 2), "a second run would hide them")
        left = self.run_it("list")
        self.assertIn("voice", [one["what"] for one in left["project"]])
        self.assertEqual(left["boards"][BOARD]["C18"], 3)

    def said(self, *args, code=0):
        got, out, err = h.run("upgrade", *args, "--project", self.tmp)
        self.assertEqual(got, code, out + err)
        return out + err

    def test_the_script_is_one_third_and_says_so(self):
        text = self.said("run")
        self.assertIn("NOT FINISHED", text)
        rest = self.run_it("list")
        names = [one["what"] for one in rest["project"]]
        self.assertTrue(rest["open"] and names and "index" in rest["look"] and BOARD in rest["look"], rest)
        self.said("finish", code=2)
        self.said("later", names[0], "--words", " ", code=2)
        for name in names:
            self.said("later", name, "--words", "not now")
        self.said("finish", code=2)                             # nobody looked at the pages yet
        self.said("seen", "app/99-x", code=2)
        self.said("seen", *rest["look"])
        self.assertIn("finished", self.said("finish"))
        self.assertNotIn("NOT FINISHED", self.said("list"))
        got, out, err = h.run("check", "--project", self.tmp)
        self.assertNotIn("upgrade.json", out + err)             # its own file is no fault on every board

    def test_going_back(self):
        before = self.files()
        self.run_it("run")
        uixlib.write_text(self.project.path("mine.txt"), "later work")
        said = self.run_it("undo")
        self.assertEqual(self.files(), before)
        self.assertTrue(os.path.isfile(os.path.join(said["kept"], "mine.txt")), "later work is not lost")

    def test_an_error_on_the_way_puts_everything_back(self):
        import upgrade
        before, real = self.files(), upgrade._carry
        self.addCleanup(setattr, upgrade, "_carry", real)

        def broken(*_):
            raise ValueError("no")
        upgrade._carry = broken
        with self.assertRaises(ValueError):
            upgrade.run(self.project)
        self.assertEqual(self.files(), before)

    def test_a_board_that_waited_still_waits(self):
        h.edit_text(self.project.path(PAGE), lambda s: s + "<!-- changed after the yes -->\n")
        said = self.run_it("run")
        self.assertEqual((said["approved"], said["waiting"]), (0, [BOARD]))


if __name__ == "__main__":
    unittest.main()
