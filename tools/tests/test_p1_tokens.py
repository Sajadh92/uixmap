"""Tests of plugins/uixmap/scripts/tokens.py."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import tempfile
import unittest

import p1_helpers as h

import colour
import tokens
import uixlib

LIGHT_DARK = [{"id": "light", "label": "Light", "kind": "light"}, {"id": "dark", "label": "Dark", "kind": "dark"}]
ALL_KINDS = LIGHT_DARK + [{"id": "dim", "label": "Dim", "kind": "dim"}]
HARD = ("#fffde7", "#050505", "#808080", "#39ff14", "#ff0000", "#3d6bd6")


class TokenCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def project(self, brand=None, **config):
        """A small project; with a brand its colours are derived."""
        over = {"config": config} if config else {}
        if brand:
            over["files"] = {"tokens/semantic.json": None}
        project = h.make_min(self.tmp, **over)
        if brand:
            self.made = tokens.derive(project, brand, force=True)
        return project

    def edit(self, project, name, fn):
        h.edit_json(project.path("tokens/%s.json" % name), fn)

    def text(self, project, rel):
        with open(project.path(rel), encoding="utf-8", newline="") as fh:
            return fh.read()

    def css(self, project):
        """{(selector, at-rules): {property: value}} of tokens.css."""
        return {(s, tuple(at)): {p: v for p, v, _ in rows}
                for s, rows, at, _ in uixlib.css_rules(self.text(project, "tokens/tokens.css"))}

    def fails(self, project, pattern):
        with self.assertRaisesRegex(tokens.TokenError, pattern):
            tokens.build(project)
        self.assertFalse(os.path.exists(project.path("tokens/tokens.css")))


class LoadTest(TokenCase):
    def test_references_are_resolved(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["link"].update(text={"$value": "{action.bg}"}))
        loaded = tokens.load(project)
        self.assertEqual(loaded.colors["light"]["link.text"], loaded.primitives["color.brand.600"])

    def test_alpha_reference(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"].update(
            scrim={"$value": {"ref": "{color.fixed.black}", "alpha": 128}}))
        self.assertEqual(tokens.load(project).colors["light"]["scrim"], (0, 0, 0, 128))

    def test_loop_is_an_error(self):
        project = self.project()

        def loop(t):
            t["themes"]["light"]["link"]["text"] = {"$value": "{focus.ring}"}
            t["themes"]["light"]["focus"]["ring"] = {"$value": "{link.text}"}
        self.edit(project, "semantic", loop)
        self.fails(project, r"loop: link\.text -> focus\.ring -> link\.text")

    def test_unknown_reference(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["bg"].update(page={"$value": "{color.brand.55}"}))
        self.fails(project, r"semantic\.json: bg\.page points to \"color\.brand\.55\"")

    def test_literal_colour_in_semantic(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["bg"].update(page={"$value": "#ffffff"}))
        self.fails(project, "bg.page.*must be a reference")

    def test_missing_key_and_missing_theme(self):
        project = self.project(themes=LIGHT_DARK)
        self.fails(project, "Theme \"dark\" has no colours")

        def copy(t):
            t["themes"]["dark"] = json.loads(json.dumps(t["themes"]["light"]))
            del t["themes"]["dark"]["text"]["muted"]
        self.edit(project, "semantic", copy)
        self.fails(project, "Theme \"dark\" has no \"text.muted\"")

        def extra(t):
            t["themes"]["dark"]["text"]["muted"] = {"$value": "{color.neutral.700}"}
            t["themes"]["dark"]["bg"]["raised"] = {"$value": "{color.neutral.700}"}
        self.edit(project, "semantic", extra)
        self.fails(project, "Theme \"light\" has no \"bg.raised\", but theme \"dark\" has it")

    def test_bad_values_name_the_file_and_the_token(self):
        cases = (("primitives", lambda t: t["color"]["brand"].update({"500": {"$value": "#FFF"}}), r"color\.brand\.500"),
                 ("primitives", lambda t: t["color"]["brand"].pop("950") and None, "\"brand\" has no step 950"),
                 ("type", lambda t: t["family"].update(en={"$value": ['x"; } body{']}), r"type\.json: family\.en"),
                 ("type", lambda t: t["family"].pop("en") and None, "language \"en\" has no \"family.en\""),
                 ("space", lambda t: t["space"].update({"4": {"$value": "16px"}}), r"space\.4 is '16px'"),
                 ("space", lambda t: t["space"].update({"4": {"$value": True}}), r"space\.4 is True"),
                 ("space", lambda t: t["space"].update({"A b": {"$value": 1}}), "not a token name"),
                 ("space", lambda t: t.pop("radius") and None, "\"radius\" is missing"),
                 ("motion", lambda t: t["easing"].update(out={"$value": [2, 0, 0, 1]}), r"easing\.out"),
                 ("semantic", lambda t: t["pairs"][0].update(min=4), "4.5 or 3"),
                 ("semantic", lambda t: t["pairs"][0].update(fg="text.nope"), "text.nope"))
        for name, change, pattern in cases:
            with self.subTest(pattern=pattern):
                shutil.rmtree(self.tmp)
                os.mkdir(self.tmp)
                project = self.project()
                self.edit(project, name, change)
                self.fails(project, pattern)

    def test_two_tokens_with_one_export_name(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["border"].update(md={"$value": "{color.brand.500}"}))
        self.edit(project, "space", lambda t: t["border"].update(md={"$value": 3}))
        self.fails(project, r"\"border\.md\" and \"border\.md\" would get the same name \"border-md\"")

    def test_reserved_theme_id(self):
        project = self.project(themes=[{"id": "space", "label": "Space", "kind": "dark"}])
        self.fails(project, "cannot be a theme id")


class BuildTest(TokenCase):
    def test_css_has_every_token_once_per_theme(self):
        project = self.project("#3d6bd6", themes=ALL_KINDS, systemTheme=True)
        text, css = self.text(project, "tokens/tokens.css"), self.css(project)
        self.assertTrue(text.startswith("/* GENERATED by uixmap tokens.py - do not edit. Source: design/tokens/*.json */\n"))
        self.assertEqual(text.count("{"), text.count("}"))
        lock = uixlib.read_json(project.path("tokens/tokens.lock.json"))
        blocks = {"light": css[(':root, :root[data-theme="light"]', ())], "dark": css[(':root[data-theme="dark"]', ())],
                  "dim": css[(':root[data-theme="dim"]', ())]}
        for theme, block in blocks.items():
            names = [n for n in block if n.startswith("--")]
            self.assertEqual(sorted(names), sorted("--" + n.replace(".", "-") for n in lock["colors"][theme]))
            for name in ("--bg-page", "--bg-surface", "--text-main", "--text-muted", "--border-main", "--action-bg",
                         "--action-text", "--focus-ring", "--link-text"):
                self.assertIn(name, block)
        for name in lock["primitives"]:
            self.assertEqual(text.count("--%s:" % name.replace(".", "-")), 1, name)
        system = css[(":root:not([data-theme])", ("@media (prefers-color-scheme: dark)",))]
        self.assertEqual(system, blocks["dark"])
        base = css[(":root", ())]
        self.assertEqual((base["--space-4"], base["--type-size-md"], base["--type-size-sm"], base["--motion-duration-fast"],
                          base["--type-weight-bold"], base["--motion-easing-out"], base["--shadow-sm"]),
                         ("16px", "1rem", "0.875rem", "120ms", "700", "cubic-bezier(0.2, 0, 0, 1)", "0px 1px 2px 0px #0000001f"))
        self.assertIn("--type-family", css[(':root, :root[lang="en"]', ())])
        self.assertEqual(css[(':root[data-text="200"]', ())], {"font-size": "200%"})

    def test_reduced_motion_stops_everything(self):
        css = self.css(self.built())
        for block in (css[(":root", ("@media (prefers-reduced-motion: reduce)",))], css[(':root[data-motion="reduce"]', ())]):
            self.assertEqual(block, {"--motion-duration-fast": "0.01ms", "--motion-duration-normal": "0.01ms",
                                     "--motion-distance-sm": "0px", "--motion-stagger": "0ms"})

    def built(self, *args, **config):
        project = self.project(*args, **config)
        tokens.build(project)
        return project

    def test_dark_chrome(self):
        key = ('[data-surface="chrome"]', ())
        project = self.project("#3d6bd6", themes=LIGHT_DARK, chrome="dark")
        self.assertEqual(self.css(project)[key], self.css(project)[(':root[data-theme="dark"]', ())])
        lock = uixlib.read_json(project.path("tokens/tokens.lock.json"))
        self.assertEqual(lock["colors"]["chrome"], lock["colors"]["dark"])
        self.assertIn("chrome", {pair["theme"] for pair in lock["pairs"]})

    def test_dark_chrome_without_a_dark_theme(self):
        project = self.project("#ff0000", chrome="dark")
        lock = uixlib.read_json(project.path("tokens/tokens.lock.json"))
        self.assertLess(colour.lum(lock["colors"]["chrome"]["bg.page"]), 0.03)
        self.assertEqual(tokens.failed_pairs(lock), [])

    def test_same_chrome_has_no_block(self):
        project = self.built()
        self.assertNotIn("data-surface", self.text(project, "tokens/tokens.css"))
        self.assertEqual(uixlib.read_json(project.path("tokens/tokens.lock.json"))["colors"]["chrome"], {})

    def test_lock_holds_the_ints_of_the_sources(self):
        project = self.built()
        lock = uixlib.read_json(project.path("tokens/tokens.lock.json"))
        source = uixlib.read_json(project.path("tokens/primitives.json"))["color"]
        for name, rgba in lock["primitives"].items():
            _, ramp, step = name.split(".")
            self.assertEqual(uixlib.hex_from_rgba(rgba), source[ramp][step]["$value"])
        self.assertEqual(set(lock["inputs"]), set(tokens.SOURCES))
        for rel, digest in lock["inputs"].items():
            self.assertEqual(digest, uixlib.sha256_file(project.path(rel)))
        self.assertEqual((lock["numbers"]["space.4"], lock["numbers"]["size.touch.min"]), (16, 44))

    def test_pair_ratio_blends_alpha(self):
        project = self.project()

        def soften(t):
            t["themes"]["light"]["text"]["muted"] = {"$value": {"ref": "{color.fixed.black}", "alpha": 100}}
            t["themes"]["light"]["bg"]["surface"] = {"$value": {"ref": "{color.fixed.black}", "alpha": 51}}
            t["pairs"].append({"fg": "text.muted", "bg": "bg.surface", "min": 4.5})
        self.edit(project, "semantic", soften)
        lock = tokens.build(project)
        page = tuple(lock["colors"]["light"]["bg.page"])
        surface = colour.blend((0, 0, 0, 51), page)
        self.assertEqual(lock["pairs"][-1]["ratio"], colour.contrast(colour.blend((0, 0, 0, 100), surface), surface))
        self.assertFalse(lock["pairs"][-1]["pass"])

    def test_low_contrast_is_reported_with_exit_1(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["text"].update(muted={"$value": "{color.neutral.200}"}))
        code, out, _ = h.run("tokens", "build", "--project", self.tmp)
        self.assertEqual(code, 1)
        self.assertRegex(out, r'Contrast of text\.muted on bg\.page in "light" is 1\.\d\d:1\. It needs 4\.5:1\.')
        self.assertTrue(os.path.isfile(project.path("tokens/tokens.css")))

    def test_two_builds_give_the_same_bytes(self):
        project = self.built("#3d6bd6")
        files = tokens.export(project) + [tokens.CSS_FILE, tokens.LOCK_FILE]
        first = [self.text(project, rel) for rel in files]
        tokens.build(project)
        tokens.export(project)
        self.assertEqual([self.text(project, rel) for rel in files], first)

    def test_is_current_sees_a_config_change(self):
        project = self.built("#3d6bd6", themes=LIGHT_DARK)
        self.assertTrue(tokens.is_current(project))
        h.edit_json(project.path("board.config.json"), lambda c: c.update(chrome="dark"))
        self.assertFalse(tokens.is_current(project))
        tokens.export(project)
        self.assertTrue(tokens.is_current(project))


class DeriveTest(TokenCase):
    def test_hard_brands_pass_in_every_theme(self):
        for brand in HARD:
            with self.subTest(brand=brand):
                shutil.rmtree(self.tmp)
                os.mkdir(self.tmp)
                project = self.project(brand, themes=ALL_KINDS, chrome="dark")
                self.assertEqual(self.made["failed"], [])
                lock = self.made["lock"]
                self.assertEqual({p["theme"] for p in lock["pairs"]}, {"light", "dark", "dim", "chrome"})
                self.assertTrue(all(p["ratio"] >= p["min"] for p in lock["pairs"]))
                source = uixlib.read_json(project.path("tokens/primitives.json"))
                self.assertIn(brand, [v["$value"] for v in source["color"]["brand"].values()])
                self.assertEqual(source["$extensions"]["derive"]["source"], brand)
                for theme, value in self.made["action"].items():        # a button that is not the brand is said aloud
                    noted = any('"%s": the button' % theme in note for note in self.made["notes"])
                    edged = lock["colors"][theme]["action.edge"] != lock["colors"][theme]["action.bg"]
                    self.assertEqual(noted, (value != brand or edged) and theme != "chrome", (theme, value))
                self.check_collisions(lock, source["$extensions"]["derive"]["collisions"])

    def check_collisions(self, lock, listed):
        names = {"action": "action.bg", "danger": "status.danger.solid", "warning": "status.warning.solid",
                 "success": "status.success.solid", "info": "status.info.solid"}
        want = set()
        for colours in lock["colors"].values():
            fills = {n: uixlib.hex_from_rgba(colours[path]) for n, path in names.items()}
            want |= {(a, b) for a in fills for b in fills if list(fills).index(a) < list(fills).index(b)
                     and colour.dE(fills[a], fills[b]) < 0.12}
        self.assertEqual({(r["a"], r["b"]) for r in listed if r.get("themes")}, want)

    def test_existing_ramps_need_force(self):
        project = self.project()
        before = self.text(project, "tokens/primitives.json")
        code, _, err = h.run("tokens", "derive", "--brand", "#3d6bd6", "--project", self.tmp)
        self.assertEqual(code, 3)
        self.assertIn("--force", err)
        self.assertEqual(self.text(project, "tokens/primitives.json"), before)

    def test_a_semantic_file_of_unknown_origin_is_not_touched(self):
        project = self.project()
        before = self.text(project, "tokens/semantic.json")
        code, out, _ = h.run("tokens", "derive", "--brand", "#fffde7", "--force", "--project", self.tmp)
        self.assertEqual(self.text(project, "tokens/semantic.json"), before)
        # The old picks do not fit a near-white brand: focus.ring is brand.500. It is reported, not hidden.
        lock = uixlib.read_json(project.path("tokens/tokens.lock.json"))
        low = [p for p in lock["pairs"] if not p["pass"]]
        self.assertEqual(code, 1 if low else 0)
        self.assertEqual(out.count("Contrast of "), len(low))

    def again(self, project, brand):
        """The same command that a person runs after init."""
        code, out, err = h.run("tokens", "derive", "--brand", brand, "--force", "--project", self.tmp)
        self.assertEqual((code, err), (0, ""), out)
        return out

    def fresh(self, brand):
        shutil.rmtree(self.tmp)
        os.mkdir(self.tmp)
        return self.project(brand, themes=ALL_KINDS, chrome="dark")

    def test_a_brand_after_init_gives_the_same_colours_as_at_init(self):
        files = ["tokens/%s" % n for n in ("semantic.json", "primitives.json", "tokens.css", "tokens.lock.json")]
        for brand in ("#111827", "#fffde7", "#3d6bd6") + HARD:
            with self.subTest(brand=brand):
                want = [self.text(self.fresh(brand), rel) for rel in files]
                made = dict(self.made)
                project = self.fresh("#5b6b7f")
                self.again(project, "#a21caf")
                out = self.again(project, brand)
                self.assertEqual([self.text(project, rel) for rel in files], want)
                self.assertIn("tokens/semantic.json", out)
                self.assertEqual([line[6:] for line in out.splitlines() if line.startswith("note: ")], made["notes"])
                self.assertEqual(out.count("(the brand colour)"), sum(v == brand for v in made["action"].values()))

    def test_a_readable_brand_is_the_button_and_another_shade_is_said_aloud(self):
        out = self.again(self.fresh("#5b6b7f"), "#111827")
        self.assertIn('button in "light": #111827 (the brand colour)', out)
        self.assertNotIn('Theme "light": the button uses', out)
        for theme in ("dark", "dim", "chrome"):
            self.assertRegex(out, 'button in "%s": #[0-9a-f]{6}\n' % theme)
        self.assertRegex(out, 'note: Theme "dark": the button uses brand')

    def test_the_owner_chooses_the_button_of_a_light_brand(self):
        project = self.fresh("#f2cd00")

        def light():
            return {k: uixlib.hex_from_rgba(v) for k, v in uixlib.read_json(project.path("tokens/tokens.lock.json"))["colors"]["light"].items()}

        self.assertEqual(light()["action.bg"], "#f2cd00")
        self.assertNotEqual(light()["action.edge"], "#f2cd00")
        code, out, err = h.run("tokens", "derive", "--brand", "#f2cd00", "--force", "--button", "deep", "--project", self.tmp)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("the owner can choose the button (now: deep)", out)
        self.assertNotEqual(light()["action.bg"], "#f2cd00")
        self.assertEqual(light()["action.bg"], light()["action.edge"])
        self.again(project, "#f2cd00")                                  # the answer stays
        self.assertNotEqual(light()["action.bg"], "#f2cd00")
        kept = uixlib.read_json(project.path("tokens/primitives.json"))["$extensions"]["derive"]
        self.assertEqual((kept["button"], [row["theme"] for row in kept["buttons"]]), ("deep", ["light"]))

    def test_a_project_from_before_the_choice_keeps_its_button_until_asked(self):
        project = self.fresh("#f2cd00")
        h.run("tokens", "derive", "--brand", "#f2cd00", "--force", "--button", "deep", "--project", self.tmp)

        def older(tokens):
            for block in tokens["themes"].values():
                del block["action"]["edge"]
            for pair in tokens["pairs"]:
                pair["fg"] = pair["fg"].replace("action.edge", "action.bg")
        self.edit(project, "semantic", older)
        self.edit(project, "primitives", lambda t: [t["$extensions"]["derive"].pop(key) for key in ("button", "buttons")])
        before = self.text(project, "tokens/semantic.json")
        self.again(project, "#f2cd00")
        self.assertEqual(self.text(project, "tokens/semantic.json"), before)
        code, out, err = h.run("tokens", "derive", "--brand", "#f2cd00", "--force", "--button", "brand", "--project", self.tmp)
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn('button in "light": #f2cd00 (the brand colour)', out)
        self.assertIn("action.edge", self.text(project, "tokens/semantic.json"))

    def test_a_pick_changed_by_hand_is_kept_and_named(self):
        for theme in ("light", "dark", "dim"):
            with self.subTest(theme=theme):
                want = uixlib.read_json(self.fresh("#3d6bd6").path("tokens/semantic.json"))
                project = self.fresh("#5b6b7f")
                own = "{color.fixed.black}" if theme == "light" else "{color.fixed.white}"
                self.edit(project, "semantic", lambda t: t["themes"][theme]["text"].update(main={"$value": own, "$description": "ours"}))
                out = self.again(project, "#3d6bd6")
                want["themes"][theme]["text"]["main"] = {"$value": own, "$description": "ours"}
                self.assertEqual(uixlib.read_json(project.path("tokens/semantic.json")), want)
                notes = [line for line in out.splitlines() if "not the tool's own" in line]
                self.assertEqual(len(notes), 1, out)
                self.assertIn('Theme "%s"' % theme, notes[0])
                self.assertIn("text.main = " + own, notes[0])
                self.again(project, "#3d6bd6")
                self.assertEqual(uixlib.read_json(project.path("tokens/semantic.json")), want)

    def test_a_button_changed_by_hand_keeps_its_label_and_has_no_wrong_note(self):
        project = self.fresh("#5b6b7f")
        self.edit(project, "semantic", lambda t: t["themes"]["dark"].update(
            action={"bg": {"$value": "{color.fixed.white}"}, "text": {"$value": "{color.fixed.black}"}}))
        out = self.again(project, "#111827")
        kept = uixlib.read_json(project.path("tokens/semantic.json"))["themes"]["dark"]["action"]
        self.assertEqual([kept[k]["$value"] for k in ("bg", "text")], ["{color.fixed.white}", "{color.fixed.black}"])
        self.assertIn("action.bg = {color.fixed.white}", out)
        self.assertNotIn('Theme "dark": the button uses', out)
        self.assertIn('Theme "dim": the button uses', out)

    def test_a_label_changed_by_hand_does_not_hold_the_button_back(self):
        project = self.fresh("#5b6b7f")
        self.edit(project, "primitives", lambda t: t["color"]["fixed"].update(paper={"$value": "#fdfdfd"}))
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["action"].update(text={"$value": "{color.fixed.paper}"}))
        out = self.again(project, "#111827")
        self.assertIn('button in "light": #111827 (the brand colour)', out)
        self.assertIn("action.text = {color.fixed.paper}", out)

    def test_own_semantic_names_and_notes_are_kept(self):
        project = self.fresh("#5b6b7f")
        def own(t):
            for block in t["themes"].values():
                block["chart"] = {"line": {"$value": "{color.brand.500}"}}
                block["action"]["bg"]["$description"] = "the main button"
        self.edit(project, "semantic", own)
        out = self.again(project, "#3d6bd6")
        for block in uixlib.read_json(project.path("tokens/semantic.json"))["themes"].values():
            self.assertEqual(block["chart"], {"line": {"$value": "{color.brand.500}"}})
            self.assertEqual(block["action"]["bg"]["$description"], "the main button")
        self.assertNotIn("not the tool's own", out)

    def test_own_colours_are_kept(self):
        project = self.project()
        self.edit(project, "primitives", lambda t: t["color"]["fixed"].update(paper={"$value": "#fdf6e3"}))
        tokens.derive(project, "#3d6bd6", force=True)
        fixed = uixlib.read_json(project.path("tokens/primitives.json"))["color"]["fixed"]
        self.assertEqual(fixed["paper"], {"$value": "#fdf6e3"})

    def test_nothing_is_written_when_it_fails(self):
        project = self.project()
        self.edit(project, "semantic", lambda t: t["themes"]["light"]["bg"].update(page={"$value": "{color.nope.1}"}))
        before = self.text(project, "tokens/primitives.json")
        with self.assertRaises(tokens.TokenError):
            tokens.derive(project, "#3d6bd6", force=True)
        self.assertEqual(self.text(project, "tokens/primitives.json"), before)

    def test_bad_brand_exits_2(self):
        self.project()
        for bad in ("blue", "#12345", "#3d6bd680"):
            self.assertEqual(h.run("tokens", "derive", "--brand", bad, "--force", "--project", self.tmp)[0], 2)


class ExportTest(TokenCase):
    """Every export is read back by a parser of its own; the ints must be those of the lock."""

    def setUp(self):
        super().setUp()
        self.p = self.project("#39ff14", themes=ALL_KINDS, chrome="dark", systemTheme=True)
        self.edit(self.p, "primitives", lambda t: t["color"]["fixed"].update(
            veil={"$value": "#12345678"}, clear={"$value": "#ffffff00"}, low={"$value": "#01020304"}))
        self.wrote = tokens.export(self.p)
        self.lock = uixlib.read_json(self.p.path("tokens/tokens.lock.json"))
        self.want = {theme: self.flat(values) for theme, values in self.lock["colors"].items()}
        self.want["primitives"] = self.flat(self.lock["primitives"])

    def flat(self, values):
        return {re.sub(r"[.-](\w)", lambda m: m.group(1).upper(), name): tuple(v) for name, v in values.items()}

    def out(self, name):
        return self.text(self.p, "dist/tokens/" + name)

    def test_files(self):
        self.assertEqual(sorted(self.wrote), sorted("dist/tokens/" + n for n in (
            "tokens.css", "tailwind.tokens.css", "tailwind.tokens.js", "tokens.dart", "Tokens.kt", "Tokens.swift", "tokens.json")))
        self.assertEqual(self.out("tokens.css"), self.text(self.p, "tokens/tokens.css"))
        for rel in self.wrote:
            head = self.text(self.p, rel)[:120]
            self.assertIn("GENERATED by uixmap tokens.py", head, rel)

    def test_css(self):
        css = self.css(self.p)
        places = {"light": ':root, :root[data-theme="light"]', "dark": ':root[data-theme="dark"]',
                  "dim": ':root[data-theme="dim"]', "chrome": '[data-surface="chrome"]', "primitives": ":root"}
        for place, selector in places.items():
            found = {re.sub(r"-(\w)", lambda m: m.group(1).upper(), name[2:]): uixlib.rgba_from_hex(value)
                     for name, value in css[(selector, ())].items() if name.startswith("--") and value.startswith("#")}
            self.assertEqual(found, self.want[place], place)

    def classes(self, name, pattern, read):
        """{place: {name: rgba}} of the classes in a Dart, Kotlin or Swift file."""
        found = {}
        for title, body in re.findall(r"Uix(\w+) \{\n(.*?)\n\}", self.out(name), re.S):
            place = title[0].lower() + title[1:]
            if place in self.want:
                rows = [re.search(pattern, line) for line in body.split("\n")]
                self.assertTrue(all(rows), place)
                found[place] = {row.group(1): read(row) for row in rows}
        return found

    @staticmethod
    def argb(row):
        a, r, g, b = bytes.fromhex(row.group(2))
        return r, g, b, a

    def test_dart(self):
        found = self.classes("tokens.dart", r"static const Color (\w+) = Color\(0x([0-9A-F]{8})\);$", self.argb)
        self.assertEqual(found, self.want)

    def test_kotlin(self):
        self.assertEqual(self.classes("Tokens.kt", r"val (\w+) = Color\(0x([0-9A-F]{8})\)$", self.argb), self.want)

    def test_swift(self):
        pattern = r"static let (\w+) = Color\(\.sRGB, red: (\d+)/255\.0, green: (\d+)/255\.0, blue: (\d+)/255\.0, " \
                  r"opacity: (\d+)/255\.0\)$"
        self.assertEqual(self.classes("Tokens.swift", pattern, lambda m: tuple(int(m.group(i)) for i in (2, 3, 4, 5))), self.want)

    def test_tailwind_js(self):
        found = {}
        for place, body in re.findall(r"\n +(\w+): \{\n((?: +\w+: '#[0-9a-f]+',\n)+)", self.out("tailwind.tokens.js")):
            found[place] = {n: uixlib.rgba_from_hex(v) for n, v in re.findall(r"(\w+): '(#[0-9a-f]+)'", body)}
        self.assertEqual(found, self.want)

    def test_json(self):
        data = json.loads(self.out("tokens.json"))
        found = {theme: self.flat(values) for theme, values in data["colors"].items()}
        found["primitives"] = self.flat(data["primitives"])
        self.assertEqual(found, self.want)
        self.assertEqual(data["numbers"], self.lock["numbers"])

    def test_tailwind_css_never_points_at_itself(self):
        own = {name for block in self.css(self.p).values() for name in block}
        rules = list(uixlib.css_rules(self.out("tailwind.tokens.css")))
        self.assertEqual(rules[0][0], "@theme inline")
        names = [name for name, _, _ in rules[0][1]]
        self.assertEqual(len(names), len(set(names)))
        for name, value, _ in rules[0][1]:
            self.assertRegex(name, r"^--(color|spacing|radius|text|font|shadow|ease)-")
            self.assertNotIn(name, own)
            self.assertIn(re.fullmatch(r"var\((--[\w-]+)\)", value).group(1), own)
        self.assertIn("--color-bg-page", names)

    def test_js_theme_points_at_the_variables(self):
        theme = self.out("tailwind.tokens.js").split("\n  theme: ", 1)[1]
        self.assertNotIn("#", theme)
        own = {name for block in self.css(self.p).values() for name in block}
        used = re.findall(r"'var\((--[\w-]+)\)'", theme)
        self.assertTrue(used)
        self.assertLessEqual(set(used), own)

    def test_old_css_is_built_before_the_export(self):
        self.edit(self.p, "primitives", lambda t: t["color"]["fixed"].update(veil={"$value": "#abcdef"}))
        tokens.export(self.p)
        self.assertIn("#abcdef", self.text(self.p, "tokens/tokens.css"))
        self.assertIn("0xFFABCDEF", self.out("tokens.dart"))


class VerifyTest(TokenCase):
    LINE = r"^[\w.]+: (checked|not checked) \(.+\)$"

    def setUp(self):
        super().setUp()
        self.p = self.project("#3d6bd6", themes=LIGHT_DARK)
        tokens.export(self.p)

    def test_every_line_says_checked_or_not_checked(self):
        code, out, _ = h.run("tokens", "verify", "--project", self.tmp)
        self.assertEqual(code, 0, out)
        lines = out.strip().split("\n")
        self.assertEqual(len(lines), 7)
        for line in lines:
            self.assertRegex(line, self.LINE)

    def test_without_tools(self):
        code, out, _ = h.run("tokens", "verify", "--project", self.tmp, env={"PATH": self.tmp})
        self.assertEqual(code, 0)
        for name, tool in (("tailwind.tokens.js", "node"), ("tokens.dart", "dart"), ("Tokens.kt", "kotlinc"),
                           ("Tokens.swift", "swiftc")):
            self.assertIn("%s: not checked (%s not found)" % (name, tool), out)
        results = uixlib.read_json(self.p.path("dist/tokens/verify.json"))["results"]
        self.assertEqual(results["tokens.dart"], {"result": "not checked", "tool": "dart", "detail": "dart not found"})

    def test_broken_files_fail(self):
        for name, text in (("tokens.css", ":root{--a:;}"), ("tokens.json", "{"), ("tailwind.tokens.css",
                           "@theme inline{--space-4:var(--space-4);}")):
            uixlib.write_text(self.p.path("dist/tokens", name), text)
        os.unlink(self.p.path("dist/tokens/tokens.dart"))
        code, out, _ = h.run("tokens", "verify", "--project", self.tmp)
        self.assertEqual(code, 1)
        for line in ("tokens.css: FAILED (built-in parser)", "tokens.json: FAILED (built-in parser)",
                     "tailwind.tokens.css: FAILED (built-in parser)", "tokens.dart: FAILED (dart)"):
            self.assertIn(line, out)

    @unittest.skipIf(os.name == "nt", "the stand-in tool is a shell script")
    def test_tool_error_is_a_failure_with_its_text(self):
        tool = os.path.join(self.tmp, "dart")
        uixlib.write_text(tool, "#!/bin/sh\necho broken here\nexit 65\n")
        os.chmod(tool, 0o755)
        code, out, err = h.run("tokens", "verify", "--project", self.tmp, env={"PATH": self.tmp})
        self.assertEqual(code, 1)
        self.assertIn("tokens.dart: FAILED (dart)", out)
        self.assertIn("broken here", err)


if __name__ == "__main__":
    unittest.main()
