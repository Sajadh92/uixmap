"""P4 task B: the engine templates of the fluid kinds (docs/plan/build/p4-base-boards.md, 7.2).

Run: python3 -m unittest discover -s tools/tests/p4 -p 'test_templates_static.py' -v
"""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import subprocess
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

TEMPLATES = os.path.join(h.PLUGIN, "templates", "engine", "templates")
KINDS = ("brand", "texts", "flows", "backend")
NODE = shutil.which("node")
# A UIX that is just big enough to draw one template and print its HTML.
STUB = r"""
var draw, vm = require('vm'), fs = require('fs'), given = JSON.parse(fs.readFileSync(0, 'utf8'));
var esc = function (v) { return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); };
var Safe = function (text) { this.text = text; }; Safe.prototype.toString = function () { return this.text; };
var put = function (v) { return v === null || v === undefined || v === false ? '' : Array.isArray(v) ? v.map(put).join('') : v instanceof Safe ? v.text : esc(v); };
var UIX = { data: given.data, host: { board: given.board }, action: function () {}, props: function (v) { return v || {}; }, raw: function (v) { return new Safe(String(v)); },
  template: function (name, fn) { draw = fn; },
  html: function (parts) { var out = parts[0]; for (var i = 1; i < parts.length; i += 1) out += put(arguments[i]) + parts[i]; return new Safe(out); } };
var style = { length: 0, getPropertyValue: function () { return ''; } };
vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), { UIX: UIX, console: console, setTimeout: setTimeout,
  getComputedStyle: function () { return style; }, document: { documentElement: { style: style }, styleSheets: [], addEventListener: function () {}, querySelectorAll: function () { return []; } }, window: { addEventListener: function () {} } });
var asked = [], ctx = { lang: given.lang, dir: given.lang === 'en' ? 'ltr' : 'rtl', data: {}, motion: 'full', theme: 'light', t: function (k) { return k; }, n: String,
  icon: function (id) { return new Safe('<svg data-icon="' + id + '"></svg>'); },
  name: function (row) { var own = (row.titles || row.labels || row.names || {})[given.lang]; return new Safe('<bdi>' + esc(own || row.title || row.label || row.name || row.id) + '</bdi>'); }, c: function (name, props) { asked.push([name, props]); return new Safe('<b data-c="' + name + '"></b><nav aria-label="' + esc(props.label) + '"></nav>'); } };
var html = String(draw({}, ctx));
process.stdout.write(JSON.stringify({ html: html, asked: asked }));
"""


def read(kind, name):
    with open(os.path.join(TEMPLATES, kind, name), encoding="utf-8") as f:
        return f.read()


def script(kind):
    """The code with no comments and without its two word tables."""
    text = re.sub(r"/\*.*?\*/", "", read(kind, "template.js"), flags=re.S)
    return re.sub(r"  var (WORDS|SAMPLES) = \{.*?\};\n", "", text, flags=re.S)


def draw(kind, data, lang="en", board=None):
    """{"html", "asked"} of one template, drawn by node with the stand-in above."""
    run = subprocess.run([NODE, "-e", STUB, os.path.join(TEMPLATES, kind, "template.js")], capture_output=True, encoding="utf-8",
                         input=json.dumps({"data": dict(data, kind=kind), "board": board or {"title": "A board"}, "lang": lang}))
    if run.returncode:
        raise AssertionError(run.stderr)
    return json.loads(run.stdout)


