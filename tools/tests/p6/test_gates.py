"""Tests of gates.py: review files, script gates, one result with and without helpers."""
import sys

sys.dont_write_bytecode = True

import json
import os
import subprocess
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from p6_helpers import BOARD, HASH, HIGH, LOW, OLD, OTHER, Case, h, review, uixlib

import build  # p6_helpers puts the scripts folder on the path

ALL = [arg for name in ("build", "check", "baseboards", "tokens", "rules", "backend") for arg in ("--set", name + "=0")]
HELPERS = ("abofles-uiux", "abofles-qa", "better-design", "uixmap-backend")


class Gates(Case):
    def setUp(self):
        super().setUp()
        self.ok("scripts", "--board", BOARD, *ALL)

    def result(self, code):
        """The record of `check`, which must end with this exit code and be the one on the disk."""
        got, record, err = self.gates("check", "--board", BOARD)
        self.assertEqual(got, code, (record or {}).get("why") or err)
        self.assertEqual(uixlib.read_json(self.path("reviews/app--10-sample.json")), record)
        return record

    def finding(self, *args):
        return ("finding", "--board", BOARD, "--by", "uixmap-reviewer", "--n") + args

    # save the reply of a reviewer

    REPLY = review(findings=[LOW]).split("\n", 1)[1]

    def save(self, text, build=HASH, code=0):
        got, out, err = h.run("gates", "review", "save", "--board", BOARD, "--by", "uixmap-reviewer", "--from", "-",
                              *(("--build", build) if build else ()), "--project", self.tmp, "--json", stdin=text)
        self.assertEqual(got, code, out + err)
        return json.loads(out) if code == 0 else err

    def test_a_reply_is_saved_in_the_form_the_gates_read(self):
        said = self.save(self.REPLY.replace("\n", "\r\n"))
        self.assertEqual((said["saved"], said["build"], said["verdict"], said["findings"], said["replaced"]),
                         ("reviews/app--10-sample/uixmap-reviewer.md", HASH, "pass", 1, False))
        with open(self.path(said["saved"]), encoding="utf-8") as fh:
            head, body = fh.read().split("\n", 1)
        self.assertEqual((head, body), ("# uixmap-review v1 by=uixmap-reviewer build=%s date=%s" % (HASH, h.NOW[:10]), self.REPLY))
        self.assertEqual(self.result(1)["open"]["low"], 1)
        path = os.path.join(self.tmp, "reply.md")
        uixlib.write_text(path, review(verdict="fail"))         # with the first line already there
        said = self.ok("review", "save", "--board", BOARD, "--by", "uixmap-reviewer", "--build", HASH, "--from", path)
        self.assertEqual((said["verdict"], said["replaced"]), ("fail", True))
        self.assertEqual(self.result(1)["result"], "fail")

    def test_a_malformed_reply_is_refused_with_the_reason(self):
        for text, why in ((self.REPLY.replace("VERDICT: pass", ""), "VERDICT"), (self.REPLY.replace("pass", "good"), "VERDICT"),
                          (self.REPLY + "VERDICT: fail\n", "2 lines"), (self.REPLY.replace("STATUS: done\n", ""), "STATUS"),
                          (self.REPLY.replace("SEEN IN BROWSER: no", "SEEN IN BROWSER: maybe"), "SEEN IN BROWSER"),
                          (self.REPLY.replace("BOARD: " + BOARD + "\n", ""), "BOARD"), (self.REPLY.replace(BOARD, OTHER), OTHER),
                          (self.REPLY.replace("- low |", "- tiny |"), "line 5"), (self.REPLY + HIGH + "\n", "line 7"),
                          ("--- original ---\n" + self.REPLY, "STATUS"), ("", "empty"), ("The board looks fine.", "STATUS"),
                          (review(build=OLD), "another build"), (review(by="abofles-qa"), "abofles-qa")):
            with self.subTest(why=why, text=text[:60]):
                self.assertIn(why, self.save(text, code=2))
        self.assertFalse(os.path.exists(self.path("reviews/app--10-sample/uixmap-reviewer.md")))

    def test_a_reply_about_an_older_build_is_not_saved_as_a_new_one(self):
        self.assertIn("another build", self.save(self.REPLY, OLD, code=2))
        self.save(self.REPLY, HASH[:12])
        self.assertIn("12", self.save(self.REPLY, HASH[:4], code=2))
        h.edit_json(self.path("dist/.manifest.json"), lambda m: m["boards"].pop(BOARD) and None)
        self.assertIn("never built", self.save(self.REPLY, code=2))

    def test_a_reply_without_the_build_it_was_given_is_not_saved(self):
        self.assertIn("--build", self.save(self.REPLY, build=None, code=2))
        self.assertIn("12", self.save(self.REPLY, build=" ", code=2))
        self.assertFalse(os.path.exists(self.path("reviews/app--10-sample/uixmap-reviewer.md")))

    def test_only_known_reviewers_and_boards(self):
        build = ("--build", HASH)
        self.refuse("review", "save", "--board", "app/99-x", "--by", "uixmap-reviewer", "--from", "-", *build)
        self.refuse("review", "save", "--board", BOARD, "--by", "somebody", "--from", "-", *build)
        self.refuse("review", "save", "--board", BOARD, "--by", "uixmap-reviewer", *build, "--from", os.path.join(self.tmp, "none.md"))

    # seen in a browser

    def seen(self, problem=None):
        """The browser part of the record. It counts as seen only when there is no problem."""
        record = self.result(0)
        self.assertEqual("not seen in a browser" in record["not_checked"], problem is not None, record["browser"])
        self.assertEqual([r["seen_in_browser"] for r in record["reviews"] if r["by"] == "uixmap-reviewer"], [problem is None])
        if problem:
            self.assertIn(problem, record["browser"]["problem"])
        return record["browser"]

    def test_seen_needs_the_report_and_a_picture_of_this_build(self):
        self.add_review(seen="yes")
        self.assertIn("reviews/app--10-sample/seen/%s.txt" % HASH[:12], self.seen("no report")["problem"])
        self.add_evidence(OLD)                                  # of an older build
        self.seen("no report")
        self.add_evidence(OLD, name=HASH[:12])                  # an old report under a new name
        self.seen("another build")
        self.add_evidence(board=OTHER)
        self.seen("another board")
        self.add_evidence()
        browser = self.seen()
        self.assertEqual((browser["pictures"], browser["issues"], browser["not_measured"], browser["problem"]),
                         ([HASH[:12] + ".list-default.png"], 1, 3, None))
        out = h.run("gates", "check", "--board", BOARD, "--project", self.tmp)[1]
        self.assertIn("browser: 1 picture(s) of this build, self-check 1 issue(s), 3 not measured", out)

    def test_no_picture_means_not_seen(self):
        self.add_review(seen="yes")
        self.add_evidence(pictures=())
        self.seen("no picture")
        for raw in (b"", b"<html>" + b"x" * 4000, b"\x89PNG\r\n\x1a\n"):      # empty, not a picture, cut off
            self.add_evidence(raw=raw)
            self.seen("is not a picture")

    def test_a_report_without_an_answer_of_every_frame_is_refused(self):
        self.add_review(seen="yes")
        for total in ("", "total: 0 issues, 0 of 0 frames answered", "total: 0 issues, 2 of 4 frames answered"):
            self.add_evidence(total=total)
            self.seen("not complete")

    def test_evidence_alone_is_not_a_look_of_the_reviewer(self):
        self.add_review(seen="no")
        self.add_evidence()
        record = self.result(0)
        self.assertIsNone(record["browser"]["problem"])
        self.assertIn("not seen in a browser", record["not_checked"])

    def test_a_report_from_another_clipboard_encoding(self):
        self.add_review(seen="yes")
        self.add_evidence()
        path = self.path("reviews/app--10-sample/seen/%s.txt" % HASH[:12])
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        for raw in (text.encode("utf-16"), text.replace("\n", "\r\n").encode("utf-8-sig"), text.encode("latin-1")):
            with open(path, "wb") as fh:
                fh.write(raw)
            self.seen()

    @unittest.skipIf(os.name == "nt", "links need rights on Windows")
    def test_a_link_is_no_evidence(self):
        self.add_review(seen="yes")
        self.add_evidence()
        picture = self.path("reviews/app--10-sample/seen/%s.list-default.png" % HASH[:12])
        os.rename(picture, os.path.join(self.tmp, "x.png"))
        os.symlink(os.path.join(self.tmp, "x.png"), picture)
        self.seen("is not a picture")

    # rules without a decision

    def set_status(self, status):
        h.edit_json(self.path("boards.json"), lambda d: d["boards"][0].update(status=status))

    def test_undecided_rules_are_shown_and_stop_a_shown_board(self):
        self.add_review()
        record = self.result(0)         # in work: the number is there, and nothing fails
        self.assertGreater(len(record["undecided"]["x"]), 5)
        self.assertGreaterEqual(record["undecided"]["count"], len(record["undecided"]["x"]))
        open_x = record["undecided"]["x"]
        for status in ("proposed", "approved"):
            self.set_status(status)
            record = self.result(1)
            self.assertEqual(record["result"], "fail")
            said = " ".join(record["why"])
            self.assertTrue(all(rule in said for rule in open_x), said)
        rows = self.ok("status")["boards"]
        self.assertEqual(next(r for r in rows if r["board"] == BOARD)["undecided"], record["undecided"])
        text = "undecided rules: %d (%d with x)" % (record["undecided"]["count"], len(open_x))
        for command in (("check", "--board", BOARD), ("status",)):
            self.assertIn(text, h.run("gates", *command, "--project", self.tmp)[1])
        rows = [{"rule": rule, "status": "applied"} for rule in open_x]
        uixlib.write_json(self.path("boards/app/10-sample/decisions.json"), rows)
        code, _, err = h.run("rules", "decide", "--board", BOARD, "--from", self.path("boards/app/10-sample/decisions.json"),
                             "--design", self.project.design)
        self.assertEqual(code, 0, err)
        record = self.result(0)
        self.assertEqual((record["result"], record["undecided"]["x"]), ("pass", []))

    def test_the_index_board_is_exempt(self):
        self.add_review()
        h.edit_json(self.path("boards.json"), lambda d: d["boards"][0].update(kind="index", status="proposed"))
        self.assertEqual(self.result(0)["result"], "pass")
        out = h.run("gates", "check", "--board", BOARD, "--project", self.tmp)[1]
        self.assertIn("undecided rules: not counted", out)

    def test_rules_that_cannot_be_matched_stop_a_shown_board(self):
        self.add_review()
        h.edit_json(self.path("boards/app/10-sample/board.json"), lambda b: b.update(profile={}))
        self.assertIn("part", self.result(0)["undecided"]["problem"])
        self.set_status("proposed")
        self.assertIn("part", " ".join(self.result(1)["why"]))

    # the same result with the helpers and without

    def test_without_helpers_one_reviewer_is_enough(self):
        self.add_review(findings=[LOW])
        record = self.result(0)
        self.assertEqual((record["result"], record["why"]), ("pass", []))
        self.assertEqual(record["open"], {"critical": 0, "high": 0, "medium": 0, "low": 1})
        for name in HELPERS:
            self.assertIn("%s: no review of this build" % name, record["not_checked"])
        self.assertIn("not seen in a browser", record["not_checked"])

    def test_with_helpers_the_same_result_and_shape(self):
        self.add_review()
        alone = self.result(0)
        self.add_evidence()
        for name in HELPERS:
            self.add_review(name, seen="yes")
        record = self.result(0)
        self.assertEqual((list(record), record["result"], record["open"]), (list(alone), "pass", alone["open"]))
        self.assertEqual((len(record["reviews"]), record["not_checked"]), (6, []))

    def test_a_helper_can_take_the_place_of_the_reviewer(self):
        self.add_review("abofles-uiux")
        self.assertEqual(self.result(0)["result"], "pass")

    def test_an_open_high_finding_of_a_helper_fails(self):
        self.add_review()
        self.add_review("abofles-qa", findings=[HIGH], verdict="fail")
        record = self.result(1)
        self.assertEqual((record["result"], record["open"]["high"]), ("fail", 1))

    def test_a_high_finding_fails_even_when_the_verdict_says_pass(self):
        self.add_review(findings=[HIGH])
        self.assertEqual(self.result(1)["result"], "fail")

    def test_no_main_reviewer_is_incomplete(self):
        self.assertEqual(self.result(1)["result"], "incomplete")
        self.add_review("better-design")
        self.assertEqual(self.result(1)["result"], "incomplete")

    def test_the_look_needs_an_eye_of_its_own(self):
        uixlib.write_text(self.path("reviews/app--10-sample/uixmap-reviewer.md"), review())
        record = self.result(1)
        self.assertEqual((record["result"], len(record["why"])), ("incomplete", 1))
        self.assertIn("review of the look", record["why"][0])
        self.add_review("uixmap-style-reviewer", findings=["- high | family | the menu has other corners | seen/a.png:1 | fix: use 12 px"], verdict="fail")
        self.assertEqual(self.result(1)["result"], "fail")

    def test_ideas_of_the_look_ask_for_the_art_reviewer(self):
        art = self.path("look/art.json")
        self.add_review()
        self.result(0)
        uixlib.write_json(art, {"v": 1, "quiet": "People read it in a hurry."})
        self.result(0)
        uixlib.write_json(art, {"v": 1, "ideas": [{"id": "ring"}]})
        self.assertTrue([one for one in self.result(1)["why"] if "uixmap-art-reviewer" in one])
        self.add_review("uixmap-art-reviewer", findings=["- high | art | (ring) [shared] the ring is cut at the corner | seen/a.png:1 | fix: one line all around"], verdict="fail")
        self.assertEqual(self.result(1)["result"], "fail")
        self.add_review("uixmap-art-reviewer")
        self.result(0)

    def test_a_voice_card_asks_for_a_reviewer_of_the_words(self):
        self.add_review()
        self.assertEqual(self.result(0)["result"], "pass")
        uixlib.write_json(self.path("data/voice.json"), {"v": 1, "langs": {"en": {"dialect": "Everyday", "address": "One person"}}})
        record = self.result(1)
        self.assertEqual((record["result"], len(record["why"])), ("incomplete", 1))
        self.assertIn("uixmap-language-reviewer", record["why"][0])
        self.add_review("uixmap-language-reviewer", findings=["- high | dialect | T001 en: nobody says it | data/strings.en.json:1 | fix: Orders"], verdict="fail")
        self.assertEqual(self.result(1)["result"], "fail")

    def test_a_look_nobody_could_see_is_said_and_stops_nothing(self):
        self.add_review()
        self.add_review("uixmap-style-reviewer", status="partial")
        self.assertIn("uixmap-style-reviewer: partial review", self.result(0)["not_checked"])

    def test_a_partial_review_is_not_enough(self):
        self.add_review(status="partial")
        record = self.result(1)
        self.assertEqual(record["result"], "incomplete")
        self.assertIn("uixmap-reviewer: partial review", record["not_checked"])

    # what a result belongs to

    def test_an_older_review_does_not_count(self):
        self.add_review(findings=[HIGH], verdict="fail", build=OLD)
        record = self.result(1)
        self.assertEqual((record["result"], record["reviews"]), ("incomplete", []))
        self.assertIn({"by": "uixmap-reviewer", "build": OLD}, record["outdated"])

    def test_a_new_build_makes_everything_old(self):
        self.add_review()
        self.assertEqual(self.result(0)["result"], "pass")
        h.edit_json(self.path("dist/.manifest.json"), lambda m: m["boards"][BOARD].update(hash="c" * 64))
        record = self.result(1)
        self.assertEqual((record["result"], set(record["scripts"].values())), ("incomplete", {"not checked"}))
        self.assertEqual(len(record["outdated"]), 2)

    def test_unbuilt_changes_are_incomplete(self):
        self.add_review()
        uixlib.write_text(self.path(".dirty/app--10-sample"), "s 2026\n")
        self.assertEqual(self.result(1)["why"], ["the sources changed after the last build"])

    def test_a_board_that_was_never_built(self):
        os.unlink(self.path("dist/.manifest.json"))
        record = self.result(1)
        self.assertEqual((record["build"], record["result"]), (None, "incomplete"))
        self.assertIn("the board was never built", record["why"])

    # script gates

    def test_a_failed_script_gate_fails(self):
        self.add_review()
        self.assertEqual(self.ok("scripts", "--board", BOARD, "--set", "rules=1")["scripts"]["rules"], "fail")
        self.assertEqual(self.result(1)["why"], ["script gate rules failed"])
        self.ok("scripts", "--board", BOARD, "--set", "rules=0")
        self.assertEqual(self.result(0)["result"], "pass")

    def test_a_missing_script_gate_is_not_a_pass(self):
        uixlib.write_text(self.path("reviews/app--20-orders/uixmap-reviewer.md"), review(board=OTHER))
        self.ok("scripts", "--board", OTHER, "--set", "build=0")
        code, record, _ = self.gates("check", "--board", OTHER)
        self.assertEqual((code, record["result"], record["scripts"]["check"]), (1, "incomplete", "not checked"))
        self.assertIn("script gate check: not checked", record["not_checked"])

    def test_bad_script_results(self):
        for text in ("nope=0", "check", "check=pass", "check=-1"):
            self.refuse("scripts", "--board", BOARD, "--set", text)

    # review files that are not in the agreed form

    def test_a_file_that_cannot_be_read_blocks_the_pass(self):
        good = review("abofles-qa")
        bad = {"another name": good.replace("by=abofles-qa", "by=abofles-uiux"),
               "no header": good.split("\n", 1)[1], "another board": good.replace(BOARD, OTHER),
               "no verdict": good.replace("VERDICT: pass", ""), "verdict": good.replace("VERDICT: pass", "VERDICT: ok"),
               "no findings": good.replace("FINDINGS:\n- none\n", ""),
               "level": good.replace("- none", LOW.replace("low", "blocker", 1)),
               "four fields": good.replace("- none", "- high | CL4 | pale | fix: darker"),
               "free text": good.replace("- none", "The text is too pale to read.")}
        self.add_review()
        for name, text in bad.items():
            with self.subTest(name):
                uixlib.write_text(self.path("reviews/app--10-sample/abofles-qa.md"), text)
                record = self.result(1)
                self.assertEqual(record["result"], "incomplete")
                self.assertEqual([r["by"] for r in record["unreadable"]], ["abofles-qa"])

    def test_the_own_text_of_a_helper_is_not_read(self):
        self.add_review()
        uixlib.write_text(self.path("reviews/app--10-sample/better-design.md"),
                          review("better-design", findings=[LOW]) + "--- original ---\nVERDICT: fail\n- critical | x\n")
        record = self.result(0)
        self.assertEqual([len(r["findings"]) for r in record["reviews"] if r["by"] != "uixmap-style-reviewer"], [1, 0])

    def test_a_bar_inside_the_finding(self):
        self.add_review(findings=[LOW.replace("a word is unclear", "says a | b")])
        self.assertEqual(self.result(0)["reviews"][0]["findings"][0]["what"], "says a | b")

    # closing findings

    def test_a_high_finding_is_waived_only_with_an_exception_that_covers_it(self):
        self.add_review(findings=[LOW, HIGH], verdict="fail")
        waive = self.finding("2", "--state", "waived", "--note", "the brand wants it")
        self.assertIn("no exception", self.refuse(*waive))
        for name in ("W-2", "W-3", "W-4", "W-5", "W-99"):
            with self.subTest(name):
                self.assertIn(name, self.refuse(*waive, "--exception", name))
        self.assertEqual(self.result(1)["open"]["high"], 1)
        for name in ("W-1", "W-6"):
            self.ok(*waive, "--exception", name)
            record = self.result(0)
            self.assertEqual((record["result"], record["open"]["high"], record["open"]["low"]), ("pass", 0, 1))
            self.assertEqual(record["reviews"][0]["findings"][1]["exception"], name)

    def test_a_closed_exception_opens_the_finding_again(self):
        self.add_review(findings=[HIGH], verdict="fail")
        self.ok(*self.finding("1", "--state", "waived", "--note", "accepted", "--exception", "W-1"))
        self.assertEqual(self.result(0)["result"], "pass")
        h.edit_json(self.path("rules/waivers.json"), lambda w: w["waivers"][0].update(status="closed"))
        self.assertEqual((self.result(1)["result"], self.result(1)["open"]["high"]), ("fail", 1))

    def test_fixed_does_not_turn_a_refusal_into_a_pass(self):
        self.add_review(findings=[HIGH], verdict="fail")
        self.ok(*self.finding("1", "--state", "fixed", "--note", "darker text"))
        record = self.result(1)
        self.assertEqual((record["open"]["high"], record["why"]), (0, ["uixmap-reviewer says VERDICT: fail"]))

    def test_a_state_stays_with_its_finding(self):
        self.add_review(findings=[LOW, LOW])
        self.ok(*self.finding("2", "--state", "fixed", "--note", "changed the word"))
        self.assertEqual([f["state"] for f in self.result(0)["reviews"][0]["findings"]], ["open", "fixed"])
        self.add_review(findings=[HIGH, LOW, LOW])
        self.assertEqual([f["state"] for f in self.result(1)["reviews"][0]["findings"]], ["open", "open", "fixed"])

    def test_bad_finding_arguments(self):
        self.add_review(findings=[LOW])
        self.refuse(*self.finding("0", "--state", "fixed", "--note", "done here"))
        self.refuse(*self.finding("2", "--state", "fixed", "--note", "done here"))
        self.refuse(*self.finding("1", "--state", "fixed", "--note", " "))
        self.refuse("finding", "--board", BOARD, "--by", "abofles-qa", "--n", "1", "--state", "fixed", "--note", "done")

    def test_two_reviewers_with_the_same_finding_are_both_kept(self):
        self.add_review(findings=[LOW])
        self.add_review("abofles-uiux", findings=[LOW])
        self.assertEqual(self.result(0)["open"]["low"], 2)

    # the rest

    def test_unknown_board_and_no_project(self):
        self.refuse("check", "--board", "app/99-nope")
        self.refuse("scripts", "--board", "../x", "--set", "build=0")
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(h.run("gates", "status", "--project", empty)[0], 2)

    def test_status_lists_every_board_and_writes_nothing(self):
        self.add_review()
        before = os.stat(self.path("reviews/app--10-sample.json")).st_mtime_ns
        rows = {row["board"]: row["result"] for row in self.ok("status")["boards"]}
        self.assertEqual(rows, {BOARD: "pass", OTHER: "incomplete"})
        self.assertFalse(os.path.exists(self.path("reviews/app--20-orders.json")))
        self.assertEqual(os.stat(self.path("reviews/app--10-sample.json")).st_mtime_ns, before)

    def test_nothing_is_approved(self):
        self.add_review()
        self.assertEqual(self.result(0)["result"], "pass")
        self.assertEqual(uixlib.read_json(self.path("approvals.json"))["approvals"], [])
        self.assertEqual(uixlib.read_json(self.path("boards.json"))["boards"][0]["status"], "wip")

    def test_writers_at_the_same_time_lose_nothing(self):
        count = 12
        self.add_review(findings=[LOW.replace("order", "order %d" % n).replace("a word", "word %d" % n)
                                  for n in range(count)])
        jobs = [subprocess.Popen([sys.executable, h.script("gates")] + list(self.finding(
            str(n + 1), "--state", "fixed", "--note", "changed word %d" % n, "--project", self.tmp)),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE) for n in range(count)]
        for job in jobs:
            _, err = job.communicate(timeout=60)
            self.assertEqual(job.returncode, 0, err)
        findings = self.result(0)["reviews"][0]["findings"]
        self.assertEqual([f.get("note") for f in findings], ["changed word %d" % n for n in range(count)])
        self.assertEqual(sorted(os.listdir(self.path("reviews"))), ["app--10-sample", "app--10-sample.json"])


