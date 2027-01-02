"""look.py: the drawn directions, the owner's choice and the signs of a dated look."""
import sys

sys.dont_write_bytecode = True

import copy
import os
import shutil
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

sys.path.insert(0, os.path.join(h.PLUGIN, "scripts"))
import baseboards
import look


def direction(name, ar):
    return {"id": name, "name": {"en": name.title(), "ar": ar}, "idea": "An idea.", "remember": "One thing.", "risk": "A risk.",
            "from": ["counter.md:14"], "axes": {a: "%s of %s" % (a, name) for a in look.AXES},
            "laws": ["A thick edge can be pressed.", {"en": "A shadow lies above.", "ar": "الظل يعني أنه فوق."}],
            "near": {"style": "paper", "different": "The tag hangs."}}


LOOK = {"v": 1, "screen": "Seeds", "usual": "Green on cream", "directions":
        [direction("market", "السوق"), direction("garden", "الحديقة"), direction("label", "الملصق")]}


def page(ids, extra=""):
    parts = "".join('<div data-part="%s"><input><br></div>' % p for p in look.PARTS)
    return "<!DOCTYPE html><html><head>%s</head><body>%s</body></html>" % (
        extra, "".join('<section data-look="%s">%s</section>' % (i, parts) for i in ids))


class LookCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-look-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        code, out, err = h.run("scaffold", "init", "--project", self.tmp, "--id", "seed", "--name", "Seedbox", "--langs", "en,ar")
        self.assertEqual(code, 0, out + err)
        self.project = h.uixlib.find_project(self.tmp)
        self.data = copy.deepcopy(LOOK)
        self.save(page(["market", "garden", "label"]))

    def save(self, source=None):
        os.makedirs(self.project.path("look"), exist_ok=True)
        h.uixlib.write_json(self.project.path("look", "look.json"), self.data)
        if source is not None:
            h.uixlib.write_text(self.project.path("look", "directions.html"), source)

    def codes(self):
        return sorted({f.code if hasattr(f, "code") else f.check for f in look.check(self.project)})

    def look(self, *args):
        return h.run("look", *args, "--project", self.tmp)


