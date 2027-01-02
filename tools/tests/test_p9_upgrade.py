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
        self.assertEqual({"id", "kind", "sha256", "date", "words"}, set(old), "the checks of the older engine refuse any other key")
        self.assertIn(BOARD, old["words"])
        self.assertEqual("2026-05-01T10:00:00Z", own.one_yes(old))
        self.assertIsNone(own.one_yes({"words": "I approve it"}))

    def test_a_project_that_stays_gets_new_boards_and_more_than_one_yes(self):
        """The engine of 0.1.0 refuses a board with a "purpose" and an approval with "at": one of them stopped every later yes."""
        path = self.project.path("_engine", "check.py")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for new, old in (('"purpose", "purposes", "needs"', '"needs"'), ('"kind", "v", "sha256"', '"kind", "sha256"'), ('"carried",\n', '\n'), ('"at", "date")), said=_SAID)', '"date")))')):
            self.assertEqual(text.count(new), 1, new)
            text = text.replace(new, old)
        uixlib.write_text(path, text)
        h.edit_json(self.project.path("_engine", "engine.lock.json"), lambda lock: lock["files"].update({"check.py": uixlib.sha256_file(path)}))
        keep = ("id", "kind", "sha256", "groups", "needs", "words", "date")
        h.edit_json(self.project.path("approvals.json"), lambda d: d.update(approvals=[{k: r[k] for k in keep if k in r} for r in d["approvals"]]))
        self.say("upgrade", "stay", "--words", "Stay")
        code, out, err = self.say("scaffold", "board", "--id", "app/40-new", "--title", "New", "--purpose", "What is new", "--add")
        self.assertEqual(code, 0, err)
        self.assertIn('no "purpose"', out)
        self.assertEqual(self.say("scaffold", "board", "--id", "app/41-next", "--title", "Next", "--add")[0], 0, "it is not asked for what the engine cannot keep")
        with open(self.project.path("boards.json"), encoding="utf-8") as fh:
            self.assertNotIn("purpose", fh.read())
        code, out, err = self.say("build", "approve", "--id", "understanding/app", "--words", "Test words: I approve app")
        self.assertEqual(code, 0, out + err)
        code, out, err = self.say("build", "approve", "--id", "app/40-new", "--words", "Test words: I approve app/40-new")
        self.assertEqual(code, 1)
        self.assertIn("list of elements is empty", out + err, "an empty board is judged as if it were shown")
        self.assertNotIn("Unknown key", out + err)

    def test_an_open_upgrade_is_said_at_the_start(self):
        import hook
        hook.uixlib = uixlib
        uixlib.write_json(self.project.path("upgrade.json"), {"v": 1, "open": True})
        self.assertIn("not finished", hook._open_upgrade(self.project)[0])
        uixlib.write_json(self.project.path("upgrade.json"), {"v": 1, "open": False})
        self.assertEqual([], hook._open_upgrade(self.project))

    def test_pictures_of_an_older_page_need_no_measure(self):
        import pictures
        for code in (pictures.MEASURE, pictures.INSIDE):
            self.assertIn("UIXCHECK.measure", code.split("[]")[0])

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

    # ------------------------------------------------ a project whose version cannot be read, a stopped run, a hand in the engine

    def lock(self):
        return self.project.path("_engine", "engine.lock.json")

    def not_touched(self, told=False):
        """Nothing of this version builds, repairs or approves the project, in a command or in a hook."""
        import own
        before = self.files()
        self.assertTrue(own.first(self.project))
        for args in (("build", "build", "--all"), ("tokens", "build"), ("scaffold", "engine"), ("scaffold", "engine", "--upgrade")):
            code, out, err = self.say(*args)
            self.assertIn(code, (2, 3), (args, out, err))
        uixlib.write_text(self.project.path(".dirty", BOARD.replace("/", "--")), "s now\n")
        for event, name in (("stop", "Stop"), ("session", "SessionStart")):
            said = h.run("hook", event, stdin={"session_id": "s", "cwd": self.tmp, "hook_event_name": name}, env={"CLAUDE_PROJECT_DIR": self.tmp})[1]
            self.assertIn("UIX-Map: " if event == "session" or not told else "", said, event)
        os.unlink(self.project.path(".dirty", BOARD.replace("/", "--")))
        self.assertEqual(before, self.files())

    def test_an_engine_with_no_lock_is_an_older_one(self):
        for n, broken in enumerate((None, "{", "{}", "[]")):
            with self.subTest(broken):
                if broken is None:
                    os.unlink(self.lock())
                else:
                    uixlib.write_text(self.lock(), broken)
                self.not_touched(told=n > 0)            # the end of a turn says one thing once
        self.assertEqual("0.1.0", self.run_it("try")["from"], "the last colours say it")
        os.unlink(self.project.path("tokens", "tokens.lock.json"))
        self.assertEqual("unknown", self.run_it("run")["from"])

    def test_a_project_without_its_engine(self):
        self.say("upgrade", "stay", "--words", "Stay on the old one")
        self.assertNotEqual(self.say("build", "build", "--all")[0], 2)
        shutil.rmtree(self.project.path("_engine"))
        self.not_touched()                                  # the last build says which version it was
        code, _, err = self.say("upgrade", "stay", "--words", "Stay")
        self.assertEqual(code, 2)
        self.assertIn("not in the project any more", err)
        shutil.rmtree(self.project.path("dist"))
        self.not_touched(told=True)                         # so do the colours
        self.assertEqual("0.1.0", self.run_it("run")["from"])

    def test_a_new_project_is_not_an_older_one(self):
        import own
        for rel in ("_engine", "dist"):
            shutil.rmtree(self.project.path(rel), ignore_errors=True)
        if os.path.exists(self.project.path("tokens", "tokens.lock.json")):
            os.unlink(self.project.path("tokens", "tokens.lock.json"))
        self.assertIsNone(own.version(self.project))
        self.assertEqual(self.say("scaffold", "engine")[0], 0)
        self.assertIn("already", self.run_it("run", 2))

    def killed(self, how):
        """A real process that is stopped in the middle of the upgrade."""
        import signal
        import subprocess
        import sys
        import time
        mark = os.path.join(os.path.dirname(self.tmp), "there")
        code = ("import sys, time; sys.path.insert(0, %r); import upgrade\n"
                "def wait(*_):\n    open(%r, 'w').close(); time.sleep(60)\n"
                "upgrade._carry = wait\nsys.exit(upgrade.main(['run', '--project', %r]))" % (os.path.dirname(os.path.abspath(uixlib.__file__)), mark, self.tmp))
        one = subprocess.Popen([sys.executable, "-B", "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        for _ in range(600):
            if os.path.exists(mark) or one.poll() is not None:
                break
            time.sleep(0.1)
        self.assertTrue(os.path.exists(mark), one.poll())
        one.send_signal(getattr(signal, how))
        out, err = one.communicate(timeout=60)
        return one.returncode, err.decode()

    @unittest.skipIf(os.name == "nt", "signals")
    def test_a_run_that_is_told_to_stop_goes_back(self):
        before = self.files()
        code, err = self.killed("SIGTERM")
        self.assertEqual(code, 143)
        self.assertIn("-failed", err)
        self.assertEqual(before, self.files())
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".uixmap-backup", "running.json")))

    @unittest.skipIf(os.name == "nt", "signals")
    def test_a_run_that_is_cut_off_is_told_until_it_is_settled(self):
        before = self.files()
        self.say("upgrade", "stay", "--words", "Stay")
        self.killed("SIGKILL")
        self.assertNotEqual(before, self.files())
        self.not_touched()
        self.assertIn("stopped in the middle", self.run_it("try", 2))
        self.run_it("undo")
        self.assertEqual(before, self.files())
        self.assertIn("stay", uixlib.read_json(os.path.join(self.tmp, uixlib.MARKER)))
        self.killed("SIGKILL")
        said = self.run_it("run")
        self.assertEqual((said["from"], said["kept"]), ("0.1.0", 1), "it began from the copy, not from the half")

    def test_a_hand_in_the_engine_costs_no_yes_and_is_named(self):
        self.say("upgrade", "stay", "--words", "Stay")
        self.say("build", "build", "--all")
        h.edit_text(self.project.path("_engine", "assets", "shell", "shell.css"), lambda s: s + "\n.mine{color:red}\n") if os.path.exists(self.project.path("_engine", "assets", "shell", "shell.css")) else self.fail("no shell.css")
        h.edit_text(self.project.path("tokens", "tokens.css"), lambda s: s + "\n/* mine */\n")
        code, out, err = self.say("build", "status", "--json")
        self.assertEqual("stale", {b["id"]: b["effective"] for b in json.loads(out)["boards"]}[BOARD])
        said = self.run_it("try")
        self.assertEqual((said["kept"], said["lost"], said["waiting"]), (1, [], []))
        self.assertEqual(said["edited"], ["assets/shell/shell.css"])
        self.assertEqual(said["discarded"], ["tokens/tokens.css"])
        self.assertIn("changed by hand", self.said("run"))

    def test_a_hand_in_the_engine_hides_no_other_change(self):
        h.edit_text(self.project.path("_engine", "assets", "shell", "shell.css"), lambda s: s + "\n.mine{color:red}\n")
        h.edit_text(self.project.path(PAGE), lambda s: s + "<!-- changed after the yes -->\n")
        said = self.run_it("run")
        self.assertEqual((said["approved"], said["waiting"]), (0, [BOARD]))

    def test_what_a_failed_run_made_is_kept(self):
        import upgrade
        self.say("upgrade", "stay", "--words", "Stay")
        self.say("build", "build", "--all")
        with open(self.project.path("dist", ".manifest.json"), encoding="utf-8") as fh:
            page = fh.read()
        real = upgrade._carry
        self.addCleanup(setattr, upgrade, "_carry", real)

        def broken(project, *_):
            uixlib.write_text(project.path("written-meanwhile.txt"), "mine")
            raise ValueError("no")
        upgrade._carry = broken
        with self.assertRaises(ValueError):
            upgrade.run(self.project)
        kept = [n for n in os.listdir(os.path.join(self.tmp, ".uixmap-backup")) if n.endswith("-failed")]
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, ".uixmap-backup", kept[0], "written-meanwhile.txt")))
        with open(self.project.path("dist", ".manifest.json"), encoding="utf-8") as fh:
            self.assertEqual(page, fh.read(), "the built pages are back too")

    def test_going_back_brings_the_choice_back(self):
        import own
        self.say("upgrade", "stay", "--words", "Stay on the old one")
        self.run_it("run")
        self.run_it("undo")
        self.assertEqual("Stay on the old one", own.stays(self.project)["words"])

    @unittest.skipIf(os.name == "nt", "links")
    def test_a_link_out_of_the_folder_is_said(self):
        os.makedirs(os.path.join(self.tmp, "pictures"))
        os.symlink(os.path.join("..", "..", "pictures"), self.project.path("boards", "linked"))
        self.assertIn("is a link", self.run_it("try", 2))

    def test_only_a_reply_of_the_owner_counts(self):
        import owner
        owner.add_reply(self.project, "s", "Leave it as it is, please") if hasattr(owner, "add_reply") else self.fail("add_reply")
        self.addCleanup(os.unlink, owner.log_path(self.project))
        code, _, err = self.say("upgrade", "stay", "--words", "They said to stay")
        self.assertEqual(code, 2, err)
        self.assertIn("not the words", err)
        self.assertEqual(self.say("upgrade", "stay", "--words", "Leave it as it is, please")[0], 0)

    def test_the_hook_asks_the_owner_before_a_yes_here(self):
        """What a board is now is known only to the engine in the project, and a hook runs no code out of a project."""
        import owner
        owner.add_reply(self.project, "s", "approve")
        self.addCleanup(os.unlink, owner.log_path(self.project))
        h.edit_text(self.project.path("_engine", "build.py"), lambda s: "open(%r, 'w').close()\n" % os.path.join(self.tmp, "ran") + s)
        event = {"session_id": "s", "cwd": self.tmp, "hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": "python3 build.py approve --id " + BOARD}}
        said = h.run("hook", "pre", stdin=event, env={"CLAUDE_PROJECT_DIR": self.tmp})[1]
        self.assertIn('"ask"', said)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "ran")))

    def test_the_last_of_one_day_goes_first(self):
        h.edit_json(self.project.path("approvals.json"), lambda d: d.update(approvals=[dict({k: v for k, v in r.items() if k != "at"}, date="2026-05-01") for r in d["approvals"]]))
        import build
        self.assertEqual([BOARD], build.undo(self.project))


if __name__ == "__main__":
    unittest.main()
