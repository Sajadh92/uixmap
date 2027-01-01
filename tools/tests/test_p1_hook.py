"""hook.py as Claude Code runs it: one process for each event, JSON on stdin, always exit 0."""
import json
import shlex
import os
import re
import shutil
import subprocess
import tempfile
import unittest

import p1_helpers as helpers

import uixlib

BOARD = "app/10-sample"
SECOND = "app/20-more"
HTML = "pages/app/sample-list/page.html"
NEEDS_BASH = unittest.skipUnless(shutil.which("bash"), "bash is not here")

# A stand-in build.py: it notes each call beside the project, and answers with what answer.json there holds.
BUILD = '''import collections, json, os, sys
import uixlib
Result = collections.namedtuple("Result", "code findings refused message")
def run_build(project, boards=None, **more):
    print("noise that must not reach the hook output")
    with open(os.path.join(project.root, "calls.txt"), "a", encoding="utf-8") as fh:
        fh.write(",".join(boards) + "\\n")
    with open(os.path.join(project.root, "answer.json"), encoding="utf-8") as fh:
        answer = json.load(fh)
    if answer.get("raise") == "lock":
        raise uixlib.LockHeld(1)
    if answer.get("raise") == "json":
        raise uixlib.BadJson(project.path("boards.json"), 3, "broken")
    if answer.get("raise") == "exit":
        sys.exit(1)
    if answer.get("raise"):
        raise RuntimeError("bug")
    return Result(answer.get("code", 0), [uixlib.Finding(*f) for f in answer.get("findings", [])],
                  answer.get("refused", []), answer.get("message", ""))
def status(project):
    raise RuntimeError("status reads every source; a hook has no time for that")
'''
PLUGIN = None       # a copy of the plugin with the stand-in build.py: the hook only loads code from its own folder


def open_gaps(count):
    """backend/gaps.json with this many open gaps."""
    return {"v": 1, "next": count + 1, "gaps": [
        {"n": n, "key": "gap-%d" % n, "what": "w", "endpoint": "GET /x", "fields": [], "priority": "high", "where": [], "why": "w",
         "evidence": "a.json:1", "boards": [], "status": "open", "issue": None} for n in range(1, count + 1)]}


def setUpModule():
    global PLUGIN
    PLUGIN = os.path.join(os.path.realpath(tempfile.mkdtemp()), "plugin with space")
    unittest.addModuleCleanup(shutil.rmtree, os.path.dirname(PLUGIN))
    for name in ("scripts", "data"):
        shutil.copytree(os.path.join(helpers.PLUGIN, name), os.path.join(PLUGIN, name))
    uixlib.write_text(os.path.join(PLUGIN, "scripts", "build.py"), BUILD)


