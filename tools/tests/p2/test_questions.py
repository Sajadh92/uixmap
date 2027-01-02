"""questions.py: catalogue, new, validate, build, chat text and the parser."""
import base64
import copy
import json
import os
import re
import unittest
from xml.etree import ElementTree

from p2_helpers import ROOT, STUB_BOARD, ProjectCase, boardconfig, load, paste, questions, save, understanding

MAIN_CODES = "A5 B2 B3 B1 A3 A4 E4 B4 E5 C3 C2 L1 L2 L3 L4 L5 C1 D4 C4 F4 C5 D1 D2 D3 E1 E3 F3 F1 F2".split()


def question(data, code):
    return next(q for q in data["questions"] if q["code"] == code)


def codes(result, level=None):
    return [p["code"] for p in result["problems"] if level in (None, p["level"])]


class Catalogue(unittest.TestCase):
    def setUp(self):
        self.data = load(questions.CATALOGUE)
        self.all = self.data["sets"]["main"] + self.data["sets"]["understanding"]

    def test_every_planned_question_is_there(self):
        self.assertEqual([q["code"] for q in self.data["sets"]["main"]], MAIN_CODES)
        found = {q["code"] for q in self.data["sets"]["understanding"]}
        self.assertEqual(found, {"U%d" % n for n in range(1, 14)} | {"T-pull", "T-habit", "T-people", "T-net"})

    def test_a_way_of_speaking_shows_three_sentences_and_belongs_to_one_language(self):
        for q in [q for q in self.data["sets"]["main"] if q["code"][0] == "L"]:
            lang = q["said_lang"]
            self.assertEqual((q["config"], q["show_if"], q["kind"]), ("project.voice_" + lang, {"q": "C2", "has_any": [lang]}, "one"))
            self.assertEqual(1, len(q["default"]["recommended"]), "one way of speaking for each language")
            for option in q["options"]:
                self.assertEqual(3, len(option["said"]), option["key"])
                self.assertTrue(all(option["said"]), option["key"])

    def test_answer_keys_are_unique(self):
        paths = [q["config"] for q in self.data["sets"]["main"]]
        self.assertEqual(len(paths), len(set(paths)))

    def test_every_text_is_in_both_languages(self):
        labels = [r[k] for r in self.data["rounds"] for k in ("title", "note")] + [c["text"] for c in self.data["conflicts"]]
        for q in self.all:
            labels += [q["why"], q["placeholder"]] + [o["label"] for o in q["options"]]
            labels += [q["title"]] if "facet" not in q else []  # that title comes from the tags file
        for label in labels:
            self.assertTrue(label["en"].strip() and label["ar"].strip(), label)

    def test_defaults_are_options_and_never_go_outside(self):
        for q in self.all:
            keys = {o["key"] for o in q["options"]}
            outside = {o["key"] for o in q["options"] if o.get("external")}
            self.assertLessEqual(set(q["default"]["recommended"]), keys, q["code"])
            self.assertFalse(set(q["default"]["recommended"]) & outside, q["code"])

    def test_every_question_brings_a_real_proposal(self):
        """Note 5: no option says "let Claude choose", and no question of the main page starts empty."""
        for q in self.all:
            self.assertNotIn("auto", [o["key"] for o in q["options"]], q["code"])
            self.assertNotIn("auto", q["default"], q["code"])
        for q in self.data["sets"]["main"]:
            self.assertTrue(q["default"]["recommended"] and q["default"]["preselect"], q["code"])

    def test_every_style_of_the_library_is_offered_with_its_picture(self):
        listed = load(os.path.join(ROOT, "plugins", "uixmap", "data", "library.json"))["styles"]
        styles = next(q for q in self.data["sets"]["main"] if q["code"] == "A5")
        self.assertEqual([o["key"] for o in styles["options"]], [row["id"] for row in listed])
        self.assertEqual(styles["max"], 3)
        for option in styles["options"]:
            self.assertEqual(option["picture"], option["key"])
        drawn = questions.pictures({"questions": [styles]})
        self.assertEqual(sorted(drawn), sorted(o["key"] for o in styles["options"]))
        self.assertEqual(sorted(name[:-5] for name in os.listdir(questions.LOOKS)), sorted(list(drawn) + ["icons"]))

    def test_a_style_is_drawn_whole_and_opens_nothing(self):
        styles = next(q for q in self.data["sets"]["main"] if q["code"] == "A5")
        drawn = questions.pictures({"questions": [styles]})
        self.assertEqual(len(set(drawn.values())), len(drawn), "two styles look the same")
        for name, uri in drawn.items():
            text = base64.b64decode(uri.split(",", 1)[1]).decode("utf-8")
            page = ElementTree.fromstring(text)
            self.assertGreater(len(list(page.iter("{http://www.w3.org/1999/xhtml}i"))), 20, name)
            self.assertIn("Waiting for you", "".join(page.itertext()), name)
            self.assertNotRegex(text, r"<script|\son\w+=|@import|@font-face", name)
            self.assertEqual(set(re.findall(r"https?://[^\s\"')%]+", text)) - {"http://www.w3.org/2000/svg", "http://www.w3.org/1999/xhtml"}, set(), name)
        self.assertEqual(questions.pictures({"questions": [{"options": [{"picture": "../x"}, {"picture": "no-such"}, {}]}]}), {})


