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
KINDS = ("system", "brand", "texts", "flows", "backend")
HOST = ("shell/look.js", "shell/read.js", "shell/devices.js", "shell/host.js", "shell/texts.js", "shell/spec.js", "shell/panel.js", "shell/map.js")
INSIDE = ("shell/frame.js", "shell/selfcheck.js", "shell/spot.js", "shell/pages.js")
SCRIPTS = HOST + INSIDE + ("shell/offer.js",) + tuple("templates/%s/template.js" % k for k in KINDS)
STYLES = ("shell/look.css", "shell/shell.css") + tuple("templates/%s/template.css" % k for k in KINDS)

BOARD_PLACEHOLDERS = {"TITLE", "BARLANG", "BARDIR", "SHELL_CSS", "FILTERS", "DATA", "HOST_JS"}
FRAME_PLACEHOLDERS = {"FRAME_CSS", "FONTS", "SPRITE", "FRAME_JS", "PARTS_JS"}
PAGE_ORDER = ["uix-skip", "wb", "uix-top", "uix-ctl", "uix-rule", "uix-review", "uix-menu", "uix-big", "uix-pins", "uix-ways", "uix-main", "uix-banner", "uix-head",
              "uix-note", "uix-desk", "uix-parts", "stage", "spec", "uix-foot", "uix-set", "uix-spot", "uix-say"]
