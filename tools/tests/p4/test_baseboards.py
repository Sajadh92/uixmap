"""Tests of plugins/uixmap/scripts/baseboards.py and of its data files. Starters and new board kinds are stand-ins."""
import sys

sys.dont_write_bytecode = True

import contextlib
import io
import json
import os
import shutil
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

import baseboards
import uixlib

DATA = os.path.join(h.PLUGIN, "data")
BOARDS = ["index", "logo", "design-system", "header", "menu", "feedback", "components", "texts", "flows", "auth", "account"]
COMPONENTS = {"button", "icon-button", "field", "select", "checkbox", "switch", "search-field", "table", "card", "pagination",
              "tabs", "menu", "badge", "alert", "toast", "dialog", "sheet", "state-box", "app-header", "nav-menu"}
TEMPLATES = {"list-page", "form-page", "auth-page"}
BUTTON_JS = ("/* props: label, state (hover) */\nUIX.component('button', function (props, ctx) {\n"
             "  return '<button class=\"c-button\">' + ctx.t('c.button.go') + ctx.icon('arrow') + '</button>';\n});\n")
BUTTON_CSS = (".c-button{color:var(--text-main)}\n.c-button:hover{color:var(--link-text)}\n"
              ".c-button:focus-visible{outline:var(--border-thick) solid var(--focus-ring)}\n")
A11Y = {"role": "button", "name": "label", "keys": [{"key": "Enter", "does": "activate"}], "focus": "visible ring"}