class Directions(LookCase):
    def test_complete(self):
        self.assertEqual(self.codes(), ["L07"], "only the choice is open")

    def test_nothing_yet(self):
        shutil.rmtree(self.project.path("look"))
        self.assertEqual(self.codes(), ["L01"])

    def test_the_card_of_a_direction(self):
        """Its laws, and the style of the library that is closest."""
        for change, code in (({"laws": ["One."]}, "L08"), ({"laws": ["1", "2", "3", "4", "5"]}, "L08"), ({"near": {"style": "moon", "different": "x"}}, "L09"),
                             ({"near": {"style": "paper"}}, "L09"), ({"near": None}, "L09"), ({"near": {"style": "none", "different": "No style hangs."}}, None)):
            self.data = copy.deepcopy(LOOK)
            self.data["directions"][0].update(change)
            self.save()
            self.assertEqual([c for c in self.codes() if c != "L07"], [code] if code else [], change)

    def test_the_foot_of_a_board_names_the_chosen_look(self):
        import build
        style = lambda: build.Source(self.project).named_style()
        self.assertIsNone(style(), "nothing was chosen")
        text = page(["market", "garden", "label"])
        self.data["choice"] = {"direction": "garden", "sha": h.uixlib.look_seal(self.data, "garden", None, text)}
        self.save()
        found = style()
        self.assertEqual((found["name"], found["near"]), (self.data["directions"][1]["name"], "paper"))
        self.assertTrue(found["from"]["en"])
        self.data["directions"][1]["idea"] = "Another idea."
        self.save()
        self.assertIsNone(style(), "it changed after the owner chose it")
        config = self.project.path("board.config.json")
        data = h.uixlib.read_json(config)
        data["project"]["style"] = "Old words"
        h.uixlib.write_json(config, data)
        self.assertIsNone(style(), "older words do not stand for a look that waits for a new yes")
        del self.data["choice"]
        self.save()
        self.assertEqual((style()["name"], style()["near"]), ("Old words", ""), "an older project keeps the words it wrote")

    def test_two_are_not_enough(self):
        self.data["directions"].pop()
        self.save()
        self.assertIn("L02", self.codes())

    def test_a_finished_design_keeps_its_one_look(self):
        del self.data["directions"][1:]
        self.data["kept"] = "old"
        self.save(page(["market"]))
        self.assertIn("L02", self.codes(), "the source it names is not there")
        h.uixlib.write_json(self.project.path("migration", "old", "source.json"), {"v": 1, "id": "old"})
        self.assertNotIn("L02", self.codes())

    def test_same_look_in_two_colours(self):
        axes = dict(self.data["directions"][0]["axes"], colour="blue", type="other", shape="other")
        self.data["directions"][1]["axes"] = axes
        self.save()
        self.assertIn("L03", self.codes())

    def test_no_fact_of_the_product(self):
        self.data["directions"][0]["from"] = [" "]
        self.save()
        self.assertIn("L04", self.codes())

    def test_a_part_is_not_drawn(self):
        self.save(page(["market", "garden", "label"]).replace('data-part="radio"', "", 1))
        found = [f for f in look.check(self.project) if "does not draw" in f.message]
        self.assertEqual(len(found), 1)
        self.assertIn("radio", found[0].message)
        self.data["leave_out"] = {"radio": "Nothing here is one of many."}
        self.save()
        self.assertNotIn("L05", self.codes())

    def test_network(self):
        fonts = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Rubik">'
        self.save(page(["market", "garden", "label"], fonts))
        self.assertNotIn("L06", self.codes())
        for bad in ('<script src="https://cdn.example.com/a.js"></script>', "<style>body{background:url(//x.example/a.png)}</style>",
                    '<link href="https://fonts.googleapis.com.example/x.css">', '<script>fetch("https://api.x.com/a")</script>',
                    '<object data="https://x.com/a.svg"></object>', '<svg><image xlink:href="//x.com/a.png"/></svg>',
                    '<img srcset="a.png 1x, https://x.com/b.png 2x">', '<style>a{background:image-set("https://x.com/a.png" 1x)}</style>',
                    '<p style="background:url(https://x.com/a.png)"></p>', '<script>import("//x.com/a.js")</script>'):
            self.save(page(["market", "garden", "label"], bad))
            self.assertIn("L06", self.codes(), bad)

    def test_not_the_network(self):
        for good in ('<a href="https://x.com">x</a>', "<p>Open https://x.com</p>", '<svg xmlns="http://www.w3.org/2000/svg"></svg>',
                     '<script>// a comment\nvar n="http://www.w3.org/2000/svg";</script>', '<input placeholder="https://x.com">',
                     '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'):
            self.save(page(["market", "garden", "label"], good))
            self.assertNotIn("L06", self.codes(), good)

    def test_build(self):
        self.assertEqual(self.look("build")[0], 0)
        self.assertTrue(os.path.isfile(self.project.path("dist", "look.html")))
        self.data["directions"].pop()
        self.save()
        os.remove(self.project.path("dist", "look.html"))
        self.assertEqual(self.look("build")[0], 1)
        self.assertFalse(os.path.exists(self.project.path("dist", "look.html")))


class Ideas(LookCase):
    """look/art.json: the ideas that a look carries through."""
    IDEA = {"id": "ring", "where": ["chips"], "never": ["labels"], **{key: "Words." for key in look.ART_KEYS}}

    def art(self, data):
        h.uixlib.write_json(self.project.path("look", "art.json"), data)
        return sorted((f.check, f.level) for f in look.art(self.project)[1])

    def test_nobody_wrote_it_is_a_warning(self):
        self.assertEqual([(f.check, f.level) for f in look.art(self.project)[1]], [("L11", "warning")])

    def test_a_quiet_look_says_why(self):
        self.assertEqual(self.art({"v": 1, "quiet": "Read in a hurry."}), [])
        self.assertEqual(self.art({"v": 1, "ideas": []}), [("L11", "error")])

    def test_an_idea_answers_every_question(self):
        self.assertEqual(self.art({"v": 1, "ideas": [self.IDEA]}), [])
        for key in list(look.ART_KEYS) + ["where", "never", "id"]:
            with self.subTest(key=key):
                self.assertEqual(self.art({"v": 1, "ideas": [{k: v for k, v in self.IDEA.items() if k != key}]}), [("L12", "error")])

    def test_five_are_noise_and_names_are_their_own(self):
        self.assertEqual(self.art({"v": 1, "ideas": [dict(self.IDEA, id="i%d" % n) for n in range(5)]}), [("L11", "error")])
        self.assertEqual(self.art({"v": 1, "ideas": [self.IDEA, self.IDEA]}), [("L12", "error")])

    def test_the_command(self):
        self.art({"v": 1, "ideas": [self.IDEA]})
        code, out, err = self.look("art")
        self.assertEqual(code, 0, out + err)
        self.assertIn("ring: Words.", out)
        self.assertEqual(h.run("look", "art", "--style", "nothing")[0], 2)

    def test_every_style_of_the_library_has_its_entry(self):
        data = h.uixlib.read_json(os.path.join(h.PLUGIN, "data", "art.json"))
        styles = h.uixlib.read_json(os.path.join(h.PLUGIN, "data", "library.json"))["styles"]
        names = [one["id"] if isinstance(one, dict) else one for one in styles]
        self.assertEqual(sorted(data["styles"]), sorted(names))
        for name, ideas in list(data["styles"].items()) + [("uix-map", data["uix-map"])]:
            with self.subTest(style=name):
                self.assertEqual(self.art({"v": 1, "ideas": ideas} if ideas else {"v": 1, "quiet": "Order."}), [])