OWN_LINKS = re.compile(r"'https://uixmap\.com/'")
BAR_KEYS = set("""grp.lang grp.theme grp.dev grp.scr grp.st grp.role grp.data grp.rules grp.motion grp.text grp.vision
theme.system dev.all data.normal data.long data.big data.empty data.one data.many motion.full motion.reduce text.100
text.200 vision.none vision.protan vision.deutan vision.tritan vision.achroma status.todo status.wip status.proposed
status.approved status.stale status.retired status.info stale.own stale.shared stale.tokens stale.engine stale.base stale.rule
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

    def test_the_parts_of_the_page_are_in_order(self):
        self.assertEqual(PAGE_ORDER, [value for value in Tags(self.board).values("id") if value != "uix-data"])

    def test_every_control_stands_in_a_named_group_and_nothing_hides_in_a_list(self):
        host = read("shell/host.js")
        self.assertIn("role: 'group', 'data-grp': name", host)
        self.assertIn("holder.setAttribute('aria-label', label)", host)
        order = [host.index("group('uix-%s', %s" % one) for one in (("own", "'lang'"), ("own", "'theme'"), ("own", "'size'"), ("own", "'dev'"))]
        self.assertEqual(order, sorted(order))
        for one in ("'scr'", "'st'", "'ax-'", "'rules'"):
            self.assertIn("group('uix-ctl', %s" % one, host)
        body = host[host.index("  function controls("):host.index("  function ruleText(")]
        self.assertNotIn("select", body, "the owner wants to see every choice of the design at once")

    def test_page_takes_language_and_direction_from_the_build(self):
        found = [(tag, attrs["lang"], attrs["dir"]) for tag, attrs in Tags(self.board).tags if attrs.get("dir")]
        self.assertEqual([("html", "__UIX_BARLANG__", "__UIX_BARDIR__")], found)

    def test_news_is_announced(self):
        say = [attrs for _, attrs in Tags(self.board).tags if attrs.get("id") == "uix-say"][0]
        self.assertEqual(("status", "polite"), (say["role"], say["aria-live"]))
        self.assertIn("out.add('stretched', node", read("shell/selfcheck.js"))
        self.assertRegex(read("templates/brand/template.css"), r"t-brand-img\)\{[^}]*object-fit:contain")
        self.assertIn("id: 'wb-check', role: 'status', 'aria-live': 'polite'", read("shell/host.js"))

    def test_no_id_of_the_page_is_asked_for_and_missing(self):
        text = "".join(read(rel) for rel in HOST)
        known = set(PAGE_ORDER) | {"uix-data"} | set(re.findall(r"id: '([\w-]+)'", text))
        asked = set(re.findall(r"(?:\$|getElementById)\('([\w-]+)'\)", text))
        self.assertEqual(set(), {one for one in asked if one not in known and not one.startswith("c-")})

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

    def test_two_states_that_look_the_same_are_named(self):
        said = self.run_node("alike", """
          var looks = {}, one = function (state, look, data) { var r = { device: 'p', lang: 'en', theme: 'l', screen: 's', role: '', state: state, look: look, data: data, issues: [] };
            alike(looks, r); return r.issues.map(function (i) { return i.msg; }); };
          process.stdout.write(JSON.stringify([one('default', 'a', 'normal'), one('loading', 'a', 'normal'), one('error', 'b', 'normal'), one('empty', 'a', 'empty')]));""")
        self.assertEqual(said, [[], ['the states "default" and "loading" look the same'], [], []])

    def test_a_phone_gives_the_page_less_than_its_glass(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        code = "global.window = {};" + read("shell/devices.js") + """
          var D = window.UIXDEVICES, phone = { id: 'phone-ios', label: 'iPhone', w: 402, h: 874 }, wide = Object.assign({}, phone, { w: 874, h: 402 });
          var small = function (d, runs, keys) { var r = D.roomOf(d, runs, keys); return [r.w, r.h, r.top, r.end]; };
          var bars = D.glass(phone, D.roomOf(phone, 'browser', true), false);
          process.stdout.write(JSON.stringify([small(phone, 'browser'), small(phone, 'native'), small(wide, 'native'), small(phone, 'browser', true),
            small({ id: 'phone-android', label: 'Android', w: 412, h: 915 }, 'browser'), small({ id: 'laptop', label: 'Laptop', group: 'desk', w: 1470, h: 956 }, 'browser'),
            /NaN|undefined/.test(bars), D.glass({ id: 'tv', group: 'tv', w: 1, h: 1 }, { kind: 'tv' }, false)]));"""
        done = subprocess.run([node, "-e", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(json.loads(done.stdout), [[402, 728, 62, 84], [402, 778, 62, 34], [750, 382, 0, 20], [402, 476, 62, 336],
                                                   [412, 795, 96, 24], [1470, 956, 0, 0], False, ""])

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
                text = text.replace("'https://github.com/Sajadh92/uixmap/issues/new?template=rule.yml'", "", 1) if rel == "shell/offer.js" else text    # a link the owner presses to offer a rule
                self.assertIsNone(re.search(r"https://\w", OWN_LINKS.sub("", text)), "only the footer may name an address, and only uixmap.com")
                self.assertIsNone(re.search(r"url\((?!#|'?\s*#|'data:image/)", text))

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
            if ".uix-set" in where:
                continue        # it opens from the side where its button stands, whatever the writing direction (NV36)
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
                        self.assertTrue(found.startswith(("t-%s-" % name, "is-", "uix-")))

    def test_templates_hold_no_literal_colour(self):
        for name in KINDS:
            for _, declarations, _, _ in uixlib.css_rules(read("templates/%s/template.css" % name)):
                for prop, value, _ in declarations:
                    with self.subTest(template=name, prop=prop):
                        self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl|hwb|lab|lch|oklab|oklch)a?\(")

    def test_template_classes_used_by_the_script_have_a_style(self):
        for name in KINDS:
            css, js = read("templates/%s/template.css" % name) + read("shell/look.css"), read("templates/%s/template.js" % name)
            used = set()
            for group in re.findall(r'class="([^"$]*)"', js):
                used.update(group.split())
            hooks = set(re.findall(r"querySelector(?:All)?\('\.([\w-]+)'", js))       # a name that only the script looks for
            for one in sorted(used - hooks):
                with self.subTest(template=name, cls=one):
                    self.assertIn("." + one, css)

    def test_nothing_in_the_host_is_left_to_the_browser(self):
        found = {}
        for _, selector, declarations, _ in self.rules():
            for prop, value, _ in declarations:
                found.setdefault(prop, []).append((selector, value))
        for prop in ("scrollbar-color", "scrollbar-width", "accent-color", "caret-color", "color-scheme", "cursor"):
            self.assertIn(prop, found)
        text = read("shell/shell.css") + read("shell/look.css")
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
        pairs = [(front, back, low) for front, low in (("--wb-fg", 4.5), ("--wb-muted", 4.5), ("--wb-link", 4.5), ("--wb-focus", 3), ("--wb-edge", 3))
                 for back in ("--wb-bg", "--wb-card", "--wb-soft")]
        pairs += [("--wb-on-fg", "--wb-on", 4.5), ("--wb-on", "--wb-bg", 3)]
        pairs += [("--wb-" + word, back, 4.5) for word in ("ok", "warn", "bad") for back in ("--wb-%s-bg" % word, "--wb-bg", "--wb-card")]
        pairs += [("--wb-" + part, "--wb-bg", 4.5) for part in ("start", "identity", "shared", "pages")]
        text = read("shell/look.css")
        looks = {"light": re.search(r"^\.uix-ui\{\n(.*?)^\}", text, re.S | re.M).group(1),
                 "dark": re.search(r'^:root\[data-ui="dark"\] \.uix-ui\{\n(.*?)^\}', text, re.S | re.M).group(1)}
        for look, block in looks.items():
            names = dict(re.findall(r"(--[\w-]+):(#[0-9a-f]{6})\b", block))
            for front, back, low in pairs:
                with self.subTest(look=look, front=front, back=back):
                    self.assertGreaterEqual(colour.contrast(*[uixlib.rgba_from_hex(names[n]) for n in (front, back)]), low)
        for part, start, end in re.findall(r'^\.uix-ui \[data-part="(\w+)"\]\{--_a:(#\w+);--_b:(#\w+)', text, re.M):
            for one in (start, end):
                with self.subTest(part=part, under=one):
                    self.assertGreaterEqual(colour.contrast(uixlib.rgba_from_hex("#ffffff"), uixlib.rgba_from_hex(one)), 4.5)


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
        for key in re.findall(r"\bbar\('([\w.]+)'[,)]", "".join(read(rel) for rel in HOST)):
            with self.subTest(key=key):
                self.assertIn(key, BAR_KEYS)

    @unittest.skipUnless(shutil.which("node"), "node is not on this machine")
    def test_built_in_dictionaries_have_the_same_keys(self):
        for rel in ("shell/host.js", "shell/spec.js", "shell/panel.js", "shell/map.js", "shell/pages.js") + tuple("templates/%s/template.js" % k for k in KINDS):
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
            var tool = {}, darkQuery = {}, WORDS = (%s), data = {project: {barLang: process.argv[1]}, bar: JSON.parse(process.argv[2])};
            var words = WORDS[data.project.barLang] || WORDS.en;
            %s
            process.stdout.write([1, 2, 3, 11, 0].map(n => amount('issues', n) + '|' + amount('frames', n)).join('/'));
            """ % (re.search(r"var WORDS = (\{.*?\n  \});", source, re.S).group(1),
                   source[source.index("  function fill("):source.index("  function has(")])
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

    def test_storage_has_three_keys_and_never_throws(self):
        text = read("shell/host.js")
        self.assertRegex(text, r"project: 'uixmap:' \+ data\.project\.id[,}\s]")
        self.assertRegex(text, r"board: 'uixmap:' \+ data\.project\.id \+ ':' \+ board\.id")
        self.assertRegex(text, r"tool: 'uixmap:' \+ data\.project\.id \+ ':boards'")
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
        self.assertRegex(read("shell/host.js"), r"window\.UIXHOST = \{ S: S, set: set, render: render, report: report, get data\(\)")
        for name in ("component", "template", "page", "rule", "action"):
            self.assertIn("%s: register('%s')" % (name, name), read("shell/frame.js"))
        for name in KINDS:
            self.assertIn("UIX.template('%s'" % name, read("templates/%s/template.js" % name))


if __name__ == "__main__":
    unittest.main()
