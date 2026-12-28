"""Static checks of the board shell and the engine templates (p1-engine.md section 4).

What only a browser can show is in P1-BROWSER.md.
"""
import html.parser
import json
import os
import re
import shutil
import subprocess
import unittest

import p1_helpers as h
import uixlib

ENGINE = os.path.join(h.PLUGIN, "templates", "engine")
SHELL = os.path.join(ENGINE, "shell")
KINDS = ("index", "system", "brand", "texts", "flows", "backend")
SCRIPTS = ("shell/host.js", "shell/spec.js", "shell/frame.js", "shell/selfcheck.js") + tuple("templates/%s/template.js" % k for k in KINDS)
STYLES = ("shell/shell.css",) + tuple("templates/%s/template.css" % k for k in KINDS)

BOARD_PLACEHOLDERS = {"TITLE", "BARLANG", "BARDIR", "SHELL_CSS", "FILTERS", "DATA", "HOST_JS"}
FRAME_PLACEHOLDERS = {"FRAME_CSS", "FONTS", "SPRITE", "FRAME_JS", "PARTS_JS"}
BAR_ORDER = ["wb-title", "wb-name", "wb-meta", "c-lang", "c-theme", "c-dev", "c-scr", "c-st", "wb-axes", "c-rules",
             "c-boards", "c-motion", "c-text", "c-vision", "wb-check", "wb-badge", "wb-copy", "wb-all", "wb-print",
             "uix-banner", "uix-note", "stage", "spec", "uix-summary"]
ROW_ORDER = ["scr", "st", "axes", "rules", "boards", "check"]
GROUP_ORDER = ["lang", "theme", "dev", "scr", "st", "rules", "motion", "text", "vision"]
BAR_KEYS = set("""grp.lang grp.theme grp.dev grp.scr grp.st grp.role grp.data grp.rules grp.motion grp.text grp.vision
theme.system dev.all data.normal data.long data.big data.empty data.one data.many motion.full motion.reduce text.100
text.200 vision.none vision.protan vision.deutan vision.tritan vision.achroma status.todo status.wip status.proposed
status.approved status.stale status.retired stale.own stale.shared stale.tokens stale.engine stale.base stale.rule
check.ok check.issues check.frames check.copy check.copied check.all check.unseen check.unmeasured check.select
banner.draft nav.index nav.twin meta.demo step print print.unsigned sign.name sign.date font.withheld native.unchecked
starter.unchanged""".split())
SIDES = re.compile(r"(^|-)(left|right)($|-)")
SIDE_VALUES = {"float", "clear", "text-align", "caption-side", "background-position", "transform-origin", "object-position"}


def read(rel):
    with open(os.path.join(ENGINE, *rel.split("/")), encoding="utf-8") as fh:
        return fh.read()


def placeholders(text):
    return set(re.findall(r"__UIX_([A-Z_]+)__", text))


class Tags(html.parser.HTMLParser):
    """Start tags in order, as (tag, attributes)."""

    def __init__(self, text):
        super().__init__()
        self.tags = []
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def values(self, name):
        return [attrs[name] for _, attrs in self.tags if attrs.get(name) is not None]


