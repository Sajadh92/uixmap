"""Notes 5, 26, 27, 28, 31 of the owner: a plain yes is enough, it covers what was shown, and no window asks again."""
import json
import os
import stat
import unittest

import p1_helpers as h
from test_p1_acceptance import Demo

import owner
import uixlib

SYSTEM, PAGE = "shared/02-design-system", "app/10-sample"
SESSION = "owner-session"


class OwnerCase(Demo):
    def setUp(self):
        super().setUp()
        h.edit_json(self.path("board.config.json"), lambda c: c.update(demo=False))
        h.understanding(self.project)
        self.env = {"CLAUDE_CODE_SESSION_ID": SESSION, "CLAUDE_PROJECT_DIR": self.root}
        self.addCleanup(owner.clear, self.project)

    def hook(self, event, name=None, session=SESSION, **data):
        names = {"prompt": "UserPromptSubmit", "stop": "Stop", "pre": "PreToolUse", "post": "PostToolUse"}
        body = dict({"cwd": self.root, "session_id": session, "hook_event_name": name or names[event]}, **data)
        code, out, err = h.run("hook", event, cwd=self.root, env=self.env, stdin=body)
        self.assertEqual((code, err), (0, ""))
        return json.loads(out) if out.strip() else None

    def boards(self):
        """The project as it is once its understanding file is approved and its boards are built."""
        self.tool("build", "approve", "--id", "understanding/app", "--words", "I approve app", env=self.env)
        self.tool("build", "build", env=self.env)

    def show(self, ids, end=True):
        out = self.tool("owner", "show", "--ids", ids, env=self.env)
        if end:
            self.hook("stop", stop_hook_active=True)
        return out

    def say(self, text, **more):
        self.hook("prompt", prompt=text, **more)

    def command(self, script, *args):
        """What the hook decides about a command of the plugin: None, "ask" or "deny"."""
        line = 'python3 "%s" %s' % (h.script(script), " ".join('"%s"' % a for a in args))
        answer = self.hook("pre", tool_name="Bash", tool_input={"command": line})
        return (answer or {}).get("hookSpecificOutput", {}).get("permissionDecision")

    def records(self):
        return uixlib.read_json(self.path("approvals.json"))["approvals"]

    def state(self):
        return json.loads(self.tool("owner", "said", "--json", env=self.env))["state"]


class PlainYes(OwnerCase):
    def test_a_plain_yes_covers_the_list_without_a_window(self):
        for words in ("موافق", "تمام موافق على كلشي", "ok", "ممتاز كمل", "👍", "اي", "زين"):
            with self.subTest(words):
                self.show("understanding/app")
                self.say(words)
                self.assertIsNone(self.command("build", "approve", "--shown"))
                self.tool("build", "approve", "--shown", env=self.env)
                entry = [e for e in self.records() if e["id"] == "understanding/app"][-1]
                self.assertNotIn(words, json.dumps(self.records(), ensure_ascii=False))
                self.assertEqual(entry["said"]["by"], "reply")
                self.assertTrue(entry["at"].endswith("Z"))
                self.tool("build", "undo", env=self.env)
                self.assertFalse([e for e in self.records() if e["id"] == "understanding/app"])

    def test_a_wish_or_a_question_is_no_yes(self):
        for words in ("موافق بس غير اللون", "شنو هذا؟", "لا", "غير اللون", "ok but make it blue"):
            with self.subTest(words):
                self.show("understanding/app")
                self.say(words)
                self.assertEqual(self.command("build", "approve", "--shown"), "deny")
                self.tool("build", "approve", "--shown", code=2, env=self.env)
                self.assertEqual(self.records(), [])

    def test_nothing_was_shown(self):
        self.say("موافق")
        self.assertEqual(self.state(), owner.UNLISTED)
        self.assertEqual(self.command("build", "approve", "--id", "understanding/app"), "deny")

    def test_a_pin_that_was_never_shown_does_not_count(self):
        self.show("understanding/app", end=False)
        self.say("موافق")
        self.assertEqual(self.state(), owner.UNLISTED)

    def test_a_change_after_the_showing(self):
        self.show("understanding/app")
        with open(self.path("understanding", "app.md"), "a", encoding="utf-8") as fh:
            fh.write("\nOne more line.\n")
        self.say("موافق")
        self.assertEqual(self.command("build", "approve", "--id", "understanding/app"), "deny")

    def test_an_old_reply_is_not_used_for_a_new_list(self):
        self.boards()
        self.show(PAGE)
        self.say("موافق")
        self.show(SYSTEM)
        self.assertEqual(self.command("build", "approve", "--id", SYSTEM), "deny")

    def test_only_the_named_thing(self):
        self.boards()
        self.show("%s,%s" % (SYSTEM, PAGE))
        self.say("موافق على %s" % PAGE)
        self.assertEqual(json.loads(self.tool("owner", "said", "--json", env=self.env))["ids"], [PAGE])
        self.assertEqual(self.command("build", "approve", "--id", SYSTEM), "deny")

    def test_a_doubtful_reply_asks_once(self):
        self.show("understanding/app")
        self.say("blorp")
        first = self.command("build", "approve", "--shown")
        self.assertEqual(first, "ask")
        self.assertIsNone(self.command("build", "approve", "--shown"))
        self.tool("build", "approve", "--shown", env=self.env)

    def test_words_that_nobody_said(self):
        self.show("understanding/app")
        self.say("غير اللون")
        self.assertEqual(self.command("build", "approve", "--id", "understanding/app", "--words", "I approve app"), "deny")


