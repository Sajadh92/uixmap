"""Tests of build.py alone. tokens.py, check.py and the engine assets are small stand-ins.

build.py and uixlib.py are copied into a folder of their own, the way scaffold.py pins them, so
rules.py and the real scripts beside them are not used.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p1_helpers as h
import uixlib

TOKENS = '''
import uixlib
SOURCES = ["tokens/%s.json" % n for n in ("primitives", "semantic", "type", "space", "motion")]
class TokenError(Exception): pass
def build(project, reader=None):
    colours = uixlib.read_json(project.path("tokens/primitives.json"))["color"]
    if "broken" in colours: raise TokenError("tokens/primitives.json: broken")
    names = {"color.%s.%s" % (r, s): v["$value"] for r, steps in colours.items() if r[0] != "$" for s, v in steps.items()}
    uixlib.write_text(project.path("tokens/tokens.css"), ":root{%s}\\n" % ";".join("--%s:%s" % (n.replace(".", "-"), v) for n, v in names.items()))
    inputs = {rel: uixlib.sha256_file(project.path(rel)) for rel in SOURCES}
    lock = {"v": 1, "engine": uixlib.ENGINE_VERSION, "inputs": inputs, "hash": uixlib.group_hash(inputs),
            "colors": {"light": {"action.bg": list(uixlib.rgba_from_hex(names["color.brand.600"]))}},
            "primitives": {}, "numbers": {"motion.duration.fast": 120}, "pairs": []}
    uixlib.write_json(project.path("tokens/tokens.lock.json"), lock)
    return lock
def export(project):
    uixlib.write_json(project.path("dist/tokens/tokens.json"), uixlib.read_json(project.path("tokens/tokens.lock.json"))["colors"])
    return ["dist/tokens/tokens.json"]
'''
# Findings of the stand-in check come from <project>/findings.json, outside the design folder.
CHECK = '''
import json, os, uixlib
def run(project, boards=None, only=None, strict=False, proposed=()):
    found = []
    path = project.path("dist/.manifest.json")
    for rel, row in (uixlib.read_json(path)["files"] if os.path.exists(path) else {}).items():
        full = project.path(rel)
        if not os.path.exists(full) or uixlib.sha256_file(full) != row["sha256"]:
            found.append(uixlib.Finding("C16", "error", rel, 0, "Generated file was edited by hand.", ""))
    path = os.path.join(project.root, "findings.json")
    if os.path.exists(path):
        found += [uixlib.Finding(*row) for row in uixlib.read_json(path)]
    return [f for f in found if (not only or f.check in only) and (boards is None or f.board in [""] + list(boards))]
'''
OTHER = "app/20-other"


class BuildCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uix build ")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.engine = os.path.join(self.tmp, "engine")
        os.makedirs(os.path.join(self.engine, "data"))
        for name in ("build", "uixlib", "understanding", "consent", "owner", "share", "spoken", "start", "texts"):
            shutil.copy(h.script(name), self.engine)
        h.stand_in_assets(self.engine)
        os.makedirs(os.path.join(self.tmp, "data"))       # understanding.py looks for the tags beside its folder
        shutil.copy(os.path.join(os.path.dirname(h.script("build")), "..", "data", "tags.json"), os.path.join(self.tmp, "data"))
        shutil.copy(os.path.join(os.path.dirname(h.script("build")), "..", "data", "viewports.json"), os.path.join(self.engine, "data"))
        for name, text in (("tokens", TOKENS), ("check", CHECK)):
            uixlib.write_text(os.path.join(self.engine, name + ".py"), text)
        self.root = os.path.join(self.tmp, "my project")
        self.project = h.make_min(self.root, files=self.more_files())

        def two_more(data):
            data["boards"] += [
                {"id": OTHER, "interface": "app", "kind": "screens", "title": "Other", "needs": ["app/10-sample"],
                 "status": "wip", "version": 1},
                {"id": "shared/00-index", "interface": "shared", "kind": "index", "title": "Index", "needs": [],
                 "status": "wip", "version": 1}]
        h.edit_json(self.path("boards.json"), two_more)

    def more_files(self):
        """A second board with a page part, a template and a component, and the index."""
        return {
            "boards/shared/00-index/board.json": {"v": 1, "id": "shared/00-index", "step": 0, "title": "Index",
                                                  "screens": []},
            "boards/app/20-other/board.json": {
                "v": 1, "id": OTHER, "title": "Other", "components": ["chip"], "rules": [], "summary": [],
                "screens": [{"id": "one", "label": "One", "page": "app/one", "states": [{"id": "default"}]},
                            {"id": "two", "label": "Two", "page": "app/two", "states": [{"id": "default"}]}],
                "motion": [{"what": "x", "trigger": "y", "duration": "{motion.duration.fast}", "easing": "", "reduced": "z"}]},
            "pages/app/one/page.json": {"v": 1, "id": "app/one", "level": "parts", "template": "sheet",
                                        "props": {"title": "@one.title"}, "parts": {"top": "parts/top.html"}},
            "pages/app/one/parts/top.html": "<p>top</p>\n",
            "pages/app/two/page.json": {"v": 1, "id": "app/two", "level": "config", "template": "sheet",
                                        "props": {}, "parts": {}},
            "templates/sheet/template.js": "UIX.template('sheet', function () { return ''; });\n",
            "templates/sheet/template.css": ".t-sheet{margin:0}\n",
            "components/chip/component.js": "UIX.component('chip', function () { return ''; });\n",
            "components/chip/component.css": ".c-chip{margin:0}\n",
            "components/chip/meta.json": {"v": 1, "name": "chip", "states": ["default"], "variants": [], "strings": [],
                                          "rules": []},
            "data/strings.en.json": {"list.title": "Orders", "one.title": "One"}}

    def path(self, *parts):
        return self.project.path(*parts)

    def put(self, rel, text):
        uixlib.write_text(self.path(rel), text)

    def read(self, rel):
        with open(self.path(rel), "rb") as fh:
            return fh.read()

    def build(self, *args, code=0, env=None):
        got, out, err = h.run(os.path.join(self.engine, "build.py"), "build", "--json", *args, cwd=self.root, env=env)
        self.assertEqual(got, code, out + err)
        data = json.loads(out)
        return data["message"] if code in (2, 3) else data

    def text(self, *args, code=0):
        got, out, err = h.run(os.path.join(self.engine, "build.py"), *args, cwd=self.root)
        self.assertEqual(got, code, out + err)
        return out + err

    def page(self, stem="app--10-sample"):
        return h.read_data(self.path("dist", stem + ".html"))

    def pages(self):
        return {n: self.read("dist/" + n) for n in sorted(os.listdir(self.path("dist"))) if n.endswith(".html")}

    def findings(self, *rows):
        uixlib.write_json(os.path.join(self.root, "findings.json"), [list(row) for row in rows])

    def real_project(self):
        """No demo, with an approved understanding."""
        h.edit_json(self.path("board.config.json"), lambda c: c.update(demo=False))
        h.understanding(self.project)
        self.text("approve", "--id", "understanding/app", "--words", "Yes, the app is right")

    def set_status(self, name, word):
        def change(data):
            next(b for b in data["boards"] if b["id"] == name)["status"] = word
        h.edit_json(self.path("boards.json"), change)


class PageTest(BuildCase):
    def test_first_build_writes_every_board(self):
        result = self.build()
        self.assertEqual(sorted(result["built"]), ["app/10-sample", OTHER, "shared/00-index"])
        self.assertEqual(sorted(self.pages()), ["app--10-sample.html", "app--20-other.html", "index.html"])
        for raw in self.pages().values():
            lines = raw.decode("utf-8").split("\n")
            self.assertEqual(lines[0], "<!doctype html>")
            self.assertTrue(lines[1].startswith("<!-- GENERATED by uixmap build.py"))
            self.assertNotIn(self.tmp.encode("utf-8"), raw)
        said = {e.get("since") for e in uixlib.read_json(self.path("dist/.manifest.json"))["boards"].values()}
        self.assertEqual({b["at"] for b in self.page("index")["nav"]["boards"]}, said, "a page says when a board changed, not when it was built")
        manifest = uixlib.read_json(self.path("dist/.manifest.json"))
        self.assertEqual(manifest["files"]["dist/index.html"]["sha256"], uixlib.sha256_file(self.path("dist/index.html")))
        self.assertIn("dist/tokens/tokens.json", manifest["files"])
        self.assertFalse(os.path.exists(self.path("dist/.pending.json")))
        self.assertFalse(os.path.exists(self.path("dist/.build.lock")))

    def test_data_of_a_screens_board(self):
        self.build()
        data = self.page("app--20-other")
        self.assertEqual((data["board"]["step"], data["board"]["effective"], data["project"]["demo"]), (20, "wip", True))
        self.assertEqual(data["screens"][0]["roles"], ["admin"])
        self.assertEqual([a["id"] for a in data["axes"]], ["role", "data"])
        self.assertEqual([b["id"] for b in data["nav"]["boards"]], ["app/10-sample", OTHER])
        self.assertEqual(data["spec"]["motion"][0]["duration"], "motion.duration.fast · 120 ms")
        self.assertEqual([t["key"] for t in data["spec"]["texts"]], ["one.title"])
        self.assertEqual(data["build"], uixlib.read_json(self.path("dist/.manifest.json"))["boards"][OTHER]["hash"])
        frame = self.frame(data)
        self.assertEqual(frame["pages"]["app/one"]["parts"], {"top": "<p>top</p>\n"})
        self.assertIn(".c-chip{margin:0}\n.t-sheet{margin:0}", data["frameDoc"])

    def frame(self, data):
        found = re.search(r'<script type="application/json" id="uix-frame-data">(.*?)</script>', data["frameDoc"], re.S)
        return json.loads(found.group(1))

    def test_same_bytes_every_time(self):
        self.build()
        first = self.pages()
        self.assertEqual(self.build()["built"], [])
        self.assertEqual(self.pages(), first)
        self.assertEqual(len(self.build("--all")["built"]), 3)
        self.assertEqual(self.pages(), first)

    def test_text_is_never_filled_or_run(self):
        text = "__UIX_DATA__ </script><script>x</script> \u2028 <!-- &"
        h.edit_json(self.path("data/strings.en.json"), lambda s: s.update({"list.title": text}))
        h.edit_json(self.path("board.config.json"), lambda c: c["project"].update(name='A "B" <i>'))
        self.put("components/chip/component.js", "var a = '</script><!--';\n")
        self.build()
        data = self.page()
        self.assertEqual(self.frame(data)["strings"]["en"]["list.title"], text)
        raw = self.read("dist/app--10-sample.html").decode("utf-8")
        self.assertNotIn("\u2028", raw)
        self.assertEqual(raw.count("</script>"), 2)
        self.assertIn("A &quot;B&quot; &lt;i&gt;</title>", raw)
        self.assertIn("var a = '\\x3c/script>\\x3c!--';", self.page("app--20-other")["frameDoc"])

    def test_unknown_and_missing_placeholders_stop_the_build(self):
        board = os.path.join(self.engine, "assets", "shell", "board.html")
        with open(board, encoding="utf-8") as fh:
            text = fh.read()
        for changed in (text + "__UIX_NEW__", text.replace("__UIX_TITLE__", "")):
            uixlib.write_text(board, changed)
            self.assertIn("placeholder", self.build(code=2))

    def test_missing_files_give_an_error_and_a_page(self):
        os.unlink(self.path("pages/app/one/parts/top.html"))
        os.unlink(self.path("components/chip/component.js"))
        for _ in range(2):      # the second time nothing is read again, and the errors stay
            result = self.build(code=1)
            self.assertEqual([f["check"] for f in result["findings"]], ["B02", "B02"])
            self.assertEqual(len(self.page("app--20-other")["errors"]), 2)
            self.assertEqual(self.page()["errors"], [])

    def test_bad_source_names_file_and_line(self):
        self.put("boards.json", '{\n"v":1,\n"boards" 3}')
        self.assertIn("boards.json:3", self.build(code=2))
        self.put("boards.json", '{"v":1,"boards":[{"id":"../x","kind":"index"}]}')
        self.assertIn('"../x" is not a board id', self.build(code=2))

    def test_broken_tokens_stop_the_build(self):
        h.edit_json(self.path("tokens/primitives.json"), lambda t: t["color"].update(broken={}))
        self.assertIn("tokens/primitives.json: broken", self.build(code=2))

    def test_size_budget(self):
        big = "<p>%s</p>" % ("x" * 1024 * 1024)
        self.put("pages/app/one/parts/top.html", big * 3)
        result = self.build()
        self.assertEqual([(f["check"], f["level"]) for f in result["findings"]], [("B01", "warning")])
        self.put("pages/app/one/parts/top.html", big * 6)
        result = self.build(code=1)
        self.assertIn("limit is 5 MiB", result["findings"][0]["message"])
        self.assertIn("limit is 5 MiB", self.page("app--20-other")["errors"][0])
        self.assertEqual(len(self.build(code=1)["findings"]), 1)


class ChangeTest(BuildCase):
    def setUp(self):
        super().setUp()
        self.build()

    def report(self):
        return {row["id"]: row for row in uixlib.read_json(self.path("dist/changes.json"))["boards"]}

    def test_page_edit_builds_one_board_and_names_the_screen(self):
        before = self.pages()
        self.put("pages/app/one/parts/top.html", "<p>new</p>\n")
        self.assertEqual(self.build()["built"], [OTHER])
        row = self.report()[OTHER]
        self.assertEqual((row["action"], row["why"], row["frames"]), ("rebuilt", ["own"], [{"screen": "one", "states": "all"}]))
        self.assertEqual(self.report()["app/10-sample"]["action"], "unchanged")
        after = self.pages()
        self.assertEqual([n for n in after if after[n] != before[n]], ["app--20-other.html", "index.html"])

    def test_component_edit_builds_its_users(self):
        self.put("components/chip/component.css", ".c-chip{margin:var(--space-1)}\n")
        self.assertEqual(self.build()["built"], [OTHER])
        self.assertEqual((self.report()[OTHER]["why"], self.report()[OTHER]["frames"]), (["shared"], "all"))

    def test_a_part_that_another_part_draws_comes_along(self):
        self.put("components/dot/component.js", "UIX.component('dot', function () { return '<i class=\"c-dot\"></i>'; });\n")
        self.put("components/dot/component.css", ".c-dot{margin:0}\n")
        self.put("components/dot/meta.json", '{"v": 1, "name": "dot", "states": ["default"], "variants": []}')
        self.put("components/chip/component.js", "UIX.component('chip', function (props, ctx) { return ctx.c('dot', {}); });\n")
        self.build("--all")
        self.assertIn("UIX.component('dot'", self.read("dist/app--20-other.html").decode("utf-8").replace("\\u0027", "'"))

    def test_new_optional_file_is_seen(self):
        self.put("brand/icons/sprite.svg", "<svg></svg>")
        self.assertEqual(len(self.build()["built"]), 3)

    def test_token_edit_builds_all_and_lists_the_change(self):
        h.edit_json(self.path("tokens/primitives.json"), lambda t: t["color"]["brand"].update({"600": {"$value": "#010203"}}))
        self.assertEqual(len(self.build()["built"]), 3)
        report = uixlib.read_json(self.path("dist/changes.json"))
        self.assertEqual([(t["name"], t["theme"], t["to"]) for t in report["tokens"]], [("action.bg", "light", "#010203")])
        self.assertIn("action.bg (light)", self.read("dist/changes.md").decode("utf-8"))

    def test_engine_edit_builds_all(self):
        uixlib.write_text(os.path.join(self.engine, "assets", "shell", "host.js"), "/* new */\n")
        self.assertEqual(len(self.build()["built"]), 3)
        self.assertEqual(self.report()[OTHER]["why"], ["engine"])

    def test_only_the_asked_board(self):
        self.put("shell/base.css", "body{margin:0}\n")
        self.assertEqual(self.build("--board", OTHER)["built"], [OTHER])
        cards = self.page("index")["nav"]["boards"]
        self.assertEqual({c["id"]: c["dirty"] for c in cards}, {"app/10-sample": True, OTHER: False})
        self.assertEqual(self.build("--dirty")["built"], ["app/10-sample"])
        self.assertIn("no board", self.build("--board", "app/99-x", code=2))

    def test_removed_board(self):
        h.edit_json(self.path("boards.json"), lambda d: d["boards"].remove(d["boards"][1]))
        self.build()
        self.assertFalse(os.path.exists(self.path("dist/app--20-other.html")))
        self.assertEqual(self.report()[OTHER]["action"], "removed")
        self.assertEqual(self.build()["findings"], [])

    def test_hand_edit(self):
        with open(self.path("dist/index.html"), "ab") as fh:
            fh.write(b" ")
        self.put("dist/questions.html", "mine")
        edited = self.read("dist/index.html")
        self.assertIn("C16 error dist/index.html", self.text(code=1))
        self.assertEqual(self.read("dist/index.html"), edited)
        self.assertIn("discarded  dist/index.html", self.text("--discard-edits"))
        self.assertEqual(self.build()["findings"], [])
        self.assertEqual(self.read("dist/questions.html"), b"mine")

    def test_hand_edit_of_the_token_file(self):
        before = self.read("tokens/tokens.css")
        self.put("tokens/tokens.css", ":root{}\n")
        self.build(code=1)
        self.assertEqual(self.read("tokens/tokens.css"), b":root{}\n")
        self.build("--discard-edits")
        self.assertEqual(self.read("tokens/tokens.css"), before)

    def test_tokens_built_on_their_own_are_not_a_hand_edit(self):
        h.edit_json(self.path("tokens/primitives.json"), lambda t: t["color"]["brand"].update({"600": {"$value": "#010203"}}))
        code = "import tokens, uixlib; tokens.build(uixlib.find_project())"
        subprocess.run([sys.executable, "-c", code], cwd=self.root, check=True, env=dict(os.environ, PYTHONPATH=self.engine))
        self.assertEqual(len(self.build()["built"]), 3)

    def test_failed_write_keeps_the_manifest_and_the_next_build_recovers(self):
        self.put("shell/base.css", "body{margin:0}\n")
        before = self.read("dist/.manifest.json")
        code = ("import build, uixlib\nreal, count = uixlib.write_text, []\n"
                "def write(path, text):\n"
                "    if path.endswith('.html'):\n"
                "        count.append(1)\n"
                "        if len(count) == 2: raise OSError('disk full')\n"
                "    real(path, text)\n"
                "uixlib.write_text = write\nbuild.run_build(uixlib.find_project())\n")
        done = subprocess.run([sys.executable, "-c", code], cwd=self.root, stderr=subprocess.PIPE,
                              env=dict(os.environ, PYTHONPATH=self.engine))
        self.assertIn(b"disk full", done.stderr)
        self.assertEqual(self.read("dist/.manifest.json"), before)
        self.assertFalse(os.path.exists(self.path("dist/.build.lock")))
        self.assertEqual(len(self.build()["built"]), 3)


class LockTest(BuildCase):
    def test_lock(self):
        for age, code in ((5, 3), (121, 0)):
            uixlib.write_text(self.path("dist/.build.lock"), "4242 %d" % (time.time() - age))
            got = self.build(code=code)
            if code:
                self.assertIn("another build is running (pid 4242)", got)
                self.assertEqual(os.listdir(self.path("dist")), [".build.lock"])


class ErrorTest(BuildCase):
    def test_banner_marker_and_blocking(self):
        self.put(".dirty/app--10-sample", "s1 now\n")
        self.put(".dirty/app--20-other", "s1 now\n")
        self.findings(("C08", "error", "boards/app/10-sample/board.json", 0, "No state.", "app/10-sample"),
                      ("C05", "warning", "data/strings.en.json", 0, "Unused.", ""))
        result = self.build(code=1)
        self.assertEqual(self.page()["errors"], ["C08 error boards/app/10-sample/board.json No state."])
        self.assertEqual(self.page("app--20-other")["errors"], [])
        self.assertEqual(os.listdir(self.path(".dirty")), ["app--10-sample"])
        self.assertFalse(result["blocking"])
        self.set_status("app/10-sample", "proposed")
        result = self.build(code=1)
        self.assertTrue(result["blocking"] and result["boards"]["app/10-sample"]["blocking"])
        self.assertEqual(self.build("--board", OTHER)["findings"][0]["level"], "warning")
        self.findings()
        self.build()
        self.assertEqual(self.page()["errors"], [])
        self.assertEqual(os.listdir(self.path(".dirty")), [])

    def test_shared_error_is_on_every_board(self):
        self.build()
        self.findings(("C04", "error", "shell/base.css", 1, "Wrong name.", ""))
        result = self.build(code=1)
        self.assertEqual(result["built"], [])
        self.assertEqual([len(self.page(p)["errors"]) for p in ("index", "app--10-sample", "app--20-other")], [1, 1, 1])


class ApprovalTest(BuildCase):
    def test_gate(self):
        h.edit_json(self.path("board.config.json"), lambda c: c.update(demo=False))
        out = self.text(code=4)
        self.assertIn('refused    app/10-sample     (understanding of "app" is not approved)', out)
        self.assertEqual(list(self.pages()), ["index.html"])        # it shows the start of the project, so it never waits
        self.real_project()
        self.build()
        self.assertEqual(len([name for name in self.pages() if not name.startswith("start--")]), 3)
        self.put("understanding/app.md", "# App 2\n")
        self.assertEqual(len(self.build(code=4)["refused"]), 2)

    def test_approve_refusals(self):
        self.assertIn("A demo project has nothing to approve", self.text("approve", "--id", "app/10-sample", "--words", "app/10-sample yes", code=2))
        self.real_project()
        before = self.read("approvals.json")
        self.assertIn('The sentence must name "app/10-sample" or its display name',
                      self.text("approve", "--id", "app/10-sample", "--words", "Yes, go on", code=2))
        self.text("approve", "--id", "app/77-x", "--words", "app/77-x yes", code=2)
        self.findings(("C08", "error", "x", 0, "No state.", "app/10-sample"))
        self.assertIn("cannot be approved", self.text("approve", "--id", "app/10-sample", "--words", "10-sample yes", code=1))
        self.assertEqual(self.read("approvals.json"), before)

    def approve_all(self):
        self.real_project()
        self.build()
        for name in ("app/10-sample", OTHER):
            self.text("approve", "--id", name, "--words", "I approve %s" % name)
            self.set_status(name, "approved")

    def effective(self):
        status = json.loads(self.text("status", "--json"))
        return {b["id"]: (b["effective"], b["stale"]) for b in status["boards"]}

    def test_an_approval_sets_the_status_and_names_open_bases(self):
        self.real_project()
        self.build()
        said = self.text("approve", "--id", OTHER, "--words", "I approve %s" % OTHER)
        with open(self.project.path("boards.json"), encoding="utf-8") as handle:
            boards = {b["id"]: b for b in json.load(handle)["boards"]}
        self.assertEqual(boards[OTHER]["status"], "approved")
        self.assertEqual(self.effective()[OTHER][0], "approved")
        self.set_status(OTHER, "retired")
        got, out, err = h.run(os.path.join(self.engine, "build.py"), "approve", "--id", OTHER, "--words", "I approve %s" % OTHER, cwd=self.root)
        self.assertNotEqual(got, 0)
        self.assertIn("retired", out + err)
        self.assertEqual("not approved yet: app/10-sample" in said, "app/10-sample" in boards[OTHER].get("needs", []))

    def test_records_about_a_board_do_not_void_its_approval(self):
        self.approve_all()

        def note(data):
            data["seen"] = {"tool": "x", "date": "2026-01-01", "build": self.page()["build"], "issues": 0}
            data["log"] = [{"version": 1, "date": "2026-01-01", "text": "Approved."}]
        h.edit_json(self.path("boards/app/10-sample/board.json"), note)
        h.edit_json(self.path("data/strings.en.json"), lambda s: s.update({"new.key": "New"}))
        h.edit_json(self.path("boards.json"), lambda d: d["boards"].append(
            {"id": "app/30-new", "interface": "app", "kind": "screens", "title": "New", "needs": [], "status": "todo", "version": 1}))
        result = self.build()
        for name in ("app/10-sample", OTHER):
            self.assertEqual(result["boards"][name]["effective"], "approved")
        self.assertEqual(self.page()["board"]["seen"]["build"], self.page()["build"])
        self.assertEqual(self.effective()["app/10-sample"], ("approved", None))

    def test_stale_reasons(self):
        self.approve_all()
        h.edit_json(self.path("boards/app/10-sample/board.json"), lambda b: b.update(summary=["New."]))
        want = {"app/10-sample": ("stale", {"reason": "own"}), OTHER: ("stale", {"reason": "base", "from": "app/10-sample"})}
        self.assertEqual({k: v for k, v in self.effective().items() if k in want}, want)
        self.build()
        self.assertEqual({k: v for k, v in self.effective().items() if k in want}, want)
        report = uixlib.read_json(self.path("dist/changes.json"))
        self.assertEqual({r["id"]: r["reason"] for r in report["stale"]}, {"app/10-sample": "own", OTHER: "base"})
        self.put("shell/base.css", "body{margin:0}\n")
        self.build()
        self.assertEqual(self.effective()[OTHER], ("stale", {"reason": "shared"}))
        self.assertIn("a shared file changed after approval", self.text())

    def test_a_used_string_voids_the_approval(self):
        self.approve_all()
        h.edit_json(self.path("data/strings.en.json"), lambda s: s.update({"one.title": "Changed"}))
        self.build()
        self.assertEqual(self.effective()[OTHER], ("stale", {"reason": "shared"}))
        self.assertEqual(self.effective()["app/10-sample"], ("approved", None))

    def test_approved_without_an_approval(self):
        self.real_project()
        self.set_status("app/10-sample", "approved")
        result = self.build(code=1)
        self.assertEqual([f["check"] for f in result["findings"]], ["C17"])
        self.assertTrue(result["boards"]["app/10-sample"]["blocking"])
        self.assertEqual(self.page()["board"]["effective"], "proposed")


class RulesTest(BuildCase):
    def with_rules(self, text):
        uixlib.write_text(os.path.join(self.engine, "rules.py"), text)

    def test_absent(self):
        self.assertEqual(self.build()["findings"], [])
        self.assertIsNone(self.page()["spec"]["rules"])

    def test_spec_is_passed_on(self):
        self.with_rules("import json\ndef main(argv):\n    print(json.dumps({'board': argv[2], 'owner_rules': [], 'x': 'ا'}))\n    return 0\n")
        self.build()
        self.assertEqual(self.page()["spec"]["rules"], {"board": "app/10-sample", "owner_rules": [], "x": "ا"})

    def test_failed_call_is_an_error(self):
        self.with_rules("import sys\nsys.stderr.write('{\"error\":{\"message\":\"No profile.\"}}')\nsys.exit(2)\n")
        result = self.build(code=1)
        self.assertEqual({(f["check"], f["level"]) for f in result["findings"]}, {("R:spec", "error")})
        self.assertIn("No profile.", result["findings"][0]["message"])
        self.assertIsNone(self.page()["spec"]["rules"])

    def test_changed_rule_asks_for_review(self):
        self.real_project()
        self.build()
        self.text("approve", "--id", "app/10-sample", "--words", "app/10-sample yes")
        self.set_status("app/10-sample", "approved")
        self.with_rules("import json\ndef main(argv):\n    print(json.dumps({'errors': [], 'stale': [{'id': 'DT8', 'boards': ['app/10-sample']}]}"
                        " if argv[0] == 'check' else {}))\n    return 0\n")
        self.assertEqual(self.build()["boards"]["app/10-sample"]["stale"], {"reason": "rule"})


if __name__ == "__main__":
    unittest.main()
