"""The 19 checks of check.py: each one with an edit that must fail and a near miss that must pass."""
import json
import os
import re
import shutil
import tempfile
import unittest

import p1_helpers as helpers

import check
import uixlib

BOARD = "boards/app/10-sample/board.json"
PAGE = "pages/app/sample-list/page.json"
HTML = "pages/app/sample-list/page.html"
CSS = "pages/app/sample-list/page.css"
JS = "pages/app/sample-list/page.js"
BASE = "shell/base.css"
SEMANTIC = "tokens/semantic.json"
STRINGS = "data/strings.en.json"
OK_HTML = '<main class="p-sample-list"><h1>{{t:list.title}}</h1>%s</main>\n'
OK_CSS = ".p-sample-list{padding-inline:var(--space-4)}\n"
BIG_BLOCK = "<section>%s</section>" % "".join('<p class="x%d"><b>a</b></p>' % n for n in range(5))


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.project = helpers.make_min(self.tmp)

    def write(self, rel, content):
        put = uixlib.write_text if isinstance(content, str) else uixlib.write_json
        put(self.project.path(rel), content)

    def edit(self, rel, change):
        helpers.edit_json(self.project.path(rel), change)

    def html(self, inner):
        self.write(HTML, OK_HTML % inner)

    def css(self, text):
        self.write(CSS, OK_CSS + text)

    def base(self, old, new):
        with open(self.project.path(BASE), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(old, text)
        self.write(BASE, text.replace(old, new))

    def second_page(self, name, inner):
        """One more page on the same board."""
        tail = name.split("/")[1]
        self.write("pages/%s/page.json" % name, {"v": 1, "id": name, "level": "full", "template": None, "props": {},
                                                 "parts": {}, "html": "page.html", "css": None, "js": None})
        self.write("pages/%s/page.html" % name, '<main class="p-%s">%s</main>\n' % (tail, inner))
        reason = "Not part of this small test project."
        self.edit(BOARD, lambda b: b["screens"].append(
            {"id": tail, "label": tail, "page": name, "states": [{"id": "default", "label": "Default"}],
             "notApplicable": {"loading": reason, "empty": reason, "error": reason}, "roles": []}))

    def second_board(self, board_id="app/20-more", **keys):
        entry = {"id": board_id, "interface": "app", "kind": "system", "title": "More", "needs": [], "status": "wip",
                 "version": 1, "twin": None}
        entry.update(keys)
        self.edit("boards.json", lambda d: d["boards"].append(entry))
        self.write("boards/%s/board.json" % board_id, {"v": 1, "id": board_id, "title": "More"})

    def component(self, name="tag", files=None, strings=()):
        self.write("components/%s/meta.json" % name, {"v": 1, "name": name, "states": [], "variants": [],
                                                      "strings": list(strings), "rules": []})
        for file, text in (files or {}).items():
            self.write("components/%s/%s" % (name, file), text)
        self.edit(BOARD, lambda b: b["components"].append(name))

    def found(self, *only, **keys):
        return check.run(self.project, only=only or None, **keys)

    def fails(self, name, start, level="error"):
        """The check `name` gives a finding of this level whose message starts with this text."""
        found = self.found(name)
        for finding in found:
            if finding.check == name and finding.level == level and finding.message.startswith(start):
                return finding
        self.fail("%s: no %s starts with %r in %s" % (name, level, start, found))

    def passes(self, *only):
        self.assertEqual(self.found(*only), [])


class Start(Case):
    def test_the_smallest_project_has_no_finding(self):
        found, not_checked = check.run_all(self.project)
        # A board in work says how many rules nobody decided. Nothing else may be found.
        self.assertEqual([(f.check, f.level, f.board) for f in found], [("R:W_UNDECIDED", "warning", "app/10-sample")])
        self.assertEqual([i["check"] for i in not_checked], ["C06", "C07", "C09", "C16", "C19"])

    def test_there_are_19_checks_in_order(self):
        self.assertEqual([name for name, _, _ in check.CHECKS], ["C%02d" % n for n in range(1, 20)])


class TextChecks(Case):
    def test_c01_filler_words(self):
        self.edit(STRINGS, lambda s: s.update({"list.title": "Lorem ipsum dolor"}))
        self.assertEqual(self.fails("C01", 'Placeholder "Lorem ipsum" is left.').line, 2)

    def test_c01_template_placeholder_and_empty_key(self):
        self.css("/* __UIX_NAME__ */")
        self.html("{{t:}}")
        texts = {f.message for f in self.found("C01")}
        self.assertEqual(texts, {'Placeholder "__UIX_NAME__" is left. Write the real text.',
                                 'Placeholder "{{t:}}" is left. Write the real text.'})

    def test_c01_board_text(self):
        self.edit(BOARD, lambda b: b.update(summary=["TODO"]))
        self.assertEqual(self.fails("C01", 'Placeholder "TODO"').board, "app/10-sample")

    def test_c01_near_misses(self):
        self.edit(STRINGS, lambda s: s.update({"list.title": "Your todo list, todos los pedidos"}))
        self.html("<!-- TODO: a note for the writer -->")
        self.edit("data/fixtures/stress.en.json", lambda s: s["one"].update(note="TODO"))
        self.passes("C01")

    def test_c05_missing_key(self):
        self.html("<p>{{t:list.note}}</p>")
        finding = self.fails("C05", 'String "list.note" is missing in "en".')
        self.assertEqual((finding.path, finding.line, finding.board), (HTML, 1, "app/10-sample"))

    def test_c05_other_places_of_a_key(self):
        self.write(PAGE, {"v": 1, "id": "app/sample-list", "level": "full", "template": None,
                          "props": {"label": "@from.props"}, "parts": {}, "html": "page.html", "css": "page.css",
                          "js": "page.js"})
        self.write(JS, "export default (props, ctx) => ctx.t('from.call') + `<uix-c name=\"tag\" label=\"@from.attr\">`;\n")
        self.component(strings=["from.meta"])
        missing = {f.message.split('"')[1] for f in self.found("C05") if f.level == "error"}
        self.assertEqual(missing, {"from.props", "from.call", "from.attr", "from.meta"})

    def test_c05_languages_differ(self):
        self.edit("board.config.json", lambda c: c["langs"].append({"id": "ar", "label": "Arabic", "dir": "rtl"}))
        self.fails("C05", 'Stress data for "ar" is missing.')
        self.write("data/strings.ar.json", {"list.title": "الطلبات", "extra": "نص"})
        self.fails("C05", 'Key "extra" is in ar but not in en.')
        self.write("data/strings.ar.json", {"list.title": " "})
        self.fails("C05", 'String "list.title" is missing in "ar"')

    def test_c05_stress_set_is_missing(self):
        self.edit("data/fixtures/stress.en.json", lambda s: s.pop("many") and None)
        self.fails("C05", 'Stress data for "en" is missing the set "many".')

    def test_c05_a_key_made_at_run_time(self):
        code = "export default (props, ctx) => ctx.t('state.' + props.state);\n"
        self.component(files={"component.js": code})
        self.fails("C05", "This text key is made while the page runs", "warning")
        self.edit(STRINGS, lambda s: s.update({"state.on": "On"}))
        self.edit("components/tag/meta.json", lambda m: m.update(strings=["state.on"]))
        self.passes("C05")

    def test_c05_near_misses(self):
        self.html('<!-- {{t:old.key}} --><a href="mailto:me@example.com">{{t:list.title}}</a>')
        self.write(JS, "// ctx.t('in.comment')\nexport default (p, ctx) => ctx.t('list.title') + format('no.key');\n")
        self.passes("C05")

    def test_c05_unused_key_is_a_warning(self):
        self.edit(STRINGS, lambda s: s.update(spare="Spare"))
        self.fails("C05", 'String "spare" is not used.', "warning")

    def test_c05_a_key_fetched_by_a_short_function_is_used(self):
        self.edit(STRINGS, lambda s: s.update(spare="Spare"))
        self.write(JS, "export default (p, ctx) => { const say = (k) => ctx.t(k); return say('spare') + ctx.t('list.title'); };\n")
        self.assertEqual([f.message for f in self.found("C05") if "is not used" in f.message], [])


class StyleChecks(Case):
    def test_c02_colours_in_css(self):
        for value in ("#fff", "#3d6bd6cc", "rgb(1 2 3)", "oklch(0.7 0.1 200)", "red"):
            with self.subTest(value=value):
                self.css(".p-sample-list b{color:%s}" % value)
                self.assertEqual(self.fails("C02", 'Colour "%s" is written here.' % value).line, 2)

    def test_c02_colours_in_html_and_js(self):
        self.html('<svg><path fill="#123456"/></svg><i style="background:teal"></i>')
        self.write(JS, "export default () => el.style.cssText = 'color:#abc';\n")
        texts = {(f.path, f.message.split('"')[1]) for f in self.found("C02")}
        self.assertEqual(texts, {(HTML, "#123456"), (HTML, "teal"), (JS, "#abc")})

    def test_c02_semantic_token_must_be_a_reference(self):
        self.edit(SEMANTIC, lambda s: s["themes"]["light"]["bg"]["page"].update({"$value": "#ffffff"}))
        self.fails("C02", 'Colour "#ffffff" is written here.')

    def test_c02_near_misses(self):
        self.edit(STRINGS, lambda s: s.update({"list.title": "Order #123"}))
        self.html('<a href="#add">&#123;</a><svg><use href="#face"/><path fill="none" stroke="currentColor"/></svg>')
        self.css("#face{}\n.p-sample-list b{mask:url(#abc);animation-name:red;"
                 "color:color-mix(in srgb,var(--text-main) 40%,transparent);--_tan-line:var(--border-main)}")
        self.write(JS, "const id = '#abc', note = 'red: stop'; export default () => id + note + 'Order #123';\n")
        self.passes("C02")

    def test_c03_restyled_component(self):
        self.component(files={"component.css": ".c-tag{color:var(--text-main)}"})
        self.css(".p-sample-list .c-tag__label{color:var(--text-muted)}")
        self.fails("C03", 'Class ".c-tag__label" belongs to component "tag".')

    def test_c03_copied_block(self):
        self.html(BIG_BLOCK)
        self.second_page("app/other", BIG_BLOCK.replace("<b>a</b>", "<b>other words</b>"))
        self.fails("C03", "The same block is in app/other and app/sample-list (line 1). Make it a component.")
        self.assertEqual(len(self.found("C03")), 1)

    def test_c03_near_misses(self):
        self.component("tag", {"component.css": ".c-tag{color:var(--text-main)}"})
        self.component("tag-list", {"component.css": ".c-tag-list__item{color:var(--text-main)}"})
        self.html('<p class="c-tag">x</p>' + '<uix-c name="tag"></uix-c>' * 9)
        self.second_page("app/other", '<p class="c-tag"><i>x</i></p>' + '<uix-c name="tag"></uix-c>' * 9)
        self.passes("C03")

    def test_c04_wrong_owner(self):
        self.css(".card{margin:0}\n.wb{margin:0}")
        self.fails("C04", 'Class ".card" in %s must start with "p-sample-list".' % CSS)
        self.fails("C04", 'Class ".wb" in %s must start with "p-sample-list". The name belongs to the review bar.' % CSS)

    def test_c04_two_owners(self):
        self.second_page("other/sample-list", "x")
        self.write("pages/other/sample-list/page.css", ".p-sample-list__row{margin:0}")
        self.css(".p-sample-list__row{padding:0}")
        self.fails("C04", 'Class ".p-sample-list__row" is defined in ')

    def test_c04_custom_property(self):
        self.css(".p-sample-list i{--gap:0}")
        self.fails("C04", 'Custom property "--gap" must be a token or start with "--_".')

    def test_c04_near_misses(self):
        self.css(".p-sample-list.is-open:has(.c-tag) [data-x=\".card\"]{--_gap:0;margin:var(--_gap)}\n"
                 "@keyframes p-sample-list-in{12.5%{opacity:0}}")
        self.html('<p class="card">Only a use, not a definition</p>')
        self.passes("C04")

    def test_c10_native_control(self):
        self.html('<select></select><input type="date">')
        self.fails("C10", "Native <select> is used outside a component. Use or make a component.")
        self.fails("C10", "Native <input> is used outside a component.")

    def test_c10_native_control_in_script(self):
        self.write(JS, "export default () => `\n<details></details>`;\n")
        self.assertEqual(self.fails("C10", "Native <details>").line, 2)

    def test_c10_base_rule_is_missing(self):
        cases = [("::selection{background:var(--action-bg);color:var(--action-text)}", "", "::selection"),
                 ("scrollbar-width:thin", "scrollbar-width:auto", "scrollbar-width"),
                 ("[disabled]{cursor:not-allowed}", "", "cursor on [disabled]"),
                 ("font:inherit;", "", "font:inherit on button"),
                 (":focus-visible{outline:var(--border-thick) solid var(--focus-ring);outline-offset:"
                  "var(--border-thick)}", ":focus-visible{outline:none}", ":focus-visible")]
        for old, new, name in cases:
            with self.subTest(name=name):
                self.project = helpers.make_min(self.tmp)
                self.base(old, new)
                self.fails("C10", "shell/base.css has no rule for %s. Nothing may be left at the browser default." % name)

    def test_c10_near_misses(self):
        self.html("<!-- <select> --><p>&lt;select&gt;</p><input type=\"text\">")
        self.component(files={"component.js": "export default () => '<select></select>';\n"})
        self.base("button,input,select,textarea{", ":where(button,input,select,textarea){")
        self.passes("C10")

    def test_c13_fixed_side(self):
        cases = [("margin-left:0", "margin-inline-start"), ("left:0", "inset-inline-start"),
                 ("text-align:right", "text-align: end"), ("border-top-left-radius:0", "border-start-start-radius")]
        for text, better in cases:
            with self.subTest(text=text):
                self.css(".p-sample-list b{%s}" % text)
                self.fails("C13", '"%s" fixes a side. Use the logical form (%s).' % (text.replace(":", ": "), better))

    def test_c13_near_misses(self):
        self.css(".chevron-right{}\n/* left */\n.p-sample-list b{text-align:start;margin-inline-start:0;content:\"left\"}\n"
                 ".p-sample-list i{text-align:left} /* rule:DT8 */\n.p-sample-list u{right:0} /* rule:P-INV-12 */\n")
        self.write(JS, "export default (p, ctx) => rect.left + ctx.motion;\n")
        self.passes("C13")

    def test_c14_literal_time_and_distance(self):
        self.css(".p-sample-list b{transition:opacity 200ms}")
        self.fails("C14", "Motion time is written as a number.")
        self.css("@keyframes p-sample-list-in{from{transform:translateY(8px)}}")
        self.fails("C14", "Motion distance is written as a number.")

    def test_c14_board_row_and_script(self):
        self.edit(BOARD, lambda b: b["motion"].append({"what": "Row in", "trigger": "load", "duration": "fast",
                                                       "easing": "out", "reduced": ""}))
        self.fails("C14", 'Motion "Row in" has no reduced-motion alternative.')
        self.write(JS, "export default (el) => el.animate([], 1);\n")
        self.fails("C14", "Script motion must read ctx.motion.")

    def test_c14_near_misses(self):
        self.css(".p-sample-list b{transition:none}\n.p-sample-list i{transition:opacity var(--motion-duration-fast, 0s) 0s}\n"
                 "@media (prefers-reduced-motion: no-preference){.p-sample-list u{transition:opacity 200ms}}\n"
                 "@media (prefers-reduced-motion: reduce){.p-sample-list u{animation-duration:0.01ms}}\n"
                 "@keyframes p-sample-list-in{from{transform:translateY(var(--motion-distance-sm))}}")
        self.write(JS, "// el.animate()\nexport default (el, ctx) => ctx.motion && el.animate([], ctx.motion.fast);\n")
        self.passes("C14")


class TokenChecks(Case):
    def lock(self, ratio, least=4.5):
        inputs = {rel: uixlib.sha256_file(self.project.path(rel)) for rel in ("tokens/primitives.json", SEMANTIC)}
        self.write("tokens/tokens.lock.json", {"v": 1, "engine": uixlib.ENGINE_VERSION, "inputs": inputs, "colors": {},
                                               "pairs": [{"theme": "light", "fg": "text.main", "bg": "bg.page",
                                                          "ratio": ratio, "min": least}]})

    def test_c07_low_contrast(self):
        self.lock(4.499)
        self.fails("C07", 'Contrast of text.main on bg.page in "light" is 4.49:1. It needs 4.5:1.')

    def test_c07_near_miss_at_the_limit(self):
        self.lock(4.5)
        self.passes("C07")

    def test_c07_pairs(self):
        self.edit(SEMANTIC, lambda s: s["pairs"].append({"fg": "text.gone", "bg": "bg.page", "min": 4.5}))
        self.fails("C07", 'A pair names the token "text.gone", which does not exist.')
        self.edit(SEMANTIC, lambda s: s.update(pairs=[p for p in s["pairs"] if p["fg"] != "text.muted"]))
        self.fails("C07", 'Token "text.muted" is in no pair')
        self.edit(SEMANTIC, lambda s: s.update(pairs=[]))
        self.fails("C07", "No colour pairs are declared.")

    def test_c07_theme_without_a_token(self):
        def dark(data):
            data["themes"]["dark"] = json.loads(json.dumps(data["themes"]["light"]))
            del data["themes"]["dark"]["text"]["muted"]
        self.edit(SEMANTIC, dark)
        self.fails("C07", 'Theme "dark" has no "text.muted"')

    def test_c07_waiver_needs_both_fields(self):
        self.lock(3.9)
        waiver = {"id": "W-1", "check": "C07", "target": "text.main/bg.page@light", "reason": "Brand rule",
                  "approved": {"words": "yes, keep it", "date": ""}}
        self.write("rules/waivers.json", {"v": 1, "waivers": [waiver]})
        self.fails("C07", "Contrast of text.main")
        waiver["approved"]["date"] = "2026-01-01"
        self.write("rules/waivers.json", {"v": 1, "waivers": [waiver]})
        found = self.found("C07", strict=True)
        self.assertEqual([f.level for f in found], ["warning"])
        self.assertTrue(found[0].message.endswith(" waived (W-1)"))

    def test_c07_colours_that_look_alike(self):
        self.edit("tokens/primitives.json", lambda p: p.update({"$extensions": {"derive": {
            "collisions": [{"a": "danger", "b": "brand", "dE": 7.2}]}}}))
        self.fails("C07", '"danger" and "brand" look alike (dE 7.2).', "warning")

    def test_c06_font_without_letters(self):
        import test_p1_glyphs as fonts
        path = self.project.path("vendor/fonts/Small.ttf")
        os.makedirs(os.path.dirname(path))
        with open(path, "wb") as fh:
            fh.write(fonts.font([ord("A")]))
        font = {"family": "Small", "file": "vendor/fonts/Small.ttf", "weight": 400, "langs": ["en"], "license": "OFL"}
        self.edit("tokens/type.json", lambda t: t.update(fonts=[font]))
        self.assertRegex(self.fails("C06", 'Font "vendor/fonts/Small.ttf" lacks ').message, r'for "en": U\+0020 U\+0021')

    def test_c06_near_misses(self):
        import test_p1_glyphs as fonts
        letters = [int(c, 16) for c in uixlib.read_json(os.path.join(uixlib.data_dir(), "glyphs", "en.json"))["required"]]
        path = self.project.path("vendor/fonts/Full.ttf")
        os.makedirs(os.path.dirname(path))
        with open(path, "wb") as fh:
            fh.write(fonts.font(letters))
        with open(self.project.path("vendor/fonts/Packed.woff2"), "wb") as fh:
            fh.write(b"wOF2" + b"\0" * 60)
        self.edit("tokens/type.json", lambda t: t.update(fonts=[
            {"family": "Full", "file": "vendor/fonts/Full.ttf", "weight": 400, "langs": ["en"], "license": "OFL"},
            {"family": "Packed", "file": "vendor/fonts/Packed.woff2", "weight": 400, "langs": ["en"], "license": "OFL"}]))
        found, not_checked = check.run_all(self.project, only=["C06"])
        self.assertEqual(found, [])
        self.assertEqual([i["check"] for i in not_checked], ["C06"])
        self.assertIn("damaged", not_checked[0]["reason"])

    def test_c17_touch_size(self):
        self.edit("tokens/space.json", lambda s: s["size"]["touch"]["min"].update({"$value": 20}))
        self.fails("C17", "Touch size token is 20. The safe minimum is 24.")
        self.edit("tokens/space.json", lambda s: s["size"]["touch"]["min"].update({"$value": 24}))
        self.fails("C17", "Touch size token is 24. The devices of this project ask for 44.", "warning")
        self.edit("data/viewports.json", lambda v: v["devices"][0].update(touchMin=23))
        self.fails("C17", 'Touch size of device "phone-ios" is 23.')

    def test_c17_words(self):
        self.edit("boards.json", lambda b: b["boards"][0].update(status="Approved"))
        self.fails("C17", 'Status "Approved" is not one of: todo, wip, proposed, approved, stale, retired.')
        self.edit("boards.json", lambda b: b["boards"][0].update(status="approved"))
        self.fails("C17", '"app/10-sample" is approved but has no approval in approvals.json.')
        self.edit("tokens/motion.json", lambda m: m.update(level="wild"))
        self.fails("C17", 'Motion level "wild" is not one of')

    def test_c17_near_misses(self):
        self.edit("data/viewports.json", lambda v: v["devices"].append(
            {"id": "tv", "label": "TV", "w": 1920, "h": 1080, "touch": False, "touchMin": 96, "group": "wall"}))
        self.edit("boards.json", lambda b: b["boards"][0].update(status="proposed"))
        self.passes("C17")


class BoardChecks(Case):
    def test_c08_state_is_not_declared(self):
        self.edit(BOARD, lambda b: b["screens"][0]["notApplicable"].pop("empty") and None)
        self.assertEqual(self.fails("C08", 'Screen "list" does not declare state "empty".').board, "app/10-sample")
        self.edit(BOARD, lambda b: b["screens"][0]["notApplicable"].update(empty="no"))
        self.fails("C08", 'Screen "list" does not declare state "empty".')

    def test_c08_no_screens_and_double_state(self):
        self.edit(BOARD, lambda b: b["screens"][0]["states"].append({"id": "default", "label": "Again"}))
        self.fails("C08", 'Screen "list" declares state "default" twice.')
        self.edit(BOARD, lambda b: b.update(screens=[]))
        self.fails("C08", 'Board "app/10-sample" has no screens.')
        self.edit("boards.json", lambda b: b["boards"][0].update(status="todo"))
        self.assertFalse(self.found("C08"), "a board that is only planned is not an error")

    def test_c08_names_only_the_board_that_was_asked_for(self):
        def note(*boards):
            _, skipped = check.run_all(self.project, list(boards) or None, ["C08"])
            return [row["reason"] for row in skipped if row["check"] == "C08"]
        self.second_board(kind="screens", status="todo")
        self.edit("boards/app/20-more/board.json", lambda b: b.update(screens=[]))
        self.assertEqual(note("app/10-sample"), [])
        self.assertEqual(note(), ["not started yet, so nothing to check: app/20-more"])
        self.edit(BOARD, lambda b: b.update(screens=[]))
        self.edit("boards.json", lambda b: b["boards"][0].update(status="todo"))
        self.assertEqual(note("app/10-sample"), ["not started yet, so nothing to check: app/10-sample"])
        self.assertIn("app/10-sample, app/20-more", note()[0])

    def test_c08_near_misses(self):
        def declare(board):
            screen = board["screens"][0]
            screen["states"].append({"id": "empty", "label": "Empty"})
            del screen["notApplicable"]["empty"]
        self.edit(BOARD, declare)
        self.second_board()             # kind "system" needs no states
        self.passes("C08")

    def rule(self, **keys):
        rule = {"id": "P-INV-1", "name": "Totals first", "text": "Show the total first.", "why": "People ask for it.",
                "try": "Open the list.", "source": {"type": "user", "ref": "2026-01-01"}}
        rule.update(keys)
        return rule

    def test_c09_reason_and_source(self):
        self.edit(BOARD, lambda b: b.update(rules=[self.rule(why=" ")]))
        self.fails("C09", "Rule P-INV-1 has no reason.")
        self.write("rules/project/invoice.json", {"v": 1, "rules": [self.rule(id="P-INV-2", source={"type": "web"})]})
        self.fails("C09", "Rule P-INV-2 has no source.")

    def test_c09_near_miss(self):
        self.write("rules/project/invoice.json", {"v": 1, "rules": [self.rule()]})
        self.edit(BOARD, lambda b: b.update(rules=[{"id": "P-INV-1", "ref": True}]))
        self.passes("C09")

    def test_c11_ids(self):
        self.write("rules/project/invoice.json", {"v": 1, "rules": [self.rule(), self.rule(id="inv-3")]})
        self.edit(BOARD, lambda b: b.update(rules=[self.rule()]))
        self.write("rules/retired.json", {"v": 1, "ids": ["P-INV-1"]})
        self.fails("C11", "Rule id P-INV-1 is used twice: ")
        self.fails("C11", 'Rule id "inv-3" is not valid.')
        self.fails("C11", "Rule id P-INV-1 was retired and cannot be used again.")

    def test_c11_near_miss(self):
        self.write("rules/project/invoice.json", {"v": 1, "rules": [self.rule(), self.rule(id="P-INV-2", status="retired")]})
        self.write("rules/retired.json", {"v": 1, "ids": ["P-INV-2", "P-INV-12"]})
        self.edit(BOARD, lambda b: b.update(rules=[{"id": "P-INV-1", "ref": True}]))
        self.passes("C11")

    def test_c12_links(self):
        self.edit("boards.json", lambda b: b["boards"][0].update(needs=["app/99-gone"]))
        self.fails("C12", 'Board "app/10-sample" needs "app/99-gone", which does not exist.')
        self.edit(BOARD, lambda b: b["screens"][0].update(page="app/gone"))
        self.fails("C12", 'Screen "list" uses the page "app/gone", which does not exist.')
        self.fails("C12", 'Page "app/sample-list" is not used by any board.')
        self.write("boards/app/30-loose/board.json", {"v": 1, "id": "app/30-loose"})
        self.fails("C12", 'Folder "boards/app/30-loose" is not in boards.json.')
        self.edit("interfaces.json", lambda i: i["interfaces"][0].update(devices=["watch"]))
        self.fails("C12", 'Interface "app" names the device "watch"')

    def test_c12_loop_is_reported_once(self):
        self.second_board(needs=["app/10-sample"])
        self.edit("boards.json", lambda b: b["boards"][0].update(needs=["app/20-more"]))
        loops = [f.message for f in self.found("C12") if "loop" in f.message]
        self.assertEqual(loops, ["Boards form a loop: app/10-sample -> app/20-more -> app/10-sample."])

    def test_c12_number_used_twice(self):
        self.second_board("app/10-other", status="retired")
        self.fails("C12", "Number 10 is used twice: app/10-sample and app/10-other.")

    def test_c12_unknown_key_and_broken_file(self):
        self.edit(BOARD, lambda b: b["screens"][0].update(pagge="x"))
        self.assertGreater(self.fails("C12", 'Unknown key "screens.pagge".').line, 1)
        self.write("data/extra.json", "{\n  broken")
        finding = self.fails("C12", "The file cannot be read: ")
        self.assertEqual((finding.path, finding.line), ("data/extra.json", 2))

    def test_c12_near_misses(self):
        """A diamond is no loop, hidden folders are free, and the keys of the P2 and P3 plans are known."""
        self.second_board()
        self.second_board("app/30-top", needs=["app/10-sample", "app/20-more"])
        self.edit("boards.json", lambda b: b["boards"][1].update(needs=["app/10-sample"]))
        self.write("boards/app/_old/board.json", {"any": 1})
        self.edit("board.config.json", lambda c: (
            c.update(interfaces={"app": {"density": {"value": "calm", "from": "user"}}}, answers={"free": {"a": [1]}}),
            c["project"].update(lang="ar")) and None)
        self.edit("interfaces.json", lambda i: i["interfaces"][0].update({"x-note": 1, "names": {"ar": "تطبيق"}}))
        self.write("rules/lock.json", {"any": {"key": 1}})
        self.write("rules/notes.json", {"any": 1})
        extra = dict.fromkeys(("example", "where", "about", "when", "tag_why", "suits", "overrides", "waiver", "status",
                               "approved", "first_board", "created", "retired"))
        self.write("rules/project/invoice.json", {"v": 1, "topic": "INV", "title": "Invoices",
                                                  "rules": [self.rule(**extra)]})
        waiver = dict.fromkeys(("id", "kind", "rules", "scope", "where", "advice", "note", "status", "created", "closed"))
        self.write("rules/waivers.json", {"v": 1, "waivers": [waiver]})
        self.passes("C12")

    def test_c12_proposed_before_its_base(self):
        self.second_board(needs=["app/10-sample"], status="proposed")
        self.fails("C12", 'Board "app/20-more" is proposed, but "app/10-sample" is not approved yet.', "warning")
        self.assertEqual({f.level for f in self.found("C12", strict=True)}, {"error"})

    def test_c15_backend(self):
        self.edit(BOARD, lambda b: b.update(elements=[{"screen": "list", "element": "Total", "backend": "maybe"}]))
        self.fails("C15", 'Element "Total" on screen "list" has no backend decision.')
        self.edit(BOARD, lambda b: b.update(elements=[]))
        self.edit("boards.json", lambda b: b["boards"][0].update(status="proposed"))
        self.fails("C15", 'Board "app/10-sample" is proposed, but its list of elements is empty.')
        self.write("backend/matrix.json", {"v": 1, "rows": [{"element": "Total", "status": "perhaps"}]})
        self.fails("C15", 'Element "Total" has the unknown status "perhaps".')

    def test_c15_near_misses(self):
        self.edit(BOARD, lambda b: b.update(elements=[
            {"screen": "list", "element": word, "backend": word} for word in uixlib.BACKEND_WORDS]))
        self.edit("boards.json", lambda b: b["boards"][0].update(status="proposed"))
        self.passes("C15")

    def built(self):
        self.write("dist/app--10-sample.html", "<p>built</p>\n")
        sha = uixlib.sha256_file(self.project.path("dist/app--10-sample.html"))
        self.write("dist/.manifest.json", {"v": 1, "boards": {}, "files": {
            "dist/app--10-sample.html": {"sha256": sha, "board": "app/10-sample"}}})

    def test_c16_hand_edit(self):
        self.built()
        self.write("dist/app--10-sample.html", "<p>built</p>\n\n")
        self.assertEqual(self.fails("C16", 'Generated file "dist/app--10-sample.html" was edited by hand.').board,
                         "app/10-sample")
        os.unlink(self.project.path("dist/app--10-sample.html"))
        self.fails("C16", 'Generated file "dist/app--10-sample.html"')
        self.write("_engine/engine.lock.json", {"v": 1, "engine": "0.1.0", "files": {"check.py": "0" * 64}})
        self.fails("C16", 'Generated file "_engine/check.py" was edited by hand.')

    def test_c16_near_miss(self):
        self.built()
        self.write("dist/questions.html", "written by another script\n")
        self.passes("C16")


class Words(Case):
    CARD = {"dialect": "Everyday", "address": "One person"}

    def voice(self, **card):
        self.write("data/voice.json", {"v": 1, "langs": {"en": dict(self.CARD, **card)}})

    def test_c18_a_text_in_the_source(self):
        self.html("<p>Hello there</p>")
        self.assertEqual([(f.level, f.path, f.line) for f in self.found("C18")], [("error", HTML, 1)])
        self.html("<p data-fixed>Hello there</p><p>Sample project</p><code>--space</code><p>12 / 34</p>")
        self.assertEqual(self.found("C18"), [])

    def test_c18_a_tag_that_a_script_builds_from_pieces(self):
        """Python 3.9 gives an unfinished tag back as text. A real project had 21 of these."""
        self.edit(PAGE, lambda p: p.update(js="page.js"))
        self.write(JS, "var a = '<div class=\"card big' + more + '\"><i class=\"icon small' + b + '\" data-look=\"one two\"><b>' + c;\n")
        self.assertEqual(self.found("C18"), [])
        self.assertEqual([check._whole_tags(t) for t in ('<div class="card big', '" title="one two"><b>Hi</b>', '<p>A > B</p>')], ["", "<b>Hi</b>", "<p>A > B</p>"])

    def test_c18_a_text_in_the_script_and_in_the_props(self):
        self.write(JS, "UIX.page(function(ctx){ ctx.root.innerHTML = '<b title=\"x\">Save it</b>'; });\n")
        self.edit(PAGE, lambda p: p.update(js="page.js", props={"title": "Written here", "other": "@list.title", "size": "large"}))
        self.assertEqual(sorted((f.level, f.path) for f in self.found("C18")), [("error", JS), ("warning", PAGE)])

    def test_c19_a_word_the_card_forbids(self):
        self.edit(STRINGS, lambda s: s.update({"list.title": "Kindly submit", "list.more": "Submitted"}))
        self.voice(avoid=[{"word": "submit", "use": "send"}])
        found = self.found("C19")
        self.assertEqual([(f.level, f.path) for f in found], [("error", STRINGS)])
        self.assertIn("send", found[0].message)

    def test_c19_an_arabic_word_with_the_article(self):
        word = "\u0637\u0644\u0628"
        for text, hit in (("\u0627\u0644" + word, True), ("\u0648\u0627\u0644" + word, True), (word + "\u0627\u062a", False), ("\u0645" + word, False)):
            with self.subTest(text):
                self.assertEqual(check.says(word, text), hit)

    def test_c19_the_shape_of_the_card(self):
        self.voice()
        self.assertEqual(self.found("C19"), [])
        for card in ({"dialect": ""}, {"mood": "x"}, {"avoid": ["submit"]}):
            with self.subTest(card):
                self.voice(**card)
                self.assertEqual([f.level for f in self.found("C19")], ["error"])

    def test_c19_a_dialect_was_chosen_and_nobody_wrote_the_card(self):
        self.edit("board.config.json", lambda c: c["answers"].update(project={"voice_en": "simple"}))
        self.assertEqual([f.level for f in self.found("C19")], ["warning"])


class RunAndCli(Case):
    def cli(self, *args, **keys):
        return helpers.run("check", "--project", self.tmp, *args, **keys)

    def test_board_limits_the_findings(self):
        self.second_board()
        self.edit("boards/app/20-more/board.json", lambda b: b.update(summary=["TBD"]))
        self.css(".p-sample-list b{color:red}")
        self.assertEqual({f.check for f in self.found("C01", "C02")}, {"C01", "C02"})
        self.assertEqual({f.check for f in self.found("C01", "C02", boards=["app/10-sample"])}, {"C02"})
        self.base("color:var(--text-main)", "color:red")
        self.assertEqual({f.path for f in self.found("C02", boards=["app/20-more"])}, {BASE})

    def test_text_output_and_exit_codes(self):
        code, out, err = self.cli()
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.endswith("UIX-Map check: 19 checks, 0 errors, 1 warnings\n"))
        self.assertIn("R:W_UNDECIDED warning", out)
        self.css(".p-sample-list b{color:red}")
        code, out, _ = self.cli()
        self.assertEqual(code, 1)
        self.assertRegex(out, r'(?m)^C02 error %s:2 Colour "red" is written here\.' % re.escape(CSS))
        self.assertEqual(self.cli("--only", "C13")[0], 0)

    def test_json_output(self):
        self.html("الطلبات TODO")
        code, out, _ = self.cli("--json", "--only", "c01,C06", env={"PYTHONIOENCODING": "ascii"})
        data = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual((data["errors"], data["warnings"]), (1, 0))
        self.assertEqual(sorted(data["findings"][0]), ["board", "check", "level", "line", "message", "path"])
        self.assertEqual(data["notChecked"], [{"check": "C06", "reason": "no font files"}])

    def test_strict(self):
        self.edit(STRINGS, lambda s: s.update(spare="Spare"))
        self.assertEqual(self.cli()[0], 0)
        self.assertEqual(self.cli("--strict")[0], 1)
        self.edit("board.config.json", lambda c: c["checks"].update(strict=True))
        self.assertEqual(self.cli()[0], 1)

    def test_what_cannot_run_gives_2_and_no_traceback(self):
        for args in (["--board", "app/99-gone"], ["--only", "C99"]):
            code, _, err = self.cli(*args)
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)
        self.write("boards.json", "{ broken")
        code, _, err = self.cli()
        self.assertEqual(code, 2)
        self.assertIn("boards.json", err)
        self.assertNotIn("Traceback", err)
        code, _, err = helpers.run("check", "--project", tempfile.gettempdir())
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)

    def test_wrong_shapes_never_crash(self):
        """Any JSON value in any place gives findings, not an exception."""
        names = ["interfaces.json", "approvals.json", "rules/waivers.json", "data/viewports.json", STRINGS,
                 "data/fixtures/stress.en.json", "tokens/primitives.json", SEMANTIC, "tokens/type.json",
                 "tokens/space.json", "tokens/motion.json", BOARD, PAGE]
        for rel in names:
            before = uixlib.read_json(self.project.path(rel))
            for key in before:
                for wrong in (None, 7, "text", [], [3], {"a": 3}, [{"id": 5}]):
                    if rel == "interfaces.json" and not isinstance(wrong, list):
                        continue                    # a main file: exit 2, tested above
                    with self.subTest(rel=rel, key=key, wrong=wrong):
                        self.write(rel, dict(before, **{key: wrong}))
                        check.run(self.project, only=[name for name, _, _ in check.CHECKS])
            self.write(rel, before)