class Files(unittest.TestCase):
    def test_a_link_of_the_contents_list_is_wide_enough_for_a_finger(self):
        for kind in KINDS + ("system",):
            css = read(kind, "template.css")
            wide = [body for name, body in re.findall(r"([^{}]*)\{([^{}]*)\}", css) if "-toc" in name and " a" in name]
            self.assertTrue([one for one in wide if "min-inline-size:var(--size-touch-min,44px)" in one], kind)

    def test_one_template_of_its_own_kind(self):
        for kind in KINDS:
            with self.subTest(kind=kind):
                self.assertEqual(re.findall(r"UIX\.template\('([\w-]+)'", script(kind)), [kind])
                self.assertTrue(read(kind, "template.css").strip())

    def test_classes_carry_the_name_of_the_kind(self):
        for kind in KINDS:
            names = set(re.findall(r"\.([a-z][\w-]*)", re.sub(r"/\*.*?\*/|\{[^{}]*\}", " ", read(kind, "template.css"), flags=re.S)))
            self.assertTrue(names)
            self.assertEqual([one for one in sorted(names) if not one.startswith("t-%s-" % kind)], [], kind)

    def test_no_colour_and_no_side_is_written(self):
        for kind in KINDS:
            css = re.sub(r"/\*.*?\*/", "", read(kind, "template.css"), flags=re.S)
            for text in (css, script(kind)):
                with self.subTest(kind=kind):
                    self.assertEqual(re.findall(r"#[0-9a-fA-F]{3,8}\b(?!-)|\b(?:rgba?|hsla?|oklch|lab)\(", text), [])
            self.assertEqual(re.findall(r"[;{\s](?:left|right|(?:margin|padding|border)-(?:left|right))\s*:", css), [])
            self.assertEqual(re.findall(r"text-align\s*:\s*(?:left|right)|float\s*:", css), [])

    def test_no_sentence_outside_the_word_table(self):
        for kind in KINDS:
            code = re.sub(r"\$\{[^{}`]*\}", " ", script(kind))
            texts = re.findall(r">([^<>`$={};]+)<", code) + re.findall(r"'([^'\n]*)'", code)
            found = [one for one in texts if re.fullmatch(r"\s*[A-Za-z][A-Za-z,.]*(?:\s+[A-Za-z,.]+){2,}\s*", one)]
            self.assertEqual(found, [], kind)


@unittest.skipUnless(NODE, "node is not installed")
class System(unittest.TestCase):
    PART = {"name": "button", "variants": ["primary"], "states": ["default", "disabled"], "native": {},
            "a11y": {"role": "button-role", "name": "the-label", "keys": [{"key": "Enter", "does": "press-it"}]}}

    def draw(self, part, lang="en", **more):
        data = {"sections": ["DS-10"], "components": [part], "themes": [], "langs": [], "boards": []}
        return draw("system", dict(data, **more), lang)

    def test_role_and_keys_are_shown(self):
        for lang in ("en", "ar"):
            page = self.draw(self.PART, lang)["html"]
            for word in ("button-role", "the-label", "Enter", "press-it"):
                self.assertIn(word, page)

    def test_mark_of_a_starter_that_nobody_changed(self):
        sha = "a" * 64
        fresh = self.draw(dict(self.PART, starter={"name": "button", "sha": sha, "unchanged": True}))["html"]
        changed = self.draw(dict(self.PART, starter={"name": "button", "sha": sha, "unchanged": False}))["html"]
        own = self.draw(self.PART)["html"]
        self.assertIn("t-system-tag", fresh)
        self.assertNotIn("t-system-tag", changed)
        self.assertNotIn("t-system-tag", own)

    def test_each_sample_has_its_own_id(self):
        asked = self.draw(dict(self.PART, variants=["primary", "quiet"]))["asked"]
        ids = [props["id"] for _, props in asked]
        self.assertEqual(len(asked), 3)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertFalse([one for one in ids if re.search(r"\s", one)])

    def test_what_can_open_is_drawn_open(self):
        asked = self.draw(dict(self.PART, name="dialog", variants=["question", "danger"], states=["default", "open", "loading"]))["asked"]
        self.assertEqual([(props["variant"], props["state"]) for _, props in asked],
                         [("question", "open"), ("danger", "open"), ("question", "loading")])

    def test_a_sample_brings_its_own_data(self):
        part = dict(self.PART, name="table", sample={"caption": "Tools", "columns": [{"key": "a"}], "rows": [{"a": 1}]})
        for _, props in self.draw(part)["asked"]:
            self.assertEqual((props["caption"], props["columns"], props["rows"]), ("Tools", [{"key": "a"}], [{"a": 1}]))

    def test_each_landmark_of_a_sample_has_a_name_of_its_own(self):
        part = dict(self.PART, name="nav-menu", variants=["side", "narrow"], sample={"label": "Main menu"})
        names = re.findall('<nav aria-label="(Main menu[^"]*)"', self.draw(part)["html"])
        self.assertEqual(names, ["Main menu", "Main menu · 2", "Main menu · 3"])

    def test_every_icon_says_if_it_turns_around(self):
        icons = [{"id": "back", "mirrors": True}, {"id": "clock", "mirrors": False}, {"id": "new", "mirrors": None}]
        page = self.draw(self.PART, sections=["DS-11"], icons=icons)["html"]
        found = {name: state for state, name in re.findall(r'data-turns="(\w+)"[^>]*>.*?dir="ltr">([\w-]+)<', page, re.S)}
        self.assertEqual(found, {"back": "yes", "clock": "no", "new": "open"})
        self.assertEqual(len(re.findall('data-icon="back"', page)), 1 + len(re.findall('data-icon="clock"', page)))
        for lang in ("en", "ar"):
            self.assertIn("DS-11", self.draw(self.PART, lang, sections=[], icons=icons)["html"])
        self.assertNotIn("data-turns", self.draw(self.PART, sections=["DS-11"], icons=[])["html"])