class ApproveNote(unittest.TestCase):
    def test_the_review_is_asked_before_the_approval_changes_the_status(self):
        order = []
        with tempfile.TemporaryDirectory() as tmp:
            h.make_demo(tmp)
            entry = {"id": BOARD, "kind": "board"}
            with mock.patch.object(build, "_reviewed", lambda *a: order.append("review") or False), \
                    mock.patch.object(build, "approve", lambda *a: order.append("approve") or entry), \
                    mock.patch.object(build, "_say", order.append):
                build.main(["approve", "--id", BOARD, "--words", "I approve it", "--project", tmp])
        self.assertEqual(order[:2], ["review", "approve"])
        self.assertIn("no complete review", " ".join(order[2:]))


class RealBuild(unittest.TestCase):
    """The hash comes from a real build, and the new folders do not disturb the engine."""

    def test_review_of_a_built_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = h.make_demo(tmp)
            self.assertEqual(h.run("build", "build", "--all", "--project", tmp)[0], 0)
            built = uixlib.read_json(project.path("dist/.manifest.json"))["boards"][BOARD]["hash"]
            before = h.run("check", "--project", tmp)
            folder = project.path("reviews/app--10-sample/seen")
            os.makedirs(folder)
            report = "UIX-Map self-check \u00b7 %s \u00b7 build %s \u00b7 2026-01-01\ntotal: 0 issues, 4 of 4 frames answered\n" \
                "not measured: 0" % (BOARD, built)
            uixlib.write_text(os.path.join(folder, built[:12] + ".txt"), report)
            with open(os.path.join(folder, built[:12] + ".list.png"), "wb") as fh:
                fh.write(b"\x89PNG\r\n\x1a\n" + b"x" * 4000)
            uixlib.write_text(project.path("reviews/app--10-sample/uixmap-reviewer.md"), review(build=built, seen="yes"))
            uixlib.write_text(project.path("reviews/app--10-sample/uixmap-style-reviewer.md"),
                              review("uixmap-style-reviewer", build=built, seen="yes"))
            code, out, err = h.run("gates", "scripts", "--board", BOARD, *ALL, "--project", tmp)
            self.assertEqual(code, 0, err)
            h.run("gates", "cost", "add", "--board", BOARD, "--agent", "uiux", "--tokens-in", "1", "--tokens-out", "1",
                  "--project", tmp)
            code, out, err = h.run("gates", "check", "--board", BOARD, "--project", tmp)
            self.assertEqual(code, 0, out + err)
            self.assertIn("build: " + built, out)
            self.assertIn("browser: 1 picture(s) of this build", out)
            self.assertTrue(build._reviewed(project, BOARD))
            self.assertNotIn("not seen in a browser", out)
            # The note in board.json changes the page and not the hash, so the evidence still counts after a build.
            h.edit_json(project.path("boards/app/10-sample/board.json"), lambda b: b.update(
                seen={"tool": "browser", "date": "2026-01-01", "build": built, "issues": 0}))
            self.assertEqual(h.run("build", "build", "--project", tmp)[0], 0)
            self.assertNotIn("not seen", h.run("gates", "check", "--board", BOARD, "--project", tmp)[1])
            self.assertTrue(os.path.isfile(project.path("costs/ledger.jsonl")))
            self.assertEqual(h.run("check", "--project", tmp), before)
            h.run("build", "build", "--project", tmp)
            self.assertEqual(uixlib.read_json(project.path("dist/.manifest.json"))["boards"][BOARD]["hash"], built)
            self.edit_the_hook_did_not_see(tmp, project)

    def edit_the_hook_did_not_see(self, tmp, project):
        """An edit in another editor leaves no marker. The gate and `build.py status` must say the same."""
        for rel in ("pages/app/sample-list/page.json", "tokens/primitives.json"):
            with open(project.path(rel), "rb") as fh:
                old = fh.read()
            with open(project.path(rel), "wb") as fh:
                fh.write(old + b"\n")
            self.assertFalse(os.path.exists(project.path(".dirty/app--10-sample")))
            status = json.loads(h.run("build", "status", "--json", "--project", tmp)[1])
            self.assertTrue(next(b for b in status["boards"] if b["id"] == BOARD)["dirty"], rel)
            code, out, err = h.run("gates", "check", "--board", BOARD, "--project", tmp)
            self.assertEqual(code, 1, rel + out + err)
            self.assertIn("the sources changed after the last build", out)
            self.assertFalse(build._reviewed(project, BOARD))
            rows = json.loads(h.run("gates", "status", "--json", "--project", tmp)[1])["boards"]
            self.assertEqual(next(r for r in rows if r["board"] == BOARD)["result"], "incomplete")
            with open(project.path(rel), "wb") as fh:
                fh.write(old)
            self.assertEqual(h.run("gates", "check", "--board", BOARD, "--project", tmp)[0], 0, rel)


if __name__ == "__main__":
    unittest.main()