def meta(name, **more):
    return dict({"v": 1, "name": name, "states": ["default"], "variants": [], "strings": [], "rules": []}, **more)


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-p4-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.p = h.make_min(self.tmp)

    def write(self, rel, content):
        (uixlib.write_text if isinstance(content, str) else uixlib.write_json)(self.p.path(rel), content)

    def run_it(self, *args):
        """(exit code, text of both outputs)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = baseboards.main(list(args) + ["--project", self.tmp])
        return code, out.getvalue()

    def data(self, *args):
        code, text = self.run_it(*args, "--json")
        return code, json.loads(text)

    def findings(self, *codes, board=None):
        _, data = self.data("check", *(["--board", board] if board else []))
        return [f for f in data["findings"] if f["check"] in codes]

    def add_board(self, board_id, kind="screens", status="wip", **own):
        entry = {"id": board_id, "interface": board_id.split("/")[0], "kind": kind, "title": "T", "needs": [], "status": status,
                 "version": 1}
        h.edit_json(self.p.path("boards.json"), lambda b: b["boards"].append(entry))
        self.write("boards/%s/board.json" % board_id, dict({"v": 1, "id": board_id, "profile": {}, "screens": []}, **own))

    def set_status(self, board_id, status):
        h.edit_json(self.p.path("boards.json"), lambda b: next(r for r in b["boards"] if r["id"] == board_id).update(status=status))

    def add_component(self, name="button", js=BUTTON_JS, css=BUTTON_CSS, listed=True, **more):
        self.write("components/%s/component.js" % name, js)
        self.write("components/%s/component.css" % name, css)
        self.write("components/%s/meta.json" % name, meta(name, **more))
        if listed:
            h.edit_json(self.p.path("boards/app/10-sample/board.json"), lambda b: b["components"].append(name))

    def use(self, html):
        self.write("pages/app/sample-list/page.html", '<main class="p-sample-list">%s</main>\n' % html)


class DataTest(unittest.TestCase):
    def setUp(self):
        self.base = uixlib.read_json(os.path.join(DATA, "base-boards.json"))

    def test_boards_and_templates(self):
        self.assertEqual([b["base"] for b in self.base["boards"]], BOARDS)
        self.assertEqual([t["base"] for t in self.base["templates"]], ["list-page", "form-page"])
        for board in self.base["boards"]:
            self.assertIn(board["scope"], ("shared", "interface"))
            self.assertLessEqual(set(board["needs"]), set(BOARDS))

    def test_lists_have_5_to_14_items_with_unique_ids(self):
        for row in self.base["boards"][1:] + self.base["templates"]:
            for key in ("cover", "questions", "never"):
                with self.subTest(base=row["base"], key=key):
                    self.assertTrue(5 <= len(row[key]) <= 14, len(row[key]))
            ids = [i["id"] for i in row["cover"]] + [q["id"] for q in row["questions"]]
            self.assertEqual(len(ids), len(set(ids)))
            for item in row["cover"]:
                self.assertTrue(item["id"].startswith(row["base"] + "."))
                self.assertIn(item["kind"], ("section", "state", "question", "file"))
            for question in row["questions"]:
                self.assertTrue(question["text"].endswith("?"))

    def test_a_contract_never_gives_a_value(self):
        for row in self.base["boards"] + self.base["templates"]:
            for text in [i["text"] for i in row["cover"]] + [q["text"] for q in row["questions"]] + row["never"]:
                self.assertNotRegex(text, r"\d|#[0-9a-f]{3}")

    def test_names_exist_elsewhere(self):
        tags = {f["key"]: {t["key"] for t in f["tags"]} for f in uixlib.read_json(os.path.join(DATA, "tags.json"))["facets"]}
        for row in self.base["boards"] + self.base["templates"]:
            with self.subTest(base=row["base"]):
                self.assertLessEqual(set(row["starters"]["components"]), COMPONENTS)
                self.assertLessEqual(set(row["starters"]["templates"]), TEMPLATES)
                for slug in row.get("recipes", []):
                    self.assertTrue(os.path.isfile(os.path.join(DATA, "recipes", slug + ".json")), slug)
                self.assertLessEqual(set(row.get("part", [])), tags["part"])
                for tag in row.get("when", []):
                    facet, name = tag.split(":")
                    self.assertIn(name, tags[facet])
                    # plan reads these facets from the understanding profile, and no others.
                    self.assertIn(facet, baseboards.SCREEN_FACETS + ("pull", "habit", "people", "net"))

    def test_named_starters_are_on_disk(self):
        for kind, wanted in (("components", COMPONENTS), ("templates", TEMPLATES)):
            with self.subTest(kind=kind):
                have = set(baseboards.starter_names(kind))
                if not have:
                    self.skipTest("the starters are not written yet")
                named = {n for r in self.base["boards"] + self.base["templates"] for n in r["starters"][kind]}
                self.assertLessEqual(named, have)

    def test_nothing_is_marked_as_checked(self):
        for name, key in (("fonts", "fonts"), ("icons", "sets")):
            for row in uixlib.read_json(os.path.join(DATA, name + ".json"))[key]:
                self.assertIsNone(row["checked"])
                self.assertTrue(row["license"])


class PlanTest(Case):
    def plan(self, job):
        self.write("understanding/app.profile.json", {"v": 1, "interface": "app", "facets": {}, "screens": [{"id": "a", "job": job}]})
        code, data = self.data("plan", "--interface", "app")
        self.assertEqual(code, 0)
        return {row["base"]: row for row in data["boards"]}

    def test_sign_in(self):
        self.assertEqual(self.plan(["find", "signin"])["auth"]["state"], "match")
        self.assertEqual(self.plan(["find"])["auth"]["state"], "no")
        self.assertEqual(self.plan("unknown")["auth"]["state"], "ask")

    def test_same_facet_or_other_facet_and(self):
        values = {"job": ["read"], "net": ["weak"], "people": "unknown"}
        for when, want in ((["job:read", "job:find"], "match"), (["job:read", "net:weak"], "match"),
                           (["job:read", "net:offline"], "no"), (["job:read", "people:roles"], "ask"),
                           (["job:find", "people:roles"], "no")):
            self.assertEqual(baseboards.judge(when, values)[0], want, when)

    def test_entries_and_nothing_written(self):
        before = uixlib.sha256_file(self.p.path("boards.json"))
        rows = self.plan(["find"])
        self.assertEqual(rows["header"]["entry"], {
            "id": "app/03-header", "interface": "app", "kind": "screens", "title": "Header",
            "needs": ["shared/02-design-system"], "status": "todo", "version": 1})
        self.assertEqual((rows["menu"]["state"], rows["logo"]["entry"]["id"]), ("ask", "shared/01-logo"))
        self.assertEqual(rows["auth"]["number_taken_by"], "app/10-sample")
        self.assertEqual(uixlib.sha256_file(self.p.path("boards.json")), before)

    def test_unknown_interface(self):
        self.assertEqual(self.run_it("plan", "--interface", "nope")[0], 2)

    def test_list(self):
        done = h.run("baseboards", "list", "--json")
        self.assertEqual(done[0], 0, done[2])
        data = json.loads(done[1])
        self.assertEqual((len(data["boards"]), len(data["templates"])), (11, 2))


class InitTest(Case):
    def test_cover_file(self):
        self.add_board("app/03-header")
        code, text = self.run_it("init", "--board", "app/03-header", "--base", "header")
        self.assertEqual(code, 0, text)
        cover = uixlib.read_json(self.p.path("boards/app/03-header/cover.json"))
        wanted = next(b for b in uixlib.read_json(os.path.join(DATA, "base-boards.json"))["boards"] if b["base"] == "header")
        self.assertEqual([i["id"] for i in cover["items"]], [i["id"] for i in wanted["cover"]])
        self.assertEqual({i["status"] for i in cover["items"]}, {"open"})
        self.assertEqual(uixlib.read_json(self.p.path("boards/app/03-header/board.json"))["profile"]["part"], wanted["part"])
        self.assertIn(wanted["questions"][0]["text"], text)
        before = uixlib.sha256_file(self.p.path("boards/app/03-header/cover.json"))
        self.assertEqual(self.run_it("init", "--board", "app/03-header", "--base", "header")[0], 3)
        self.assertEqual(uixlib.sha256_file(self.p.path("boards/app/03-header/cover.json")), before)

    def test_own_part_and_own_data_are_kept(self):
        self.add_board("app/08-flows", "flows", profile={"part": ["card"]})
        self.write("boards/app/08-flows/flows.json", {"v": 1, "flows": [{"id": "mine"}]})
        self.assertEqual(self.run_it("init", "--board", "app/08-flows", "--base", "flows")[0], 0)
        self.assertEqual(uixlib.read_json(self.p.path("boards/app/08-flows/board.json"))["profile"]["part"], ["card"])
        self.assertEqual(uixlib.read_json(self.p.path("boards/app/08-flows/flows.json"))["flows"], [{"id": "mine"}])

    def test_skeletons(self):
        self.add_board("shared/01-logo", "brand")
        self.add_board("app/08-flows", "flows")
        self.assertEqual(self.run_it("init", "--board", "shared/01-logo", "--base", "logo")[0], 0)
        self.assertEqual(self.run_it("init", "--board", "app/08-flows", "--base", "flows")[0], 0)
        brand = uixlib.read_json(self.p.path("boards/shared/01-logo/brand.json"))
        self.assertEqual(set(brand), {"v", "source", "story", "files", "sections", "sizes", "clear", "wrong", "ready", "missing"})
        self.assertEqual(uixlib.read_json(self.p.path("boards/app/08-flows/flows.json")), {"v": 1, "flows": [], "outside": []})

    def test_wrong_arguments_write_nothing(self):
        for board, base in (("app/03-header", "header"), ("app/10-sample", "nope"), ("app/10-sample", "index"),
                            ("app/10-sample", "flows"), ("../x", "header")):
            self.assertEqual(self.run_it("init", "--board", board, "--base", base)[0], 2, (board, base))
        self.assertFalse(os.path.exists(self.p.path("boards/app/10-sample/cover.json")))


class StarterTest(Case):
    def setUp(self):
        super().setUp()
        base = os.path.join(self.tmp, "starters")
        self.addCleanup(setattr, baseboards, "STARTERS", baseboards.STARTERS)
        baseboards.STARTERS = base
        one = os.path.join(base, "components", "button")
        uixlib.write_text(os.path.join(one, "component.js"), BUTTON_JS)
        uixlib.write_text(os.path.join(one, "component.css"), BUTTON_CSS)
        uixlib.write_json(os.path.join(one, "meta.json"), meta("button", strings=["c.button.go"], a11y=A11Y))
        two = os.path.join(base, "templates", "list-page")
        uixlib.write_text(os.path.join(two, "template.js"),
                          "UIX.template('list-page', function (page, ctx) { return ctx.t('list.title') + ctx.c('table', {}); });\n")
        uixlib.write_text(os.path.join(two, "template.css"), ".t-list-page{margin:0}\n")

    def test_list(self):
        self.assertEqual(self.data("starter", "list")[1], {"v": 1, "components": ["button"], "templates": ["list-page"]})

    def test_add_component(self):
        code, done = self.data("starter", "add", "--component", "button")
        self.assertEqual(code, 0)
        self.assertEqual(done["strings"], {"c.button.go": ["en"]})
        self.assertEqual(done["icons"], ["arrow"])
        self.assertEqual(sorted(os.listdir(self.p.path("components/button"))), ["component.css", "component.js", "meta.json"])
        mark = uixlib.read_json(self.p.path("components/button/meta.json"))["starter"]
        self.assertEqual(mark, {"from": "button", "sha": uixlib.sha256_bytes((BUTTON_JS + BUTTON_CSS).encode())})
        self.assertEqual(self.run_it("starter", "add", "--component", "button")[0], 3)
        self.assertEqual([n for n in os.listdir(self.p.design) if n.startswith(".starter")], [])

    def test_add_template(self):
        code, done = self.data("starter", "add", "--template", "list-page")
        self.assertEqual((code, done["components"], done["strings"]), (0, ["table"], {}))
        self.assertEqual(self.run_it("starter", "add", "--template", "nope")[0], 2)

    def test_b10_follows_the_status_and_leaves_after_a_change(self):
        self.run_it("starter", "add", "--component", "button")
        self.run_it("starter", "add", "--template", "list-page")
        h.edit_json(self.p.path("boards/app/10-sample/board.json"), lambda b: b["components"].append("button"))
        h.edit_json(self.p.path("pages/app/sample-list/page.json"), lambda p: p.update(template="list-page"))
        self.assertEqual([f["level"] for f in self.findings("B10")], ["warning"] * 2)
        self.set_status("app/10-sample", "proposed")
        found = self.findings("B10")
        self.assertEqual([f["level"] for f in found], ["error"] * 2)
        self.assertIn("app/10-sample", found[0]["message"])
        self.write("components/button/component.css", BUTTON_CSS.replace("--link-text", "--action-bg"))
        self.write("templates/list-page/template.css", ".t-list-page{padding:0}\n")
        self.assertEqual(self.findings("B10"), [])


class CheckTest(Case):
    def one(self, code, path, *parts, level="error"):
        found = self.findings(code)
        self.assertEqual(len(found), 1, found)
        self.assertEqual((found[0]["path"], found[0]["level"]), (path, level))
        for part in parts:
            self.assertIn(part, found[0]["message"])
        return found[0]

    def cover(self, board, base, **items):
        """A cover file where only the named items are not finished; key "a_b" stands for "<base>.a-b"."""
        rows = [{"id": i["id"], "status": "not-applicable", "where": "", "reason": "Not in this test."}
                for i in baseboards.Contracts().by_base[base]["cover"]]
        for key, change in items.items():
            next(r for r in rows if r["id"] == "%s.%s" % (base, key.replace("_", "-"))).update(change)
        self.write("boards/%s/cover.json" % board, {"v": 1, "base": base, "items": rows})

    def test_b01(self):
        self.cover("app/10-sample", "list-page", loading={"status": "open"})
        found = self.one("B01", "boards/app/10-sample/cover.json", "list-page.loading", level="warning")
        self.assertGreater(found["line"], 1)
        self.assertEqual(self.run_it("check")[0], 0)
        self.set_status("app/10-sample", "proposed")
        self.one("B01", "boards/app/10-sample/cover.json", level="error")
        self.assertEqual(self.run_it("check")[0], 1)

    def test_strict(self):
        self.assertEqual(self.run_it("check")[0], 0)        # B04 warnings only
        self.assertEqual(self.run_it("check", "--strict")[0], 1)

    def test_a_board_that_nobody_began_is_not_asked_for_its_files(self):
        self.add_board("app/03-header", status="todo")
        self.assertEqual([f for f in self.findings("B01") + self.findings("B16") if "app/03-header" in str(f)], [])

    def test_b19_a_component_has_a_name_for_a_person(self):
        self.write("components/split-bill/component.js", "UIX.component('split-bill', function () { return ''; });\n")
        self.write("components/split-bill/component.css", ".c-split-bill{margin:0}\n")
        self.write("components/split-bill/meta.json", {"v": 1, "name": "split-bill", "states": ["default"]})
        self.one("B19", "components/split-bill/meta.json", "no name for a person", level="warning")
        self.write("components/split-bill/meta.json", {"v": 1, "name": "split-bill", "states": ["default"], "titles": {"en": "Split the bill"}})
        self.assertEqual(self.findings("B19"), [])

    def test_b20_a_board_that_shows_nothing_gets_no_rules(self):
        self.add_board("shared/01-logo", kind="brand", status="wip")
        self.write("boards/shared/01-logo/board.json", {"v": 1, "id": "shared/01-logo", "profile": {"part": []}})
        h.edit_json(self.p.path("board.config.json"), lambda c: c.update(demo=False))
        self.assertIn("shared/01-logo", str(self.findings("B20")))
        self.write("boards/shared/01-logo/board.json", {"v": 1, "id": "shared/01-logo", "profile": {"part": ["icon"]}})
        self.assertNotIn("shared/01-logo", str(self.findings("B20")))

    def test_b01_missing_file_or_item_is_not_silent(self):
        self.add_board("app/03-header", status="proposed")
        self.one("B01", "boards/app/03-header/cover.json", "no cover file")
        self.write("boards/app/03-header/cover.json", {"v": 1, "base": "header", "items": []})
        self.assertGreater(len(self.findings("B01")), 5)

    def test_b02_and_b03(self):
        for where, good in (("list:default", True), ("list:nope", False), ("", False), ("rule:P-X-1", False),
                            ("file:shell/note.html", True), ("file:../.uixmap.json", False), ("spec:summary", True),
                            ("spec:access", False)):
            self.cover("app/10-sample", "list-page", loading={"status": "covered", "where": where})
            self.assertEqual(len(self.findings("B02")), 0 if good else 1, where)
        self.one("B02", "boards/app/10-sample/cover.json", "list-page.loading", "spec:access")
        self.cover("app/10-sample", "list-page", loading={"reason": " "})
        self.one("B03", "boards/app/10-sample/cover.json", "list-page.loading")

    def test_b02_places_of_the_other_kinds(self):
        self.add_board("shared/02-design-system", "system")
        self.add_board("shared/01-logo", "brand")
        self.add_board("app/07-texts", "texts")
        self.add_board("app/08-flows", "flows")
        self.write("boards/shared/01-logo/brand.json", {"v": 1, "story": {"basis": "user"}, "sections": [{"id": "idea"}], "sizes": []})
        self.write("boards/app/08-flows/flows.json", {"v": 1, "flows": [{"id": "order", "steps": []}]})
        for board, base, item, good, bad in (
                ("shared/02-design-system", "design-system", "scales", "DS-03", "DS-77"),
                ("shared/01-logo", "logo", "idea", "idea", "sizes"),
                ("app/07-texts", "texts", "all", "key:list.title", "key:nope"),
                ("app/08-flows", "flows", "main", "order", "outside")):
            for where, count in ((good, 0), (bad, 1)):
                self.cover(board, base, **{item: {"status": "covered", "where": where}})
                self.assertEqual(len(self.findings("B02", board=board)), count, (board, where))

    def test_b04(self):
        found = self.findings("B04")
        self.assertEqual({f["message"].split('"')[1] for f in found}, {
            "shared/00-index", "shared/01-logo", "shared/02-design-system", "app/03-header", "app/05-feedback",
            "app/06-components", "app/07-texts", "app/08-flows"})
        self.assertEqual({f["level"] for f in found}, {"warning"})

    def test_b05_and_b06(self):
        self.add_component(css=".c-button:hover{color:var(--link-text)}\n", a11y=dict(A11Y, focus=""))
        self.one("B05", "components/button/meta.json", "button", "focus")
        self.one("B06", "components/button/component.css", "button")
        self.add_component("note", js="UIX.component('note', function () { return '<p></p>'; });\n", css=".c-note{margin:0}\n")
        self.assertEqual(len(self.findings("B05", "B06")), 2)       # a text is not a control

    def test_b07(self):
        self.add_component(a11y=A11Y, states=["default", "hover", "focus", "pressed"])
        self.one("B07", "components/button/meta.json", "pressed", level="warning")

    def test_b07_ignores_the_props_comment(self):
        self.add_component(css=BUTTON_CSS.replace(":hover", ""), a11y=A11Y, states=["hover"])
        self.one("B07", "components/button/meta.json", "hover", level="warning")

    def test_b08(self):
        self.add_component(css=BUTTON_CSS + ".c-button-arrow{margin:0}\n", a11y=A11Y, dir={"mirrors": ["arrow"], "fixed": []})
        self.one("B08", "components/button/meta.json", "arrow", level="warning")
        self.write("components/button/component.css", BUTTON_CSS + '[dir="rtl"] .c-button-arrow{transform:scaleX(-1)}\n')
        self.assertEqual(self.findings("B08"), [])

    def test_b09(self):
        self.add_component(a11y=A11Y, native={"web": {"name": "button", "checked": None}})
        self.assertEqual(self.findings("B09"), [])          # the tech is not known
        for tech, count in (("Vue 3", 0), ("Flutter", 1), ("React Native", 1)):
            h.edit_json(self.p.path("interfaces.json"), lambda i: i["interfaces"][0].update(tech=tech))
            self.assertEqual(len(self.findings("B09")), count, tech)
        self.one("B09", "components/button/meta.json", "react-native", level="warning")

    def test_b11(self):
        self.add_board("app/08-flows", "flows")
        self.write("boards/app/08-flows/flows.json", {"v": 1, "flows": [{"id": "order", "steps": [
            {"id": "s1", "board": None, "next": []}, {"id": "s2", "board": None, "end": True}]}], "outside": []})
        found = self.findings("B11")
        self.assertEqual(len(found), 2)
        self.assertIn("app/10-sample", found[0]["message"])
        self.assertIn('"s1"', found[1]["message"])
        h.edit_json(self.p.path("boards/app/08-flows/flows.json"), lambda f: f.update(
            outside=[{"board": "app/10-sample", "screen": "list", "reason": "Opened from a link."}]))
        self.assertEqual(len(self.findings("B11")), 1)

    def test_b12(self):
        h.edit_json(self.p.path("board.config.json"), lambda c: c["langs"].append({"id": "ar", "label": "ar", "dir": "rtl"}))
        self.write("data/strings.en.json", {"a": "{n} of {total}", "b": "Hi {name}", "c": "x"})
        self.write("data/strings.ar.json", {"a": "{total} / {n}", "b": "مرحبا", "c": ""})
        self.one("B12", "data/strings.ar.json", '"b"', "{name}")

    def test_b13(self):
        self.add_board("shared/01-logo", "brand")
        self.one("B13", "boards/shared/01-logo/brand.json", "missing")
        row = {"place": "@logo.tab", "status": "needs-version", "reason": "Too wide", "fix": ""}
        self.write("boards/shared/01-logo/brand.json", {"v": 1, "story": {"basis": "reading"}, "ready": [row, dict(row, status="ready")]})
        self.one("B13", "boards/shared/01-logo/brand.json", "@logo.tab", "fix")
        h.edit_json(self.p.path("boards/shared/01-logo/brand.json"), lambda b: b.update(ready=[], story={"text": "x"}))
        self.one("B13", "boards/shared/01-logo/brand.json", "basis")

    def test_b14(self):
        self.add_component(a11y=A11Y)
        self.one("B14", "components/button/component.js", "arrow")
        self.write("brand/icons/sprite.svg", '<svg><symbol id="arrow" viewBox="0 0 24 24"></symbol></svg>')
        self.assertEqual(self.findings("B14"), [])
        self.use('<uix-c name="button" icon="bell"></uix-c>')
        self.one("B14", "pages/app/sample-list/page.html", "bell")
        self.use("")
        h.edit_json(self.p.path("tokens/type.json"), lambda t: t["fonts"].append({"family": "Mine", "file": "f.ttf", "weight": 400}))
        self.one("B14", "tokens/type.json", "Mine")

    def test_one_board_only(self):
        self.add_component(a11y={}, listed=False)
        self.assertEqual(len(self.findings("B05")), 1)
        self.assertEqual(self.findings("B05", "B04", "B14", board="app/10-sample"), [])
        self.use('<uix-c name="button"></uix-c>')
        self.assertEqual(len(self.findings("B05", board="app/10-sample")), 1)
        self.assertEqual(self.run_it("check", "--board", "app/99-x")[0], 2)

    def test_retired_boards_are_left_alone(self):
        self.add_board("app/03-header", status="retired")
        self.assertEqual(self.findings("B01"), [])

    def test_broken_json_is_exit_2(self):
        self.write("boards/app/10-sample/cover.json", "{")
        code, text = self.run_it("check")
        self.assertEqual(code, 2)
        self.assertIn("cover.json", text)


class ShapeTest(Case):
    """Valid JSON of a wrong shape is a finding or exit 2, never a traceback."""
    COMMANDS = (("check",), ("check", "--board", "app/10-sample"), ("plan", "--interface", "app"), ("report",),
                ("init", "--board", "app/11-new", "--base", "list-page"))
    GONE = object()         # the key is not there
    WRONG = (GONE, None, 5, ["x"], {"a": 5}, [{"id": ["x"]}])

    def setUp(self):
        super().setUp()
        patch = mock.patch.object(baseboards, "private_copies", lambda project: ([], ""))
        patch.start()
        self.addCleanup(patch.stop)
        self.add_component(a11y=A11Y, native={"web": {"name": "button", "checked": None}}, starter={"from": "button", "sha": "0"},
                           dir={"mirrors": ["arrow"]}, states=["default", "hover"], variants=["quiet"])
        self.use('<uix-c name="button"></uix-c>')
        for board, kind in (("app/11-new", "screens"), ("app/08-flows", "flows"), ("shared/01-logo", "brand"),
                            ("shared/02-design-system", "system")):
            self.add_board(board, kind)
        item = {"id": "one", "status": "covered", "where": "list:default", "reason": ""}
        states = [{"id": "default"}]
        screens = [{"id": "list", "title": "L", "page": "app/sample-list", "states": states}]
        h.edit_json(self.p.path("boards/app/10-sample/board.json"), lambda b: b.update(screens=screens, rules=[{"id": "R1"}]))
        self.write("boards/app/10-sample/cover.json", {"v": 1, "base": "components", "items": [
            item, dict(item, id="two", where="rule:P1"), dict(item, id="three", where="file:brand/x.svg"),
            dict(item, id="four", status="not-applicable")]})
        self.write("boards/shared/02-design-system/cover.json", {"v": 1, "base": "design-system", "items": [dict(item, where="DS-01")]})
        self.write("boards/shared/02-design-system/board.json", {"v": 1, "sections": ["DS-01"], "components": ["button"]})
        self.write("boards/app/08-flows/cover.json", {"v": 1, "base": "flows", "items": [item, dict(item, id="two", where="outside")]})
        self.write("boards/app/08-flows/flows.json", {"v": 1, "flows": [{"id": "order", "steps": [
            {"id": "s1", "board": "app/10-sample", "screen": "list", "next": []}]}], "outside": [{"board": "app/11-new", "screen": "a"}]})
        self.write("boards/shared/01-logo/cover.json", {"v": 1, "base": "logo", "items": [dict(item, where="story")]})
        self.write("boards/shared/01-logo/brand.json", {"v": 1, "story": {"text": "t", "basis": "reading"}, "sections": [{"id": "s"}],
                                                        "ready": [{"place": "tab", "status": "no", "reason": "", "fix": ""}]})
        self.write("rules/project/p.json", {"v": 1, "rules": [{"id": "P1"}]})
        self.write("templates/mine/template.js", "UIX.template('mine', function () {});\n")
        self.write("templates/mine/starter.json", {"v": 1, "from": "mine", "sha": "0"})
        h.edit_json(self.p.path("pages/app/sample-list/page.json"), lambda p: p.update(template="mine"))
        self.write("understanding/app.profile.json", {"v": 1, "facets": {"auth": {"tags": ["account"]}},
                                                      "screens": [{"id": "a", "archetype": ["list"]}]})
        self.write("data/strings.en.json", {"a": "{n} rows"})
        h.edit_json(self.p.path("board.config.json"), lambda c: c.update(interfaces={"app": {"tech": {"value": "vue"}}}))
        h.edit_json(self.p.path("tokens/type.json"), lambda t: t.update(fonts=[{"family": "Mine", "license": ""}]))

    FILES = ("board.config.json", "interfaces.json", "boards.json", "data/strings.en.json", "tokens/type.json",
             "boards/app/10-sample/board.json", "boards/app/10-sample/cover.json", "boards/app/11-new/board.json",
             "boards/app/08-flows/cover.json", "boards/app/08-flows/flows.json", "boards/shared/01-logo/cover.json",
             "boards/shared/01-logo/brand.json", "boards/shared/02-design-system/board.json", "rules/project/p.json",
             "components/button/meta.json", "templates/mine/starter.json", "pages/app/sample-list/page.json",
             "understanding/app.profile.json")

    def tries(self, *args):
        try:
            code, text = self.run_it(*args)
        except Exception as err:        # what a person would see as a traceback
            return "%s: %s" % (type(err).__name__, err)
        return "" if code in (0, 1, 2, 3) else "exit %s %s" % (code, text)

    def test_every_value_of_every_file(self):
        def places(node, at=()):
            yield at
            for key, value in node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ():
                yield from places(value, at + (key,))

        def changed(node, at, value):
            if not at:
                return {} if value is self.GONE else value
            copy = dict(node) if isinstance(node, dict) else list(node)
            if value is self.GONE and len(at) == 1:
                del copy[at[0]]
            else:
                copy[at[0]] = changed(node[at[0]], at[1:], value)
            return copy
        for args in self.COMMANDS[:-1]:
            self.assertIn(self.run_it(*args)[0], (0, 1), args)          # the project itself is good
        new, broken = self.p.path("boards/app/11-new/cover.json"), []
        for rel in self.FILES:
            good = uixlib.read_json(self.p.path(rel))
            for at in places(good):
                for value in self.WRONG:
                    with open(self.p.path(rel), "w", encoding="utf-8") as fh:
                        json.dump(changed(good, at, value), fh)
                    for args in self.COMMANDS:
                        said = self.tries(*args)
                        if said:
                            broken.append((rel, at, value, args[0], said))
                    if os.path.exists(new):
                        os.unlink(new)
            self.write(rel, good)
        self.assertEqual(broken[:20], [], "%d in all" % len(broken))

    def test_the_wrong_value_is_named(self):
        self.write("boards/app/10-sample/cover.json", {"v": 1, "base": ["list-page"], "items": [{"id": ["x"], "status": {}}]})
        found = self.findings("B01")
        self.assertTrue(any("base" in f["message"] and "list-page" in f["message"] for f in found), found)
        self.assertTrue(any("status" in f["message"] for f in found), found)


class ReportTest(Case):
    def test_unused_listed_only_and_copied(self):
        self.add_component(a11y=A11Y)
        self.add_component("lonely", js="UIX.component('lonely', function () { return '<i></i>'; });\n", css="", listed=False)
        self.add_component("badge", js="UIX.component('badge', function () { return '<b></b>'; });\n", css="")
        self.add_component("inner", js="UIX.component('inner', function () { return '<b></b>'; });\n", css=".c-inner{margin:0}\n", listed=False)
        self.write("components/button/component.js", BUTTON_JS + "// ctx.c('lonely')\nvar x = ctx => ctx.c('inner', {});\n")
        self.use('<uix-c label="Go" name="button"></uix-c>')
        self.write("pages/app/sample-list/page.css", ".p-sample-list .c-inner{margin:0}\n")
        code, data = self.data("report")
        self.assertEqual(code, 0)
        rows = {c["name"]: c for c in data["components"]}
        self.assertEqual(data["unused"], ["badge", "lonely"])
        self.assertEqual(rows["badge"]["listed_not_used"], ["app/10-sample"])
        self.assertEqual((rows["button"]["used"], rows["button"]["pages"]), (["app/10-sample"], ["app/sample-list"]))
        self.assertEqual(rows["inner"]["used_not_listed"], ["app/10-sample"])      # drawn inside another component
        self.assertEqual(rows["inner"]["copies"], ["pages/app/sample-list/page.css:1"])
        self.assertEqual(data["copies_not_checked"], "")
        text = self.run_it("report")[1]
        for part in ("unused: badge, lonely", "listed but not used: app/10-sample", "private copy: pages/app/sample-list/page.css:1"):
            self.assertIn(part, text)

    def test_never_shown_on_the_components_board(self):
        self.add_component(a11y=A11Y, states=["default", "hover", "disabled"], variants=["primary", "quiet"],
                           native={"web": {"name": "button", "checked": None}, "flutter": {"name": "x", "checked": {"date": "d"}}})
        self.use('<uix-c name="button" variant="primary" state="hover"></uix-c>')
        row = self.data("report")[1]["components"][0]
        self.assertIsNone(row["states_not_shown"])
        self.write("boards/app/10-sample/cover.json", {"v": 1, "base": "components", "items": []})
        row = self.data("report")[1]["components"][0]
        self.assertEqual((row["variants_not_shown"], row["states_not_shown"]), (["quiet"], ["disabled"]))
        self.assertEqual(row["native_not_checked"], ["web"])


if __name__ == "__main__":
    unittest.main()