class RulesScript(Case):
    """check.py beside a stand-in rules.py, in a copy of the script folder."""

    def scripts(self, answer=None, code=0, err=""):
        folder = os.path.join(self.tmp, "scripts")
        os.makedirs(folder)
        for name in ("check.py", "glyphs.py", "uixlib.py"):
            shutil.copy(helpers.script(name), folder)
        if answer is not None:
            uixlib.write_text(os.path.join(folder, "rules.py"),
                              "import sys\nassert sys.argv[1:3] == ['check', '--design']\n"
                              "sys.stdout.write(%r)\nsys.stderr.write(%r)\nsys.exit(%d)\n" % (answer, err, code))
        return helpers.run(os.path.join(folder, "check.py"), "--project", self.tmp, "--json")

    def test_an_error_of_rules_py(self):
        answer = {"ok": False, "warnings": [{"code": "W_OLD", "where": "rules/lock.json", "message": "old"}], "stale": [],
                  "errors": [{"code": "E_X", "where": "rules/lock.json: CL4 @ app/10-sample", "message": "no decision"}]}
        code, out, _ = self.scripts(json.dumps(answer), 1)
        found = json.loads(out)["findings"]
        self.assertEqual(code, 1)
        self.assertEqual([(f["check"], f["level"], f["board"], f["message"]) for f in found],
                         [("R:E_X", "error", "app/10-sample", "no decision"), ("R:W_OLD", "warning", "", "old")])

    def test_rules_py_that_cannot_run(self):
        code, out, _ = self.scripts("", 4, "library is broken\nmore")
        self.assertEqual(code, 1)
        found = json.loads(out)["findings"]
        self.assertEqual([(f["check"], f["message"]) for f in found],
                         [("R:run", "rules.py could not run: library is broken")])

    def test_no_rules_py(self):
        code, out, _ = self.scripts()
        self.assertEqual(code, 0)
        self.assertIn({"check": "rules", "reason": "not checked (rules.py not present)"}, json.loads(out)["notChecked"])


if __name__ == "__main__":
    unittest.main()