@unittest.skipUnless(NODE, "node is not installed")
class Texts(unittest.TestCase):
    def limited(self, limits):
        keys = ("c.desk.late", "c.desk.late-count", "c.desk.late.named", "c.desk")
        page = draw("texts", {"strings": {"en": dict.fromkeys(keys, "a text of many letters")}, "langs": [{"id": "en", "label": "English", "dir": "ltr"}],
                              "texts": {"limits": limits}})["html"]
        cards = re.findall(r'<article.*?<h3 dir="ltr">([^<]*)</h3>(.*?)</article>', page, re.S)
        self.assertEqual(len(cards), len(keys))
        return sorted(key for key, body in cards if "t-texts-bad" in body)

    def test_a_limit_matches_whole_parts_between_dots(self):
        self.assertEqual(self.limited({"c.desk.late": {"chars": 5}}), ["c.desk.late", "c.desk.late.named"])
        self.assertEqual(self.limited({"c.desk.late.": {"chars": 5}}), ["c.desk.late", "c.desk.late.named"])

    def test_the_closest_limit_counts(self):
        self.assertEqual(self.limited({"c.desk": {"chars": 5}, "c.desk.late": {"chars": 90}}), ["c.desk", "c.desk.late-count"])


@unittest.skipUnless(NODE, "node is not installed")
class Names(unittest.TestCase):
    """Names of boards, screens, states and roles in the language of the page."""
    BOARD = {"title": "Journeys", "titles": {"ar": "TITLE-AR"}}
    FLOWS = {"flows": {
        "flows": [{"id": "find", "title": "Find", "role": "viewer", "steps": [{"id": "s1", "board": "app/10-a", "screen": "list", "state": "empty", "end": True}]}],
        "roles": [{"id": "viewer", "label": "Helper", "labels": {"ar": "ROLE-AR"}}],
        "targets": {"app/10-a": {"file": "a.html", "title": "Tools", "titles": {"ar": "BOARD-AR"}, "screens": [
            {"id": "list", "label": "The list", "labels": {"ar": "SCREEN-AR"}, "states": [{"id": "empty", "label": "Nothing yet", "labels": {"ar": "STATE-AR"}}]}]}}}}

    def test_the_journeys(self):
        page = draw("flows", self.FLOWS, "ar", self.BOARD)["html"]
        for name in ("TITLE-AR", "BOARD-AR", "SCREEN-AR", "STATE-AR", "ROLE-AR"):
            self.assertIn(name, page)
        for name in ("Journeys", "Tools", "The list", "Nothing yet", "Helper", "viewer"):
            self.assertNotIn(name, page)

    def test_a_missing_language_shows_the_plain_name(self):
        page = draw("flows", self.FLOWS, "ckb", self.BOARD)["html"]
        for name in ("Journeys", "Tools", "The list", "Nothing yet", "Helper"):
            self.assertIn(name, page)

    def test_the_index_and_the_texts(self):
        boards = [{"id": "app/10-a", "title": "Tools", "titles": {"ar": "BOARD-AR"}, "interfaceName": "Desk", "interfaceNames": {"ar": "SIDE-AR"}},
                  {"id": "app/20-b", "title": "Form", "needs": ["app/10-a"], "titles": {"ar": "FORM-AR"}, "status": "approved", "effective": "stale",
                   "stale": {"reason": "base", "from": "app/10-a"}}]
        page = draw("index", {"boards": boards}, "ar", self.BOARD)["html"]
        self.assertEqual(page.count("BOARD-AR"), 3)
        self.assertIn("SIDE-AR", page)
        self.assertNotRegex(page, "Tools|Desk|Form|&lt;bdi")
        self.assertIn("TITLE-AR", draw("texts", {"strings": {}}, "ar", self.BOARD)["html"])


if __name__ == "__main__":
    unittest.main()