class Pages(unittest.TestCase):
    def setUp(self):
        self.board, self.frame = read("shell/board.html"), read("shell/frame.html")

    def test_placeholders_are_exactly_those_of_the_build(self):
        self.assertEqual(BOARD_PLACEHOLDERS, placeholders(self.board))
        self.assertEqual(FRAME_PLACEHOLDERS, placeholders(self.frame))
        for rel in SCRIPTS + STYLES + ("shell/filters.svg", "shell/bar.en.json", "shell/bar.ar.json"):
            with self.subTest(file=rel):
                self.assertEqual(set(), placeholders(read(rel)))

    def test_bar_ids_rows_and_groups_are_in_order(self):
        tags = Tags(self.board)
        ids = [value for value in tags.values("id") if value != "uix-data"]
        self.assertEqual(BAR_ORDER, ids)
        self.assertEqual(ROW_ORDER, tags.values("data-row"))
        self.assertEqual(GROUP_ORDER, tags.values("data-grp"))

    def test_the_boards_and_the_checks_share_one_line_that_never_grows(self):
        last = self.board[self.board.index('class="wb-last"'):]
        self.assertLess(last.index('id="c-boards"'), last.index('id="wb-check"'))
        self.assertGreater(self.board.index('class="wb-last"'), self.board.index('id="c-rules"'))
        nav = " ".join(re.findall(r"\.wb-(?:nav|list)\{([^}]*)\}", read("shell/shell.css")))
        self.assertIn("overflow-x:auto", nav)
        self.assertNotIn("flex-wrap:wrap", nav)

    def test_page_and_bar_take_language_and_direction_from_the_build(self):
        found = {tag: attrs for tag, attrs in Tags(self.board).tags if attrs.get("dir")}
        self.assertEqual({"html", "div"}, set(found))
        for attrs in found.values():
            self.assertEqual(("__UIX_BARLANG__", "__UIX_BARDIR__"), (attrs["lang"], attrs["dir"]))

    def test_the_badge_is_announced(self):
        check = [attrs for _, attrs in Tags(self.board).tags if attrs.get("id") == "wb-check"][0]
        self.assertEqual(("status", "polite"), (check["role"], check["aria-live"]))

    def test_the_data_script_is_not_run(self):
        data = [attrs for tag, attrs in Tags(self.board).tags if tag == "script" and attrs.get("id") == "uix-data"]
        self.assertEqual(["application/json"], [attrs["type"] for attrs in data])
        self.assertLess(self.board.index("__UIX_DATA__"), self.board.index("__UIX_HOST_JS__"))

    def test_one_vision_filter_per_choice(self):
        ids = set(re.findall(r'<filter id="uix-cb-([a-z]+)"', read("shell/filters.svg")))
        choices = {key.split(".")[1] for key in BAR_KEYS if key.startswith("vision.")} - {"none"}
        self.assertEqual(choices, ids)


