"""Checks of the questions board template: static rules, the pure JS block in node, and the way back through questions.py."""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "plugins" / "uixmap" / "scripts"
FOLDER = ROOT / "plugins" / "uixmap" / "templates" / "engine" / "questions-board"
HTML = (FOLDER / "board.html").read_text(encoding="utf-8")
UI = {lang: json.loads((FOLDER / ("ui.%s.json" % lang)).read_text(encoding="utf-8")) for lang in ("en", "ar")}
PURE = re.search(r"/\*UXQ-PURE-START\*/(.*?)/\*UXQ-PURE-END\*/", HTML, re.S)
SCRIPT_BLOCKS = [block for block in re.findall(r"<script>(.*?)</script>", HTML, re.S) if "__UXQ_" not in block]
NODE = shutil.which("node")
REQUIRED_UI = ("home lead copy copied copy_failed reset undo change recommended unanswered text_label text_wins ready missing_title "
               "same_for_all storage_off detected imported use_this current effect_review effect_rebuild effect_none theme").split()


def css():
    return "\n".join(re.findall(r"<style>(.*?)</style>", HTML, re.S))


def option(key, label=None, **more):
    return dict({"key": key, "label": label or key.title()}, **more)


def per(recommended, preselect=True, **more):
    return dict({"recommended": recommended, "why": "A reason.", "evidence": "",
                 "preselect": preselect, "detected": False, "tags_always": {}, "current": None,
                 "imported": None, "effect": None}, **more)


def question(code, kind, options, answers, **more):
    return dict({"code": code, "round": code[0], "kind": kind, "per_interface": "*" not in answers, "ask": True,
                 "config": "", "title": "Title " + code, "external": False,
                 "options": options,
                 "text": {"allowed": True, "placeholder": "Write"}, "show_if": None, "per": answers}, **more)


def board():
    """A small board with one question of every sort."""
    return {
        "v": 1, "project": "souq", "set": "main", "rev": 3, "lang": "ar", "dir": "rtl", "title": "أسئلة",
        "ui": UI["ar"], "interfaces": [{"id": "shop", "name": "المتجر"}, {"id": "desk", "name": "Desk | back"}],
        "rounds": [{"id": "A", "title": "البداية", "note": ""}, {"id": "F", "title": "المساعدة", "note": ""}],
        "questions": [
            question("A1", "one", [option("calm", "هادئ"), option("rich", "غني (جدا)")],
                     {"shop": per(["calm"]), "desk": per(["calm"], preselect=False)}, title="النمط"),
            question("A2", "many", [option("phone"), option("tv")], {"shop": per(["phone"]), "desk": per(["tv"])}),
            question("A3", "one", [option("shared"), option("split")],
                     {"shop": per(["shared"], preselect=False), "desk": per(["shared"], preselect=False)},
                     show_if={"q": "A2", "has_any": ["phone"]}),
            question("A4", "many", [option("ar", "عربي"), option("en", "English")],
                     {"*": per(["ar", "en"], detected=True, evidence="src/ar.json:1")}, ask=False),
            question("F1", "one", [option("connect", external=True), option("skip")],
                     {"*": per(["connect"], preselect=False)}, external=True),
        ],
        "conflicts": [{"id": "K1", "level": "conflict", "text": "No",
                       "if": {"all": [{"q": "A1", "is": "rich"}, {"q": "A2", "has_any": ["tv"]}]}}],
    }


