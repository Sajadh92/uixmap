"""boardconfig.py: apply, set, effect, import and the versions of the file."""
import json
import os
import re
import unittest

from p2_helpers import ProjectCase, boardconfig, load, paste, save, understanding


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


class Apply(ProjectCase):
    def setUp(self):
        super().setUp()
        self.first = load(self.path("board.config.json"))
        self.data = self.main_board()

    def test_sources_and_open_questions(self):
        config = self.apply(self.data, {"A4@merchant": "=simple", "B2": "~ لون هادئ", "E3": "?"})
        project, merchant = config["answers"]["project"], config["answers"]["interfaces"]["merchant"]
        self.assertEqual((merchant["style"]["value"], merchant["style"]["source"]), ("medium", "auto"))
        self.assertEqual((merchant["density"]["value"], merchant["density"]["source"]), ("simple", "user"))
        self.assertEqual((project["languages"]["value"], project["languages"]["source"]), (["ar", "en"], "detected"))
        self.assertIn("ar.json:1", project["languages"]["evidence"])
        self.assertEqual((project["design_system"]["value"], project["design_system"]["source"]), ("own", "auto"))
        self.assertEqual(project["logo"]["detail"], {"path": "public/logo.svg"})
        self.assertEqual((project["abofles"]["value"], project["styles"]["value"]), ("skip", ["clean"]))
        for key in ("colour", "rules_review", "better_design"):
            self.assertNotIn(key, project, "nothing is written silently")
        self.assertEqual(config["answers"]["pending"], [{"q": "B2", "text": "لون هادئ"}])
        self.assertLessEqual({"B2", "E3"}, set(config["answers"]["unanswered"]))
        self.assertEqual(config["answers"]["questions"], {"set": "main", "rev": 1})
        with self.assertRaisesRegex(understanding.UserError, "E3"):
            boardconfig.answer(config, None, "rules_review")
        self.assertEqual(boardconfig.answer(config, "merchant", "languages"), project["languages"])

    def test_facets_follow_the_options(self):
        config = self.apply(self.data)
        merchant = config["interfaces"]["merchant"]
        self.assertEqual(merchant["screen"], {"value": ["phone", "desktop"], "from": ["screens"]})
        self.assertEqual(merchant["input"]["value"], ["touch", "pointer", "keys"])
        self.assertEqual(merchant["host"]["value"], ["web"])
        self.assertEqual(config["project"]["lang"], {"value": ["rtl", "bidi", "multilang"], "from": ["languages"]})
        self.assertEqual(config["interfaces"]["shop"]["screen"]["value"], ["phone", "desktop"], "the general proposal counts too")
        # rules.py reads the same facets under "answers".
        self.assertEqual(config["answers"]["interfaces"]["merchant"]["screen"], merchant["screen"])
        self.assertEqual(config["answers"]["project"]["lang"], config["project"]["lang"])

    def test_no_tag_is_an_answer_too(self):
        self.apply(self.data)
        self.ok(boardconfig, "set", "--project", self.root, "--key", "languages", "--value", "en", "--said", "English only")
        entry = load(self.path("board.config.json"))["answers"]["project"]["languages"]
        self.assertEqual(entry["tags"], {"lang": []})
        save(self.path("board.config.json"), dict(self.first))
        self.ok(boardconfig, "set", "--project", self.root, "--interface", "shop", "--key", "languages", "--value", "en",
                "--said", "English only")
        config = load(self.path("board.config.json"))
        self.assertEqual(config["project"]["lang"]["value"], "unknown")
        self.assertNotIn("rtl", config["interfaces"]["shop"]["lang"]["value"])

    def test_engine_keys(self):
        config = self.apply(self.data, {"C1": "=light,dark,dark-chrome", "F3": "=ar"})
        self.assertEqual([(row["id"], row["dir"]) for row in config["langs"]], [("ar", "rtl"), ("en", "ltr")])
        self.assertEqual([(row["id"], row["kind"]) for row in config["themes"]], [("light", "light"), ("dark", "dark")])
        self.assertEqual((config["chrome"], config["systemTheme"], config["project"]["barLang"]), ("dark", True, "ar"))
        for key in ("checks", "demo"):
            self.assertEqual(config[key], self.first[key])

    def test_devices(self):
        def devices():
            return {row["id"]: row["devices"] for row in load(self.path("interfaces.json"))["interfaces"]}
        self.apply(self.data)
        self.assertEqual(devices(), {"merchant": ["phone-ios", "phone-android", "laptop"], "shop": ["phone-ios", "phone-android", "laptop"]})
        self.ok(boardconfig, "set", "--project", self.root, "--key", "platform", "--interface", "merchant", "--value", "android",
                "--said", "بس اندرويد")
        self.assertEqual(devices()["merchant"], ["phone-android", "laptop"])

    def test_conflict_is_not_applied(self):
        config = self.apply(self.data, {"A3@merchant": "=simple,heavy"}, code=1)
        self.assertNotIn("style", config["answers"]["interfaces"]["merchant"])
        self.assertIn("A3@merchant", config["answers"]["unanswered"])
        self.assertEqual(config["answers"]["interfaces"]["merchant"]["density"]["value"], "heavy")

    def test_an_older_board_does_not_replace_the_users_choice(self):
        self.apply(self.data)
        self.ok(boardconfig, "set", "--project", self.root, "--key", "style", "--interface", "merchant", "--value", "heavy",
                "--said", "اريده ثقيل")
        config = self.apply(self.data)
        style = config["answers"]["interfaces"]["merchant"]["style"]
        self.assertEqual((style["value"], style["source"], style["said"]), ("heavy", "user", "اريده ثقيل"))

    def test_no_answer_keeps_the_old_value(self):
        self.apply(self.data)
        config = self.apply(self.data, {"A3@merchant": "?"})
        self.assertEqual(config["answers"]["interfaces"]["merchant"]["style"]["value"], "medium")
        self.assertNotIn("A3@merchant", config["answers"]["unanswered"])

    def test_the_same_answers_again_write_nothing(self):
        self.apply(self.data)
        before = read(self.path("board.config.json"))
        self.apply(self.data)
        self.assertEqual(read(self.path("board.config.json")), before)

    def test_facet_question_goes_to_the_profile(self):
        data = self.new("understanding", "--only", "T")
        self.apply(data, {"T-net@merchant": "=weak"})
        profile = load(self.path("understanding", "merchant.profile.json"))
        self.assertEqual(profile["facets"]["net"], {"tags": ["weak"], "evidence": "answer:T-net@merchant"})
        data = self.new("understanding", "--only", "T-net@merchant")
        self.apply(data, {"T-net@merchant": "=none"})
        self.assertEqual(load(self.path("understanding", "merchant.profile.json"))["facets"]["net"]["tags"], [])

    def test_a_facet_left_to_claude_stays_open_and_asks_for_files(self):
        before = load(self.path("understanding", "merchant.profile.json"))
        data = self.new("understanding", "--only", "T-net@merchant")
        self.parse(data, paste(data, {"T-net@merchant": "?"}))
        stem = self.path("understanding", "answers", "understanding-r%d.json" % data["rev"])
        code, out, err = self.run_script(boardconfig, "apply", "--project", self.root, "--answers", stem,
                                         "--questions", os.path.join(self.root, "asked.json"))
        self.assertEqual(load(self.path("understanding", "merchant.profile.json")), before)
        command = re.search(r"--evidence \"([^\"]+)\"", out + err).group(1)
        self.assertTrue(command.startswith("answer:T-net@merchant; "), command)
        self.assertIn("files", out + err)
        self.assertIn("claude:", out + err)

    def test_answers_of_another_board(self):
        stem = self.path("understanding", "answers", "main-r1")
        self.parse(self.data, paste(self.data))
        other = self.main_board()
        path = os.path.join(self.root, "other.json")
        save(path, other)
        code, _, err = self.run_script(boardconfig, "apply", "--project", self.root, "--answers", stem + ".json", "--questions", path)
        self.assertEqual(code, 2)
        self.assertIn("same board", err)