class New(ProjectCase):
    def test_main_board_validates_in_both_languages_and_another_one(self):
        for lang, direction in (("ar", "rtl"), ("en", "ltr"), ("fr", "ltr")):
            out = os.path.join(self.root, lang + ".json")
            text = self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", lang, "--out", out)
            self.ok(questions, "validate", out, "--project", self.root)
            self.assertEqual(load(out)["dir"], direction)
            self.assertEqual("translate" in text, lang == "fr")

    def test_proposals_and_safety(self):
        data = self.main_board()
        self.assertEqual(question(data, "A3")["per"]["merchant"]["recommended"], ["medium"])
        self.assertFalse(question(data, "A3")["per"]["merchant"]["general"])
        self.assertTrue(question(data, "A3")["per"]["shop"]["preselect"], "a proposal is always chosen")
        self.assertTrue(question(data, "A3")["per"]["shop"]["general"], "nothing is known about the shop yet")
        self.assertFalse(question(data, "C2")["ask"], "found in the project, so not asked")
        self.assertTrue(question(data, "C5")["ask"], "one interface is still open")
        outside = question(data, "F2")["per"]["*"]
        self.assertEqual((outside["recommended"], outside["preselect"]), (["skip"], True), "nothing outside is chosen for the owner")
        advice = os.path.join(self.root, "p.json")
        save(advice, {"v": 1, "proposals": [{"q": "F1", "recommended": ["connect"], "why": "w"}, {"q": "B4", "recommended": ["auto"], "why": "w"}]})
        text = self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", "en", "--proposals", advice)
        self.assertIn("B4 says \"auto\"", text)
        data = load(text.strip().splitlines()[-1][len("wrote "):].split(" (set ")[0])
        self.assertFalse(question(data, "F1")["per"]["*"]["preselect"])
        self.assertEqual(question(data, "B4")["per"]["*"]["recommended"], ["lucide"])

    def test_the_general_proposal_follows_the_project(self):
        data = self.new()
        self.assertEqual((question(data, "C5")["per"]["shop"]["recommended"], question(data, "D1")["per"]["*"]["recommended"]),
                         (["existing"], ["code"]) if os.path.isdir(self.path("understanding", "reading")) else (["web"], ["none"]))

    def test_an_option_that_needs_a_find_is_left_out(self):
        self.assertIn("existing", questions.option_keys(question(self.main_board(), "B1")))
        self.assertNotIn("existing", questions.option_keys(question(self.new(), "B1")))

    def test_rev_goes_up(self):
        self.assertEqual([self.new()["rev"], self.new()["rev"]], [1, 2])

    def test_only_one_round_drops_what_points_outside(self):
        data = self.new("settings", "--only", "D")
        self.assertEqual({q["round"] for q in data["questions"]}, {"D"})
        self.assertEqual([r["id"] for r in data["rounds"]], ["D"])
        self.assertEqual([c["id"] for c in data["conflicts"]], ["K2"])
        alone = self.new("settings", "--only", "C4")
        self.assertIsNone(question(alone, "C4")["show_if"])
        self.ok(questions, "validate", self.path("understanding", "questions-settings-2.json"))

    def without_interfaces(self, set_name, lang="en", *args):
        """(questions data, stdout) of a board made before any interface is known."""
        save(self.path("interfaces.json"), {"v": 1, "interfaces": []})
        out = self.path("understanding", "first.json")
        text = self.ok(questions, "new", "--project", self.root, "--set", set_name, "--lang", lang, "--out", out, *args)
        self.ok(questions, "validate", out, "--project", self.root)
        return load(out), text

    def test_no_interface_yet_is_said_plainly(self):
        for set_name, lang, codes_, words in (
                ("understanding", "en", ["U%d" % n for n in range(3, 13)], "second board"),
                ("understanding", "ar", ["U%d" % n for n in range(3, 13)], "لوحة ثانية"),
                ("main", "en", ["A3", "A4", "E4", "C3", "D4", "C4", "C5"], "second board")):
            with self.subTest(set_name=set_name, lang=lang):
                data, text = self.without_interfaces(set_name, lang)
                self.assertIn("%d questions for each interface are missing (%s)" % (len(codes_), ", ".join(codes_)), text)
                self.assertIn("interfaces.json", text)
                step = next(r for r in data["rounds"] if any(q["round"] == r["id"] and q["per"] for q in data["questions"]))
                self.assertIn(words, step["note"], "the first step the user sees")
                self.assertIn(str(len(codes_)), step["note"])
                self.assertEqual(sum(words in r["note"] for r in data["rounds"]), 1)
                self.assertIn(words, self.ok(questions, "text", self.path("understanding", "first.json"), "--project", self.root))

    def test_known_interfaces_need_no_such_note(self):
        for args in ((), ("--only", "B2")):
            text = self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", "en", *args)
            self.assertNotIn("second board", text)
        self.assertNotIn("second board", self.without_interfaces("main", "en", "--only", "B2")[1])

    def test_a_board_with_no_question_is_refused(self):
        save(self.path("interfaces.json"), {"v": 1, "interfaces": []})
        code, _, err = self.run_script(questions, "new", "--project", self.root, "--set", "understanding", "--lang", "en", "--only", "V")
        self.assertEqual(code, 2)
        self.assertIn("interfaces.json", err)

    def test_the_second_board_it_names_leads_to_a_profile(self):
        text = self.without_interfaces("understanding")[1]
        command = re.search(r"questions\.py (new --set understanding [^\n]*?--only \S+[A-Za-z0-9])", text).group(1).split()
        save(self.path("interfaces.json"), {"v": 1, "interfaces": [{"id": "driver", "name": "Driver app"}]})
        out, answers = self.path("understanding", "questions-second.json"), self.path("understanding", "second-answers.json")
        self.ok(questions, command[0], "--project", self.root, "--out", out, *command[1:])
        save(self.path("understanding", "second.txt"), paste(load(out), {"U3@driver": "= duty (work)"}))
        self.run_script(questions, "parse", out, "--paste", self.path("understanding", "second.txt"), "--out", answers)
        self.ok(understanding, "draft", "--project", self.root, "--answers", answers)
        self.assertEqual(load(self.path("understanding", "driver.profile.json"))["facets"]["pull"]["tags"], ["duty"])

    def test_the_count_is_what_the_user_sees(self):
        """The count of the output against the chat text, which holds the questions the user is asked."""
        for args in (("main",), ("main", "--proposals", self.path("understanding", "proposals.json")), ("understanding",)):
            with self.subTest(args):
                out = os.path.join(self.root, "count.json")
                text = self.ok(questions, "new", "--project", self.root, "--lang", "en", "--out", out, "--set", *args)
                chat = self.ok(questions, "text", out, "--project", self.root).splitlines()
                asked = [at for at, line in enumerate(chat) if re.match(r"^[A-Z][\w-]*(@[\w-]+)? \| ", line)]
                hidden = [at for at in asked if chat[at + 1].startswith("   (%s " % questions.words("en")["only_if"])]
                found = len(questions.index(load(out))) - len(asked)
                self.assertIn("%d questions the user sees now" % (len(asked) - len(hidden)), text)
                self.assertEqual("%d more appear after other answers" % len(hidden) in text, bool(hidden), text)
                self.assertEqual("%d found in the project and not asked" % found in text, bool(found), text)

    def test_only_with_a_wrong_name(self):
        for wrong in ("Z9", "B2@merchant", "A3@nobody"):
            code, _, err = self.run_script(questions, "new", "--project", self.root, "--set", "main", "--lang", "ar", "--only", wrong)
            self.assertEqual(code, 2, wrong)
            self.assertIn("--only", err)

    def test_settings_show_the_current_answer_and_keep_it(self):
        self.apply(self.main_board(), {"A3@merchant": "=heavy", "D2": "=ideal-issues", "B2": "~ اخضر"})
        self.ok(boardconfig, "set", "--project", self.root, "--key", "colour", "--value", "custom",
                              "--detail", '{"hex":"#0a7d4f"}', "--said", "اخضر #0a7d4f")
        effects = os.path.join(self.root, "effects.json")
        save(effects, self.ok(boardconfig, "effect", "--project", self.root, "--all", "--preview"))
        data = self.new("settings", "--effects", effects)
        style = question(data, "A3")["per"]["merchant"]
        self.assertEqual((style["current"]["options"], style["recommended"], style["preselect"]), (["heavy"], ["heavy"], True))
        self.assertEqual(style["effect"]["rebuild"], "all")
        self.assertIn("0a7d4f", question(data, "B2")["per"]["*"]["current"]["text"])
        self.assertFalse(question(data, "D2")["per"]["*"]["preselect"], "outside the project is never preselected")
        before = load(self.path("board.config.json"))["answers"]["project"]
        after = self.apply(data)["answers"]["project"]
        self.maxDiff = None
        self.assertEqual(before, after, "leaving a settings board as it is changes nothing")

    def test_mid_board_asks_what_is_open(self):
        self.apply(self.main_board(), {"B2": "~ لون هادئ", "A3@merchant": "?"})
        data = self.new("mid")
        asked = set(questions.index(data))
        self.assertLessEqual({"B2", "A3@merchant"}, asked)
        self.assertNotIn("A4@merchant", asked)
        self.assertIn("ساعات", question(data, "A3")["per"]["merchant"]["why"], "the project's own reason is kept")

    def test_unknown_facets_become_questions(self):
        data = self.new("understanding", "--only", "T")
        self.assertEqual(list(questions.index(data)), ["T-net@merchant"])
        self.assertEqual(questions.option_keys(question(data, "T-net")), ["weak", "offline", "none"])
        self.ok(questions, "validate", self.path("understanding", "questions-understanding-1.json"))

    def test_understanding_board_offers_the_interfaces(self):
        data = self.new("understanding")
        self.assertEqual(questions.option_keys(question(data, "U2")), ["merchant", "shop"])
        self.assertNotIn("T-net", [q["code"] for q in data["questions"]])
        code, result, _ = self.parse(data, paste(data, {"U2": "=merchant"}))
        self.assertEqual(result["answers"]["U3@shop"]["status"], "not_asked")
        self.assertEqual(result["answers"]["U3@merchant"]["status"], "unanswered")

    def test_import_beside_our_own_proposal(self):
        path = os.path.join(self.root, "import.json")
        save(path, {"v": 1, "from": "Other", "proposals": [
            {"q": "A3@merchant", "options": ["medium"], "text": "", "kind": "config"},
            {"q": "A4@merchant", "options": ["simple"], "text": "", "kind": "config"},
            {"q": "B2", "options": [], "text": "#0a7d4f", "detail": {"hex": "#0a7d4f"}, "kind": "config"}]})
        data = self.new("main", "--proposals", self.path("understanding", "proposals.json"), "--import", path)
        same, other = question(data, "A3")["per"]["merchant"], question(data, "A4")["per"]["merchant"]
        self.assertTrue(same["preselect"])
        self.assertEqual((other["recommended"], other["preselect"]), (["simple"], True))
        self.assertIn("قليلة", other["why"])
        self.assertIn("كثيرة", other["why"])
        colour = question(data, "B2")["per"]["*"]
        self.assertEqual(colour["imported"]["text"], "#0a7d4f")
        self.assertFalse(colour["preselect"], "imported text is shown, never filled in")

    def test_no_marker(self):
        os.remove(os.path.join(self.root, ".uixmap.json"))
        code, _, err = self.run_script(questions, "new", "--project", self.root, "--set", "main", "--lang", "ar")
        self.assertEqual(code, 2)
        self.assertIn(".uixmap.json", err)


