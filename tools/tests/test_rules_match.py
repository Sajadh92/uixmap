"""rules.py match, show and conflicts (docs/plan/build/p3-rules.md, 3.3 and 7.2)."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _util as u  # noqa: E402

READY = all(os.path.isfile(p) for p in (u.RULES, u.PROFILES, os.path.join(u.DATA, "rules", "index.json")))
PINNED = "numbers were measured on the library of " + u.PINNED_VERSION
FULL = ("--out-limit", "1000")

LIST_BOARD = {"part": ["list", "filter", "search"], "job": ["find", "track"], "stakes": ["costly"],
              "shape": ["records", "amount"], "volume": ["many"]}
TABLE_BOARD = dict(LIST_BOARD, part=["table", "filter", "paging"])
FORM = ["form", "field", "button"]
FORM_BOARD = {"part": FORM, "job": ["enter"], "stakes": ["costly"], "shape": [], "volume": ["few"]}


def row(rows, rule_id):
    found = [r for r in rows if r["id"] == rule_id]
    return found[0] if found else None


def failed(out, rule_id):
    """facet -> failed entry, for a rule that must be in `out`."""
    r = row(out["out"], rule_id)
    if r is None:
        raise AssertionError("%s is not in out" % rule_id)
    return {f["facet"]: f for f in r["failed"]}


def state(out, rule_id):
    for name in ("in", "ask", "out"):
        if row(out[name], rule_id):
            return name
    return None


@unittest.skipUnless(READY, "rules.py, the library data or profiles.json is not there yet")
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = u.load(os.path.join(u.DATA, "rules", "index.json"))
        cls.tags = u.load(os.path.join(u.DATA, "tags.json"))
        cls.products = list(u.load(u.PROFILES)["products"])
        cls.all_ids = [r["id"] for r in cls.index["rules"]]
        cls.always = [r["id"] for r in cls.index["rules"] if r["level"] == "core" or r["guard"]]

    def question(self, facet):
        return [f for f in self.tags["facets"] if f["key"] == facet][0]["question"]


class ThreeProducts(Base):
    """Acceptance 1: three products get different rule sets, each with its reason."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.m, cls.l, cls.w = (u.match(p, *FULL) for p in ("merchant", "ledger", "law"))

    def reach(self, out):
        return set(u.ids(out["in"]) + u.ids(out["ask"]))

    def jaccard(self, a, b):
        with_when = {r["id"] for r in self.index["rules"] if r["when"]}
        a, b = self.reach(a) & with_when, self.reach(b) & with_when
        return len(a & b) / len(a | b)

    def test_every_rule_has_exactly_one_state(self):
        for out in (self.m, self.l, self.w):
            got = u.ids(out["in"]) + u.ids(out["ask"]) + u.ids(out["out"])
            self.assertEqual(sorted(got), sorted(self.all_ids))
            self.assertEqual(out["out_more"], 0)

    @unittest.skipUnless(u.pinned(), PINNED)
    def test_pinned_counts(self):
        got = [(len(o["in"]), len(o["ask"]), len(o["out"])) for o in (self.m, self.l, self.w)]
        self.assertEqual(got, [(618, 0, 31), (547, 0, 102), (440, 1, 208)])

    def test_counts_agree_with_rows(self):
        for out in (self.m, self.l, self.w):
            self.assertEqual((out["counts"]["in"], out["counts"]["ask"], out["counts"]["out"]),
                             (len(out["in"]), len(out["ask"]), len(out["out"])))

    def test_sets_are_pairwise_different(self):
        a, b, c = self.reach(self.m), self.reach(self.l), self.reach(self.w)
        self.assertTrue(a != b and a != c and b != c)

    def test_products_are_not_similar(self):
        for a, b in ((self.m, self.l), (self.m, self.w), (self.l, self.w)):
            self.assertLess(self.jaccard(a, b), 0.85)

    @unittest.skipUnless(u.pinned(), PINNED)
    def test_pinned_similarity(self):
        got = [round(self.jaccard(a, b), 3)
               for a, b in ((self.m, self.l), (self.m, self.w), (self.l, self.w))]
        self.assertEqual(got, [0.762, 0.381, 0.258])

    def test_ac18_follows_metered_stakes(self):
        self.assertIn("stakes:metered", row(self.m["in"], "AC18")["via"])
        self.assertEqual((state(self.l, "AC18"), state(self.w, "AC18")), ("out", "out"))

    def test_lp3_follows_consider_job(self):
        self.assertIn("job:consider", row(self.w["in"], "LP3")["via"])
        self.assertIn("job", failed(self.m, "LP3"))
        self.assertIn("job", failed(self.l, "LP3"))

    def test_dt18_follows_periods(self):
        self.assertIn("shape:periods", row(self.l["in"], "DT18")["via"])
        self.assertIn("shape", failed(self.m, "DT18"))
        self.assertEqual(state(self.w, "DT18"), "out")

    def test_ly7_needs_a_phone(self):
        self.assertEqual((state(self.m, "LY7"), state(self.w, "LY7")), ("in", "in"))
        self.assertEqual(failed(self.l, "LY7")["screen"],
                         {"facet": "screen", "needs": ["phone"], "has": ["desktop", "paper"]})

    def test_empty_set_is_a_real_answer(self):
        self.assertEqual(failed(self.w, "BD24")["people"]["has"], [])

    def test_pf2_fails_on_host(self):
        self.assertEqual(failed(self.w, "PF2")["host"]["has"], ["web"])

    def test_unknown_facet_asks_one_question(self):
        self.assertEqual(row(self.w["ask"], "ST67")["unknown"], ["net"])
        self.assertEqual([q["facet"] for q in self.w["questions"]], ["net"])

    def test_every_row_has_its_reason(self):
        for out in (self.m, self.l, self.w):
            for r in out["in"]:
                self.assertTrue(r["via"], r["id"])
            for r in out["out"]:
                self.assertTrue(r["failed"], r["id"])
                for f in r["failed"]:
                    self.assertEqual({"facet", "needs", "has"}, set(f), r["id"])

    def test_show_gives_a_why_for_every_law_rule(self):
        wanted = u.ids(self.w["in"])
        code, out, err = u.run("show", *wanted)
        self.assertEqual(code, 0, err)
        self.assertEqual(sorted(u.ids(out["rules"])), sorted(wanted))
        self.assertEqual([r["id"] for r in out["rules"] if not (r["why"] or "").strip()], [])