def run_js(code, *values):
    """Run the pure block alone, with only TextEncoder in reach, and return the value of the expression."""
    program = ("const vm=require('vm'),v=JSON.parse(require('fs').readFileSync(0,'utf8'));"
               "const box=vm.createContext({TextEncoder,v});"
               "vm.runInContext(v.pure,box);console.log(vm.runInContext('JSON.stringify('+v.code+')',box))")
    done = subprocess.run([NODE, "-e", program], input=json.dumps({"pure": PURE.group(1), "code": code, "x": values}),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", timeout=30)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def entry(options=(), text="", by="user"):
    return {"o": list(options), "t": text, "by": by}


def answers_of(text):
    """{id: answer part} of a copied text."""
    rows = [line.split(" | ", 2) for line in text.splitlines() if " | " in line]
    return {row[0]: row[2] for row in rows}


class Static(unittest.TestCase):
    def test_places_for_the_build(self):
        for place in ('<script type="application/json" id="uxq-data">/*__UXQ_DATA__*/</script>',
                      '<style id="uxq-tokens">/*__UXQ_TOKENS__*/</style>', "<script>/*__UXQ_LOOK__*/</script>"):
            self.assertEqual(HTML.count(place), 1, place)
        self.assertEqual(len(re.findall(r"__UXQ_\w+?__", HTML)), 3)
        self.assertIsNotNone(PURE)

    def test_one_file_without_network(self):
        self.assertEqual(re.findall(r"https?://[^\s\"']+", HTML), ["https://uixmap.com/"], "only the line at the foot")
        for word in ("src=", "<link", 'type="module"', "@import", "url(", "fetch(", "import(", "XMLHttpRequest"):
            self.assertNotIn(word, HTML)
        self.assertLess(len(HTML.encode("utf-8")), 256 * 1024)

    def test_no_text_can_become_markup(self):
        for word in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
            self.assertNotIn(word, HTML)

    def test_css_works_in_both_directions(self):
        self.assertEqual(re.findall(r"(?<![\w])(?:left|right)\b", css()), [])
        physical = r"(?:margin|padding|border)-(?:top|bottom)|(?<![\w-])(?:top|bottom|width|height|min-width|max-height)\s*:"
        rules = re.sub(r"@media[^{]*\{", "", css())
        self.assertEqual(re.findall(physical, rules), [])

    def test_the_colours_are_those_of_uixmap(self):
        """One look on every page of UIX-Map: a colour of its own here would be a second one."""
        self.assertEqual(set(re.findall(r"#[0-9a-fA-F]{3,8}\b", css())) - {"#000000"}, set())

    def test_one_page_without_steps(self):
        """Notes 5 and 11: nothing is behind a next button, and no list has to be opened first."""
        for word in ("<select", '"select"', "step", "<details", '"details"'):
            self.assertNotIn(word, HTML)

    def test_states_and_preferences(self):
        for word in ('role="status"', '"fieldset"', '"legend"', "prefers-color-scheme:dark", "prefers-reduced-motion:no-preference",
                     "forced-colors:active", ":focus-visible", "::placeholder", "appearance:none"):
            self.assertIn(word, HTML)

    def test_storage_is_always_inside_try(self):
        uses = [line for line in HTML.splitlines() if "localStorage" in line]
        self.assertTrue(uses)
        for line in uses:
            self.assertRegex(line, r"try \{.*localStorage")


class Texts(unittest.TestCase):
    def test_same_keys_and_places_to_fill(self):
        self.assertEqual(list(UI["en"]), list(UI["ar"]))
        self.assertEqual([key for key in REQUIRED_UI if not UI["en"].get(key)], [])
        for key, text in UI["en"].items():
            if key != "v":
                self.assertTrue(UI["ar"][key].strip(), key)
                self.assertEqual(sorted(re.findall(r"\{\w+\}", text)), sorted(re.findall(r"\{\w+\}", UI["ar"][key])), key)

    def test_every_text_the_page_asks_for_exists(self):
        used = set(re.findall(r'\bt\("(\w+)"', HTML)) - {"theme_", "effect_"}
        self.assertTrue(used)
        self.assertEqual(sorted(used - set(UI["en"])), [])

    def test_no_long_dashes(self):
        for lang, texts in UI.items():
            for key, text in texts.items():
                self.assertNotRegex(str(text), "[\u2013\u2014]", "%s %s" % (lang, key))


@unittest.skipUnless(NODE, "node is not installed")
class PureBlock(unittest.TestCase):
    def serialize(self, answers=None, data=None):
        return run_js("UXQ.serialize(v.x[0],v.x[1])", data or board(), {"a": answers or {}})

    def test_all_scripts_parse(self):
        for block in SCRIPT_BLOCKS:
            done = subprocess.run([NODE, "--check", "-"], input=block, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  encoding="utf-8", timeout=30)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_untouched_board(self):
        text = self.serialize()
        lines = text.splitlines()
        self.assertEqual(lines[0], "#uixmap answers v=1 project=souq set=main rev=3 lang=ar")
        self.assertRegex(lines[-1], r"^#uixmap end lines=7 sum=[0-9a-f]{8}$")
        self.assertEqual(lines[1], "A · البداية")
        self.assertEqual(lines[2], "A1@shop | النمط · المتجر | +calm (هادئ)")
        got = answers_of(text)
        self.assertEqual(got["A1@desk"][0], "?")
        self.assertEqual(got["A4"], "!ar,en (عربي، English)")
        self.assertEqual(got["F1"][0], "?")
        self.assertNotIn("A3@desk", got)

    def test_a_pipe_in_a_title_does_not_break_the_line(self):
        line = [row for row in self.serialize().splitlines() if row.startswith("A1@desk")][0]
        self.assertEqual(line.count("|"), 2)
        self.assertIn("Desk / back", line)

    def test_text_wins_and_becomes_one_line(self):
        got = answers_of(self.serialize({"A1@shop": entry(["rich"], " calm\r\n\tbut | warm\u00a0 \u200f")}))
        self.assertEqual(got["A1@shop"], "~ calm but | warm")
        got = answers_of(self.serialize({"A1@shop": entry(["rich"], " \n ")}))
        self.assertTrue(got["A1@shop"].startswith("=rich "))

    def test_an_emptied_answer_is_not_a_proposal(self):
        self.assertEqual(answers_of(self.serialize({"A2@shop": entry([])}))["A2@shop"][0], "?")

    def test_hidden_questions_follow_the_answers(self):
        got = answers_of(self.serialize({"A2@shop": entry(["tv"]), "A3@shop": entry(["split"]), "A2@desk": entry(["phone"])}))
        self.assertNotIn("A3@shop", got)
        self.assertEqual(got["A3@desk"][0], "?")

    def test_a_proposal_in_words_is_sent_until_the_owner_corrects_it(self):
        data = board()
        data["questions"].append(question("A5", "text", [], {"*": per([], preselect=False, text="A shop | for families")}))
        self.assertEqual(answers_of(self.serialize(data=data))["A5"], "~ A shop | for families")
        self.assertEqual(answers_of(self.serialize({"A5": entry([], "A market")}, data))["A5"], "~ A market")
        self.assertEqual(answers_of(self.serialize({"A5": entry([], "", by="user")}, data))["A5"][0], "?", "emptied on purpose")

    def test_accept_never_stands_for_something_outside(self):
        got = answers_of(self.serialize({"F1": entry(["connect"], by="accept")}))
        self.assertEqual(got["F1"][0], "?")
        self.assertTrue(answers_of(self.serialize({"F1": entry(["connect"])}))["F1"].startswith("=connect"))

    def test_conditions(self):
        seen = {"A2@shop": {"keys": ["phone", "tv"], "answered": True}, "F1": {"keys": [], "answered": True}}
        cases = [({"q": "A2", "has_any": ["tv", "x"]}, True), ({"q": "A2", "has_all": ["tv", "x"]}, False),
                 ({"q": "A2", "is": "tv"}, False), ({"q": "A2@desk", "answered": True}, False),
                 ({"q": "F1", "answered": True}, True), ({"not": {"q": "F1", "is": "skip"}}, True),
                 ({"any": [{"q": "A2", "is": "tv"}, {"q": "A2", "has_any": ["phone"]}]}, True),
                 ({"all": [{"q": "A2", "has_any": ["tv"]}, {"q": "F1", "answered": False}]}, False), (None, True)]
        codes = {"A2": {"per_interface": True}, "F1": {"per_interface": False}}
        got = run_js("v.x[0].map(c=>UXQ.evalCond(c,'shop',v.x[1],v.x[2]))", [c for c, _ in cases], seen, codes)
        self.assertEqual(got, [want for _, want in cases])

    def test_conflicts_are_found_for_the_right_interface(self):
        found = run_js("UXQ.conflicts(v.x[0],v.x[1])", board(), {"a": {"A1@desk": entry(["rich"]), "A1@shop": entry(["rich"])}})
        self.assertEqual([row["ids"] for row in found], [["A1@desk", "A2@desk"]])

    def test_storage_key(self):
        def key(**change):
            return run_js("UXQ.storageKey(v.x[0])", dict(board(), **change))
        self.assertEqual(key(), "uixmap:souq:questions:main:3")
        self.assertEqual(len({key(), key(project="other"), key(set="mid"), key(rev=4)}), 4)


@unittest.skipUnless(NODE and (SCRIPTS / "questions.py").is_file(), "needs node and questions.py")
class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(SCRIPTS))
        try:
            spec = importlib.util.spec_from_file_location("uxq_questions", str(SCRIPTS / "questions.py"))
            cls.questions = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.questions)
        finally:
            sys.path.remove(str(SCRIPTS))

    def test_the_parser_reads_what_the_board_copies(self):
        for lang in ("ar", "en"):
            with self.subTest(lang=lang):
                data = dict(board(), lang=lang, ui=UI[lang])
                data["questions"][1]["options"].append(option("auto", "Auto"))      # a page from before "auto" went away
                state = {"a": {"A1@shop": entry(["rich"]), "A1@desk": entry([], "أخضر\nقريب من #0a7d4f | (warm)"),
                               "A2@desk": entry(["auto"])}}
                result = self.questions.parse(data, run_js("UXQ.serialize(v.x[0],v.x[1])", data, state))
                self.assertEqual([p for p in result["problems"] if p["level"] != "info"], [])
                got = {qid: (row["status"], row["options"], row["text"]) for qid, row in result["answers"].items()}
                self.assertEqual(got, {
                    "A1@shop": ("chosen", ["rich"], ""), "A1@desk": ("text", [], "أخضر قريب من #0a7d4f | (warm)"),
                    "A2@shop": ("accepted", ["phone"], ""), "A2@desk": ("auto", ["tv"], ""),
                    "A3@shop": ("unanswered", [], ""), "A3@desk": ("not_asked", [], ""),
                    "A4": ("detected", ["ar", "en"], ""), "F1": ("unanswered", [], "")})

    def test_both_sides_hide_the_same_questions(self):
        data = board()
        for answers in ({}, {"A2@shop": entry(["tv"])}, {"A2@desk": entry(["phone"])}, {"A2@shop": entry([], "a watch")}):
            with self.subTest(answers=answers):
                text = run_js("UXQ.serialize(v.x[0],v.x[1])", data, {"a": answers})
                shown = run_js("UXQ.visible(v.x[0],v.x[1])", data, {"a": answers})
                parsed = self.questions.parse(data, text)["answers"]
                self.assertEqual({qid for qid, on in shown.items() if not on},
                                 {qid for qid, row in parsed.items() if row["status"] == "not_asked"})

    def test_build_fills_every_place_and_escapes(self):
        data = board()
        data["title"] = "</script><b>&\u2028 /*__UXQ_TOKENS__*/"
        page = self.questions.build_html(data, HTML, home="index.html")
        held = re.search(r'id="uxq-data">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(json.loads(held)["title"], data["title"])
        self.assertNotRegex(held, "[<>&\u2028]")
        self.assertEqual(json.loads(held)["home"], "index.html")
        self.assertIn("--wb-on:", page)
        self.assertIn("window.UIXLOOK =", page)


if __name__ == "__main__":
    unittest.main()