class Validate(ProjectCase):
    def setUp(self):
        super().setUp()
        self.good = self.main_board()
        self.project_view = self.project()
        self.tags = understanding.load_tags(self.design)

    def problems(self, change):
        data = copy.deepcopy(self.good)
        change(data)
        return "\n".join(questions.validate(data, self.tags, self.project_view))

    def test_good_board(self):
        self.assertEqual(self.problems(lambda d: None), "")

    def test_each_rule(self):
        def per(d, code, name="*"):
            return question(d, code)["per"][name]
        cases = {
            "\"recommended\" needs": lambda d: per(d, "B2").update(recommended=[]),
            "never choose something outside": lambda d: per(d, "F1").update(auto=["connect"]),
            "must not be preselected": lambda d: per(d, "F1").update(recommended=["connect"], preselect=True),
            "can hold only one key": lambda d: per(d, "A5").update(recommended=["play", "depth", "bold", "fine"]),
            "is not valid (small": lambda d: question(d, "B2")["options"][0].update(key="Big Key"),
            "\"ui\" texts are missing: next": lambda d: d["ui"].pop("next"),
            "names the question \"C9\"": lambda d: question(d, "C4").update(show_if={"q": "C9", "is": "x"}),
            "conflict K2: names": lambda d: d["conflicts"][1]["if"]["all"][0].update(q="X7"),
            "\"why\" is empty": lambda d: per(d, "B2").update(why=" "),
            "but no evidence": lambda d: per(d, "C2").update(evidence=""),
            "does not exist": lambda d: per(d, "C2").update(evidence="nothing/here.json:1"),
            "needs \"detected\": true": lambda d: question(d, "B2").update(ask=False),
            "tag that does not exist": lambda d: question(d, "C3")["options"][0].update(tags={"screen": ["watch"]}),
            "which is not an option": lambda d: per(d, "B2").update(auto=["gold"]),
            "is there twice": lambda d: d["questions"].append(copy.deepcopy(question(d, "B2"))),
        }
        for text, change in cases.items():
            with self.subTest(text):
                self.assertIn(text, self.problems(change))