class ShowForAnAgent(unittest.TestCase):
    """`show --brief --out`: every reason of a board in one file that an agent can read."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        table = {"part": ["table", "filter", "paging"], "job": ["find"], "stakes": ["costly"], "shape": ["records"],
                 "volume": ["many"]}
        self.cwd = u.make_design(temp.name, "m", [dict(table, id="orders")], [{"id": "m/20-orders", "profile": table}])
        self.out = os.path.join("design", "reviews", "m--20-orders", "rules.json")

    def show(self, *args):
        code, out, err = u.run("show", *args, cwd=self.cwd)
        self.assertEqual(code, 0, err)
        return out

    def test_the_rules_of_a_board_in_one_file(self):
        u.run("rule", "add", "--file", "-", cwd=self.cwd, stdin={
            "topic": "ORD", "text": "Show the shop first.", "why": "The user asked.", "scope": "board", "where": "m/20-orders",
            "source": {"type": "file", "ref": "a.vue:1"}, "about": {"part": ["table"]}})
        code, matched, err = u.run("match", "--board", "m/20-orders", cwd=self.cwd)
        self.assertEqual(code, 0, err)
        said = self.show("--board", "m/20-orders", "--brief", "--out", self.out)
        path = os.path.join(self.cwd, self.out)
        self.assertEqual((said["rules"], said["project"], said["bytes"]), (len(matched["in"]), 1, os.path.getsize(path)))
        self.assertGreater(said["rules"], 30)
        data = u.load(path)
        self.assertEqual(u.ids(data["rules"]), u.ids(matched["in"]))
        for row in data["rules"]:
            self.assertTrue(row["en"].strip() and row["why"].strip() and row["level"], row["id"])
        self.assertEqual({r["id"]: r.get("x") for r in data["rules"]}, {r["id"]: r["x"] for r in matched["in"]})
        self.assertEqual(data["project"][0]["why"], "The user asked.")
        self.assertLess(said["bytes"], 700 * (said["rules"] + 1))         # 80 rules stay under 60 KB
        with open(path, encoding="utf-8") as fh:
            self.assertLess(max(map(len, fh)), 2000)                      # a longer line is cut when an agent reads it

    def test_brief_keeps_the_example_and_all_of_a_recipe_in_english(self):
        full, brief = self.show("SP2", "signup-journey"), self.show("SP2", "signup-journey", "--brief")
        rule, recipe = brief["rules"][0], brief["recipes"][0]
        self.assertEqual((rule["example"], rule["why"], rule["x"]), ("Visible 26, touch 44", full["rules"][0]["why"], "core+guard"))
        for key in ("problem", "use_when", "anatomy", "behaviour", "states", "access", "details", "pitfalls", "rules", "instead"):
            self.assertEqual(recipe[key] if key != "instead" else recipe[key][0]["key"],
                             full["recipes"][0][key] if key != "instead" else "sign-up-form", key)
        self.assertNotRegex(json.dumps(brief, ensure_ascii=False), "[\u0600-\u06ff]")

    def test_the_file_goes_only_beside_the_reviews_of_a_board(self):
        before = u.load(os.path.join(self.cwd, "design", "boards.json"))
        for wrong in ("design/boards.json", "design/reviews/m--20-orders.json", "design/reviews/m--20-orders/rules.md",
                      "rules.json", "design/reviews/../rules/lock.json"):
            code, _, err = u.run("show", "SP2", "--out", wrong, cwd=self.cwd)
            self.assertEqual((code, u.error_code(err)), (2, "E_ARGS"), wrong)
        self.assertEqual(u.load(os.path.join(self.cwd, "design", "boards.json")), before)

    def test_nothing_to_show(self):
        self.assertEqual(u.error_code(u.run("show", cwd=self.cwd)[2]), "E_ARGS")
        self.assertEqual(u.error_code(u.run("show", "--board", "m/99-x", cwd=self.cwd)[2]), "E_UNKNOWN_ID")


class ApprovedCandidates(Base):
    """The 11 rules the owner approved on 2026-12-24 reach only the products and boards they suit."""

    NEW = "SR42 PK13 PF11 TY23 SR43 SR44 AU23 IN21 AX42 AC51 LY44".split()

    def reached(self, product, **sets):
        out = u.match(product, *FULL, **sets)
        return {i for i in u.ids(out["in"]) + u.ids(out["ask"]) if i in self.NEW}

    def test_products(self):
        for product, wanted in (("merchant", "SR42 PK13 SR43 SR44 AU23 IN21 AX42 AC51 LY44"),
                                ("ledger", "SR42 PK13 SR43 SR44 IN21 AX42 AC51"),
                                ("law", "AX42"), ("tv", "PK13 PF11 TY23 AX42")):
            self.assertEqual(self.reached(product), set(wanted.split()), product)

    # board -> (product, its tags, the new rules that must be there and no other)
    BOARDS = {
        "checkout": ("merchant", dict(part=FORM, job=["commit"], stakes=["final"], shape=["amount"]), "LY44 AX42"),
        "sign-in": ("merchant", dict(part=FORM, job=["signin"], shape=[]), "AU23 LY44 AX42"),
        "report export": ("ledger", dict(part=["table", "chart", "button", "filter"], job=["read", "compare"],
                                         shape=["amount", "periods"]), "SR43 SR44 AC51 AX42"),
        "bulk export": ("ledger", dict(part=["table", "button"], job=["bulk"], shape=["records"]), "IN21 AC51 AX42"),
        "copy a period": ("merchant", dict(part=["form", "button"], job=["setup"], shape=["periods"]), "AC51 AX42"),
        "my orders": ("merchant", dict(part=["list", "card"], job=["track", "read"], shape=["records"]), "IN21"),
        "activity log": ("merchant", dict(part=["list"], job=["track"], shape=["feed"]), "IN21"),
        "price range": ("store", dict(part=["filter"], job=["browse"], shape=["visual", "amount"]), "SR43 SR44"),
        "branch filter": ("merchant", dict(part=["filter", "picker"], job=["find"], shape=["tree"]),
                          "SR42 PK13 SR43 SR44 AX42"),
        "option list": ("merchant", dict(part=["picker"], job=["enter"], shape=[]), "PK13 AX42"),
        "tv layout": ("tv", dict(part=["layout"]), "PF11"),
        "tv type": ("tv", dict(part=["type"]), "TY23"),
        # where most of them are nonsense
        "settings form": ("merchant", dict(part=FORM, job=["setup"], shape=[]), "AX42"),
        "cover images": ("merchant", dict(part=["media", "card"], job=["browse"], shape=["visual"]), ""),
        "phone layout": ("merchant", dict(part=["layout", "type"], shape=[]), ""),
        "law page": ("law", dict(part=["pitch", "media"], job=["consider"], shape=["prose"]), ""),
        "tv films": ("tv", dict(part=["card", "media", "list"], job=["browse"], shape=["visual"]), ""),
    }

    def test_boards(self):
        for name, (product, tags, wanted) in self.BOARDS.items():
            self.assertEqual(self.reached(product, **tags), set(wanted.split()), name)

    def test_each_rule_has_a_board_it_was_written_for(self):
        self.assertEqual({i for _, _, wanted in self.BOARDS.values() for i in wanted.split()}, set(self.NEW))


class EveryRuleIsReachable(Base):
    """Acceptance 2: every rule and recipe matches at least one test product."""

    def test_rules(self):
        reached, counts = set(), {}
        for p in self.products:
            out = u.match(p)
            reached |= set(u.ids(out["in"]) + u.ids(out["ask"]))
            counts[p] = len(out["in"])
        self.assertEqual(set(self.all_ids) - reached, set())
        if u.pinned():
            low, high = min(counts, key=counts.get), max(counts, key=counts.get)
            self.assertEqual((low, counts[low], high, counts[high]), ("game", 431, "school", 624))

    def test_recipes(self):
        keys = {r["key"] for r in u.load(os.path.join(u.DATA, "recipes", "index.json"))["recipes"]}
        reached = set()
        for p in self.products:
            out = u.match(p, "--kind", "recipes")
            reached |= set(u.ids(out["in"], "key") + u.ids(out["ask"], "key"))
            for name in ("project", "overridden", "inherited"):
                self.assertNotIn(name, out)
        self.assertEqual(keys - reached, set())

    def test_recipe_rows_are_in_english(self):
        titles = {r["key"]: r["en"] for r in u.load(os.path.join(u.DATA, "recipes", "index.json"))["recipes"]}
        rows = u.match("merchant", "--kind", "recipes")["in"]
        self.assertEqual({r["key"]: r["en"] for r in rows}, {r["key"]: titles[r["key"]] for r in rows})
        self.assertFalse(any("ar" in r for r in rows))
        self.assertNotIn("en", u.match("merchant", "--kind", "recipes", "--no-text")["in"][0])


class OneBoard(Base):
    """Acceptance 3: one board reads a small part of the library."""

    def test_list_board(self):
        out = u.match("merchant", **LIST_BOARD)
        self.assertLess(out["counts"]["before_inherit"], 250)
        self.assertEqual(set(u.GUARDS) - set(u.ids(out["in"])), set())
        self.assertEqual(out["counts"]["always"], len(self.always))
        if u.pinned():
            self.assertEqual(out["counts"]["before_inherit"], 113)

    def test_table_board(self):
        out = u.match("merchant", *FULL, **TABLE_BOARD)
        self.assertLess(out["counts"]["before_inherit"], 250)
        self.assertIn("volume:many", row(out["in"], "DT9")["via"])
        self.assertIn("part", failed(out, "DT14"))
        self.assertIn("part", failed(out, "LY7"))
        if u.pinned():
            self.assertEqual(out["counts"]["before_inherit"], 89)

    def test_form_board(self):
        out = u.match("merchant", **FORM_BOARD)
        self.assertLess(out["counts"]["before_inherit"], 250)
        if u.pinned():
            self.assertEqual(out["counts"]["before_inherit"], 172)

    def test_smallest_board(self):
        out = u.match("merchant", part=["paging"])
        got = set(u.ids(out["in"]))
        self.assertEqual(set(self.always) - got, set())
        if u.pinned():
            self.assertEqual(got - set(self.always), set("LY28 ST51 DT9 DT32 DT43 SR4".split()))
            self.assertEqual(len(out["in"]), 46)

    def test_unknown_volume_asks_once(self):
        out = u.match("merchant", **dict(LIST_BOARD, volume="unknown"))
        self.assertEqual(sorted(u.ids(out["ask"])), ["NV29", "NV9"])
        self.assertEqual(len(out["questions"]), 1)
        q = out["questions"][0]
        self.assertEqual((q["facet"], q["question"]), ("volume", self.question("volume")))
        self.assertEqual(sorted(q["rules"]), ["NV29", "NV9"])
        self.assertIn("few", [o["key"] for o in q["options"]])

    def test_empty_volume_is_an_answer(self):
        out = u.match("merchant", *FULL, **dict(LIST_BOARD, volume=[]))
        self.assertEqual(failed(out, "NV9")["volume"]["has"], [])
        self.assertEqual(out["questions"], [])

    def test_failed_facet_beats_unknown(self):
        # NV9 needs a volume and the search part. No search part: the answer cannot save it.
        out = u.match("merchant", *FULL, **dict(LIST_BOARD, part=["list"], volume="unknown"))
        self.assertEqual(state(out, "NV9"), "out")

    def test_out_limit_counts_the_rest(self):
        out = u.match("merchant", "--out-limit", "5", **LIST_BOARD)
        self.assertEqual(len(out["out"]), 5)
        self.assertEqual(out["counts"]["out"], 5 + out["out_more"])

    def test_no_text(self):
        out = u.match("merchant", "--no-text", **LIST_BOARD)
        self.assertEqual([r["id"] for r in out["in"] if "ar" in r], [])


class Ordering(Base):
    def test_in_order(self):
        for sets in (LIST_BOARD, TABLE_BOARD, {}):
            rows = u.match("merchant", **sets)["in"]

            def tier(r):
                if r["level"] == "core":
                    return 0
                return 1 if r["guard"] else {"recommended": 2, "optional": 3}[r["level"]]
            position = {i: n for n, i in enumerate(self.all_ids)}
            self.assertEqual(rows, sorted(rows, key=lambda r: (tier(r), -r["score"], position[r["id"]])))

    def test_out_order_is_nearest_first(self):
        rows = u.match("merchant", *FULL, **LIST_BOARD)["out"]
        keys = [(len(r["failed"]), "part" in [f["facet"] for f in r["failed"]]) for r in rows]
        self.assertEqual(keys, sorted(keys))

    def test_two_runs_are_identical(self):
        args = ("match", "--profile", u.PROFILES, "--product", "school")
        self.assertEqual(u.run_raw(*args), u.run_raw(*args))


class SuitsNeverFilter(Base):
    def test_only_named_facets_change_a_state(self):
        rules = {r["id"]: r for r in self.index["rules"]}
        self.assertTrue({"net", "pull"} <= set(rules["SR7"]["suits"]))
        base = u.match("merchant", *FULL)
        for facet, values in (("net", ([], ["offline"], "unknown")),
                              ("pull", ([], ["choice"], "unknown"))):
            unnamed = [i for i, r in rules.items() if facet not in r["about"] and facet not in r["when"]]
            self.assertIn("SR7", unnamed)
            for value in values:
                out = u.match("merchant", *FULL, **{facet: value})
                moved = [i for i in unnamed if state(out, i) != state(base, i)]
                self.assertEqual(moved, [], "%s=%s" % (facet, value))


class ProjectMode(Base):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def design(self, profile=None, facets=None):
        return u.make_design(
            self.tmp.name, "m", [dict(TABLE_BOARD, id="orders")],
            [{"id": "shared/02-design-system", "kind": "system", "profile": {"part": ["colour"]}},
             {"id": "m/20-orders", "needs": ["shared/02-design-system"],
              "profile": TABLE_BOARD if profile is None else profile}], facets)

    def ok(self, *args):
        code, out, err = u.run(*args, cwd=self.tmp.name)
        self.assertEqual(code, 0, err)
        return out

    def flat(self, **sets):
        path = os.path.join(self.tmp.name, "flat.json")
        u.save(path, dict(u.DEFAULT_FACETS, **sets))
        return self.ok("match", "--profile", path, *FULL)

    def test_inheritance(self):
        self.design()
        self.ok("decide", "--board", "shared/02-design-system", "--rule", "CL4",
                "--status", "applied", "--as", "token")
        out = self.ok("match", "--interface", "m", "--board", "m/20-orders")
        self.assertEqual(out["inherited"], [{"id": "CL4", "from": "shared/02-design-system", "as": "token"}])
        self.assertNotIn("CL4", u.ids(out["in"]))
        full = self.ok("match", "--interface", "m", "--board", "m/20-orders", "--no-inherit")
        self.assertIn("CL4", u.ids(full["in"]))
        self.assertEqual(out["counts"]["before_inherit"], full["counts"]["before_inherit"])

    def test_board_only_decisions_are_not_inherited(self):
        self.design()
        self.ok("decide", "--board", "shared/02-design-system", "--rule", "CL4", "--status", "applied")
        out = self.ok("match", "--interface", "m", "--board", "m/20-orders")
        self.assertIn("CL4", u.ids(out["in"]))
        self.assertEqual(out["inherited"], [])

    def test_board_and_screen_equal_a_flat_profile(self):
        self.design()
        flat, general = u.ids(self.flat(**TABLE_BOARD)["in"]), set(self.index["general_parts"])
        about = {r["id"]: set(r["about"]["part"]) for r in self.index["rules"]}
        for option in (("--board", "m/20-orders"), ("--screen", "orders")):
            here = u.ids(self.ok("match", "--interface", "m", *option)["in"])
            self.assertEqual([i for i in flat if i in here], here, option)
            kept = set(self.ok("match", "--interface", "m", *option)["kept"])
            self.assertEqual("--board" in option, "BD1" in kept)
            for gone in set(flat) - set(here) - kept:      # only what speaks of a part that this screen does not have
                own = about[gone] - general
                self.assertTrue(own, gone)
                self.assertFalse(own & set(TABLE_BOARD["part"]), gone)

    def test_a_small_board_gets_a_short_list(self):
        self.design(profile={"part": ["board", "colour"]})
        u_boards = os.path.join(self.tmp.name, "design", "boards.json")
        before = u.ids(self.ok("match", "--board", "m/20-orders")["in"])
        data = u.load(u_boards)
        for kind, parts in (("brand", ["board", "colour"]), ("texts", ["copy"]), ("flows", ["nav", "board"])):
            data["boards"][-1]["kind"] = kind
            u.save(u_boards, data)
            out = self.ok("match", "--board", "m/20-orders", "--set", "part=" + ",".join(parts), "--set", "job=")
            x = [r["id"] for r in out["in"] if r["x"]]
            self.assertLess(len(x), 18, (kind, x))
            for gone in ("FM69", "AX4", "AX14", "AU19", "DT19", "BD12"):
                self.assertNotIn(gone, u.ids(out["in"]), kind)
        self.assertIn("CL4", before)

    def test_a_part_that_the_source_draws_brings_its_safety_rules(self):
        self.design(profile={"part": ["card"]})
        self.assertNotIn("AX4", u.ids(self.ok("match", "--board", "m/20-orders")["in"]))
        path = os.path.join(self.tmp.name, "design", "boards", "m", "20-orders", "extra.html")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write('<div role="dialog"><input type="date"></div>')
        out = self.ok("match", "--board", "m/20-orders")
        self.assertIn("AX4", u.ids(out["in"]))
        self.assertIn("FM69", u.ids(out["in"]))
        self.assertEqual([w["parts"] for w in out["warnings"] if w["code"] == "W_PART_SEEN"], [["field", "picker", "overlay"]])

    def test_totals_of_the_project(self):
        self.design()
        for rule, more in (("CL4", ["--status", "applied"]), ("AX1", ["--status", "applied"]),
                           ("MO8", ["--status", "na", "--reason", "Nothing moves"])):
            self.ok("decide", "--board", "m/20-orders", "--rule", rule, *more)
        out = self.ok("totals")
        kept = self.ok("match", "--board", "m/20-orders")["kept"]
        self.assertEqual((out["library"], out["used"], out["na"], out["skipped"]), (len(self.index["rules"]), 2 + len(kept), 1, 0))
        self.assertEqual(out["used_ids"], sorted(["CL4", "AX1"] + kept, key=u.ids(self.index["rules"]).index))
        row = next(r for r in out["used_rules"] if r["id"] == "CL4")
        self.assertEqual(row["boards"], ["m/20-orders"])
        self.assertTrue(row["en"] and row["ar"])
        self.assertEqual(out["total"], out["library"] + out["project"])
        board = next(b for b in out["boards"] if b["board"] == "m/20-orders")
        self.assertEqual((board["applied"], board["na"]), (2, 1))

    def test_not_applicable_needs_a_reason_and_no_exception(self):
        self.design(profile={"part": ["card", "message"]})
        place = ("decide", "--board", "m/20-orders")
        self.assertEqual(u.error_code(u.run(*place, "--rule", "AX37", "--status", "na", cwd=self.tmp.name)[2]), "E_REASON")
        self.ok(*place, "--rule", "AX37", "--status", "na", "--reason", "Nothing here has a time limit")
        cover = self.ok("spec", "--board", "m/20-orders")["coverage"]
        self.assertEqual((cover["na"], "AX37" in cover["undecided_x"]), (1, False))
        code, _, err = u.run(*place, "--rule", "CL4", "--status", "na", "--reason", "x", cwd=self.tmp.name)
        self.assertEqual((code, u.error_code(err)), (3, "E_GUARD"))

    def test_interface_run_adds_general_parts(self):
        self.design()
        parts = TABLE_BOARD["part"] + self.index["general_parts"]
        out = self.ok("match", "--interface", "m")
        self.assertEqual(set(out["profile"]["part"]), set(parts))
        self.assertEqual(u.ids(out["in"]), u.ids(self.flat(**dict(TABLE_BOARD, part=parts))["in"]))

    def test_missing_facet_is_unknown_with_a_warning(self):
        facets = {k: v for k, v in u.DEFAULT_FACETS.items() if k != "net"}
        self.design(profile=dict(TABLE_BOARD, part=["status", "form"]), facets=facets)
        out = self.ok("match", "--interface", "m", "--board", "m/20-orders")
        self.assertEqual(row(out["ask"], "ST67")["unknown"], ["net"])
        self.assertTrue([w for w in out["warnings"] if "net" in str(w)], out["warnings"])

    def test_board_without_part_is_an_error(self):
        self.design(profile={"job": ["find"]})
        code, out, err = u.run("match", "--interface", "m", "--board", "m/20-orders", cwd=self.tmp.name)
        self.assertEqual((code, u.error_code(err), out), (2, "E_PROFILE", None))


class Conflicts(Base):
    def conflicts(self, product, *flags):
        code, out, err = u.run("conflicts", "--profile", u.PROFILES, "--product", product, *flags)
        self.assertEqual(code, 0, err)
        return {c["n"]: c for c in out["conflicts"]}

    def test_shortlist(self):
        got = {p: self.conflicts(p) for p in ("merchant", "ledger", "law")}
        for found in got.values():
            self.assertEqual(len(found), 22)
            self.assertTrue(all(c["default"] for c in found.values()))

        def matching(n):
            return {p for p, c in got.items() if any(e["state"] == "match" for e in c[n]["entries"])}
        self.assertIn("merchant", matching(1))
        self.assertNotIn("law", matching(1))
        self.assertEqual(matching(2), {"merchant", "law"})
        self.assertEqual(matching(8), {"law"})

    def test_all_keeps_every_entry(self):
        source = {c["n"]: c for c in u.load(os.path.join(u.DATA, "conflicts.json"))["conflicts"]}
        for n, c in self.conflicts("law", "--all").items():
            self.assertEqual(len(c["entries"]), len(source[n]["when"]))
            self.assertTrue(all(e["state"] in ("match", "ask", "no") for e in c["entries"]))
            self.assertEqual(set(c), {"n", "topic", "default", "entries"})

    def test_default_leaves_out_entries_that_do_not_match(self):
        for c in self.conflicts("law").values():
            self.assertNotIn("no", [e["state"] for e in c["entries"]])


class Show(Base):
    def show(self, *wanted):
        code, out, err = u.run("show", *wanted)
        self.assertEqual(code, 0, err)
        return {r["id"]: r for r in out["rules"]}

    def test_official_link(self):
        dt8 = self.show("DT8")["DT8"]
        link = [o for o in dt8["official"] if o["k"] == "gov:components/table"][0]
        self.assertTrue(link["url"])
        self.assertEqual(dt8["source_label"], "official")

    def test_platform_guide_is_marked(self):
        self.assertIn("apple", [o["read_if"] for o in self.show("PF3")["PF3"]["official"]])

    def test_safety_mark(self):
        self.assertEqual(self.show("CL4")["CL4"]["x"], "core+guard")

    def test_recipe_in_both_languages(self):
        code, out, err = u.run("show", "saved-views")
        self.assertEqual(code, 0, err)
        recipe = out["recipes"][0]
        self.assertEqual((recipe["key"], recipe["family"], recipe["family_en"]),
                         ("saved-views", "table", "Tables and their menus"))
        for name in ("en", "problem", "family_en"):
            self.assertTrue(recipe[name].isascii(), name)
        for name in ("ar", "problem_ar", "family_ar"):
            self.assertRegex(recipe[name], "[\u0621-\u064a]")
        self.assertEqual(len(recipe["states"]), len(recipe["states_ar"]))

    def test_unknown_id(self):
        code, out, err = u.run("show", "CL4", "NOPE1")
        self.assertEqual((code, out, u.error_code(err)), (2, None, "E_UNKNOWN_ID"))
        self.assertEqual(err["error"]["items"], ["NOPE1"])


class Errors(Base):
    def test_unknown_tag_lists_the_valid_ones(self):
        code, _, err = u.run("match", "--profile", u.PROFILES, "--product", "merchant",
                             "--set", "screen=mobile")
        self.assertEqual((code, u.error_code(err)), (2, "E_TAG"))
        self.assertIn("phone", str(err["error"]["hint"]))

    def test_no_library(self):
        code, _, err = u.run("match", "--library", "/nonexistent", "--profile", u.PROFILES,
                             "--product", "merchant")
        self.assertEqual((code, u.error_code(err)), (4, "E_LIBRARY"))


if __name__ == "__main__":
    unittest.main()