class Effect(ProjectCase):
    def setUp(self):
        super().setUp()
        self.apply(self.main_board())
        self.boards = read(self.path("boards.json"))

    def set(self, *args, code=0):
        found, out, err = self.run_script(boardconfig, "set", "--project", self.root, "--said", "كلام المستخدم", *args)
        self.assertEqual(found, code, out + err)
        self.assertEqual(read(self.path("boards.json")), self.boards)
        return json.loads(out.splitlines()[0]) if code == 0 else err

    def test_every_answer_has_an_effect_and_no_effect_is_left_over(self):
        self.assertEqual(set(boardconfig.EFFECTS), {"voice" if key.startswith("voice_") else key for key in boardconfig._keys()})

    def test_colour(self):
        done = self.set("--key", "colour", "--value", "custom", "--detail", '{"hex":"#0a7d4f"}')
        self.assertEqual((done["rebuild"], len(done["review"]), done["actions"]), ("all", 4, ["tokens", "build"]))
        again = self.set("--key", "colour", "--value", "custom", "--detail", '{"hex":"#0a7d50"}')
        self.assertEqual(again["rebuild"], "all", "another hex is a change")

    def test_language(self):
        added = self.set("--key", "languages", "--value", "ar,en,ckb")
        self.assertEqual((added["rebuild"], len(added["review"])), ("all", 4))
        self.assertLessEqual({"strings", "glyphs"}, set(added["actions"]))
        self.assertTrue(added["blocks"])
        removed = self.set("--key", "languages", "--value", "ar")
        self.assertEqual((removed["actions"], removed["blocks"]), (["frames", "rematch", "build"], []))

    def test_order_of_languages(self):
        self.assertEqual(self.set("--key", "languages", "--value", "en,ar")["actions"], ["build"])
        self.assertEqual(load(self.path("board.config.json"))["langs"][0]["id"], "en")

    def test_screen_touches_one_interface(self):
        done = self.set("--key", "screens", "--interface", "merchant", "--value", "phone,desktop,tv")
        self.assertEqual(done["review"], ["shared/01-logo", "shared/02-design-system", "merchant/10-orders"])
        self.assertEqual((done["rebuild"], done["scope"]), ("interface", "interface:merchant"))
        self.assertIn("rematch", done["actions"])
        self.assertEqual(self.set("--key", "screens", "--interface", "merchant", "--value", "phone")["review"], done["review"])

    def test_theme_added(self):
        done = self.set("--key", "themes", "--value", "light,dark,dim")
        self.assertEqual(len(done["review"]), 4, "every approved board")

    def test_style(self):
        done = self.set("--key", "style", "--interface", "merchant", "--value", "heavy")
        self.assertEqual((done["actions"], done["rebuild"]), (["tokens", "build"], "all"))
        self.assertIn("shop/10-home", done["review"], "all interfaces share the tokens")

    def test_tech_changes_a_facet(self):
        self.assertIn("rematch", self.set("--key", "tech", "--interface", "merchant", "--value", "mobile-app")["actions"])

    def test_helper_changes_nothing(self):
        done = self.set("--key", "abofles", "--value", "skip")
        self.assertEqual((done["actions"], done["rebuild"], done["review"]), ([], "none", []))

    def test_dry_run_and_effect_write_nothing(self):
        before = read(self.path("board.config.json"))
        self.set("--key", "colour", "--value", "neutral", "--dry-run")
        self.ok(boardconfig, "effect", "--project", self.root, "--key", "colour", "--value", "neutral")
        self.ok(boardconfig, "effect", "--project", self.root, "--all", "--preview")
        self.assertEqual(read(self.path("board.config.json")), before)

    def test_rev_history_and_open_lists(self):
        before = load(self.path("board.config.json"))["answers"]["rev"]
        self.set("--key", "better_design", "--value", "skip")
        config = load(self.path("board.config.json"))
        self.assertEqual(config["answers"]["rev"], before + 1)
        self.assertNotIn("F1", config["answers"]["unanswered"])
        with open(self.path("understanding", "answers", "history.jsonl"), encoding="utf-8") as fh:
            last = json.loads(fh.read().splitlines()[-1])
        self.assertEqual((last["rev"], last["key"], last["new"], last["source"]), (before + 1, "project.better_design", "skip", "user"))

    def test_exception(self):
        self.set("--key", "colour", "--value", "neutral", "--waiver", "W-2", "--advice", "الاخضر اوضح")
        entry = load(self.path("board.config.json"))["answers"]["project"]["colour"]
        self.assertEqual(entry["waiver"], {"exception": "W-2", "advice": "الاخضر اوضح"})
        self.assertIn("W-3", self.set("--key", "colour", "--value", "auto", "--waiver", "X-2", "--advice", "a", code=2))
        self.assertIn("together", self.set("--key", "colour", "--value", "auto", "--waiver", "W-2", code=2))

    def test_mistakes(self):
        for args, text in (
                (("--key", "color", "--value", "auto"), "no answer key"),
                (("--key", "style", "--value", "heavy"), "add --interface"),
                (("--key", "style", "--interface", "nobody", "--value", "heavy"), "not in interfaces.json"),
                (("--key", "colour", "--interface", "merchant", "--value", "auto"), "leave --interface out"),
                (("--key", "colour", "--value", "gold"), "no option gold"),
                (("--key", "colour", "--value", "custom"), "needs --detail"),
                (("--key", "colour", "--value", "custom", "--detail", '{"hex":"green"}'), "#0f766e"),
                (("--key", "colour", "--value", "custom", "--detail", "{"), "not valid JSON"),
                (("--key", "logo", "--value", "custom", "--detail", '{"path":"none.svg"}'), "does not exist"),
                (("--key", "style", "--interface", "merchant", "--value", "simple,heavy"), "one value")):
            with self.subTest(text):
                self.assertIn(text, self.set(*args, code=2))

    def test_show(self):
        text = self.ok(boardconfig, "show", "--project", self.root, "--interface", "merchant")
        self.assertIn("interfaces.merchant.style = \"medium\"", text)
        self.assertNotIn("project.", text)