class Build(ProjectCase):
    def build(self, data, *args):
        source, out = os.path.join(self.root, "q.json"), os.path.join(self.root, "out", "q.html")
        save(source, data)
        code, text, err = self.run_script(questions, "build", source, "--project", self.root, "--out", out, "--template",
                                          os.path.join(STUB_BOARD, "board.html"), *args)
        if code:
            return code, text + err
        with open(out, encoding="utf-8", newline="") as fh:
            return code, fh.read()

    def test_text_is_escaped_and_survives(self):
        data = self.main_board()
        data["title"] = "</script><b> & \u2028 /*__UXQ_TOKENS__*/ \\1"
        save(self.path("tokens", "tokens.css"), ":root{--bg-page:#fff}\n")
        code, html = self.build(data)
        self.assertEqual(code, 0, html)
        inside = re.search(r'id="uxq-data">(.*?)</script>', html, re.S).group(1)
        for char in "<>&\u2028":
            self.assertNotIn(char, inside)
        held = json.loads(inside)
        self.assertEqual(set(held.pop("pictures")), {o["key"] for o in question(data, "A5")["options"]})
        self.assertEqual(held, data)
        self.assertNotIn("--bg-page:#fff", html, "the page wears the look of UIX-Map, not that of the product")
        self.assertIn("--wb-", html)
        self.assertNotIn("/*__UXQ_DATA__*/", html)
        self.assertNotIn("\r", html)

    def test_a_bad_board_is_not_built(self):
        data = self.main_board()
        question(data, "B2")["options"].pop(0)
        self.assertEqual(self.build(data)[0], 1)

    def test_missing_template(self):
        source = os.path.join(self.root, "q.json")
        save(source, self.main_board())
        code, _, err = self.run_script(questions, "build", source, "--project", self.root, "--out", "x.html", "--template", "nope.html")
        self.assertEqual(code, 2)
        self.assertIn("template is missing", err)

    def test_template_without_a_place(self):
        with self.assertRaises(understanding.UserError):
            questions.build_html(self.main_board(), "<html>/*__UXQ_DATA__*/</html>")


