"""Tests of plugins/uixmap/scripts/colour.py."""
import sys

sys.dont_write_bytecode = True

import json
import os
import unittest

import p1_helpers  # noqa: F401  (puts the plugin scripts on sys.path)

import colour
import uixlib

HARD = {"near-white yellow": "#fffde7", "near-black": "#050505", "neutral grey": "#808080", "neon green": "#39ff14",
        "pure red": "#ff0000", "mid blue": "#3d6bd6"}
BRANDS = dict(HARD, white="#ffffff", black="#000000", teal="#166a54", amber="#ffc107", orange="#f97316",
              violet="#7c3aed", pink="#e91e63", pastel="#f4c2d7", navy="#0b2d6f", cyan="#00ffff", blue="#0000ff")
WHITE = "#ffffff"


def defaults():
    return uixlib.read_json(os.path.join(uixlib.data_dir(), "colour-defaults.json"))


def light(hex_value):
    return colour.hex2lch(hex_value)[0]


class ColourTest(unittest.TestCase):
    def setUp(self):
        self.d = defaults()

    def ramps(self, brand):
        ramps = {"brand": colour.scale(brand, self.d), "neutral": colour.neutral(brand, self.d),
                 "fixed": {"white": WHITE, "black": "#000000"}}
        ramps.update(colour.roles(brand, self.d)[0])
        return ramps

    def each(self, brands=BRANDS):
        for name, brand in brands.items():
            with self.subTest(brand=name):
                yield brand

    # maths

    def test_contrast_of_known_colours(self):
        self.assertAlmostEqual(colour.contrast((0, 0, 0, 255), (255, 255, 255, 255)), 21)
        self.assertEqual(colour.contrast("#777777", WHITE), colour.contrast(WHITE, "#777777"))
        self.assertLess(colour.contrast("#777777", WHITE), 4.5)         # 4.48: must not be rounded up
        self.assertGreater(colour.contrast("#767676", WHITE), 4.5)

    def test_alpha_is_blended_before_the_contrast(self):
        self.assertEqual(colour.blend((0, 0, 0, 128), (255, 255, 255, 255)), (127, 127, 127, 255))
        self.assertEqual(colour.blend((9, 8, 7, 0), (1, 2, 3, 255)), (1, 2, 3, 255))
        self.assertEqual(colour.contrast((0, 0, 0, 128), (255, 255, 255, 255)), colour.contrast("#7f7f7f", WHITE))
        with self.assertRaises(ValueError):
            colour.contrast((0, 0, 0, 255), (255, 255, 255, 128))

    def test_oklch_round_trip_gives_the_same_bytes(self):
        for value in list(BRANDS.values()) + ["#010203", "#fefefe", "#7f8081"]:
            self.assertEqual(colour.to_hex(*colour.hex2lch(value)), value)

    def test_cmax_is_the_edge_of_srgb(self):
        for L, H in ((0.2, 30), (0.6, 150), (0.9, 100)):
            edge = colour.cmax(L, H)
            self.assertTrue(colour.ingamut(L, edge, H))
            self.assertFalse(colour.ingamut(L, edge + 0.002, H))

    # ramps

    def test_ramp_keeps_the_brand_and_gets_darker(self):
        for brand in self.each():
            ramp = colour.scale(brand, self.d)
            self.assertEqual(tuple(ramp), colour.STEPS)
            self.assertEqual(ramp[ramp.step], brand)
            nearest = min(self.d["ladder"], key=lambda L: abs(L - light(brand)))
            self.assertEqual(self.d["ladder"][colour.STEPS.index(ramp.step)], nearest)
            values = [light(v) for v in ramp.values()]
            self.assertTrue(all(a > b for a, b in zip(values, values[1:])), values)

    def test_upper_case_brand_is_the_same_colour(self):
        self.assertEqual(colour.scale("#3D6BD6", self.d), colour.scale("#3d6bd6", self.d))

    def test_grey_brand_gives_pure_greys(self):
        for brand in ("#808080", "#050505", "#ffffff", "#000000"):
            for ramp in (colour.neutral(brand, self.d), colour.scale(brand, self.d)):
                for value in ramp.values():
                    self.assertEqual(len(set(uixlib.rgba_from_hex(value)[:3])), 1, value)
        tinted = colour.neutral("#3d6bd6", self.d)
        self.assertNotEqual(len(set(uixlib.rgba_from_hex(tinted["500"])[:3])), 1)

    def test_bad_brand_is_an_error(self):
        for bad in ("3d6bd6", "#fff", "red", "", "#3d6bd680"):
            with self.assertRaises(ValueError):
                colour.scale(bad, self.d)

    # roles

    def test_role_fills_are_apart_or_listed(self):
        for brand in self.each():
            ramps, collisions = colour.roles(brand, self.d)
            self.assertEqual(tuple(ramps), colour.ROLES)
            fills = dict({"brand": brand}, **{name: ramp.source for name, ramp in ramps.items()})
            names, close = list(fills), set()
            for at, a in enumerate(names):
                for b in names[at + 1:]:
                    if colour.dE(fills[a], fills[b]) < self.d["dEFloor"]:
                        close.add((a, b))
            self.assertEqual({(row["a"], row["b"]) for row in collisions}, close)

    def test_role_hue_stays_in_its_family(self):
        for brand in self.each():
            for name, ramp in colour.roles(brand, self.d)[0].items():
                role, (_, _, hue) = self.d["roles"][name], colour.hex2lch(ramp.source)
                self.assertTrue(role["lo"] - 4 <= hue <= role["hi"] + 4, "%s %s hue %.1f" % (name, ramp.source, hue))

    def test_red_brand_moves_danger_away(self):
        ramps, _ = colour.roles("#ff0000", self.d)
        self.assertGreaterEqual(colour.dE(ramps["danger"].source, "#ff0000"), self.d["dEFloor"])

    def test_collision_is_listed_when_the_floor_cannot_be_met(self):
        self.d["dEFloor"] = 0.6
        _, collisions = colour.roles("#3d6bd6", self.d)
        self.assertIn(("brand", "info"), [(row["a"], row["b"]) for row in collisions])

    # the action colour

    def test_action_reaches_its_targets_on_light_and_dark_pages(self):
        for brand in self.each():
            ramp, ink = colour.scale(brand, self.d), colour.neutral(brand, self.d)["950"]
            for page in ("#fbfbfb", "#0f1115", "#2a2c30"):
                found = colour.action(ramp, page, self.d)
                fill, label = ramp[found["step"]], WHITE if found["on"] == "fixed.white" else ink
                self.assertGreaterEqual(colour.contrast(label, fill), 4.5)
                self.assertGreaterEqual(colour.contrast(fill, page), 3)
                self.assertEqual(found["same_as_brand"], fill == brand)

    def test_a_good_brand_is_used_as_it_is(self):
        found = colour.action(colour.scale("#3d6bd6", self.d), "#ffffff", self.d)
        self.assertEqual(found, {"step": "600", "on": "fixed.white", "edge": "600", "same_as_brand": True})
        self.assertFalse(colour.action(colour.scale("#fffde7", self.d), "#ffffff", self.d)["same_as_brand"])

    def test_a_light_brand_stays_on_the_button_with_an_edge(self):
        ramps = self.ramps("#f2cd00")
        for way, same in (("brand", True), ("deep", False)):
            found = colour.action(ramps["brand"], "#ffffff", self.d, button=way)
            fill, edge = ramps["brand"][found["step"]], ramps["brand"][found["edge"]]
            self.assertEqual(found["same_as_brand"], same)
            self.assertEqual(fill == "#f2cd00", same)
            self.assertGreaterEqual(colour.contrast(edge, "#ffffff"), 3)
            self.assertEqual(found["edge"] == found["step"], not same)
        kinds = [("day", "light"), ("night", "dark")]
        rows = colour.buttons(ramps, kinds, self.d)
        self.assertEqual([row["theme"] for row in rows], ["day"])
        self.assertEqual(rows[0]["brand"]["bg"], "#f2cd00")
        self.assertGreaterEqual(colour.contrast(rows[0]["brand"]["text"], "#f2cd00"), 4.5)
        self.assertEqual(colour.buttons(self.ramps("#3d6bd6"), kinds, self.d), [])

    def test_impossible_target_is_an_error_with_names(self):
        flat = {step: "#8a8a8a" for step in colour.STEPS}
        with self.assertRaisesRegex(colour.ColourError, r'action in theme "night".*#8a8a8a.*#808080'):
            colour.action(flat, "#808080", self.d, theme="night")
        with self.assertRaisesRegex(colour.ColourError, r'link in theme "night".*4\.5:1 on #808080'):
            colour.text_step(flat, ["#808080"], name="link", theme="night")
        self.d["roles"]["danger"]["range"] = [0.90, 0.95]       # white text on a pale red
        with self.assertRaisesRegex(colour.ColourError, "danger"):
            colour.roles("#3d6bd6", self.d)

    def test_flat_ramp_is_an_error(self):
        self.d["neutralLadder"] = [0.5] * 11
        with self.assertRaisesRegex(colour.ColourError, "neutral ramp"):
            colour.neutral("#3d6bd6", self.d)

    # whole themes

    def check_theme(self, ramps, kind):
        tokens, notes = colour.theme_tokens(ramps, kind, self.d)

        def value(path):
            node = tokens
            for part in path.split("."):
                node = node[part]
            _, ramp, step = node["$value"][1:-1].split(".")
            return ramps[ramp][step]

        for pair in colour.pairs():
            ratio = colour.contrast(value(pair["fg"]), value(pair["bg"]))
            self.assertGreaterEqual(ratio, pair["min"], "%s %s" % (kind, pair))
        for name in ("page", "surface"):        # the only fill that may stay below 3 must be in the notes
            if colour.contrast(value("status.warning.solid"), value("bg." + name)) < 3:
                self.assertTrue(any("warning" in note for note in notes))
        if value("action.bg") != ramps["brand"].source:
            self.assertTrue(any("button" in note and ramps["brand"].source in note for note in notes))

    def test_every_pair_of_every_theme_meets_its_target(self):
        for brand in self.each():
            ramps = self.ramps(brand)
            for kind in ("light", "dark", "dim"):
                self.check_theme(ramps, kind)

    def test_sweep_over_the_colour_space(self):
        for hue in range(0, 360, 45):
            for chroma in (0.01, 0.05, 0.15, 0.3):
                for L in (0.05, 0.3, 0.5, 0.7, 0.9, 0.99):
                    brand = colour.to_hex(L, colour.fit(L, chroma, hue)[0], hue)
                    with self.subTest(brand=brand):
                        ramps = self.ramps(brand)
                        for kind in ("light", "dark", "dim"):
                            self.check_theme(ramps, kind)

    def test_themes_have_the_same_keys_and_only_references(self):
        ramps = self.ramps("#3d6bd6")
        blocks = [colour.theme_tokens(ramps, kind, self.d)[0] for kind in ("light", "dark", "dim")]

        def shape(node):
            return None if "$value" in node else {key: shape(value) for key, value in node.items()}

        self.assertEqual(shape(blocks[0]), shape(blocks[1]))
        self.assertEqual(shape(blocks[0]), shape(blocks[2]))
        self.assertNotRegex(json.dumps(blocks), "#[0-9a-f]{6}")


if __name__ == "__main__":
    unittest.main()