class WhoSpoke(OwnerCase):
    def test_a_program_and_a_pasted_text_say_nothing(self):
        self.show("understanding/app")
        self.say("<task-notification>موافق</task-notification>")
        self.say("موافق", source="loop_wakeup")
        self.say('<pasted_content id="1">موافق</pasted_content id="1">')
        self.assertEqual(self.state(), owner.OFF)

    def test_a_card_counts_as_a_reply(self):
        self.show("understanding/app", end=False)
        ask = {"questions": [{"question": "Approve?"}]}
        self.hook("pre", tool_name="AskUserQuestion", tool_input=ask)
        self.hook("post", tool_name="AskUserQuestion", tool_input=ask, tool_response={"answers": {"Approve?": "موافق"}})
        self.assertEqual(self.state(), owner.YES)
        self.tool("build", "approve", "--shown", env=self.env)
        self.assertEqual(self.records()[-1]["said"]["by"], "card")

    def test_a_subagent_does_not_show_anything(self):
        self.show("understanding/app", end=False)
        self.hook("stop", name="SubagentStop", stop_hook_active=True)
        self.assertEqual(owner.read(self.project), [])


class TheLog(OwnerCase):
    def test_outside_the_project_and_private(self):
        self.say("موافق")
        path = owner.log_path(self.project)
        self.assertFalse(path.startswith(self.root))
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.tool("owner", "clear", env=self.env)
        self.assertFalse(os.path.exists(path))

    def test_it_stays_small(self):
        for n in range(owner.ROWS + 5):
            owner.add_reply(self.project, SESSION, "reply %d" % n)
        rows = owner.read(self.project)
        self.assertLessEqual(len(rows), owner.ROWS)
        self.assertEqual(rows[-1]["text"], "reply %d" % (owner.ROWS + 4))

    def test_claude_cannot_write_it(self):
        path = owner.log_path(self.project)
        for tool, given in (("Write", {"file_path": path, "content": "x"}), ("Edit", {"file_path": path}),
                            ("Bash", {"command": "echo x >> '%s'" % path}),
                            ("Bash", {"command": "python3 -c 'import owner; owner.add_reply(p, 1, 2)'"})):
            answer = self.hook("pre", tool_name=tool, tool_input=given)
            self.assertEqual(answer["hookSpecificOutput"]["permissionDecision"], "deny", given)

    def test_a_wrong_id_is_a_plain_message(self):
        out = self.tool("owner", "show", "--ids", "app/99-nothing", code=2, env=self.env)
        self.assertNotIn("Traceback", out)

    def test_issues_and_publishing_are_alone(self):
        self.assertIn("alone", self.tool("owner", "show", "--ids", "understanding/app,publish", code=2, env=self.env))

    def test_without_hooks_the_name_is_needed(self):
        self.tool("build", "approve", "--shown", code=2, env=self.env)
        self.assertIn("app", self.tool("build", "approve", "--id", "understanding/app", "--words", "موافق", code=2, env=self.env))
        self.tool("build", "approve", "--id", "understanding/app", "--words", "I approve app", env=self.env)


class OldApprovals(OwnerCase):
    def test_a_new_look_of_uixmap_keeps_them(self):
        entry = {"sha256": "a", "groups": {"engine": "1", "tokens": "t", "shared": "s", "own": "o"}}
        now = {"engine": "2", "tokens": "t", "shared": "s", "own": "o"}
        self.assertIsNone(uixlib.changed_group(entry, "b", now))
        self.assertEqual(uixlib.changed_group(dict(entry, v=2), "b", now), "engine")
        self.assertEqual(uixlib.changed_group(entry, "b", dict(now, own="x")), "own")

    def test_the_bar_is_not_in_the_hash(self):
        self.boards()
        before = uixlib.read_json(self.path("dist/.manifest.json"))["boards"][PAGE]["hash"]
        with open(self.path("_engine/assets/shell/shell.css"), "a", encoding="utf-8") as fh:
            fh.write("\n.x{color:red}\n")
        self.tool("build", "build", code=1, env=self.env)       # C16 says that the engine copy was edited
        self.assertEqual(uixlib.read_json(self.path("dist/.manifest.json"))["boards"][PAGE]["hash"], before)


if __name__ == "__main__":
    unittest.main()
