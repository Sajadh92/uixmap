"""spoken.py: the boards speak one language at a time (BD2, C20)."""
import json
import os
import re
import shutil
import tempfile
import unittest

import p1_helpers as helpers

import spoken
import uixlib

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "uixmap")
LINE, REASON = "المدير يرى الطلبات هنا.", "هذه الشاشة للتجربة فقط."
LANGS = [{"id": "ar", "label": "العربية", "dir": "rtl"}, {"id": "en", "label": "English", "dir": "ltr"}]


class TheWords(unittest.TestCase):
    """What is foreign on a board, and what is not."""

    def test_only_words_of_the_other_language_are_strange(self):
        for text, lang, first, want in ((LINE, "en", "ar", True), (LINE, "ar", "ar", False), ("See `العربية` here", "en", "ar", False), ("RiverCare", "ar", "en", False),
                                        ("The list opens first", "ar", "en", True), ("GET /api/orders", "ar", "en", False), ("one.two/three", "ar", "en", False)):
            self.assertEqual(spoken.strange(text, lang, first), want, text)

    def test_a_name_with_its_translation_and_the_texts_of_the_product_are_left_alone(self):
        row = {"title": "الطلبات", "titles": {"en": "Orders"}, "strings": {"ar": {"a": LINE}}, "text": {"ar": LINE, "en": "x"}, "label": LINE}
        self.assertEqual(spoken.texts(row, "en", "ar"), [LINE])

    def test_a_word_to_avoid_stays_and_its_reason_is_said(self):
        row = {"avoid": [{"word": "الرجاء", "use": "اضغط", "why": LINE}], "files": [{"use": REASON}]}
        self.assertEqual(spoken.texts(row, "en", "ar"), [LINE, REASON])

    def test_the_name_of_an_element_is_code_and_needs_words_in_arabic_also_for_the_owner(self):
        rows = {"elements": [{"element": "bulk bar", "endpoint": "GET /x"}]}
        self.assertEqual(spoken.texts(rows, "ar", "ar"), ["bulk bar"])
        self.assertEqual(spoken.texts(rows, "en", "ar"), [])
        self.assertEqual(spoken.used(rows, {"bulk bar": {"ar": "شريط"}}, ["ar", "en"], "ar"), {"ar": {"bulk bar": "شريط"}})

    def test_a_quote_of_the_owner_is_said_too(self):
        self.assertEqual(spoken.texts(["user: " + LINE], "en", "ar"), [LINE])
        self.assertEqual(spoken.say(["user: " + LINE], {LINE: {"en": "Here"}}, "en"), ["user: Here"])

    def test_a_language_is_offered_when_the_product_or_the_owner_speaks_it(self):
        config = lambda first, langs, **more: {"project": dict({"barLang": first}, **more), "langs": [{"id": one} for one in langs]}
        self.assertEqual(spoken.wanted(config("en", ["en"])), ["en"])
        self.assertEqual(spoken.wanted(config("ar", ["ar", "en-US"])), ["ar", "en"])
        self.assertEqual(spoken.wanted(config("en", ["tr"], barLangs=["ar"])), ["en", "ar"])
        self.assertEqual(spoken.offered(config("ar", ["ar", "en"]), {}), ["ar"])
        self.assertEqual(spoken.offered(config("ar", ["ar", "en"]), {"a": {"en": "b"}}), ["ar", "en"])

    def test_the_page_and_the_build_leave_the_same_things_alone(self):
        with open(os.path.join(ROOT, "templates", "engine", "shell", "look.js"), encoding="utf-8") as fh:
            line = re.search(r"var SILENT = /\^\(\?:(.*?)\)\$/", fh.read()).group(1)
        self.assertEqual(set(line.replace("logos?", "logo|logos").split("|")) - {"en", "ar"}, spoken.SILENT)