class Choice(LookCase):
    def choose(self, words, name="garden", *more):
        return self.look("choose", "--direction", name, "--words", words, *more)[0]

    def test_named(self):
        for words in ("I take Garden", "number 2", "رقم ٢", "عجبتني الحديقة", "garden please", "the second one", "الثاني", "I like the second",
                      "number 2, not number 1", "الحديقة أحلى من الكل"):
            self.save()
            self.assertEqual(self.choose(words), 0, words)
            self.assertEqual(self.codes(), [], words)

    def test_not_a_choice(self):
        for words in ("continue", "the nice one", "not Garden", "مو الحديقة", "ما أريد رقم 2", "Garden?", "number 12", "number 1", "",
                      "anything but number 2", "الحديقة لا، السوق", "garden. no wait, market", "give me 2 more days", "2.5", "wait a second",
                      "كلشي إلا الحديقة", "كل شي غير الحديقة", "number 2 or number 3", "number 2 with the buttons of number 1"):
            self.assertEqual(self.choose(words), 3, words)
        self.assertEqual(self.codes(), ["L07"])

    def test_a_name_is_not_yet_a_choice(self):
        for words in ("garden is ugly", "I hate garden", "drop garden", "maybe garden", "what is garden", "garden - no", "garden if you fix the colour",
                      "garden was the old one", "الحديقة بشعة", "الحديقة ممكن", "شيل الحديقة", "market is better than garden", "السوق أحلى من الحديقة",
                      "garden is fine but I want market", "garden I think, not sure", "garden is meh", "garden gives me a headache", "الثاني سيء",
                      "الحديقة مملة", "garden looks like every other shop", "why garden", "garden, my head hurts", "garden but market", "garden but market is nicer", "is garden good",
                      "so-so garden", "garden really", "garden is good is it", "good garden", "garden but it is odd"):
            self.assertEqual(self.choose(words), 3, words)
        for words in ("let's go with the second one", "number two", "اختار الحديقة", "نمشي على رقم 2", "رقم 2 بس الظل خفيف", "garden, make the buttons bigger", "garden looks great, take it", "الحديقة هي الأفضل"):
            self.assertEqual(self.choose(words), 0, words)
        self.assertEqual(self.choose("garden, and nothing from market", "garden", "--mix", "button=market"), 3)

    def test_mix(self):
        self.assertEqual(self.choose("number 2 with the buttons of number 1", "garden", "--mix", "button=market"), 0)
        data = look.data_of(self.project)
        self.assertEqual((data["asked"]["mix"], "choice" in data), ({"button": "market"}, False), "nobody says yes to a mix they have not seen")
        found = [f for f in look.check(self.project) if f.check == "L07"]
        self.assertIn("mix that nobody has drawn", found[0].message)
        self.assertEqual(self.choose("number 2", "garden", "--mix", "button=market"), 3, "market was not named")
        self.assertEqual(self.choose("number 2 and 1", "garden", "--mix", "hat=market"), 2)

    def test_a_changed_direction_is_shown_again(self):
        self.assertEqual(self.choose("number 2"), 0)
        self.data = look.data_of(self.project)
        self.data["directions"][1]["idea"] = "Something else."
        self.save()
        self.assertEqual(self.codes(), ["L07"])

    def test_a_changed_page_or_mix_is_shown_again(self):
        self.assertEqual(self.choose("number 2 with the buttons of number 1", "garden", "--mix", "button=market"), 0)
        self.data = look.data_of(self.project)
        both = direction("both", "الاثنين")
        both.update(mix_of=["garden", "market"], axes=dict(self.data["directions"][1]["axes"], controls="keys"))
        self.data["directions"].append(both)
        self.save(page(["market", "garden", "label", "both"]))
        self.assertEqual(self.codes(), ["L07"], "a mix may be like the two it comes from")
        self.assertEqual(self.choose("number 4", "both"), 0)
        self.assertEqual((self.codes(), "asked" in look.data_of(self.project)), ([], False))
        h.uixlib.write_text(self.project.path("look", "directions.html"), page(["market", "garden", "label", "both"]) + "<p>New</p>")
        self.assertEqual(self.codes(), ["L07"])

    def test_a_mix_is_no_third_direction(self):
        self.data["directions"][2]["mix_of"] = ["market", "garden"]
        self.save()
        self.assertIn("L02", self.codes())
        self.data["directions"][2]["mix_of"] = ["market", "moon"]
        self.save()
        self.assertIn("L10", self.codes())

    def test_the_hook_shows_the_sentence(self):
        import hook
        hook.uixlib = h.uixlib
        for command in ('python3 "$ROOT/scripts/look.py" choose --direction garden --words "number 2" --mix button=market',
                        "python3 -c 'import look; look.choose(p, \"garden\", \"number 2\", [])'"):
            given = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": self.tmp}
            said = (hook.on_pre(given, self.project) or {}).get("hookSpecificOutput", {})
            self.assertEqual(said.get("permissionDecision"), "ask", command)
            self.assertIn("number 2", said["permissionDecisionReason"])
        given["tool_input"]["command"] = "python3 look.py check"
        self.assertIsNone(hook.on_pre(given, self.project))

    def test_the_design_system_board_tells_the_style(self):
        h.edit_json(self.project.path("board.config.json"), lambda c: c.update(demo=True))
        for name in ("02-design-system", "06-components"):
            self.assertEqual(h.run("scaffold", "board", "--id", "shared/" + name, "--title", name, "--kind", "system", "--purpose", "P", "--add", "--project", self.tmp)[0], 0)

        def built(name="02-design-system"):
            code, out, err = h.run("build", "build", "--project", self.tmp)
            manifest = h.uixlib.read_json(self.project.path("dist", ".manifest.json"))["boards"]["shared/" + name]
            with open(self.project.path("dist", "shared--%s.html" % name), encoding="utf-8") as fh:
                return "The tag hangs." in fh.read(), manifest["hash"]

        before, gallery = built(), built("06-components")
        self.assertFalse(before[0], "no choice, no style")
        self.assertEqual(self.choose("number 2"), 0)
        after = built()
        self.assertTrue(after[0])
        self.assertNotEqual(before[1], after[1], "another style is another board")
        self.assertEqual(gallery, built("06-components"))

    def test_design_system_waits_for_it(self):
        self.assertEqual(h.run("scaffold", "board", "--id", "shared/02-design-system", "--title", "Design system", "--kind", "system", "--purpose", "P",
                               "--add", "--project", self.tmp)[0], 0)

        def found():
            return [f for f in baseboards.Check(self.project).run() if f.check == "B15"]

        self.assertEqual([f.level for f in found()], ["warning"])
        h.edit_json(self.project.path("boards.json"), lambda d: next(
            b for b in d["boards"] if b["id"] == "shared/02-design-system").update(status="proposed"))
        self.assertEqual([f.level for f in found()], ["error"])
        self.assertEqual(self.choose("number 2"), 0)
        self.assertEqual(found(), [])


