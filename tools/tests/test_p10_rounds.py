"""The reviewer that looks: pictures of a board, rounds of corrections, and no board reaches the owner before somebody looked."""
import json
import os
import unittest

import p1_helpers as h
from test_p1_acceptance import Demo

import gates
import owner
import pictures
import uixlib

PAGE = "app/10-sample"
REPLY = """STATUS: done
BOARD: %s
SEEN IN BROWSER: %s
FINDINGS:
%s
VERDICT: %s
"""
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 2000


class Case(Demo):
    def setUp(self):
        super().setUp()
        h.edit_json(self.path("board.config.json"), lambda c: c.update(demo=False))
        h.understanding(self.project)
        self.tool("build", "approve", "--id", "understanding/app", "--words", "I approve app")
        self.tool("build", "build")
        self.addCleanup(owner.clear, self.project)

    def answer(self, value, detail=None):
        def put(config):
            config.setdefault("answers", {}).setdefault("project", {})["review_rounds"] = dict({"value": value, "source": "user"}, **({"detail": detail} if detail else {}))
        h.edit_json(self.path("board.config.json"), put)

    def again(self, text):
        """A correction: the board is built again and has another hash."""
        h.edit_json(self.path("boards/app/10-sample/board.json"), lambda b: b["summary"].append("Corrected: %s." % text))
        self.tool("build", "build")

    def see(self):
        build = gates.board_hash(self.project, PAGE)
        folder = self.path("reviews", uixlib.board_stem(PAGE), "seen")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, build[:12] + ".txt"), "w", encoding="utf-8") as fh:
            fh.write("UIX-Map self-check · %s · build %s · 2027-01-02\ntotal: 0 issues, 4 of 4 frames answered\nnot measured: 0\n" % (PAGE, build))
        with open(os.path.join(folder, build[:12] + ".top.png"), "wb") as fh:
            fh.write(PNG)
        return build

    def review(self, high=0, medium=0, low=0, seen="yes"):
        build, path = self.see() if seen == "yes" else gates.board_hash(self.project, PAGE), self.path("reply.txt")
        rows = ["- %s | room | fault %d %s | top.png:1 | fix: move it" % (level, n, level) for level, count in (("high", high), ("medium", medium), ("low", low)) for n in range(count)]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(REPLY % (PAGE, seen, "\n".join(rows) or "- none", "fail" if high else "pass"))
        self.tool("gates", "review", "save", "--board", PAGE, "--by", "uixmap-style-reviewer", "--build", build, "--from", path)

    def state(self):
        return gates.rounds_state(self.project, PAGE)

    def next(self):
        return self.state()["next"]


class Rounds(Case):
    def test_the_answer_of_the_owner_is_the_limit(self):
        self.assertEqual(gates.rounds_wanted(self.project), (2, False), "two without an answer")
        for value, detail, wanted in (("1", None, (1, False)), ("3", None, (3, False)), ("clean", None, (5, True)), ("custom", {"rounds": 4}, (4, False)),
                                      ("custom", {"text": "سويلي ٦ جولات"}, (6, False)), ("custom", {"rounds": 999}, (gates.MOST_ROUNDS, False)), ("custom", {"text": "?"}, (2, False))):
            self.answer(value, detail)
            self.assertEqual(gates.rounds_wanted(self.project), wanted, (value, detail))

    def test_two_rounds_and_then_the_owner_is_asked(self):
        self.assertEqual(self.next(), "look")
        self.review(high=2, medium=3)
        self.assertEqual(self.next(), "correct")
        self.again("a")
        self.assertEqual(self.next(), "look")
        self.review(high=1)
        out = self.tool("gates", "rounds", "--board", PAGE, code=3)
        self.assertIn("show: the last of 2 round(s) is used", out)
        self.assertIn("- high: fault 0 high", out)
        self.assertIn("--more N", out)

    def test_it_stops_when_nothing_is_left(self):
        self.review(low=2)
        self.assertEqual((self.next(), self.state()["why"]), ("show", "nothing is open"))

    def test_it_stops_when_a_round_made_nothing_better(self):
        self.answer("clean")
        self.review(high=1, medium=2)
        self.again("a")
        self.review(high=1, medium=2)
        self.assertEqual((self.next(), self.state()["why"]), ("show", "the last round made nothing better"))

    def test_alone_until_clean_ends_at_five(self):
        self.answer("clean")
        for left in range(9, 4, -1):
            self.assertIn(self.next(), ("look",))
            self.review(high=left)
            if left > 5:
                self.assertEqual(self.next(), "correct")
                self.again("n%d" % left)
        self.assertEqual(self.next(), "show")

    def test_several_reviewers_of_one_build_are_one_round(self):
        self.review(high=1)
        self.review(high=2)
        self.assertEqual(self.state()["used"], 1)

    def test_only_the_owner_gives_more_rounds(self):
        self.answer("1")
        self.review(high=1)
        self.assertEqual(self.next(), "show")
        self.tool("gates", "rounds", "--board", PAGE, "--more", "2", code=2)
        self.tool("gates", "rounds", "--board", PAGE, "--more", "2", "--said", "كمل جولتين")
        self.assertEqual((self.next(), self.state()["limit"]), ("correct", 3))

    def test_after_the_owner_saw_it_the_count_begins_again(self):
        self.answer("1")
        self.review(medium=1)
        out = self.tool("owner", "show", "--ids", PAGE)
        self.assertIn("Still open on %s, tell the owner: medium: fault 0 medium" % PAGE, out)
        self.again("b")
        self.assertEqual((self.next(), self.state()["used"]), ("look", 0))
        self.review(high=1)
        self.assertEqual(self.state()["used"], 1)


