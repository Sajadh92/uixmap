"""The parts of a product: the list, the names of the library that ship with the plugin, the full text, and "the components board first"."""
import sys

sys.dont_write_bytecode = True

import os
import subprocess
import sys as system
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h
import baseboards
import library
from test_baseboards import Case, BUTTON_CSS, BUTTON_JS

GALLERY, PAGE = "app/06-components", "app/10-sample"
PART = {"id": "button", "group": "Buttons", "from": "library", "library": "button-main", "why": "", "screens": ["app/list"], "states": ["default"]}
TEXT = """# Buttons

## P | The parts | What a person presses

### One button does the work
A person sees at once what to press.
- why: two strong buttons make people stop and compare.
- source: owner
"""


class Listed(Case):
    def setUp(self):
        super().setUp()
        self.add_board(GALLERY, "system", components=["button"])
        self.write("boards/%s/cover.json" % GALLERY, {"v": 1, "base": "components", "items": []})
        self.add_component()
        self.profile("list")
        self.parts(PART)

    def profile(self, *screens):
        self.write("understanding/app.profile.json", {"v": 1, "interface": "app", "facets": {}, "screens": [{"id": s} for s in screens]})

    def parts(self, *rows):
        self.write("parts.json", {"v": 1, "parts": list(rows)})

    def told(self, code, board=GALLERY):
        return [f["message"] for f in self.findings(code, board=board)]


class Inventory(Listed):
    def test_a_true_list(self):
        self.assertEqual(self.told("B17"), [])
        code, text = self.run_it("parts")
        self.assertEqual(code, 0, text)
        self.assertIn("1 parts: 1 with a start in the library", text)

    def test_every_fault_is_told(self):
        for change, words in (({"library": "moon"}, "not in the library"), ({"from": "luck"}, '"from"'), ({"from": "new"}, "what the library lacks"),
                              ({"states": []}, "no state"), ({"screens": []}, "no screen"), ({"screens": ["app/moon"]}, "no profile has"),
                              ({"id": ""}, "no id of its own")):
            self.parts(dict(PART, **change))
            self.assertIn(words, " ".join(self.told("B17")), change)
            self.assertEqual(self.run_it("parts")[0], 1, change)

    def test_no_screen_is_left_out(self):
        self.profile("list", "pay")
        self.assertIn("No part is named for: app/pay", " ".join(self.told("B17")))

    def test_a_part_that_is_not_drawn_yet_waits_for_the_status(self):
        self.parts(PART, dict(PART, id="split-bill", **{"from": "new", "why": "It divides by people only."}))
        self.assertEqual([(f["level"], "split-bill" in f["message"]) for f in self.findings("B17")], [("warning", True)])
        self.set_status(GALLERY, "proposed")
        self.assertEqual([f["level"] for f in self.findings("B17")], ["error"])

    def test_no_list(self):
        os.remove(self.p.path("parts.json"))
        self.assertIn("no list of the parts", " ".join(self.told("B17")))
        self.assertEqual(self.run_it("parts")[0], 2)


class GalleryFirst(Listed):
    def test_a_page_waits_for_a_new_part(self):
        use = "".join('<uix-c name="%s"></uix-c>' % n for n in ("button", "chip"))
        self.write("pages/app/sample-list/page.html", use)
        self.add_component("chip", js=BUTTON_JS.replace("'button'", "'chip'").replace("c-button", "c-chip"), css=BUTTON_CSS.replace("c-button", "c-chip"), listed=False)
        found = self.told("B18", PAGE)
        self.assertEqual(len(found), 1)
        self.assertIn("uses chip", found[0])
        h.edit_json(self.p.path("boards/%s/board.json" % GALLERY), lambda b: b.update(components=["button", "chip"]))
        self.assertEqual(self.told("B18", PAGE), [])


class FullText(Listed):
    def setUp(self):
        super().setUp()
        self.rel = "boards/%s/text.en.md" % GALLERY

    def test_no_text(self):
        self.assertIn("no full text", " ".join(self.told("B16")))
        self.assertEqual({f["level"] for f in self.findings("B16", board=GALLERY)}, {"warning"})
        self.set_status(GALLERY, "proposed")
        self.assertEqual({f["level"] for f in self.findings("B16", board=GALLERY)}, {"error"})

    def test_every_point_has_a_reason_and_a_source(self):
        self.write(self.rel, TEXT)
        self.assertEqual(self.told("B16"), [])
        for line, word in (("- why: two strong buttons make people stop and compare.\n", "no why"), ("- source: owner\n", "no source")):
            self.write(self.rel, TEXT.replace(line, ""))
            self.assertIn(word, " ".join(self.told("B16")))

    def test_a_part_whose_name_holds_a_space(self):
        self.write("pages/app/sample-list/page.html", '<p data-el="top bar">x</p><p data-el="${made}">y</p>')
        self.write("boards/%s/text.en.md" % PAGE, TEXT)
        said = " ".join(self.told("B16", PAGE))
        self.assertIn("No point shows: top bar.", said)
        self.write("boards/%s/text.en.md" % PAGE, TEXT.replace("- source", "- show: top bar on list/default\n- source"))
        self.assertNotIn("No point shows:", " ".join(self.told("B16", PAGE)))

    def test_the_languages_say_the_same(self):
        h.edit_json(self.p.path("board.config.json"), lambda c: c["langs"].append({"id": "ar", "label": "AR", "dir": "rtl"}))
        self.write(self.rel, TEXT)
        self.write("boards/%s/text.ar.md" % GALLERY, TEXT)
        self.assertEqual(self.told("B16"), [])
        self.write("boards/%s/text.ar.md" % GALLERY, TEXT + TEXT.split("\n", 2)[2].replace("## P |", "## Q |"))
        self.assertIn("are not those of text.en.md", " ".join(self.told("B16")))


class Names(unittest.TestCase):
    def test_the_shipped_names_are_those_of_the_site(self):
        done = subprocess.run([system.executable, os.path.join(h.PLUGIN, "..", "..", "site", "tools", "library_index.py"), "--check"],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        self.assertEqual(done.returncode, 0, done.stdout.decode("utf-8", "replace"))

    def test_the_list_needs_no_network(self):
        code, out, err = h.run("library", "list", env={"UIXMAP_LIBRARY": "", "https_proxy": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9"})
        self.assertEqual(code, 0, err)
        self.assertGreater(len(baseboards.library_items()), 400)
        self.assertIn("button-main", h.run("library", "list", "--group", "buttons")[1])


if __name__ == "__main__":
    unittest.main()