class Import(ProjectCase):
    def test_only_what_may_travel(self):
        entry = {"value": "own", "source": "user", "q": "E1", "said": "PRIVATE", "waiver": {"exception": "W-1", "advice": "x"}}
        other = os.path.join(self.root, "other", "board.config.json")
        save(other, {"v": 1, "demo": True, "project": {"id": "old", "name": "Old shop"}, "answers": {
            "rev": 3, "unanswered": ["B3"], "project": {
                "design_system": entry, "colour": {"value": "custom", "detail": {"hex": "#0a7d4f"}, "source": "user", "q": "B2"},
                "logo": {"value": "existing", "detail": {"path": "logo.svg"}, "source": "detected", "q": "B1"},
                "ideal": {"value": "ideal-issues", "source": "user", "q": "D2"},
                "better_design": {"value": "connect", "source": "user", "q": "F1"},
                "abofles": {"value": "install", "source": "user", "q": "F2"},
                "publish": {"value": "artifact", "source": "user", "q": "F4"}},
            "interfaces": {"merchant": {"style": {"value": "heavy", "source": "user", "q": "A3@merchant"}},
                           "admin": {"style": {"value": "simple", "source": "user", "q": "A3@admin"}}}}})
        self.ok(boardconfig, "import", "--project", self.root, "--from", other)
        data = load(self.path("understanding", "import.json"))
        found = {row["q"]: row for row in data["proposals"]}
        self.assertEqual(set(found), {"E1", "B2", "A3@merchant"})
        self.assertEqual((found["B2"]["text"], found["B2"]["options"]), ("#0a7d4f", []))
        self.assertTrue(found["A3@merchant"]["evidence"].startswith("config:"))
        self.assertEqual({row["key"] for row in data["dropped"]}, {
            "project.logo", "project.ideal", "project.better_design", "project.abofles", "project.publish",
            "interfaces.admin.style"})
        text = json.dumps(data)
        for word in ("PRIVATE", "W-1", "demo", "unanswered"):
            self.assertNotIn(word, text)
        board = self.new("main", "--import", self.path("understanding", "import.json"))
        style = next(q for q in board["questions"] if q["code"] == "A3")["per"]["merchant"]
        self.assertEqual((style["recommended"], style["preselect"]), (["heavy"], True))

    def test_own_config(self):
        code, _, err = self.run_script(boardconfig, "import", "--project", self.root, "--from", self.design)
        self.assertEqual(code, 2)
        self.assertIn("same project", err)


class Versions(ProjectCase):
    def test_newer_file(self):
        path = self.path("board.config.json")
        save(path, dict(load(path), v=2))
        before = read(path)
        code, _, err = self.run_script(boardconfig, "show", "--project", self.root)
        self.assertEqual(code, 2)
        self.assertIn("update the plugin", err)
        self.assertEqual(read(path), before)

    def test_migration_keeps_the_old_file(self):
        self.addCleanup(setattr, boardconfig, "VERSION", boardconfig.VERSION)
        self.addCleanup(boardconfig.MIGRATIONS.clear)
        boardconfig.VERSION = 2
        boardconfig.MIGRATIONS.append(lambda config: dict(config, v=2, moved=True))
        old = read(self.path("board.config.json"))
        self.assertTrue(boardconfig.load(self.design)["moved"])
        self.assertEqual(read(self.path("board.config.json.v1.bak")), old)
        self.assertEqual(load(self.path("board.config.json"))["v"], 2)

    def test_broken_file_is_one_line(self):
        save(self.path("board.config.json"), "{\"v\": 1,")
        code, _, err = self.run_script(boardconfig, "show", "--project", self.root)
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
