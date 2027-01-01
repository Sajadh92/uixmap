"""The names, states and promises of a component in the language of the boards."""
import glob
import json
import os
import re
import unittest

import p1_helpers as h

import build

STARTERS = sorted(glob.glob(os.path.join(h.PLUGIN, "templates", "starters", "components", "*", "meta.json")))


class PartWords(unittest.TestCase):
    def test_every_starter_is_known_in_every_language(self):
        for path in STARTERS:
            with open(path, encoding="utf-8") as fh:
                meta = json.load(fh)
            said = build.part_words(meta, meta["name"])
            self.assertEqual({"en", "ar"}, set(said["titles"]), meta["name"])
            for one in meta["states"] + meta["variants"]:
                self.assertIn(one, said["words"], meta["name"])
            a11y = build.said_in(meta["a11y"])
            for key in ("name", "focus", "announces", "touch", "reduced"):
                self.assertIn("ar", a11y[key], "%s %s" % (meta["name"], key))
            for row in a11y["keys"]:
                self.assertIn("ar", row["does"], meta["name"])
            for value in [v for v in (build.sides(meta["dir"]) or {}).values() if isinstance(v, list)]:
                for note in value:
                    self.assertTrue(isinstance(note, dict) or re.fullmatch(r"c-[\w-]+", note), note)

    def test_the_words_of_the_project_win(self):
        meta = {"states": ["late", "odd"], "titles": {"en": "Order row"}, "words": {"late": {"en": "Too late"}}}
        said = build.part_words(meta, "order-row")
        self.assertEqual(said, {"titles": {"en": "Order row"}, "words": {"late": {"en": "Too late"}}})
        self.assertEqual(build.said_in({"role": "row", "name": "its number"}), {"role": "row", "name": "its number", "keys": []})
        self.assertIsNone(build.said_in(None))


if __name__ == "__main__":
    unittest.main()