class NobodyLooked(Case):
    def test_a_board_that_nobody_looked_at_is_not_shown(self):
        out = self.tool("owner", "show", "--ids", PAGE, code=2)
        self.assertIn("pictures.py take", out)
        self.see()                                              # pictures, and no reviewer
        self.assertIn("no reviewer looked", self.tool("owner", "show", "--ids", PAGE, code=2))
        self.review()
        self.assertNotIn("nobody looked", self.tool("owner", "show", "--ids", PAGE))

    def test_a_reason_lets_it_through_and_is_told(self):
        self.assertIn("Tell the owner: nobody looked at pictures of %s. Why: no browser here" % PAGE, self.tool("owner", "show", "--ids", PAGE, "--unseen", "no browser here"))

    def test_an_old_picture_does_not_count_for_a_new_build(self):
        self.review()
        self.again("c")
        self.tool("owner", "show", "--ids", PAGE, code=2)


class Plan(unittest.TestCase):
    OFFERS = {"parts": [{"id": "a", "title": "A", "folds": True, "rows": 60, "words": 900}, {"id": "b", "title": "B", "folds": True, "rows": 0, "words": 4000}, {"id": "c", "title": "C", "folds": True, "rows": 0, "words": 10}],
              "menu": True, "gear": True, "views": ["cards", "compact", "table"], "high": 5000, "fluid": False, "devices": ["phone", "tablet", "laptop"],
              "screens": [{"id": "list", "states": ["default", "empty", "error"]}, {"id": "form", "states": ["default"]}], "inLangs": ["ar", "en"], "themes": ["light", "dark"],
              "axes": [{"id": "role", "values": ["doctor", "nurse"]}]}

    def test_the_places_where_faults_hide_are_in_the_plan(self):
        plan = {one[0]: one for one in pictures.scenes(self.OFFERS)}
        self.assertLessEqual({"top", "top-dark", "between", "phone", "menu", "settings", "view-compact", "view-table", "folded", "folded-other", "inside-1", "inside-2", "inside-between", "inside-phone", "end"}, set(plan))
        self.assertEqual(plan["inside-1"][4][0][1], "a", "the longest table first")
        self.assertEqual({one[2] for one in plan.values()}, {0, 1}, "both languages of the boards")
        self.assertEqual({one[3] for one in plan.values()}, {"light", "dark"})

    def test_every_state_role_language_theme_and_device_is_seen(self):
        rows = pictures.states(self.OFFERS)
        self.assertEqual({one[:2] for one in rows}, {("list", "default"), ("list", "empty"), ("list", "error"), ("form", "default")})
        self.assertEqual(({one[2] for one in rows}, {one[3] for one in rows}, {one[5] for one in rows}), ({"ar", "en"}, {"light", "dark"}, {"phone", "tablet", "laptop"}))
        self.assertIn(("role", "nurse"), [one[4] for one in rows])

    def test_one_fault_at_many_widths_is_one_line(self):
        found = [(900, "cut | li | 12 px are cut"), (880, "cut | li | 14 px are cut"), (400, "side | body | the page scrolls sideways")]
        self.assertEqual(pictures.ranges(found), [("cut | li | 12 px are cut", 880, 900, 2), ("side | body | the page scrolls sideways", 400, 400, 1)])

    def test_a_page_without_folding_sections_is_seen_in_its_middle(self):
        names = [one[0] for one in pictures.scenes(dict(self.OFFERS, parts=[], menu=False, gear=False, views=[]))]
        self.assertLessEqual({"middle", "later", "middle-phone"}, set(names))
        self.assertNotIn("menu", names)


def browser():
    try:
        return pictures.find_browser()
    except pictures.PictureError:
        return None


class Taking(Case):
    def test_another_name_is_refused(self):
        self.assertIn("not in boards.json", self.tool("pictures", "take", "--board", "app/99-x", code=2))
        self.tool("pictures", "take", "--page", "../../secret.html", code=2)
        self.assertIn("no browser at", self.tool("pictures", "take", "--board", PAGE, "--browser", "/nowhere", code=2))

    @unittest.skipUnless(browser(), "no Chrome, Chromium or Edge on this computer")
    def test_real_pictures_count_as_seen(self):
        out = json.loads(self.tool("pictures", "take", "--board", PAGE, "--only", "top,between", "--json"))
        self.assertEqual([one["size"] for one in out["pictures"]], ["1440 x 1000", "750 x 1000"])
        self.tool("pictures", "take", "--board", PAGE)
        found = gates.browser_evidence(self.project, PAGE, gates.board_hash(self.project, PAGE))
        self.assertIsNone(found["problem"])
        self.assertGreater(len(found["pictures"]), 8)


if __name__ == "__main__":
    unittest.main()
