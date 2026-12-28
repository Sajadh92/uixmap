"""A matched rule without a decision: an error for a safety rule on a shown board, a warning for the rest."""
import os
import tempfile
import unittest

import _util as u

BASE, A = "shared/02-design-system", "m/20-orders"
TABLE = {"part": ["table", "filter", "paging"], "job": ["find", "track"], "stakes": ["costly"], "shape": ["records"], "volume": ["many"]}


class Undecided(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = u.make_design(temp.name, "m", [dict(TABLE, id="orders")], [
            {"id": BASE, "kind": "system", "profile": {"part": ["colour"]}}, {"id": A, "needs": [BASE], "profile": TABLE}])
        self.status(BASE, "todo")

    def path(self, *parts):
        return os.path.join(self.cwd, "design", *parts)

    def edit(self, change, *parts):
        data = u.load(self.path(*parts))
        change(data)
        u.save(self.path(*parts), data)

    def status(self, board, status):
        self.edit(lambda d: next(b for b in d["boards"] if b["id"] == board).update(status=status), "boards.json")

    def ok(self, *args, **kw):
        code, out, err = u.run(*args, cwd=self.cwd, **kw)
        self.assertEqual(code, 0, err)
        return out

    def decide(self, rows, board=A):
        self.ok("decide", "--board", board, "--from", "-", stdin=rows)

    def check(self, code):
        """(errors, warnings) about undecided rules, after `check` ended with this code."""
        got, out, err = u.run("check", cwd=self.cwd)
        self.assertEqual(got, code, out or err)
        return [[row for row in out[key] if row["code"].endswith("_UNDECIDED")] for key in ("errors", "warnings")]

    def rules(self):
        rows = self.ok("match", "--board", A)["in"]
        return [r["id"] for r in rows if r.get("x")], [r["id"] for r in rows if not r.get("x")]

    def test_a_board_in_work_has_one_warning_and_no_error(self):
        x, other = self.rules()
        errors, warnings = self.check(0)
        self.assertEqual((errors, len(warnings)), ([], 1))
        self.assertTrue(warnings[0]["where"].endswith("@ " + A))
        self.assertIn("%d matched rules have no decision" % len(x + other), warnings[0]["message"])
        self.assertIn("%d of them" % len(x), warnings[0]["message"])
        self.assertIn(": %s." % ", ".join(x[:5]), warnings[0]["message"])

    def test_a_shown_board_has_an_error_for_each_safety_rule(self):
        x, other = self.rules()
        self.assertGreater(min(len(x), len(other)), 5)
        for status in ("proposed", "approved"):
            self.status(A, status)
            errors, warnings = self.check(1)
            self.assertEqual({e["where"] for e in errors}, {"rules/lock.json: %s @ %s" % (rule, A) for rule in x})
            self.assertTrue(all(rule in " ".join(e["message"] for e in errors) for rule in x))
            self.assertEqual(len(warnings), 1)
            self.assertIn("%d matched rules have no decision" % len(other), warnings[0]["message"])
            self.assertIn(": %s." % ", ".join(other[:5]), warnings[0]["message"])
            self.assertNotIn(other[5] + ",", warnings[0]["message"])

    def test_decisions_and_the_base_board_close_them(self):
        self.status(A, "proposed")
        x, other = self.rules()
        self.decide([{"rule": x[0], "status": "applied", "as": "token"}], BASE)       # inherited
        self.decide([{"rule": rule, "status": "applied"} for rule in x[1:]])
        errors, warnings = self.check(0)
        self.assertEqual((errors, len(warnings)), ([], 1))
        self.decide([{"rule": r, "status": "skipped", "reason": "Not on this board"} for r in other])
        self.assertEqual(self.check(0), [[], []])

    def test_a_question_is_not_a_decision(self):
        self.status(A, "proposed")
        x, other = self.rules()
        self.decide([{"rule": rule, "status": "applied"} for rule in x[1:] + other])
        self.decide([{"rule": x[0], "status": "ask", "reason": "The user must say"}])
        errors, warnings = self.check(1)
        self.assertEqual((len(errors), warnings), (1, []))
        self.assertIn(x[0], errors[0]["message"])

    def test_boards_that_are_not_shown_or_not_begun(self):
        for status in ("todo", "retired"):
            self.status(A, status)
            self.assertEqual(self.check(0), [[], []])

    def test_the_index_board_is_exempt(self):
        """The engine makes it from the other boards, so nobody decides rules on it."""
        self.edit(lambda d: next(b for b in d["boards"] if b["id"] == A).update(kind="index"), "boards.json")
        for profile in (TABLE, {}):
            self.edit(lambda b: b.update(profile=profile), "boards", "m", "20-orders", "board.json")
            for status in ("wip", "proposed", "approved"):
                self.status(A, status)
                code, out, _ = u.run("check", cwd=self.cwd)
                self.assertEqual((code, out["errors"], out["warnings"]), (0, [], []))
            self.assertEqual(self.ok("spec", "--board", A)["coverage"]["undecided_x"], [])

    def test_rules_that_wait_for_an_answer_are_counted_apart(self):
        self.edit(lambda b: b["profile"].update(volume="unknown"), "boards", "m", "20-orders", "board.json")
        out = self.ok("match", "--board", A)
        warning = self.check(0)[1][0]["message"]
        self.assertIn("%d matched rules" % len(out["in"]), warning)
        self.assertIn("%d more wait" % len(out["ask"]), warning)
        self.assertIn("volume", warning)

    def test_a_board_that_cannot_be_matched_is_not_silent(self):
        self.edit(lambda b: b.update(profile={}), "boards", "m", "20-orders", "board.json")
        code, out, _ = u.run("check", cwd=self.cwd)
        self.assertEqual((code, [w["code"] for w in out["warnings"]]), (0, ["E_PROFILE"]))
        self.status(A, "proposed")
        code, out, _ = u.run("check", cwd=self.cwd)
        self.assertEqual((code, [e["code"] for e in out["errors"]]), (1, ["E_PROFILE"]))

    def test_spec_names_the_safety_rules_that_are_open(self):
        x, _ = self.rules()
        self.decide([{"rule": x[0], "status": "applied"}])
        self.assertEqual(self.ok("spec", "--board", A)["coverage"]["undecided_x"], x[1:])


if __name__ == "__main__":
    unittest.main()
