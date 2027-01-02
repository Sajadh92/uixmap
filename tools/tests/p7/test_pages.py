"""pages.py: the plain pages of the public site, made without a network."""
import sys

sys.dont_write_bytecode = True

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("pages", ROOT / "site/tools/pages.py")
pages = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pages)
sys.path.insert(0, str(ROOT / "site/tools"))
import sheets
LINKS = {"site": "https://uixmap.com", "github": "https://github.com/Sajadh92/uixmap", "market": "https://claude.ai/x"}
GROUPS = [{"id": "buttons", "en": "Buttons", "ar": "أزرار", "items": [{"id": "a-b", "en": "Save & go", "ar": "احفظ", "use": {"en": "For <one> action.", "ar": ""}}]},
          {"id": "shop", "en": "Shop", "ar": "متجر", "kind": "model", "items": [{"id": "model-x", "en": "Shop", "ar": "متجر"}]}]
LOOKS = [{"id": "play", "en": "Play", "ar": "لعب", "fits": {"en": "Games."}}]


class Pages(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.paths = pages.write(Path(tmp.name), LINKS, GROUPS, LOOKS)
        self.made = {p: (Path(tmp.name) / p.strip("/") / "index.html").read_text(encoding="utf-8") for p in self.paths}

    def test_each_page_stands_alone(self):
        for path, text in self.made.items():
            self.assertIn('<link rel="canonical" href="https://uixmap.com%s">' % path, text)
            self.assertNotIn("%s", text)
            self.assertFalse(re.findall(r"<script[^>]*src=|<style[^>]*>@import|https?://[^\"' ]+\.(?:js|css|woff2?)\b", text))   # nothing from elsewhere
            self.assertIn("</footer>", text)
            self.assertIn("window.TURN", text.split("<body>")[0])   # the theme turns on every page

    def test_the_sheets_are_there_in_both_languages(self):
        for name in sheets.PAGES:
            for path, lang, turn in (("/%s/" % name, "en", "ltr"), ("/ar/%s/" % name, "ar", "rtl")):
                text = self.made[path]
                self.assertIn('<html lang="%s" dir="%s"' % (lang, turn), text)
                self.assertEqual(text.count('rel="alternate" hreflang='), 3)

    def test_every_rule_of_the_plugin_is_on_the_page_without_a_script(self):
        ids = {r["id"] for g in sheets.subjects() for r in g["rules"]}
        self.assertGreater(len(ids), 700)
        for path in ("/rules/", "/ar/rules/"):
            self.assertEqual(ids - set(re.findall(r'id="([A-Z]+\d+)"', self.made[path])), set())

    def test_the_change_log_starts_with_the_version_of_the_plugin(self):
        log = json.loads((ROOT / "site/app/changes.json").read_text(encoding="utf-8"))
        now = json.loads((ROOT / "plugins/uixmap/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        self.assertEqual(log[0]["version"], now)

    def test_privacy_and_terms_say_the_same_in_both_languages(self):
        for path in ("/privacy/", "/terms/"):
            en, ar = re.findall(r"<article.*?</article>", self.made[path], re.S)
            self.assertEqual((en.count("<h2>"), en.count("<p>")), (ar.count("<h2>"), ar.count("<p>")))

    def test_the_list_names_every_part_and_escapes_it(self):
        text = self.made["/components/"]
        for wanted in ('href="/#/part/a-b">Save &amp; go<', "For &lt;one&gt; action.", 'href="/#/model/model-x"', "1 components and 1 finished screens"):
            self.assertIn(wanted, text)

    def test_every_question_is_in_both_languages(self):
        for item in json.loads((ROOT / "site/app/faq.json").read_text(encoding="utf-8")):
            self.assertEqual([len(item[lang]) for lang in ("en", "ar")], [2, 2])
            self.assertTrue(all(item["en"] + item["ar"]))


if __name__ == "__main__":
    unittest.main()