class Signs(LookCase):
    def test_signs_of_a_dated_look(self):
        for name in "abcd":
            os.makedirs(self.project.path("components", name))
            h.uixlib.write_text(self.project.path("components", name, "component.css"),
                                ".c-%s{border:var(--border-thin) solid var(--border-main)}" % name)
        before = look.signs(self.project)
        self.assertTrue([s for s in before if "4 of 4 components are held" in s], before)
        self.assertTrue([s for s in before if "Only 0 of 4" in s], before)
        for name in "abcd":
            h.uixlib.write_text(self.project.path("components", name, "component.css"),
                                ".c-%s{background:var(--bg-raised);transition:transform var(--motion-duration-fast)}" % name)
        self.assertFalse([s for s in look.signs(self.project) if "components" in s])

    def test_broken_files_do_not_crash(self):
        for name in ("space", "type", "semantic", "primitives"):
            h.uixlib.write_json(self.project.path("tokens", name + ".json"), {"radius": 3, "themes": [], "family": None})
        self.assertEqual(look.signs(self.project), [])
        self.data["directions"] = [3, {"id": None}, {"id": "a", "axes": 4, "from": 5}, {"id": "b", "from": True}]
        self.save()
        self.assertEqual(self.look("check")[0], 1)


if __name__ == "__main__":
    unittest.main()