class TheBoards(unittest.TestCase):
    """A project of an Arabic owner with a product in two languages."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        base = helpers._min_files()
        board = dict(base["boards/app/10-sample/board.json"], summary=[LINE])
        project = dict(base["board.config.json"]["project"], barLang="ar")
        family = dict(base["tokens/type.json"]["family"], ar={"$value": ["sans-serif"]})
        helpers.make_min(self.tmp, config={"langs": LANGS, "project": project}, files={
            "boards/app/10-sample/board.json": board, "data/strings.ar.json": {key: "نص" for key in base["data/strings.en.json"]},
            "data/fixtures/stress.ar.json": base["data/fixtures/stress.en.json"], "tokens/type.json": dict(base["tokens/type.json"], family=family, leading={k: {"$value": 1.5} for k in ("en", "ar")})})
        self.project = uixlib.find_project(self.tmp)

    def build(self):
        return helpers.run("build", "build", "--all", "--project", self.tmp)

    def test_a_second_language_comes_with_its_first_words_and_then_needs_them_all(self):
        code, out, err = self.build()
        import build
        told = lambda: [(f.level, f.check) for f in spoken.silent(build.Source(self.project).config, spoken.table(self.project), "x")]
        self.assertEqual(told(), [("warning", "C20")])
        self.assertNotIn(LINE, out + err)
        spoken.add(self.project, {"x": {"en": "y"}})
        self.assertEqual(told(), [])
        code, out, err = self.build()
        self.assertIn('C20 error data/words.json No words in "en" for: ' + LINE, out + err)
        rows = spoken.missing(self.project)
        self.assertIn(LINE, rows)
        self.assertGreater(spoken.add(self.project, {text: {lang: ("The %d" % n if lang == "en" else "اسم") for lang in row} for n, (text, row) in enumerate(rows.items())}), 0)
        self.assertEqual(spoken.missing(self.project), {})
        code, out, err = self.build()
        self.assertNotIn("C20", out + err)
        with open(self.project.path("dist", "app--10-sample.html"), encoding="utf-8") as fh:
            data = json.loads(re.search(r'id="uix-data">(.*?)</script>', fh.read(), re.S).group(1))
        self.assertIn(LINE, data["words"]["en"])

    def test_the_words_change_no_approval(self):
        import build
        sign = lambda: {row["id"]: build._entry(self.project, build.Source(self.project), row["id"])[0]["sha256"] for row in build.Source(self.project).boards if row["kind"] != "index"}
        was = sign()
        spoken.add(self.project, {LINE: {"en": "The manager sees the orders here."}})
        self.assertEqual(sign(), was)

    def test_the_kinds_of_devices_have_a_name_in_arabic(self):
        import build
        uixlib.write_json(self.project.path("data", "viewports.json"), {"v": 1, "devices": [{"id": "pad", "label": "Tablet", "w": 834, "h": 1210, "touch": True, "touchMin": 44, "group": "hand"}]})
        self.assertEqual(build.Source(self.project).devices[0]["labels"], {"ar": "جهاز لوحي"})       # an old project has no names there
        with open(os.path.join(ROOT, "scripts", "build.py"), encoding="utf-8") as fh:
            self.assertIn('**translated(d, "labels")) for d in devices]', fh.read())
        with open(os.path.join(ROOT, "templates", "engine", "shell", "host.js"), encoding="utf-8") as fh:
            self.assertIn("data.axes, data.devices,", fh.read())

    def test_a_wrong_list_is_refused(self):
        with self.assertRaises(ValueError):
            spoken.add(self.project, {LINE: "Here"})


class TheShell(unittest.TestCase):
    def test_a_choice_of_language_that_would_do_nothing_is_not_shown(self):
        """Journeys, logo, texts and backend boards had the language and the theme of the design in their header, and nothing on them followed (AC52)."""
        with open(os.path.join(ROOT, "templates", "engine", "shell", "host.js"), encoding="utf-8") as fh:
            self.assertIn("!/^(?:brand|texts|flows|backend)$/.test(data.board.kind)", fh.read())

    def test_the_browser_check_opens_every_board_in_both(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser", "tongue.js"), encoding="utf-8") as fh:
            self.assertIn("['en', 'ar']", fh.read())


if __name__ == "__main__":
    unittest.main()