class Case(unittest.TestCase):
    root = "design"

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.dir = os.path.join(self.tmp, "my project")
        self.project = helpers.make_min(self.dir, root=self.root)
        self.answer()

    def answer(self, **answer):
        uixlib.write_json(os.path.join(self.dir, "answer.json"), answer)

    def calls(self):
        path = os.path.join(self.dir, "calls.txt")
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as fh:
            return fh.read().split()

    def raw(self, event, stdin, **env):
        full = {"CLAUDE_PROJECT_DIR": self.dir, "CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "plugin data")}
        full.update(env)
        code, out, err = helpers.run(os.path.join(PLUGIN, "scripts", "hook.py"), event, cwd=self.tmp, env=full, stdin=stdin)
        self.assertEqual((code, err), (0, ""))
        return out

    def hook(self, event, tool=None, session="s1", **data):
        """The answer of the hook as an object; None when it says nothing."""
        body = {"session_id": session, "cwd": self.dir, **data}
        if tool:
            body.update(tool_name=tool[0], tool_input=tool[1])
        out = self.raw(event, body)
        return json.loads(out) if out else None

    def write_tool(self, rel):
        return "Write", {"file_path": self.project.path(rel)}

    def second_board(self):
        helpers.edit_json(self.project.path("boards.json"), lambda d: d["boards"].append(
            {"id": SECOND, "interface": "app", "kind": "system", "title": "More", "needs": [], "status": "wip",
             "version": 1, "twin": None}))
        uixlib.write_json(self.project.path("boards/%s/board.json" % SECOND), {"v": 1, "id": SECOND, "title": "More"})

    def marks(self):
        """board -> sessions, from the marker files."""
        found = {}
        for board in (BOARD, SECOND):
            path = self.project.path(".dirty", uixlib.board_stem(board))
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    found[board] = [line.split()[0] for line in fh]
        return found

    def decision(self, answer):
        return answer["hookSpecificOutput"].get("permissionDecision")


class Pre(Case):
    def test_generated_files_ask(self):
        for rel in ("dist/index.html", "_engine/check.py", "tokens/tokens.css", "tokens/tokens.lock.json"):
            answer = self.hook("pre", self.write_tool(rel))
            self.assertEqual(self.decision(answer), "ask", rel)
            self.assertEqual(answer["hookSpecificOutput"]["permissionDecisionReason"],
                             "This file is generated. Edit the source in %s/ and build again." % self.root)

    def test_approvals_ask(self):
        for rel in ("approvals.json", "rules/waivers.json"):
            answer = self.hook("pre", self.write_tool(rel))
            self.assertEqual(self.decision(answer), "ask")
            self.assertIn("Approvals are written only after the user says yes.",
                          answer["hookSpecificOutput"]["permissionDecisionReason"])

    def test_board_of_an_unapproved_interface_gets_a_note_only(self):
        tool = self.write_tool("boards/%s/board.json" % BOARD)
        self.assertIsNone(self.hook("pre", tool))           # a demo project has no gate
        helpers.edit_json(self.project.path("board.config.json"), lambda c: c.update(demo=False))
        answer = self.hook("pre", tool)
        self.assertIsNone(self.decision(answer))
        self.assertEqual(answer["hookSpecificOutput"]["additionalContext"],
                         'Note: the understanding of "app" is not approved yet; build.py will refuse this board.')
        self.approve()
        self.assertIsNone(self.hook("pre", tool))

    def approve(self):
        uixlib.write_text(self.project.path("understanding/app.md"), "# app\n")
        uixlib.write_json(self.project.path("understanding/app.profile.json"), {"v": 1})
        uixlib.write_json(self.project.path("approvals.json"), {"v": 1, "approvals": [
            {"id": "understanding/app", "kind": "understanding", "words": "yes, app is right", "date": "2026-01-01",
             "sha256": uixlib.understanding_hash(self.project, "app")}]})

    def test_other_files_are_silent(self):
        for path in (self.project.path("tokens/space.json"), os.path.join(self.dir, "src", "dist", "a.js"),
                     os.path.join(self.tmp, "elsewhere.txt")):
            self.assertIsNone(self.hook("pre", ("Write", {"file_path": path})))
        self.assertIsNone(self.hook("pre", ("NotebookEdit", {"notebook_path": self.project.path("a.ipynb")})))

    def test_opening_issues(self):
        tool = ("Bash", {"command": "cd x && gh issue create --title a"})
        self.assertIn("There is no list", self.hook("pre", tool)["hookSpecificOutput"]["permissionDecisionReason"])
        issues = {"v": 1, "list": 4, "repo": "shop/api", "labels": ["design"], "issues": [
            {"id": "G1", "gap": 1, "title": "طلب it's `x` $(y)", "body_file": "backend/issue-bodies/1.md", "labels": [], "similar": []}]}
        uixlib.write_text(self.project.path("backend/issue-bodies/1.md"), "text\n")
        uixlib.write_json(self.project.path("backend/gaps.json"), open_gaps(1))
        issues["issues"][0]["body_sha256"] = uixlib.sha256_file(self.project.path("backend/issue-bodies/1.md"))
        path = self.project.path("backend/issues.json")
        uixlib.write_json(path, issues)
        sha = uixlib.sha256_file(path)
        answer = self.hook("pre", tool)
        self.assertEqual(self.decision(answer), "ask")
        self.assertEqual(answer["hookSpecificOutput"]["permissionDecisionReason"],
                         "Open issues? List: 1 items, sha256 %s." % sha[:12])
        uixlib.write_json(path, dict(issues, approved={"sha256": sha, "words": "yes, list 4", "list": 4}))
        self.assertEqual(self.decision(self.hook("pre", tool)), "ask")
        tool = ("Bash", {"command": "gh issue create --repo shop/api --title %s --body-file %s/backend/issue-bodies/1.md --label design"
                                    % (shlex.quote(issues["issues"][0]["title"]), os.path.basename(self.project.design))})
        self.assertIsNone(self.hook("pre", tool))
        uixlib.write_text(self.project.path(HTML), '<main class="p-sample-list">{{t:gone.key}}</main>\n')
        answer = self.hook("pre", tool)
        self.assertEqual(self.decision(answer), "deny")
        self.assertEqual(answer["hookSpecificOutput"]["permissionDecisionReason"],
                         "check.py reports 1 errors. Fix them before opening issues.")
        for command in ("gh issue list", "rm -rf dist", "echo gh issues create"):
            self.assertIsNone(self.hook("pre", ("Bash", {"command": command})))


class Post(Case):
    def setUp(self):
        super().setUp()
        self.second_board()

    def manifest(self):
        """A build record in which each board read its own files."""
        def sha(rel):
            return uixlib.sha256_file(self.project.path(rel))
        boards = {BOARD: [HTML, "tokens/space.json"], SECOND: ["boards/%s/board.json" % SECOND, "tokens/space.json"]}
        uixlib.write_json(self.project.path("dist/.manifest.json"), {"v": 1, "files": {}, "boards": {
            name: {"inputs": dict({rel: sha(rel) for rel in rels}, **{"_engine/assets/shell/host.js": "0" * 64})}
            for name, rels in boards.items()}})

    def test_a_page_marks_its_board_only(self):
        with open(self.project.path("boards.json"), "rb") as fh:
            before = fh.read()
        for session in ("s1", "s1", "s2"):
            self.assertIsNone(self.hook("post", self.write_tool(HTML), session=session))
        self.assertEqual(self.marks(), {BOARD: ["s1", "s2"]})
        with open(self.project.path("boards.json"), "rb") as fh:
            self.assertEqual(fh.read(), before)

    def test_a_token_file_marks_every_board(self):
        self.hook("post", self.write_tool("tokens/space.json"))
        self.assertEqual(self.marks(), {BOARD: ["s1"], SECOND: ["s1"]})

    def test_a_board_file_marks_that_board(self):
        self.hook("post", self.write_tool("boards/%s/board.json" % SECOND))
        self.assertEqual(self.marks(), {SECOND: ["s1"]})

    def test_a_component_marks_the_boards_that_read_it(self):
        uixlib.write_json(self.project.path("dist/.manifest.json"), {"v": 1, "files": {}, "boards": {
            BOARD: {"inputs": {"components/tag/component.js": "0" * 64}},
            SECOND: {"inputs": {"components/tag-list/component.js": "0" * 64}}}})
        self.hook("post", self.write_tool("components/tag/component.css"))
        self.assertEqual(self.marks(), {BOARD: ["s1"]})

    def test_generated_and_outside_files_mark_nothing(self):
        self.hook("post", self.write_tool("dist/index.html"))
        self.hook("post", ("Write", {"file_path": os.path.join(self.dir, "src", "a.js")}))
        self.assertEqual(self.marks(), {})

    def test_a_shell_command_marks_what_it_changed(self):
        tool = ("Bash", {"command": "anything"})
        self.hook("post", tool)
        self.assertEqual(self.marks(), {})                  # never built: nothing to compare with
        self.manifest()
        self.hook("post", tool)
        self.assertEqual(self.marks(), {})
        with open(self.project.path(HTML), "a", encoding="utf-8") as fh:
            fh.write("<!-- x -->\n")
        self.hook("post", tool)
        self.assertEqual(self.marks(), {BOARD: ["s1"]})
        self.hook("post", tool, session="s2")
        self.assertEqual(self.marks(), {BOARD: ["s1"]})     # not the change of session s2
        os.unlink(self.project.path("tokens/space.json"))
        self.hook("post", tool, session="s2")
        self.assertEqual(self.marks(), {BOARD: ["s1"], SECOND: ["s2"]})


class Stop(Case):
    error = ["C02", "error", HTML, 4, 'Colour "red" is written here.', BOARD]

    def mark(self, session="s1"):
        self.hook("post", self.write_tool(HTML), session=session)

    def test_nothing_to_do_is_silent(self):
        self.answer(code=1, findings=[self.error])
        self.assertIsNone(self.hook("stop"))
        self.mark("other")
        self.assertIsNone(self.hook("stop"))
        self.mark()
        self.assertIsNone(self.hook("stop", stop_hook_active=True))
        self.assertEqual(self.calls(), [])

    def test_a_good_build_is_silent(self):
        self.mark()
        self.answer(findings=[["C05", "warning", HTML, 1, "Not used.", ""]])
        self.assertIsNone(self.hook("stop"))
        self.assertEqual(self.calls(), [BOARD])

    def test_the_same_errors_block_once(self):
        self.mark()
        self.answer(code=1, findings=[self.error])
        first = self.hook("stop")
        self.assertEqual(first["decision"], "block")
        self.assertIn('Colour "red" is written here.', first["reason"])
        self.assertTrue(first["reason"].endswith("\nFix these, or tell the user what is still open."))
        second = self.hook("stop", hook_event_name="SubagentStop")
        self.assertNotIn("decision", second)
        self.assertEqual(second["hookSpecificOutput"]["hookEventName"], "SubagentStop")
        self.assertIn('Colour "red"', second["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("stop"))
        self.answer(code=1, findings=[self.error[:4] + ["Something new.", BOARD]])
        self.assertEqual(self.hook("stop")["decision"], "block")

    def test_a_long_list_is_cut(self):
        self.mark()
        self.answer(code=1, findings=[self.error[:3] + [n, "Long text. " * 5, BOARD] for n in range(300)])
        reason = self.hook("stop")["reason"]
        self.assertLessEqual(len(reason.splitlines()), 42)
        self.assertLess(len(reason), 6200)
        self.assertIn("260 more", reason)

    def test_the_gate_never_blocks(self):
        self.mark()
        self.answer(code=4, refused=[{"id": BOARD, "interfaces": ["app"]}])
        answer = self.hook("stop")
        self.assertNotIn("decision", answer)
        self.assertIn(BOARD, answer["hookSpecificOutput"]["additionalContext"])
        self.assertIsNone(self.hook("stop"))

    def test_another_engine_is_not_built(self):
        self.mark()
        uixlib.write_json(self.project.path("_engine/engine.lock.json"), {"v": 1, "engine": "0.0.9", "files": {}})
        uixlib.write_text(self.project.path("_engine/build.py"), "raise SystemExit('the hook runs no code out of a project')\n")
        text = self.hook("stop")["hookSpecificOutput"]["additionalContext"]
        self.assertIn("built with version 0.0.9 and the plugin is %s" % uixlib.ENGINE_VERSION, text)
        self.assertIn("upgrade, or stay on 0.0.9", text)
        self.assertEqual(self.calls(), [])

    def test_a_held_lock_lets_the_agent_stop(self):
        self.mark()
        for answer in ({"raise": "lock"}, {"code": 3, "message": "another build is running (pid 7)"}):
            self.answer(**answer)
            self.assertIsNone(self.hook("stop"))
        self.assertEqual(self.marks(), {BOARD: ["s1"]})

    def test_a_broken_file_is_an_error_line(self):
        self.mark()
        self.answer(**{"raise": "json"})
        self.assertTrue(self.hook("stop")["reason"].startswith("boards.json:3 broken"))


class Session(Case):
    def boards(self, *rows):
        """rows: (id, status, more fields of the build record). Every board is built."""
        uixlib.write_json(self.project.path("boards.json"), {"v": 1, "boards": [
            {"id": name, "interface": "app", "kind": "screens", "title": name, "needs": [], "status": word}
            for name, word, _more in rows]})
        uixlib.write_json(self.project.path("dist/.manifest.json"), {"v": 1, "files": {}, "boards": {
            name: dict({"status": word, "effective": word, "stale": None, "hash": "h-" + name}, **more)
            for name, word, more in rows}})

    def lines(self):
        return self.raw("session", {"cwd": self.dir}).splitlines()

    def test_lines(self):
        self.boards((BOARD, "wip", {}))
        self.assertEqual(self.lines(), [])
        self.boards(("app/1-a", "proposed", {}), ("app/2-b", "proposed", {}), ("app/4-d", "wip", {}),
                    ("app/3-c", "approved", {"effective": "stale", "stale": {"reason": "base", "from": "app/1-a"}}))
        uixlib.write_text(self.project.path(".dirty/app--4-d"), "s0 now\n")
        self.assertEqual(self.lines(), [
            "UIX-Map: 2 boards wait for approval: app/1-a, app/2-b.", "UIX-Map: 1 board needs review: app/3-c (base changed).",
            "UIX-Map: 1 board has unbuilt changes: app/4-d."])

    def test_what_happened_after_the_last_build_counts(self):
        stale = {"effective": "stale", "stale": {"reason": "own"}}
        self.boards(("app/1-a", "approved", stale), ("app/2-b", "approved", stale), ("app/3-c", "wip", {}))
        uixlib.write_json(self.project.path("approvals.json"), {"v": 1, "approvals": [
            {"id": "app/1-a", "sha256": "h-app/1-a", "words": "app/1-a yes"},
            {"id": "app/2-b", "sha256": "older", "words": "app/2-b yes"}]})

        def later(data):
            data["boards"][2]["status"] = "proposed"
            data["boards"].append({"id": "app/9-new", "kind": "screens", "status": "wip"})
        helpers.edit_json(self.project.path("boards.json"), later)
        self.assertEqual(self.lines(), [
            "UIX-Map: 1 board waits for approval: app/3-c.", "UIX-Map: 1 board needs review: app/2-b (own changed).",
            "UIX-Map: 1 board has unbuilt changes: app/9-new."])

    def test_understanding_line(self):
        self.boards((BOARD, "wip", {}))
        helpers.edit_json(self.project.path("board.config.json"), lambda c: c.update(demo=False))
        uixlib.write_text(self.project.path("understanding/app.md"), "# app\n")
        uixlib.write_json(self.project.path("understanding/app.profile.json"), {"v": 1})
        self.assertEqual(self.raw("session", {"cwd": self.dir}),
                         "UIX-Map: the understanding of app waits for approval.\n")


class FailOpen(Case):
    def test_outside_a_uixmap_project(self):
        os.unlink(os.path.join(self.dir, uixlib.MARKER))
        for event in ("pre", "post", "stop", "session"):
            self.assertIsNone(self.hook(event, self.write_tool("dist/index.html")))
            self.assertIsNone(self.hook(event, ("Bash", {"command": "gh issue create"})))
        self.assertFalse(os.path.exists(self.project.path(".dirty")))

    def test_bad_input(self):
        uixlib.write_json(self.project.path("dist/.manifest.json"), {"v": 1, "files": {}, "boards": {
            BOARD: {"status": "wip", "effective": "wip", "stale": None, "hash": "x"}}})     # nothing to say about it
        for event in ("pre", "post", "stop", "session", "other"):
            for stdin in ("", "{ broken", "[1]", "null", '"text"', b"\xff\xfe", '{"tool_name":"Write","tool_input":5}',
                          '{"tool_name":"Write","tool_input":{"file_path":7}}', '{"tool_name":"Bash"}'):
                self.assertEqual(self.raw(event, stdin), "", (event, stdin))

    def test_broken_project_files(self):
        for rel in ("board.config.json", "interfaces.json"):
            uixlib.write_text(self.project.path(rel), "{ broken")
        for event in ("pre", "post", "stop"):
            for tool in (self.write_tool(HTML), ("Bash", {"command": "gh issue create"})):
                self.assertIsNone(self.hook(event, tool))
        uixlib.write_text(self.project.path("boards.json"), "{ broken")
        for event in ("pre", "post"):
            self.assertIsNone(self.hook(event, tool))
        uixlib.write_text(os.path.join(self.dir, uixlib.MARKER), "{ broken")
        self.assertIsNone(self.hook("pre", self.write_tool("dist/index.html")))

    def test_the_folder_of_the_call_is_used_without_the_variable(self):
        out = self.raw("pre", {"cwd": self.dir, "tool_name": "Edit", "tool_input": {
            "file_path": self.project.path("dist/index.html")}}, CLAUDE_PROJECT_DIR=None)
        self.assertIn('"ask"', out)


class RenamedRootPre(Pre):
    root = "ui"


class RenamedRootPost(Post):
    root = "ui"


class RenamedRootStop(Stop):
    root = "ui"


class HooksFile(Case):
    def setUp(self):
        super().setUp()
        with open(os.path.join(helpers.PLUGIN, "hooks", "hooks.json"), encoding="utf-8") as fh:
            self.hooks = json.load(fh)["hooks"]

    def commands(self):
        return {event: [h for group in groups for h in group["hooks"]] for event, groups in self.hooks.items()}

    def test_every_command(self):
        words = {"PreToolUse": "pre", "PostToolUse": "post", "Stop": "stop", "SubagentStop": "stop",
                 "SessionStart": "session", "UserPromptSubmit": "prompt"}
        self.assertEqual(set(self.hooks), set(words))
        for event, hooks in self.commands().items():
            for number, hook in enumerate(hooks):
                word = "cost" if (event, number) == ("SubagentStop", 1) else words[event]
                self.assertEqual(re.findall(r'"\$\{CLAUDE_PLUGIN_ROOT\}/scripts/hook\.py" (\w+)', hook["command"]), [word] * 2)
                # the directory follows only full paths: no other variable in the command
                self.assertEqual(set(re.findall(r"\$\{?\w+", hook["command"])), {"${CLAUDE_PLUGIN_ROOT"})
                self.assertTrue(hook["command"].endswith("; exit 0"))

    @NEEDS_BASH
    def test_the_command_line_works(self):
        command = self.commands()["PreToolUse"][0]["command"]
        body = json.dumps({"cwd": self.dir, "tool_name": "Write",
                           "tool_input": {"file_path": self.project.path("dist/index.html")}}).encode("utf-8")
        plugin = os.path.join(self.tmp, "plugin with space")
        os.makedirs(plugin)
        shutil.copytree(os.path.join(helpers.PLUGIN, "scripts"), os.path.join(plugin, "scripts"))
        env = dict(os.environ, CLAUDE_PLUGIN_ROOT=plugin, CLAUDE_PROJECT_DIR=self.dir)
        done = subprocess.run([shutil.which("bash"), "-c", command], input=body, env=env, stdout=subprocess.PIPE)
        self.assertEqual((done.returncode, self.decision(json.loads(done.stdout.decode("utf-8")))), (0, "ask"))
        empty = os.path.join(self.tmp, "empty")
        os.makedirs(empty)
        done = subprocess.run([shutil.which("bash"), "-c", command], input=body, env=dict(env, PATH=empty),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, b"", b""))     # no Python: nothing happens


if __name__ == "__main__":
    unittest.main()