class Conditions(unittest.TestCase):
    QUESTIONS = {"C3": {"per_interface": True}, "D1": {"per_interface": False}}
    STATE = {"C3@m": {"keys": ["phone", "tv"], "answered": True}, "D1": {"keys": [], "answered": True}, "H": None}

    def check(self, cond):
        return questions.eval_cond(cond, "m", self.STATE, self.QUESTIONS)

    def test_forms(self):
        self.assertTrue(self.check({"q": "C3", "has_any": ["phone", "x"]}))
        self.assertTrue(self.check({"q": "C3", "has_all": ["phone", "tv"]}))
        self.assertFalse(self.check({"q": "C3", "has_all": ["phone", "x"]}))
        self.assertFalse(self.check({"q": "C3", "is": "phone"}))
        self.assertTrue(self.check({"q": "D1", "answered": True}), "free text has no keys, but it is an answer")
        self.assertFalse(self.check({"q": "D1", "has_any": ["none"]}))
        self.assertTrue(self.check({"not": {"q": "D1", "is": "none"}}))
        self.assertTrue(self.check({"any": [{"q": "D1", "is": "none"}, {"q": "C3@m", "has_any": ["tv"]}]}))

    def test_an_answer_that_is_held_back_leaves_it_open(self):
        held = {"q": "H", "is": "x"}
        self.assertIsNone(self.check(held))
        self.assertIsNone(self.check({"all": [held, {"q": "C3", "has_any": ["tv"]}]}))
        self.assertFalse(self.check({"all": [held, {"q": "D1", "is": "none"}]}))