class CheckAll(unittest.TestCase):
    def run_node(self, name, tail):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with open(os.path.join(SHELL, "host.js"), encoding="utf-8") as handle:
            text = handle.read()
        start = text.index("  function %s(" % name)
        body = text[start:text.index("\n  }\n", start) + 5]
        done = subprocess.run([node, "-e", body + tail], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_the_limit_never_cuts_a_language_a_theme_or_a_state(self):
        order = self.run_node("spread", """
          var list = [];
          ['en', 'ar'].forEach(function (lang) { ['light', 'dark'].forEach(function (theme) {
            for (var st = 0; st < 29; st += 1) ['a', 'b'].forEach(function (role) { ['x', 'y', 'z'].forEach(function (kind) {
              list.push({ lang: lang, theme: theme, scr: 's', st: st, ax: { role: role, data: kind } }); }); }); }); });
          process.stdout.write(JSON.stringify(spread(list)));""")
        self.assertEqual(len(order), 696)
        self.assertEqual(len({json.dumps(one, sort_keys=True) for one in order}), 696, "a view was lost or came twice")
        cut = order[:200]
        self.assertEqual(len({(one["lang"], one["theme"], one["st"]) for one in cut}), 2 * 2 * 29)
        self.assertEqual({one["st"] for one in order[:29]}, set(range(29)), "every state comes before any state comes twice")
        self.assertEqual(len({(one["lang"], one["theme"]) for one in order[:29]}), 4)
        self.assertEqual(len({(one["ax"]["role"], one["ax"]["data"]) for one in cut}), 4)

    def test_a_screen_without_the_first_role_is_not_left_to_the_end(self):
        order = self.run_node("spread", """
          var list = [], add = function (scr, role) { for (var st = 0; st < 3; st += 1)
            list.push({ lang: 'en', theme: 'light', scr: scr, st: st, ax: { role: role } }); };
          add('a', 'owner'); add('a', 'guest'); add('b', 'guest');
          process.stdout.write(JSON.stringify(spread(list)));""")
        self.assertEqual({(one["scr"], one["st"]) for one in order[:6]}, {(s, n) for s in "ab" for n in range(3)})

    def test_one_line_for_a_fault_that_many_views_show(self):
        lines = self.run_node("grouped", """
          process.stdout.write(JSON.stringify(grouped(['tablet | en light | a/b | - normal | cut | p.x | outside',
            'tablet | ar dark | a/b | - normal | cut | p.x | outside', 'tablet | en light | a/b | - normal | scroll | html | 837 px'])));""")
        self.assertEqual(lines, ["cut | p.x | outside (x2, first: tablet, en light, a/b, - normal)",
                                 "scroll | html | 837 px (x1, first: tablet, en light, a/b, - normal)"])


class RuleLanguage(unittest.TestCase):
    def test_a_rule_is_shown_in_the_language_of_the_bar(self):
        with open(os.path.join(SHELL, "spec.js"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("inBarLang(data, rule)", text)
        self.assertNotIn("rule.ar || rule.text", text, "an English board showed the rules in Arabic")


class SelfContained(unittest.TestCase):
    def test_nothing_is_loaded_from_outside(self):
        for rel in SCRIPTS + STYLES + ("shell/board.html", "shell/frame.html", "shell/filters.svg"):
            text = read(rel)
            with self.subTest(file=rel):
                for word in ("fetch(", "XMLHttpRequest", "import(", "@import", 'type="module"', "<link", "src=", "WebSocket", "http:"):
                    self.assertNotIn(word, text)
                self.assertIsNone(re.search(r"^\s*(import|export)\s", text, re.M))
                self.assertIsNone(re.search(r"https://\w", text))
                self.assertIsNone(re.search(r"url\((?!#|'?\s*#)", text))

    def test_scripts_cannot_end_their_own_element(self):
        for rel in SCRIPTS:
            with self.subTest(file=rel):
                self.assertNotRegex(read(rel).lower(), r"</script|<!--")

    def test_files_stay_small(self):
        for folder, _, names in os.walk(ENGINE):
            if "questions-board" in folder:
                continue
            for name in names:
                with self.subTest(file=name):
                    self.assertLess(os.path.getsize(os.path.join(folder, name)), 256 * 1024)


class Styles(unittest.TestCase):
    def rules(self):
        for rel in STYLES:
            for selector, declarations, stack, line in uixlib.css_rules(read(rel)):
                yield "%s:%d %s" % (rel, line, selector), selector, declarations, stack

    def test_only_logical_sides(self):
        for where, _, declarations, _ in self.rules():
            for prop, value, _ in declarations:
                with self.subTest(at=where, prop=prop):
                    self.assertIsNone(SIDES.search(prop))
                    if prop in SIDE_VALUES:
                        self.assertNotRegex(value, r"\b(left|right)\b")
                    self.assertNotEqual("direction", prop)

    def test_template_classes_have_their_prefix(self):
        for name in KINDS:
            text = read("templates/%s/template.css" % name)
            for selector, _, _, _ in uixlib.css_rules(text):
                for found in re.findall(r"\.([a-zA-Z][\w-]*)", selector):
                    with self.subTest(template=name, cls=found):
                        self.assertTrue(found.startswith(("t-%s-" % name, "is-")))

    def test_templates_hold_no_literal_colour(self):
        for name in KINDS:
            for _, declarations, _, _ in uixlib.css_rules(read("templates/%s/template.css" % name)):
                for prop, value, _ in declarations:
                    with self.subTest(template=name, prop=prop):
                        self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl|hwb|lab|lch|oklab|oklch)a?\(")

    def test_template_classes_used_by_the_script_have_a_style(self):
        for name in KINDS:
            css, js = read("templates/%s/template.css" % name), read("templates/%s/template.js" % name)
            used = set()
            for group in re.findall(r'class="([^"$]*)"', js):
                used.update(group.split())
            for one in sorted(used):
                with self.subTest(template=name, cls=one):
                    self.assertIn("." + one, css)

    def test_nothing_in_the_host_is_left_to_the_browser(self):
        found = {}
        for _, selector, declarations, _ in self.rules():
            for prop, value, _ in declarations:
                found.setdefault(prop, []).append((selector, value))
        for prop in ("scrollbar-color", "scrollbar-width", "accent-color", "caret-color", "color-scheme", "cursor"):
            self.assertIn(prop, found)
        text = read("shell/shell.css")
        for part in ("::selection", ":focus-visible", "::-webkit-scrollbar-thumb", "button:disabled"):
            self.assertIn(part, text)

    def test_less_motion_stops_every_transition(self):
        rules = list(uixlib.css_rules(read("shell/shell.css")))
        moving = [r for r in rules if any(p.startswith(("transition", "animation")) for p, _, _ in r[1])]
        still = [r for r in moving if any("prefers-reduced-motion" in one for one in r[2])]
        self.assertGreater(len(moving), len(still))
        self.assertTrue(any("none!important" in v.replace(" ", "") for r in still for p, v, _ in r[1] if p == "transition"))

    def test_bar_colours_can_be_read(self):
        try:
            import colour
        except ImportError:
            self.skipTest("colour.py is not written yet")
        pairs = [("--wb-fg", "--wb-bg", 4.5), ("--wb-muted", "--wb-bg", 4.5), ("--wb-link", "--wb-bg", 4.5),
                 ("--wb-on-fg", "--wb-on", 4.5), ("--wb-fg", "--wb-soft", 4.5), ("--wb-bg", "--wb-line", 3),
                 ("--wb-line", "--wb-bg", 3), ("--wb-on", "--wb-bg", 3), ("--wb-focus", "--wb-bg", 3),
                 ("--wb-ok", "--wb-bg", 4.5), ("--wb-bad", "--wb-bg", 4.5), ("--wb-warn", "--wb-bg", 3)]
        pairs += [(front, back, low) for front, low in (("--wb-fg", 4.5), ("--wb-muted", 4.5), ("--wb-link", 4.5), ("--wb-focus", 3),
                                                        ("--wb-bad", 4.5), ("--wb-ok", 4.5))
                  for back in ("--uix-stage", "--uix-card")]
        screen, paper = [dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{6})\b", block))
                         for block in re.findall(r"^\.uix-host(?:\[data-print\])?\{\n(.*?)^\}", read("shell/shell.css"), re.S | re.M)[:2]]
        for look, names in (("screen", screen), ("paper", paper)):
            for front, back, low in pairs:
                if look == "paper" and back == "--wb-soft" or (front, back) == ("--wb-bg", "--wb-line") and look == "paper":
                    continue            # hover and pressed looks of the bar, which is not on paper
                with self.subTest(look=look, front=front, back=back):
                    self.assertGreaterEqual(colour.contrast(*[uixlib.rgba_from_hex(names[n]) for n in (front, back)]), low)


class Words(unittest.TestCase):
    def test_bar_files_have_exactly_the_keys_of_the_contract(self):
        for lang in ("en", "ar"):
            words = json.loads(read("shell/bar.%s.json" % lang))
            with self.subTest(lang=lang):
                self.assertEqual(BAR_KEYS, set(words))
                self.assertEqual([], [key for key, text in words.items() if not str(text).strip()])

    def test_arabic_words_are_arabic(self):
        """One Arabic word for each thing: the same words as on the questions board."""
        loans = re.compile("بورد|توكن|ثيم|ماوس|الكود|كارد|موبايل|سكرين|متقاعد")
        for folder, _, names in os.walk(ENGINE):
            for name in names:
                if name.endswith((".js", ".json", ".html")):
                    with open(os.path.join(folder, name), encoding="utf-8") as fh:
                        self.assertEqual(loans.findall(fh.read()), [], name)

    def test_both_languages_use_the_same_variables(self):
        en, ar = json.loads(read("shell/bar.en.json")), json.loads(read("shell/bar.ar.json"))
        for key in en:
            with self.subTest(key=key):
                self.assertEqual(sorted(re.findall(r"\{\w+\}", en[key])), sorted(re.findall(r"\{\w+\}", ar[key])))

    def test_no_em_dash_in_any_text(self):
        for rel in SCRIPTS + ("shell/bar.en.json", "shell/bar.ar.json", "shell/board.html", "shell/frame.html"):
            with self.subTest(file=rel):
                self.assertNotRegex(read(rel), "[\u2013\u2014]")

    def test_scripts_only_ask_for_bar_words_that_exist(self):
        for key in re.findall(r"\bbar\('([\w.]+)'[,)]", read("shell/host.js")):
            with self.subTest(key=key):
                self.assertIn(key, BAR_KEYS)

    @unittest.skipUnless(shutil.which("node"), "node is not on this machine")
    def test_built_in_dictionaries_have_the_same_keys(self):
        for rel in ("shell/host.js", "shell/spec.js") + tuple("templates/%s/template.js" % k for k in KINDS):
            source = re.search(r"var WORDS = (\{.*?\n  \});", read(rel), re.S).group(1)
            # Plural forms differ per language, so a noun counts once and its variables are left out.
            script = ("const w=(%s);const p=/_(one|two|few|many|other)$/;"
                      "const k=o=>[...new Set(Object.keys(o).map(n=>n.replace(p,'_')))].sort().join();"
                      "const v=o=>Object.entries(o).filter(([n])=>!p.test(n)).map(([n,t])=>n+(String(t).match(/\\{\\w+\\}/g)||[]).sort()).sort().join();"
                      "process.exit(k(w.en)===k(w.ar)&&v(w.en)===v(w.ar)?0:1)" % source)
            with self.subTest(file=rel):
                self.assertEqual(0, subprocess.run(["node", "-e", script]).returncode)


    @unittest.skipUnless(shutil.which("node"), "node is not on this machine")
    def test_counts_agree_with_their_noun(self):
        source = read("shell/host.js")
        script = """
            const WORDS = (%s), data = {project: {barLang: process.argv[1]}, bar: JSON.parse(process.argv[2])};
            const words = WORDS[data.project.barLang] || WORDS.en;
            %s
            process.stdout.write([1, 2, 3, 11, 0].map(n => amount('issues', n) + '|' + amount('frames', n)).join('/'));
            """ % (re.search(r"var WORDS = (\{.*?\n  \});", source, re.S).group(1),
                   source[source.index("  function fill("):source.index("  function el(")])
        said = {}
        for lang, words in (("en", "en"), ("ar", "ar"), ("xx", "en")):
            bar = read("shell/bar.%s.json" % words)
            if lang == "xx":        # a project with its own bar words: they are used for every number
                bar = json.dumps({"check.issues": "I{n}", "check.frames": "F{n}"})
            done = subprocess.run(["node", "-e", script, lang, bar], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(0, done.returncode, done.stderr.decode("utf-8"))
            said[lang] = [pair.split("|") for pair in done.stdout.decode("utf-8").split("/")]
        self.assertEqual([["1 issue", "1 frame"], ["2 issues", "2 frames"]], said["en"][:2])
        self.assertEqual(["مشكلة واحدة", "إطار واحد"], said["ar"][0])
        self.assertEqual(5, len({frames for _, frames in said["ar"]}))
        self.assertEqual([["I1", "F1"], ["I2", "F2"]], said["xx"][:2])


class Scripts(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node is not on this machine")
    def test_every_script_parses(self):
        for rel in SCRIPTS:
            with self.subTest(file=rel):
                done = subprocess.run(["node", "--check", os.path.join(ENGINE, *rel.split("/"))], stderr=subprocess.PIPE)
                self.assertEqual(0, done.returncode, done.stderr.decode("utf-8"))

    def test_storage_has_two_keys_and_never_throws(self):
        text = read("shell/host.js")
        self.assertRegex(text, r"project: 'uixmap:' \+ data\.project\.id[,}\s]")
        self.assertRegex(text, r"board: 'uixmap:' \+ data\.project\.id \+ ':' \+ board\.id")
        for found in re.finditer(r"(local|session)Storage\.", text):
            before = text[:found.start()]
            with self.subTest(at=before.count("\n") + 1):
                self.assertGreater(before.rfind("try {"), before.rfind("catch ("))

    def test_messages_are_only_taken_from_the_known_window(self):
        self.assertIn("contentWindow === event.source", read("shell/host.js"))
        self.assertIn("event.source !== window.parent", read("shell/frame.js"))
        for rel in ("shell/host.js", "shell/frame.js"):
            self.assertIn(".uix !== 1", read(rel))

    def test_public_names_of_the_contract_exist(self):
        self.assertRegex(read("shell/host.js"), r"window\.UIXHOST = \{ S: S, set: set, render: render, report: report, data: data \}")
        for name in ("component", "template", "page", "rule", "action"):
            self.assertIn("%s: register('%s')" % (name, name), read("shell/frame.js"))
        for name in KINDS:
            self.assertIn("UIX.template('%s'" % name, read("templates/%s/template.js" % name))


if __name__ == "__main__":
    unittest.main()
