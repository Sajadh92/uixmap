"""rules.py project rules, notes, exceptions, lock and trace (p3-rules.md sections 3.5, 4 and 7.3)."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _util as u  # noqa: E402

READY = all(os.path.isfile(p) for p in (u.RULES, os.path.join(u.DATA, "rules", "index.json")))
ORDERS, PRODUCTS, SYSTEM = "m/20-orders", "m/21-products", "shared/02-design-system"
WORDS = "إي، خليها هيج  وأني أتحمل القرار"
EXCEPTION = "إي، أوافق على الاستثناء وأني أتحمل القرار"
DATE = "2026-12-20"
TABLE = {"part": ["table", "filter", "paging"], "job": ["find", "track"], "stakes": ["costly"],
         "shape": ["records", "amount"], "volume": ["many"]}


@unittest.skipUnless(READY, "rules.py or the library data is not there yet")
class Base(unittest.TestCase):
    inline = None

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = u.make_design(
            tmp.name, "m", [dict(TABLE, id="orders")],
            [{"id": SYSTEM, "kind": "system", "profile": {"part": ["colour"]}},
             {"id": ORDERS, "needs": [SYSTEM], "profile": TABLE, "rules": self.inline or []},
             {"id": PRODUCTS, "needs": [SYSTEM], "profile": TABLE}])

    # files
    def path(self, *parts):
        return os.path.join(self.cwd, "design", *parts)

    def read(self, *parts):
        return u.load(self.path(*parts))

    def lock_bytes(self):
        try:
            with open(self.path("rules", "lock.json"), "rb") as fh:
                return fh.read()
        except FileNotFoundError:
            return None

    def rules(self, topic="inv"):
        return self.read("rules", "project", topic + ".json")["rules"]

    # calls
    def ok(self, *args, **kw):
        code, out, err = u.run(*args, cwd=self.cwd, **kw)
        self.assertEqual(code, 0, "%s: %s" % (args[:3], err))
        return out

    def refused(self, exit_code, error, *args, **kw):
        code, out, err = u.run(*args, cwd=self.cwd, **kw)
        self.assertEqual((code, u.error_code(err)), (exit_code, error), "%s: %s" % (args[:3], out or err))
        return err

    def draft(self, text="Show the total under the table.", **over):
        rule = {"topic": "INV", "text": text, "why": "The user compares it with the paper invoice.",
                "source": {"type": "file", "ref": "src/pages/invoice.vue:40"},
                "scope": "board", "where": ORDERS, "about": {"part": ["table"]}}
        rule.update(over)
        return {k: v for k, v in rule.items() if v is not None}

    def add(self, *args, **over):
        """Add a rule and return it as stored."""
        rule = self.draft(*args, **over)
        self.ok("rule", "add", "--file", "-", stdin=rule)
        return self.rules(rule["topic"].lower())[-1]

    def refuse_add(self, exit_code, error, **over):
        return self.refused(exit_code, error, "rule", "add", "--file", "-", stdin=self.draft(**over))

    def match(self, board=ORDERS, *flags):
        return self.ok("match", "--interface", "m", "--board", board, *flags)

    def waiver_args(self, rules, *drop, scope="board", where=ORDERS, kind="break"):
        options = {"--kind": kind, "--rules": rules, "--scope": scope, "--where": where,
                   "--reason": "The user wants it", "--advice": "Keep the rule",
                   "--words": EXCEPTION, "--date": DATE}
        flags = [x for k, v in options.items() if k not in drop and v is not None for x in (k, v)]
        return ["waiver", "add"] + flags

    def waive(self, rules, **kw):
        self.ok(*self.waiver_args(rules, **kw))
        return self.read("rules", "waivers.json")["waivers"][-1]["id"]

    def skip_args(self, rule, board=ORDERS, *more):
        return ("decide", "--board", board, "--rule", rule, "--status", "skipped",
                "--reason", "Not wanted here") + more

    def check(self, *flags):
        """(exit code, set of error codes, whole report)"""
        code, out, err = u.run("check", *flags, cwd=self.cwd)
        self.assertIsNotNone(out, err)
        return code, {e["code"] for e in out["errors"]}, out


class Ids(Base):
    def next_id(self):
        return json.dumps(self.ok("rule", "next-id", "--topic", "INV"))

    def test_ids_never_repeat(self):
        self.assertIn('"P-INV-1"', self.next_id())
        self.assertEqual(self.add("First rule.")["id"], "P-INV-1")
        self.assertEqual(self.add("Second rule.")["id"], "P-INV-2")
        self.ok("rule", "set-status", "--id", "P-INV-2", "--status", "retired", "--reason", "Not true now")
        self.assertEqual(self.add("Third rule.")["id"], "P-INV-3")
        self.assertIn("P-INV-2", self.read("rules", "retired.json")["ids"])
        kept = [r for r in self.rules() if r["id"] == "P-INV-2"][0]
        self.assertEqual((kept["status"], kept["retired"]["reason"]), ("retired", "Not true now"))

    def test_a_number_known_only_as_retired_is_not_used_again(self):
        u.save(self.path("rules", "retired.json"), {"v": 1, "ids": ["P-INV-7", "P-ORD-30"]})
        self.assertIn('"P-INV-8"', self.next_id())
        self.assertEqual(self.add()["id"], "P-INV-8")


class NoFiller(Base):
    def test_a_rule_needs_text_why_and_source(self):
        for over in ({"text": ""}, {"why": None}, {"why": ""}, {"source": None},
                     {"source": {"type": "file", "ref": ""}}):
            with self.subTest(over):
                self.refuse_add(2, "E_RULE_INCOMPLETE", **over)
        self.assertFalse(os.path.exists(self.path("rules", "project", "inv.json")))

    def test_same_text_twice(self):
        first = self.add("Show the total  under the table.")
        err = self.refuse_add(2, "E_DUPLICATE", text=" Show the total under   the table. ")
        self.assertIn(first["id"], json.dumps(err))

    def test_library_fields_are_reserved(self):
        self.refuse_add(2, "E_RESERVED", guard=True)
        self.refuse_add(2, "E_RESERVED", level="core")


class Tags(Base):
    X_FOO = {"shape": ["x-foo"]}

    def test_when_needs_a_reason(self):
        self.refuse_add(2, "E_TAG_WHY", when={"shape": ["amount"]})

    def test_library_limits_hold(self):
        four = {"shape": ["amount"], "volume": ["many"], "net": ["weak"], "lang": ["rtl"]}
        self.refuse_add(2, "E_WHEN_LIMIT", when=four, tag_why={k: "because" for k in four})

    def test_unknown_tag(self):
        self.refuse_add(2, "E_TAG", about={"part": ["invoice-table"]})

    def test_project_tag_must_be_declared(self):
        over = {"when": self.X_FOO, "tag_why": {"shape": "Lines add up to one total."}}
        self.refuse_add(2, "E_TAG", **over)
        u.save(self.path("tags.json"), {"tags": [
            {"facet": "shape", "key": "x-foo", "ar": "سطور دفتر", "means": "Lines that sum to one total.",
             "test": "Do the lines add up?", "nearest": "shape:amount",
             "why_not_enough": "amount says nothing about lines", "first_rule": "P-INV-1"}]})
        self.assertEqual(self.add(**over)["when"], self.X_FOO)


class Approval(Base):
    def test_approval_is_never_invented(self):
        rule = self.add()
        self.assertEqual((rule["status"], rule["approved"]), ("proposed", None))
        approve = ("rule", "set-status", "--id", rule["id"], "--status", "approved")
        self.refused(2, "E_APPROVAL_REQUIRED", *approve, "--date", DATE)
        self.refused(2, "E_APPROVAL_REQUIRED", *approve, "--words", WORDS)
        self.assertEqual(self.rules()[0]["status"], "proposed")
        self.ok(*approve, "--words", WORDS, "--date", DATE)
        stored = self.rules()[0]
        self.assertEqual((stored["status"], stored["approved"]), ("approved", {"words": WORDS, "date": DATE}))

    def test_an_approval_emptied_by_hand_is_found(self):
        self.add()
        path = self.path("rules", "project", "inv.json")
        topic = u.load(path)
        topic["rules"][0].update(status="approved", approved={"words": "", "date": DATE})
        u.save(path, topic)
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("E_APPROVAL_REQUIRED", codes)


class Scope(Base):
    inline = [{"id": "P-INL-1", "name": "Row actions", "text": "Hide actions the role cannot use.",
               "why": "A refused action is a dead end.", "source": {"type": "user", "ref": "N-1"},
               "scope": "board"},
              {"id": "P-INV-1", "ref": True}]

    def on(self, board):
        return u.ids(self.match(board)["project"])

    def test_scopes(self):
        board = self.add("Only here.")["id"]
        interface = self.add("Whole interface.", scope="interface", where="m")["id"]
        kind = self.add("Every system board.", scope="kind", where="system", about={"part": ["colour"]})["id"]
        whole = self.add("Whole project.", scope="project", where=None)["id"]
        self.assertEqual(sorted(self.on(ORDERS)), sorted(["P-INL-1", board, interface, whole]))
        self.assertEqual(sorted(self.on(PRODUCTS)), sorted([interface, whole]))
        self.assertEqual(self.on(SYSTEM), [kind])

    def test_tags_filter_inside_the_scope(self):
        self.add("Only for charts.", about={"part": ["chart"]})
        self.assertEqual(self.on(ORDERS), ["P-INL-1"])

    def test_retired_rules_are_gone(self):
        rule = self.add()["id"]
        self.ok("rule", "set-status", "--id", rule, "--status", "retired", "--reason", "Changed")
        self.assertNotIn(rule, self.on(ORDERS))

    def test_scope_needs_a_known_place(self):
        self.refuse_add(2, "E_SCOPE", where=None)
        self.refuse_add(2, "E_SCOPE", where="m/99-nothing")

    def test_rows_carry_text(self):
        self.add("Only here.")
        rows = {r["id"]: r for r in self.match()["project"]}
        self.assertEqual(rows["P-INV-1"]["text"], "Only here.")
        self.assertEqual(rows["P-INV-1"]["via"], ["part:table"])

    def test_an_id_defined_twice_is_found(self):
        self.add()
        path = self.path("rules", "project", "inv.json")
        topic = dict(u.load(path), topic="INL", title="Inline")
        topic["rules"][0]["id"] = "P-INL-1"
        u.save(self.path("rules", "project", "inl.json"), topic)
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("E_DUP_ID", codes)


class NoProject(unittest.TestCase):
    @unittest.skipUnless(READY, "rules.py or the library data is not there yet")
    def test_no_project(self):
        with tempfile.TemporaryDirectory() as empty:
            code, _, err = u.run("rule", "next-id", "--topic", "INV", cwd=empty)
        self.assertEqual((code, u.error_code(err)), (2, "E_NO_PROJECT"))


class ManyRules(Base):
    def test_a_thousand_rules(self):
        topics = ["INV", "ORD", "PRD", "CUS", "PAY", "TAX", "STK", "RPT", "USR", "SET"]
        mine, everywhere = set(), set()
        for t, topic in enumerate(topics):
            rules = []
            for n in range(1, 101):
                rule = dict(self.draft("Rule %s %d." % (topic, n), where=PRODUCTS), id="P-%s-%d" % (topic, n),
                            when={}, tag_why={}, suits={}, overrides=[], waiver=None, status="proposed",
                            approved=None, first_board=PRODUCTS, created=DATE, retired=None)
                del rule["topic"]
                if n == 50 and t < 5:
                    rule["where"] = ORDERS
                    mine.add(rule["id"])
                elif n == 60 and t < 3:
                    rule["scope"] = "project"
                    del rule["where"]
                    everywhere.add(rule["id"])
                rules.append(rule)
            u.save(self.path("rules", "project", topic.lower() + ".json"),
                   {"v": 1, "topic": topic, "title": topic, "rules": rules})
        self.assertEqual((len(mine), len(everywhere)), (5, 3))
        self.assertEqual(set(u.ids(self.match()["project"])), mine | everywhere)
        code, codes, _ = self.check()
        self.assertEqual((code, codes), (0, set()))


class Override(Base):
    def test_a_project_rule_wins_over_a_library_rule(self):
        self.assertIn("DT8", u.ids(self.match()["in"]))
        rule = self.add(overrides=["DT8"])["id"]
        out = self.match()
        self.assertEqual(out["overridden"], [{"id": "DT8", "by": rule}])
        self.assertNotIn("DT8", u.ids(out["in"]))
        self.assertIn("DT8", u.ids(self.match(PRODUCTS)["in"]))

    def test_a_guard_rule_needs_an_exception(self):
        self.refuse_add(3, "E_GUARD", overrides=["CL4"])
        self.assertFalse(os.path.exists(self.path("rules", "project", "inv.json")))
        waiver = self.waive("CL4")
        self.add(overrides=["CL4"], waiver=waiver)
        self.assertIn("CL4", u.ids(self.match()["overridden"]))
        self.assertEqual(self.check()[0], 0)

    def test_a_guard_override_written_by_hand_does_nothing(self):
        self.add()
        path = self.path("rules", "project", "inv.json")
        topic = u.load(path)
        topic["rules"][0]["overrides"] = ["CL4"]
        u.save(path, topic)
        out = self.match()
        self.assertIn("CL4", u.ids(out["in"]))
        self.assertNotIn("CL4", u.ids(out["overridden"]))
        self.assertIn({"code": "E_GUARD", "rule": "CL4", "by": "P-INV-1"}, out["warnings"])
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("E_GUARD", codes)


class SafetyGate(Base):
    def test_each_guard_rule_breaks_only_with_a_visible_exception(self):
        for rule in u.GUARDS:
            with self.subTest(rule):
                before = self.lock_bytes()
                self.refused(3, "E_GUARD", *self.skip_args(rule))
                self.assertEqual(self.lock_bytes(), before)
                self.refused(2, "E_APPROVAL_REQUIRED", *self.waiver_args(rule, "--words"))
                self.refused(2, "E_APPROVAL_REQUIRED", *self.waiver_args(rule, "--date"))
                waiver = self.waive(rule)
                self.ok(*self.skip_args(rule, ORDERS, "--waiver", waiver))
                spec = self.ok("spec", "--board", ORDERS)
                shown = {e["id"]: e for e in spec["exceptions"]}[waiver]
                self.assertEqual((shown["kind"], shown["rules"], shown["approved"]),
                                 ("break", [rule], {"words": EXCEPTION, "date": DATE}))
                self.assertEqual({r["id"]: r["status"] for r in spec["method_rules"]}[rule], "skipped")
                self.assertEqual(self.check()[:2], (0, set()))

    def test_core_and_wcag_rules_have_the_same_gate(self):
        for rule in ("BD1", "LY13"):
            with self.subTest(rule):
                self.refused(3, "E_GUARD", *self.skip_args(rule))
                self.ok(*self.skip_args(rule, ORDERS, "--waiver", self.waive(rule)))

    def test_an_ordinary_rule_needs_only_a_reason(self):
        self.refused(2, "E_REASON", "decide", "--board", ORDERS, "--rule", "DT8", "--status", "skipped")
        self.ok(*self.skip_args("DT8"))
        entry = self.read("rules", "lock.json")["rules"]["DT8"]["boards"][ORDERS]
        self.assertEqual((entry["status"], entry["reason"]), ("skipped", "Not wanted here"))

    def test_a_waiver_covers_only_its_own_board(self):
        waiver = self.waive("AX1")
        self.refused(3, "E_GUARD", *self.skip_args("AX1", PRODUCTS, "--waiver", waiver))
        wide = self.waive("AX1", scope="interface", where="m")
        self.ok(*self.skip_args("AX1", PRODUCTS, "--waiver", wide))
        self.refused(3, "E_GUARD", *self.skip_args("AX1", SYSTEM, "--waiver", wide))

    def test_a_waiver_covers_only_its_own_rule(self):
        self.refused(3, "E_GUARD", *self.skip_args("AX3", ORDERS, "--waiver", self.waive("AX1")))

    def test_a_closed_waiver_opens_nothing(self):
        waiver = self.waive("AX1")
        self.ok("waiver", "close", "--id", waiver, "--reason", "The user changed his mind")
        self.refused(3, "E_GUARD", *self.skip_args("AX1", ORDERS, "--waiver", waiver))
        kept = self.read("rules", "waivers.json")["waivers"][0]
        self.assertEqual((kept["id"], kept["status"], kept["closed"]["reason"]),
                         (waiver, "closed", "The user changed his mind"))

    def test_against_advice_is_shown_but_opens_nothing(self):
        waiver = self.waive("AX1", kind="against-advice")
        self.refused(3, "E_GUARD", *self.skip_args("AX1", ORDERS, "--waiver", waiver))
        logo = self.waive(None, kind="against-advice")
        spec = self.ok("spec", "--board", ORDERS)
        self.assertEqual([e["id"] for e in spec["exceptions"]], [waiver, logo])

    def test_waiver_needs_a_known_place(self):
        self.refused(2, "E_SCOPE", *self.waiver_args("AX1", where=None))
        self.refused(2, "E_SCOPE", *self.waiver_args("AX1", where="m/99-nothing"))

    def test_a_batch_is_all_or_nothing(self):
        batch = self.path("batch.json")
        u.save(batch, [{"rule": "DT8", "status": "applied"},
                       {"rule": "CL4", "status": "skipped", "reason": "Not wanted"}])
        self.refused(3, "E_GUARD", "decide", "--board", ORDERS, "--from", batch)
        self.assertIsNone(self.lock_bytes())


class CheckWaivers(Base):
    def test_p1_entries_are_never_touched(self):
        first = {"id": "W-1", "check": "C07", "target": "text.muted/bg.surface@dark", "reason": "Brand colour",
                 "approved": {"words": WORDS, "date": DATE}}
        path = self.path("rules", "waivers.json")
        u.save(path, {"v": 1, "waivers": [first]})
        self.assertEqual(self.waive("CL4"), "W-2")
        self.assertEqual(json.dumps(u.load(path)["waivers"][0]), json.dumps(first))
        rows = {e["id"]: e for e in self.ok("spec", "--board", PRODUCTS)["exceptions"]}
        self.assertEqual((rows["W-1"]["kind"], rows["W-1"]["target"]), ("check", first["target"]))
        self.assertNotIn("W-2", rows)


class Tampering(Base):
    def test_an_emptied_approval(self):
        self.ok(*self.skip_args("CL4", ORDERS, "--waiver", self.waive("CL4")))
        path = self.path("rules", "waivers.json")
        log = u.load(path)
        log["waivers"][0]["approved"]["words"] = ""
        u.save(path, log)
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertTrue({"E_GUARD", "E_APPROVAL_REQUIRED"} <= codes, codes)

    def test_a_skip_written_by_hand(self):
        self.ok("decide", "--board", ORDERS, "--rule", "AX1", "--status", "applied")
        self.assertEqual(self.check()[0], 0)
        path = self.path("rules", "lock.json")
        lock = u.load(path)
        lock["rules"]["AX1"]["boards"][ORDERS].update(status="skipped", reason="by hand")
        u.save(path, lock)
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("E_GUARD", codes)

    def test_a_deleted_project_rule(self):
        rule = self.add()["id"]
        self.ok("decide", "--board", ORDERS, "--rule", rule, "--status", "applied")
        os.remove(self.path("rules", "project", "inv.json"))
        code, codes, _ = self.check()
        self.assertEqual(code, 1)
        self.assertIn("E_MISSING_REF", codes)


class PullBack(Base):
    def test_a_pulled_rule_is_visible(self):
        self.assertNotIn("DT32", u.ids(self.match()["in"]))
        pull = ("decide", "--board", ORDERS, "--rule", "DT32", "--status", "applied", "--pulled")
        self.refused(2, "E_REASON", *pull)
        self.ok(*pull, "--reason", "Counting takes four seconds here")
        rows = [e for e in self.ok("spec", "--board", ORDERS)["exceptions"] if e["kind"] == "pull-in"]
        self.assertEqual([(e["id"], e["rules"], e["reason"]) for e in rows],
                         [(None, ["DT32"], "Counting takes four seconds here")])


class Notes(Base):
    def notes(self):
        return self.read("rules", "notes.json")["notes"]

    def note(self):
        self.ok("note", "add", "--words", WORDS, "--date", DATE, "--board", ORDERS)
        return self.notes()[-1]

    def test_words_are_kept_and_open_notes_are_reported(self):
        note = self.note()
        self.assertEqual((note["id"], note["words"], note["outcome"]), ("N-1", WORDS, None))
        code, _, report = self.check()
        self.assertEqual(code, 0)
        self.assertIn("N-1", json.dumps(report["warnings"]))

    def test_outcomes_need_their_reference(self):
        self.note()
        resolve = ("note", "resolve", "--id", "N-1", "--explain", "Because")
        self.refused(2, "E_UNKNOWN_ID", *resolve, "--outcome", "rule", "--ref", "P-INV-9")
        self.refused(2, "E_MISSING_REF", *resolve, "--outcome", "against-advice")
        self.assertIsNone(self.notes()[0]["outcome"])

    def test_the_three_outcomes(self):
        for _ in range(3):
            self.note()
        rule = self.add(source={"type": "user", "ref": "N-1"})["id"]
        waiver = self.waive(None, kind="against-advice")
        for note, outcome, ref in (("N-1", "rule", rule), ("N-2", "once", None),
                                   ("N-3", "against-advice", waiver)):
            self.ok("note", "resolve", "--id", note, "--outcome", outcome, "--explain", "Done",
                    *(("--ref", ref) if ref else ()))
        self.assertEqual([(n["outcome"], n["ref"]) for n in self.notes()],
                         [("rule", rule), ("once", None), ("against-advice", waiver)])
        self.assertNotIn("N-1", json.dumps(self.ok("note", "list", "--open")))


class SpecAndTrace(Base):
    def test_coverage(self):
        out = self.match()
        plain = [r["id"] for r in out["in"] if not r.get("x")]
        self.assertIn("DT8", plain)
        applied = ["DT8"] + [i for i in plain if i != "DT8"][:2]
        for rule in applied:
            self.ok("decide", "--board", ORDERS, "--rule", rule, "--status", "applied")
        self.ok(*self.skip_args([i for i in plain if i not in applied][0]))
        matched = out["counts"]["before_inherit"]
        trace = self.ok("trace")
        row = [c for c in trace["coverage"] if c["board"] == ORDERS][0]
        kept = out["counts"]["kept"]
        self.assertGreater(kept, 0)
        self.assertEqual((row["matched"], row["applied"], row["skipped"], row["undecided"], row["percent"]),
                         (matched, 3, 1, matched - 4 - kept, 100 * (4 + kept) // matched))
        coverage = self.ok("spec", "--board", ORDERS)["coverage"]
        self.assertEqual(coverage, {k: v for k, v in row.items() if k != "board"})

    def test_a_rule_leads_to_its_boards_and_components(self):
        self.ok("decide", "--board", ORDERS, "--rule", "DT8", "--status", "applied",
                "--as", "component", "--component", "data-table")
        self.assertIn("data-table", json.dumps(self.ok("trace")["warnings"]))
        u.save(self.path("components", "data-table", "meta.json"), {"v": 1, "rules": ["DT8"]})
        trace = self.ok("trace", "--rule", "DT8")
        self.assertEqual([r["id"] for r in trace["rules"]], ["DT8"])
        self.assertEqual(trace["rules"][0]["boards"], [{"board": ORDERS, "status": "applied", "as": "component"}])
        self.assertEqual(trace["rules"][0]["components"], ["data-table"])
        self.assertEqual(trace["warnings"], [])

    def test_unused_project_rules(self):
        used, unused = self.add("Used.")["id"], self.add("Not used.")["id"]
        self.ok("decide", "--board", ORDERS, "--rule", used, "--status", "applied")
        self.assertEqual(self.ok("trace")["unused_project_rules"], [unused])

    def test_spec_lists_owner_rules_and_inherited_ids(self):
        rule = self.add("Only here.")["id"]
        self.ok("decide", "--board", SYSTEM, "--rule", "CL4", "--status", "applied", "--as", "token")
        self.ok("decide", "--board", ORDERS, "--rule", "DT8", "--status", "applied")
        spec = self.ok("spec", "--board", ORDERS)
        self.assertEqual([(r["id"], r["text"]) for r in spec["owner_rules"]], [(rule, "Only here.")])
        rows = {r["id"]: r for r in spec["method_rules"]}
        self.assertTrue(rows["CL4"]["inherited"])
        self.assertTrue(rows["CL4"]["ar"])      # the page shows the words of every rule, not only its id
        self.assertEqual((rows["BD1"]["inherited"], rows["BD1"]["as"]), (True, "kept"))
        self.assertFalse(rows["DT8"]["inherited"])
        self.assertTrue(rows["DT8"]["ar"])
        self.assertTrue(rows["DT8"]["official"][0]["url"])


class Stale(Base):
    @unittest.skipUnless(os.path.isdir(u.SRC), "the working notes of the owner are not in this copy")
    def test_a_changed_library_text_is_reported(self):
        self.ok("decide", "--board", ORDERS, "--rule", "DT8", "--status", "applied")
        old = self.read("rules", "lock.json")["rules"]["DT8"]["h"]
        self.assertEqual(self.check()[2]["stale"], [])
        src, lib = os.path.join(self.cwd, "src"), os.path.join(self.cwd, "lib")
        os.makedirs(os.path.join(src, "i18n"))
        for name in ("methodology.json", "patterns.json", "tags.json", "sources.json",
                     "i18n/recipes.json", "i18n/misc.json"):
            shutil.copy(os.path.join(u.SRC, name), os.path.join(src, name))
        texts = u.load(os.path.join(u.SRC, "i18n", "rules.json"))
        texts["DT8"]["ar"] += " نص جديد."
        u.save(os.path.join(src, "i18n", "rules.json"), texts)
        code, _, err = u.run("--src", src, "--out", lib, script=u.BUILD)
        self.assertEqual(code, 0, err)
        code, codes, report = self.check("--library", lib)
        self.assertEqual((code, codes), (0, set()))
        self.assertEqual([s["id"] for s in report["stale"]], ["DT8"])
        stale = report["stale"][0]
        self.assertEqual((stale["old_h"], stale["boards"]), (old, [ORDERS]))
        self.assertNotIn(stale["new_h"], (old, None, ""))


if __name__ == "__main__":
    unittest.main()