class Parse(ProjectCase):
    def setUp(self):
        super().setUp()
        self.data = self.main_board()
        for code in ("A3", "B3"):               # a page that was built before "auto" went away
            question(self.data, code)["options"].append({"key": "auto", "label": "Auto"})

    def answers(self, given, **more):
        return self.parse(self.data, paste(self.data, given, **more))

    def test_all_forms(self):
        code, result, _ = self.answers({"A4@merchant": "=simple (قليلة)", "B2": "~ اخضر | قريب من #0a7d4f (مو فاتح)",
                                        "B3": "=auto (تلقائي)", "C1": "=light,dark (فاتح، داكن)"})
        answers = result["answers"]
        self.assertEqual(code, 0)
        self.assertEqual(answers["A3@merchant"], {"status": "accepted", "options": ["medium"], "text": ""})
        self.assertEqual(answers["A4@merchant"], {"status": "chosen", "options": ["simple"], "text": ""})
        self.assertEqual(answers["B2"], {"status": "text", "options": [], "text": "اخضر | قريب من #0a7d4f (مو فاتح)"})
        self.assertEqual(answers["B3"]["status"], "auto")
        self.assertEqual(answers["C1"]["options"], ["light", "dark"])
        self.assertEqual(answers["C2"], {"status": "detected", "options": ["ar", "en"], "text": ""})
        self.assertEqual((answers["F2"]["status"], answers["F2"]["options"]), ("accepted", ["skip"]))
        self.assertEqual(sum(result["counts"].values()), len(answers))
        self.assertEqual(set(codes(result)), {"needs_reading", "unanswered"})

    def test_auto_becomes_its_target(self):
        _, result, _ = self.answers({"A3@merchant": "=auto"})
        self.assertEqual(result["answers"]["A3@merchant"]["options"], ["medium"])

    def test_no_more_styles_than_can_be_told_apart(self):
        code, result, _ = self.answers({"A5": "=play,depth,bold"})
        self.assertEqual((code, result["answers"]["A5"]["options"]), (0, ["play", "depth", "bold"]))
        code, result, out = self.answers({"A5": "=play,depth,bold,fine"})
        self.assertEqual((code, codes(result, "conflict")), (1, ["too_many"]))
        self.assertIn("3 options at most", out)

    def test_conflicts_are_held_and_the_rest_is_kept(self):
        cases = {"unknown_option": "=huge", "bad_answer": "medium please", "too_many": "=simple,heavy", "auto_mixed": "=auto,heavy"}
        for name, answer in cases.items():
            with self.subTest(name):
                code, result, out = self.answers({"A3@merchant": answer})
                self.assertEqual(code, 1)
                self.assertEqual(codes(result, "conflict"), [name])
                self.assertIn("A3@merchant", out)
                self.assertNotIn("A3@merchant", result["answers"])
                self.assertEqual(result["held"]["A3@merchant"], answer)
                self.assertEqual(result["answers"]["A4@merchant"]["options"], ["heavy"])

    def test_a_false_mark_is_not_believed(self):
        for qid, answer in (("A3@merchant", "+heavy"), ("A3@merchant", "!medium"), ("F1", "+connect")):
            code, result, _ = self.answers({qid: answer})
            self.assertEqual((code, codes(result, "conflict")), (1, ["bad_answer"]), answer)

    def test_unknown_id(self):
        code, result, _ = self.answers({}, extra=["Q9 | سؤال | =x", "A3@nobody | سؤال | =medium"])
        self.assertEqual(code, 1)
        self.assertEqual([p["ids"] for p in result["problems"] if p["code"] == "unknown_id"], [["Q9"], ["A3@nobody"]])

    def test_duplicates(self):
        code, result, _ = self.answers({}, extra=["A3@merchant | نمط | =heavy"])
        self.assertEqual((code, codes(result, "conflict")), (1, ["duplicate"]))
        self.assertNotIn("A3@merchant", result["answers"])
        text = paste(self.data)
        code, result, _ = self.parse(self.data, text + "\n" + text)
        self.assertEqual((code, codes(result, "conflict"), codes(result, "warn")), (0, [], []))

    def test_missing_line_is_not_agreement(self):
        code, result, _ = self.answers({}, skip=("A3@merchant",))
        self.assertEqual((code, codes(result, "conflict")), (1, ["missing_line"]))
        self.assertNotIn("A3@merchant", result["answers"])

    def test_hidden_question(self):
        code, result, _ = self.answers({"C3@merchant": "=desktop", "C4@merchant": "=ios"})
        self.assertEqual((code, codes(result, "warn")), (0, ["hidden_answered"]))
        self.assertEqual(result["answers"]["C4@merchant"]["status"], "not_asked")

    def test_answers_that_do_not_fit_together(self):
        code, result, _ = self.answers({"C4@merchant": "=ios", "D1": "=none", "D3": "=dynamicwhere"})
        self.assertEqual(code, 1)
        self.assertEqual({p["level"]: p["ids"] for p in result["problems"] if p["code"] == "cross"},
                         {"conflict": ["C4@merchant", "C5@merchant"], "warn": ["D3", "D1"]})
        self.assertNotIn("C4@merchant", result["answers"])
        self.assertEqual(result["answers"]["D3"]["options"], ["dynamicwhere"], "a warning does not hold an answer back")

    def test_a_condition_on_a_held_answer_hides_nothing(self):
        _, result, _ = self.answers({"C3@merchant": "=watch", "C4@merchant": "=shared"})
        self.assertEqual(result["answers"]["C4@merchant"]["options"], ["shared"])

    def test_fatal(self):
        text = paste(self.data)
        for change, name in ((text.replace("#uixmap answers", "answers"), "no_header"), ("", "no_header"),
                             (text.replace("rev=1", "rev=7"), "stale_set"), (text.replace("project=souq", "project=x"), "stale_set"),
                             (text.replace("set=main", "set=mid"), "stale_set")):
            code, result, out = self.parse(self.data, change)
            self.assertEqual((code, result), (2, None))
            self.assertIn(name, out)

    def test_transit(self):
        text = paste(self.data, {"B2": "~ اخضر غامق"})
        for changed in (text.replace("غامق", "فاتح"), text[:text.index("#uixmap end")], text.replace("lines=", "lines=9")):
            code, result, _ = self.parse(self.data, changed)
            self.assertEqual((code, codes(result, "warn")), (0, ["transit"]))

    def test_what_a_chat_does_to_the_text(self):
        text = paste(self.data, {"B2": "~ اخضر غامق مثل الشجر"})
        changed = "تفضل الاجوبة | شكرا\r\n" + "\r\n".join(
            "> \u200f" + line.replace(" | ", "\u00a0|  ") + " " for line in text.splitlines()) + "\r\nخلصت | باي"
        changed = changed.replace("\u00a0|  ", "\u00a0| ")
        code, result, _ = self.parse(self.data, changed)
        self.assertEqual((code, codes(result, "warn"), result["ignored"]), (0, [], []))
        self.assertEqual(result["answers"]["B2"]["text"], "اخضر غامق مثل الشجر")

    def test_a_broken_line_is_joined_only_when_the_sum_proves_it(self):
        text = paste(self.data, {"B2": "~ اخضر غامق مثل الشجر"})
        code, result, _ = self.parse(self.data, text.replace("غامق مثل", "غامق\nمثل"))
        self.assertEqual((code, codes(result, "warn")), (0, []))
        self.assertEqual(result["answers"]["B2"]["text"], "اخضر غامق مثل الشجر")
        code, result, _ = self.parse(self.data, text.replace("غامق مثل", "غامق\nيشبه"))
        self.assertEqual(codes(result, "warn"), ["transit"])
        self.assertEqual(result["ignored"], ["يشبه الشجر"], "nothing is lost without a word")

    def test_none_with_another_answer(self):
        data = self.new("understanding", "--only", "T-net@merchant")
        code, result, _ = self.parse(data, paste(data, {"T-net@merchant": "=none,weak"}))
        self.assertEqual((code, codes(result, "conflict"), result["answers"]), (1, ["cross"], {}))

    def test_checksum_is_the_written_rule(self):
        self.assertEqual(questions.checksum(["a"]), "00000061")
        self.assertEqual(questions.checksum(["a", "b"]), "%08x" % ((97 * 31 + 10) * 31 + 98))
        self.assertEqual(questions.checksum(["a\u200f \u00a0 b\u2069 "]), questions.checksum(["a b"]))


class Loose(ProjectCase):
    def test_text_and_answers(self):
        data = self.main_board()
        question(data, "E1")["options"].insert(0, {"key": "15", "label": "A key that is a number"})
        path = os.path.join(self.root, "q.json")
        save(path, data)
        text = self.ok(questions, "text", path, "--project", self.root)
        self.assertIn("A3@merchant | ", text)
        self.assertNotIn("\nC2 | ", text, "what the project already answers is not asked")
        reply = "شكرا\nA3@merchant = ٣\na4@merchant=1\nC1 = ۱، 2\nB2 : اخضر | هادئ = حلو\nE1 = 15\nE3 = 9\nD2 = الأول\nF1 = ?\n"
        code, result, _ = self.parse(data, reply, "--loose")
        answers = result["answers"]
        self.assertEqual(code, 1)
        self.assertEqual(answers["A3@merchant"]["options"], ["heavy"])
        self.assertEqual(answers["A4@merchant"]["options"], ["simple"])
        self.assertEqual(answers["C1"]["options"], ["light", "dark"])
        self.assertEqual(answers["B2"]["text"], "اخضر | هادئ = حلو")
        self.assertEqual(answers["E1"]["options"], ["15"])
        self.assertEqual(answers["C2"]["status"], "detected")
        self.assertEqual(answers["F1"]["status"], "unanswered")
        named = {p["code"]: p["ids"] for p in result["problems"] if p["ids"] in (["E3"], ["D2"])}
        self.assertEqual(named, {"unknown_option": ["E3"], "bad_answer": ["D2"]})
        self.assertIn("missing_line", codes(result))
        self.assertEqual(result["ignored"], ["شكرا"])

    def test_nothing_to_read(self):
        code, _, out = self.parse(self.main_board(), "كمل", "--loose")
        self.assertEqual(code, 2)
        self.assertIn("no_header", out)


class AddQuestion(ProjectCase):
    def test_a_question_of_this_product(self):
        path = os.path.join(self.root, "q.json")
        self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", "ar", "--out", path)
        common = ["add", path, "--project", self.root, "--why", "w"]
        self.ok(questions, *common, "--code", "X1", "--title", "t", "--option", "yes=Yes", "--option", "no=No = never",
                "--recommend", "yes")
        self.ok(questions, *common, "--code", "X2", "--title", "t")
        self.assertIn("every question has a proposal", self.run_script(questions, *common, "--code", "X3", "--title", "t", "--option", "a=A")[2])
        after = load(path)
        one, two = question(after, "X1"), question(after, "X2")
        self.assertEqual([o["key"] for o in one["options"]], ["yes", "no"])
        self.assertEqual(one["options"][1]["label"], "No = never")
        self.assertEqual((one["per"]["*"]["recommended"], one["per"]["*"]["preselect"]), (["yes"], True))
        self.assertEqual((two["kind"], [o["key"] for o in two["options"]]), ("text", []))
        self.ok(questions, "validate", path, "--project", self.root)
        saved = load(path)
        for bad in (["--code", "X1", "--title", "t"], ["--code", "X3", "--title", "t", "--interface", "nobody"],
                    ["--code", "X3", "--title", "t", "--option", "nolabel"],
                    ["--code", "X3", "--title", "t", "--option", "a=A", "--recommend", "b"]):
            self.assertNotEqual(self.run_script(questions, *common, *bad)[0], 0, bad)
            self.assertEqual(load(path), saved, "a refused question changes nothing")

    def test_a_new_step_and_dropped_parts(self):
        path = os.path.join(self.root, "q.json")
        self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", "en", "--out", path)
        self.ok(questions, "add", path, "--project", self.root, "--code", "X1", "--title", "t", "--why", "w",
                "--round", "X", "--round-title", "Open points")
        self.assertEqual(load(path)["rounds"][-1]["title"], "Open points")
        data = load(path)
        key = question(data, "B4")["options"][0]["key"]
        question(data, "B4")["per"]["*"].update(recommended=[key], preselect=True)
        save(path, data)
        self.assertIn("the proposal was taken out", self.ok(questions, "drop", path, "F3", "B4=" + key, "--project", self.root))
        after = load(path)
        self.assertNotIn("F3", [q["code"] for q in after["questions"]])
        self.assertNotIn(key, [o["key"] for o in question(after, "B4")["options"]])
        per = question(after, "B4")["per"]["*"]
        self.assertEqual((per["recommended"], per["preselect"]), ([question(after, "B4")["options"][0]["key"]], True))
        self.ok(questions, "validate", path, "--project", self.root)
        for bad in ("ZZ", "B4=nothing", "B4=auto"):
            self.assertNotEqual(self.run_script(questions, "drop", path, bad, "--project", self.root)[0], 0, bad)
        self.assertEqual(load(path), after)

    def test_an_old_fault_does_not_stop_a_change(self):
        """Note 8: one wrong field somewhere else on the page must not refuse a new question."""
        path = self.board()
        data = load(path)
        question(data, "B2")["per"]["*"]["why"] = " "
        save(path, data)
        out = self.ok(questions, "add", path, "--project", self.root, "--code", "X1", "--title", "t", "--why", "w")
        self.assertIn("still wrong, and it was before", out)
        self.assertIn("X1", [q["code"] for q in load(path)["questions"]])
        self.ok(questions, "drop", path, "F3", "--project", self.root)

    def board(self, set_name="main", *args):
        """The path of a fresh board, where the real flow keeps it."""
        path = self.path("understanding", "questions-test.json")
        self.ok(questions, "new", "--project", self.root, "--set", set_name, "--lang", "en", "--out", path, *args)
        return path

    def test_drop_takes_the_conflicts_with_it(self):
        path = self.board()
        before = load(path)
        gone = [c["id"] for c in before["conflicts"] if "D3" in [r.split("@")[0] for r in questions.refs(c["if"])]]
        self.assertTrue(gone)
        out = self.ok(questions, "drop", path, "D3", "--project", self.root)
        after = load(path)
        self.assertNotIn("D3", [q["code"] for q in after["questions"]])
        self.assertEqual([c["id"] for c in after["conflicts"]], [c["id"] for c in before["conflicts"] if c["id"] not in gone])
        for name in gone:
            self.assertIn(name, out)
        self.ok(questions, "validate", path, "--project", self.root)
        self.assertNotIn("conflict", self.ok(questions, "drop", path, "F3", "--project", self.root))

    def test_drop_of_a_question_that_others_wait_for(self):
        path = self.board()
        before = load(path)
        waits = {q["code"]: {r.split("@")[0] for r in questions.refs(q["show_if"])} for q in before["questions"]}
        named = sorted(set().union(*waits.values()))[0]
        dependent = sorted(code for code, codes_ in waits.items() if named in codes_)
        code, _, err = self.run_script(questions, "drop", path, named, "--project", self.root)
        self.assertEqual(code, 2)
        for name in dependent:
            self.assertIn(name, err)
        self.assertEqual(load(path), before, "a refused drop changes nothing")
        for order in ([named] + dependent, dependent + [named]):
            save(path, before)
            self.ok(questions, "drop", path, *order, "--project", self.root)
            self.assertFalse({named, *dependent} & {q["code"] for q in load(path)["questions"]})
            self.ok(questions, "validate", path, "--project", self.root)

    def test_an_added_option_outside_the_project(self):
        path = self.board()
        add = ["add", path, "--project", self.root, "--title", "t", "--why", "w", "--option", "buy=Buy it", "--option", "rent=Rent it",
               "--option", "free=Free"]
        self.ok(questions, *add, "--code", "X1", "--external", "buy", "--external", "rent", "--recommend", "free")
        one = question(load(path), "X1")
        self.assertEqual(questions.option_keys(one, external=True), ["buy", "rent"])
        self.assertEqual(one["per"]["*"]["recommended"], ["free"])
        code, _, err = self.run_script(questions, *add, "--code", "X2", "--external", "buy", "--recommend", "buy")
        self.assertEqual(code, 2)
        self.assertIn("outside the project", err)
        self.ok(questions, "validate", path, "--project", self.root)
        saved = load(path)
        for bad in ("auto", "nothing"):
            self.assertEqual(self.run_script(questions, *add, "--code", "X3", "--external", bad)[0], 2, bad)
        self.assertEqual(load(path), saved)

    def change(self, path, number):
        self.ok(questions, "add", path, "--project", self.root, "--code", "X%d" % number, "--title", "t", "--why", "w")
        return load(path)["rev"]

    def test_a_board_nobody_has_seen_keeps_its_number(self):
        path = self.board()
        rev = load(path)["rev"]
        self.assertEqual([self.change(path, 1), self.change(path, 2)], [rev, rev])
        self.ok(questions, "drop", path, "X1", "--project", self.root)
        self.assertEqual(load(path)["rev"], rev)

    def test_a_board_that_was_built_gets_a_new_number_once(self):
        path = self.board()
        rev = load(path)["rev"]
        out = self.path("dist", "questions-test.html")
        self.ok(questions, "build", path, "--project", self.root, "--out", out)
        self.assertEqual([self.change(path, 1), self.change(path, 2)], [rev + 1, rev + 1])
        self.ok(questions, "build", path, "--project", self.root, "--out", out)
        self.assertIn("rev %d" % (rev + 2), self.ok(questions, "drop", path, "X1", "--project", self.root))
        self.ok(questions, "drop", path, "X2", "--project", self.root)
        self.assertEqual(load(path)["rev"], rev + 2)

    def test_answers_of_a_board_give_it_a_new_number(self):
        for name, content in (("main-r%d.txt", "paste"), ("reply.json", {"v": 1, "set": "main", "answers": {}})):
            with self.subTest(name):
                self.setUp()
                path = self.board()
                rev = load(path)["rev"]
                if isinstance(content, dict):
                    content = dict(content, rev=rev)
                save(self.path("understanding", "answers", name % rev if "%" in name else name), content)
                self.assertEqual([self.change(path, 1), self.change(path, 2)], [rev + 1, rev + 1])

    def test_the_new_number_belongs_to_no_other_board(self):
        path = self.board()
        rev = load(path)["rev"]
        self.ok(questions, "build", path, "--project", self.root, "--out", self.path("dist", "questions-test.html"))
        save(self.path("understanding", "questions-other.json"), dict(load(path), rev=rev + 1))
        self.assertEqual(self.change(path, 1), rev + 2)
        other = self.board("mid", "--only", "B2")
        self.assertEqual(self.change(other, 1), load(other)["rev"], "a page of another set does not count")

    def test_a_broken_page_in_dist_does_not_stop_a_change(self):
        path = self.board()
        for name, text in (("questions-a.html", "<script>{broken</script>"), ("questions-b.html", ""), ("questions-c.html", "<script>[1]</script>")):
            save(self.path("dist", name), text)
        self.assertEqual(self.change(path, 1), load(path)["rev"])


if __name__ == "__main__":
    unittest.main()
