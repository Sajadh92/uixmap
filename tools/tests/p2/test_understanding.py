"""understanding.py: evidence, reading reports, the understanding file, the approval status, no-code projects."""
import hashlib
import os
import unittest

from p2_helpers import ProjectCase, boardconfig, load, paste, questions, save, understanding

MD = ("understanding", "merchant.md")
PROFILE = ("understanding", "merchant.profile.json")


class Base(ProjectCase):
    def edit(self, parts, old, new):
        path = self.path(*parts)
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(old, text)
        save(path, text.replace(old, new, 1))

    def fails(self, command, text, *args):
        code, out, err = self.run_script(understanding, command, "--project", self.root, *args)
        self.assertEqual(code, 1, out + err)
        self.assertIn(text, out)

    def approve(self, words, interface="merchant", sha=None):
        path = self.path("approvals.json")
        data = load(path)
        digest = hashlib.sha256()
        for tail in (".md", ".profile.json"):
            with open(self.path("understanding", interface + tail), "rb") as fh:
                digest.update(fh.read())
        data["approvals"].append({"id": "understanding/" + interface, "kind": "understanding",
                                  "sha256": sha or digest.hexdigest(), "words": words, "date": "2026-01-01"})
        save(path, data)

    def state(self, interface="merchant"):
        return understanding.status(self.design)[interface]


class EvidenceForms(Base):
    def check(self, text):
        return understanding.Evidence(self.project()).problems(text)

    def test_good(self):
        save(self.path("understanding", "answers", "main-r1.json"), {"v": 1, "answers": {"B2": {"status": "text"}}})
        for text in ("api/auth/roles.cs:5", "api/auth/roles.cs:1-5", "user: نعم; لا", "answer:B2", "image:public/logo.svg",
                     "figma:12:7", "web:https://example.com/a", "config:../old/board.config.json#project.colour",
                     "api\\auth\\roles.cs:1", "user: a; b; api/auth/roles.cs:2"):
            self.assertEqual(self.check(text), [], text)

    def test_bad(self):
        save(self.path("understanding", "answers", "main-r1.json"), {"v": 1, "answers": {"F1": {"status": "unanswered"}}})
        for text in ("", None, "api/auth/roles.cs", "api/auth/roles.cs:6", "api/auth/roles.cs:0", "api/auth/roles.cs:3-2",
                     "api/none.cs:1", "../secret.txt:1", "/etc/hosts:1", "api:1", "user:", "answer:F1", "answer:Z1",
                     "image:none.png", "web:http://example.com", "config:x", "apps/merchant/.env:1",
                     "user: a; api/none.cs:2"):
            self.assertTrue(self.check(text), text)


class Reading(Base):
    PAGES = ("understanding", "reading", "pages-1.md")

    def test_good_reports(self):
        self.assertIn("ok: 2 reading reports", self.ok(understanding, "check-reading", "--project", self.root))

    def test_each_mistake(self):
        cases = (
            ("## UNKNOWN", "## OTHER", "section \"## UNKNOWN\" is missing"),
            (" | api/auth/roles.cs:3-4", "", "pages-1.md:16"),
            ("roles.cs:3-4", "roles.cs:30", "has 5 lines"),
            ("- api/auth/roles.cs | 1-5 of 5", "- api/auth/gone.cs | 1-5 of 5", "gone.cs does not exist"),
            ("- api/auth/roles.cs | 1-5 of 5", "- apps/merchant/.env | 1-5 of 5", "secret file"),
            (".env | secret", ".env", "needs a reason"),
            (" | looked: apps/merchant/src/router/index.ts:1", "", "looked:"),
            ("# uixmap-reading v1", "# report", "first line"),
            ("part: pages", "part: colours", "unknown part"),
        )
        for old, new, text in cases:
            with self.subTest(text):
                self.setUp()
                self.edit(self.PAGES, old, new)
                self.fails("check-reading", text)

    def test_coverage_verdict(self):
        self.edit(("understanding", "reading", "coverage.md"), "complete", "maybe")
        self.fails("check-reading", "verdict")

    def test_snapshot_and_changed(self):
        self.ok(understanding, "snapshot", "--project", self.root)
        self.assertIn("nothing changed", self.ok(understanding, "changed", "--project", self.root))
        save(os.path.join(self.root, "api", "auth", "roles.cs"), "enum Role {}\n")
        save(os.path.join(self.root, "apps", "merchant", "src", "new.ts"), "x\n")
        save(os.path.join(self.root, "node_modules", "a", "index.js"), "x\n")
        os.remove(os.path.join(self.root, "apps", "merchant", "package.json"))
        self.assertEqual(self.ok(understanding, "changed", "--project", self.root).splitlines(), [
            "changed api/auth/roles.cs", "new apps/merchant/src/new.ts", "deleted apps/merchant/package.json"])


class File(Base):
    def test_good(self):
        out = self.ok(understanding, "check", "--project", self.root, "--interface", "merchant")
        self.assertIn("T-net@merchant", out)

    def test_each_mistake(self):
        cases = (
            (MD, " `api/auth/roles.cs:3-4`", "", "must end with its evidence"),
            (MD, "`api/auth/roles.cs:3-4`", "`api/auth/roles.cs:3-40`", "has 5 lines"),
            (MD, "- الاتصال: T-net@merchant", "", "every unknown needs one"),
            (MD, "T-net@merchant", "نسأله", "name the question id"),
            (MD, "<!-- s:mistake -->", "", "s:mistake --> must be there"),
            (MD, "interface=merchant", "interface=shop", "first line"),
            (MD, "- order-details:", "- order-detail:", "\"order-detail\" is in merchant.md but not in the profile"),
            (MD, "- المالك", "المالك", "bullets only"),
            (PROFILE, "\"table\"", "\"tables\"", "\"tables\" is not a tag"),
            (PROFILE, "\"net\": \"unknown\"", "\"lang\": \"unknown\"", "exactly pull, habit, people, net"),
            (PROFILE, "\"v\": 1,", "\"v\": 1, \"approved\": true,", "approvals.json"),
            (PROFILE, "\"evidence\": \"api/auth/roles.cs:3\"", "\"evidence\": \"\"", "facets.people: no evidence"),
        )
        for parts, old, new, text in cases:
            with self.subTest(text):
                self.setUp()
                self.edit(parts, old, new)
                self.fails("check", text, "--interface", "merchant")

    def test_project_tag(self):
        save(self.path("tags.json"), {"tags": [{"facet": "shape", "key": "x-ledger", "means": "Lines"}]})
        self.edit(PROFILE, "\"amount\"", "\"x-ledger\"")
        self.ok(understanding, "check", "--project", self.root, "--interface", "merchant")

    def test_a_missing_file(self):
        self.fails("check", "shop.md is missing", "--interface", "shop")


class Approval(Base):
    def test_no_entry(self):
        self.assertEqual(self.state(), "unapproved")

    def test_a_sentence_that_names_the_interface(self):
        for words in ("موافق على Merchant", "اوافق على لوحة التاجر", "I approve merchant."):
            with self.subTest(words):
                self.setUp()
                self.approve(words)
                self.assertEqual(self.state(), "approved")

    def test_a_name_in_another_language(self):
        data = load(self.path("interfaces.json"))
        data["interfaces"][0]["names"] = {"ckb": "پانێڵی بازرگان"}
        save(self.path("interfaces.json"), data)
        self.approve("پانێڵی بازرگان باشە")
        self.assertEqual(self.state(), "approved")

    def test_a_sentence_that_does_not(self):
        for words in ("continue", "كمل ولا تسألني", "موافق", "merchants are fine", ""):
            with self.subTest(words):
                self.setUp()
                self.approve(words)
                self.assertEqual(self.state(), "unapproved")

    def test_any_changed_byte(self):
        for parts in (MD, PROFILE):
            with self.subTest(parts):
                self.setUp()
                self.approve("merchant ok")
                with open(self.path(*parts), "ab") as fh:
                    fh.write(b"\n")
                self.assertEqual(self.state(), "changed")

    def test_the_newest_entry_wins(self):
        self.approve("merchant ok")
        self.approve("continue")
        self.assertEqual(self.state(), "unapproved")
        self.approve("merchant ok", sha="0" * 64)
        self.assertEqual(self.state(), "changed")
        self.approve("merchant ok")
        self.assertEqual(self.state(), "approved")

    def test_facet_is_closed_after_the_approval(self):
        args = ("facet", "--project", self.root, "--interface", "merchant", "--facet", "net", "--evidence", "user: ينقطع هواي")
        self.ok(understanding, *args, "--tags", "weak")
        self.approve("merchant ok")
        code, _, err = self.run_script(understanding, *args, "--tags", "none")
        self.assertEqual(code, 1)
        self.assertIn("--reopen", err)
        self.assertEqual(self.state(), "approved")
        self.assertIn("void", self.ok(understanding, *args, "--tags", "none", "--reopen"))
        self.assertEqual(self.state(), "changed")
        self.assertEqual(load(self.path(*PROFILE))["facets"]["net"]["tags"], [])

    def test_facet_needs_a_real_tag_and_evidence(self):
        for tags, evidence in (("slow", "user: x"), ("weak", "answer:T-net@merchant"), ("", "user: x")):
            code, _, _ = self.run_script(understanding, "facet", "--project", self.root, "--interface", "merchant",
                                         "--facet", "net", "--tags", tags, "--evidence", evidence)
            self.assertEqual(code, 2)

    def left_open(self, qid="T-net@merchant", options=("auto",), rev=1, name=None):
        save(self.path("understanding", "answers", "%s-r%d.json" % (name or "understanding", rev)), {
            "v": 1, "set": name or "understanding", "rev": rev,
            "answers": {qid: {"status": "auto" if options == ("auto",) else "chosen", "options": list(options), "text": ""}}})

    def facet(self, evidence):
        code, _, err = self.run_script(understanding, "facet", "--project", self.root, "--interface", "merchant",
                                       "--facet", "net", "--tags", "weak", "--evidence", evidence)
        return code, err

    def test_auto_is_not_the_users_choice(self):
        self.left_open()
        before = load(self.path(*PROFILE))
        code, err = self.facet("answer:T-net@merchant")
        self.assertEqual(code, 2)
        self.assertIn("claude:", err)
        self.assertEqual(self.facet("answer:T-net@merchant; answer:T-net@merchant")[0], 2)
        self.assertEqual(self.facet("answer:T-net@merchant; nowhere.ts:1")[0], 2, "the second evidence must be real too")
        self.assertEqual(self.facet("answer:T-net@merchant; claude:")[0], 2, "a choice needs its reason")
        self.assertEqual(load(self.path(*PROFILE)), before)
        real = before["facets"]["pull"]["evidence"].split("; ")[0]
        for evidence in ("answer:T-net@merchant; " + real, "answer:T-net@merchant; claude: a phone in the street; no wire"):
            self.assertEqual(self.facet(evidence), (0, ""), evidence)
            self.assertEqual(load(self.path(*PROFILE))["facets"]["net"]["evidence"], evidence)

    def test_the_users_own_choice_needs_nothing_more(self):
        self.left_open(rev=9)
        self.left_open(rev=10, options=("weak",))
        self.assertEqual(self.facet("answer:T-net@merchant")[0], 0, "the newer board of the same set counts")
        self.left_open(rev=11)
        self.assertEqual(self.facet("answer:T-net@merchant")[0], 2)

    def test_claude_is_evidence_only_beside_an_open_answer(self):
        self.left_open(options=("weak",))
        for evidence in ("claude: I think so", "answer:T-net@merchant; claude: I think so", "user: yes; claude: I think so"):
            self.assertEqual(self.facet(evidence)[0], 2, evidence)

    def test_claude_stands_only_beside_the_question_of_the_same_facet_and_interface(self):
        others = ("T-pull@merchant", "T-net@store", "T-net", "B2")
        for number, qid in enumerate(others):
            self.left_open(qid, name="set%d" % number)
        self.left_open(options=("weak",))
        for qid in others:
            for evidence in ("answer:%s; claude: I think so", "answer:T-net@merchant; answer:%s; claude: I think so"):
                code, err = self.facet(evidence % qid)
                self.assertEqual(code, 2, evidence % qid)
                self.assertIn("answer:T-net@merchant", err)
        self.left_open(rev=2)
        self.assertEqual(self.facet("answer:B2; answer:T-net@merchant; claude: I think so")[0], 0)

    def test_claude_in_the_file_the_seed_and_the_screens(self):
        self.left_open()
        self.left_open("T-net@store", name="store")
        evidence = understanding.Evidence(understanding.Project(self.root, self.design))
        chosen = "answer:T-net@%s; claude: I think so"
        text = "<!-- uixmap:understanding v1 interface=merchant -->\n<!-- s:device -->\n- A phone. `answer:T-net@%s`; `claude: I think so`\n"
        said = lambda interface: [m for _, m in understanding.check_file(text % interface, "merchant", evidence)[0] if "claude:" in m]
        self.assertEqual((len(said("merchant")), len(said("store"))), (0, 1))
        profile = load(self.path(*PROFILE))
        profile["facets"]["net"] = {"tags": ["weak"], "evidence": chosen % "merchant"}
        wrong = lambda: [m for m in understanding.check_profile(profile, "merchant", understanding.load_tags(self.design), evidence)[0]
                         if "claude:" in m]
        self.assertEqual(wrong(), [])
        profile["facets"]["habit"] = {"tags": ["daily"], "evidence": chosen % "merchant"}
        profile["seed"] = {"volume": {"tags": ["many"], "evidence": chosen % "merchant"}}
        profile["screens"][0]["evidence"] = chosen % "merchant"
        self.assertEqual(sorted(m.split(":")[0].split(".")[0] for m in wrong()), ["facets", "screens", "seed"])

    def test_an_approved_choice_from_before_still_passes(self):
        self.left_open("T-pull@merchant")
        profile = load(self.path(*PROFILE))
        profile["facets"]["net"] = {"tags": ["weak"], "evidence": "answer:T-pull@merchant; claude: I think so"}
        save(self.path(*PROFILE), profile)
        check = ("check", "--project", self.root, "--interface", "merchant")
        code, out, _ = self.run_script(understanding, *check)
        self.assertEqual(code, 1)
        self.assertIn("\nmerchant.profile.json: facets.net", "\n" + out)
        self.approve("merchant ok")
        code, out, _ = self.run_script(understanding, *check)
        self.assertIn("note: merchant.profile.json: facets.net", out)
        self.assertNotIn("\nmerchant.profile.json: facets.net", "\n" + out)
        self.assertEqual(self.state(), "approved")

    def test_check_finds_a_choice_that_reads_as_the_users(self):
        def write(evidence):
            profile = load(self.path(*PROFILE))
            profile["facets"]["net"] = {"tags": ["weak"], "evidence": evidence}
            save(self.path(*PROFILE), profile)
            return self.run_script(understanding, "check", "--project", self.root, "--interface", "merchant")
        self.left_open()
        code, out, _ = write("answer:T-net@merchant")
        self.assertEqual(code, 1)
        self.assertIn("facets.net", out)
        code, out, _ = write("answer:T-net@merchant; claude: a phone in the street")
        self.assertNotIn("facets.net", out)
        self.assertIn("not confirmed", out)

    def test_an_approved_file_from_before_still_passes(self):
        self.ok(understanding, "facet", "--project", self.root, "--interface", "merchant", "--facet", "net", "--tags", "weak",
                "--evidence", "user: x")
        self.left_open()
        profile = load(self.path(*PROFILE))
        profile["facets"]["net"]["evidence"] = "answer:T-net@merchant"
        save(self.path(*PROFILE), profile)
        self.assertEqual(self.state(), "unapproved")
        before = self.run_script(understanding, "check", "--project", self.root, "--interface", "merchant")
        self.assertEqual(before[0], 1)
        self.approve("merchant ok")
        code, out, _ = self.run_script(understanding, "check", "--project", self.root, "--interface", "merchant")
        self.assertIn("note: merchant.profile.json: facets.net", out)
        self.assertNotIn("\nmerchant.profile.json: facets.net", "\n" + out)
        self.assertEqual(self.state(), "approved")

    def test_no_command_writes_approvals(self):
        self.approve("merchant ok")
        with open(self.path("approvals.json"), "rb") as fh:
            before = fh.read()
        data = self.main_board()
        self.apply(data)
        config = self.path("board.config.json")
        other = os.path.join(self.root, "other.json")
        save(other, load(config))
        for module, args in ((understanding, ("check-reading",)), (understanding, ("snapshot",)), (understanding, ("changed",)),
                             (understanding, ("check",)), (understanding, ("status", "--json")),
                             (understanding, ("facet", "--interface", "merchant", "--facet", "net", "--tags", "weak",
                                              "--evidence", "user: x", "--reopen")),
                             (boardconfig, ("set", "--key", "abofles", "--value", "skip", "--said", "لا")),
                             (boardconfig, ("effect", "--all", "--preview")), (boardconfig, ("import", "--from", other)),
                             (boardconfig, ("show",)), (questions, ("new", "--set", "settings", "--lang", "ar"))):
            self.run_script(module, args[0], "--project", self.root, *args[1:])
            with open(self.path("approvals.json"), "rb") as fh:
                self.assertEqual(fh.read(), before, args)


class NoCode(Base):
    """A project with nothing but the user's words gets to an approved understanding file."""

    def setUp(self):
        super().setUp()
        for parts in (MD, PROFILE, ("interfaces.json",)):
            os.remove(self.path(*parts))
        proposals = os.path.join(self.root, "words.json")
        save(proposals, {"interfaces": [{"id": "clinic", "name": "لوحة العيادة"}, {"id": "patient", "name": "تطبيق المراجع"}]})
        self.data = self.new("understanding", "--proposals", proposals)

    def draft(self, given):
        self.parse(self.data, paste(self.data, given))
        save(self.path("understanding", "questions-understanding-1.json"), self.data)
        return self.run_script(understanding, "draft", "--project", self.root, "--answers",
                               self.path("understanding", "answers", "understanding-r1.json"))

    GIVEN = {"U1": "~ نظام حجز لعيادة أسنان", "U2": "=clinic", "U3@clinic": "=duty (هذا شغلهم)", "U4@clinic": "~ حسب اليوم",
             "U5@clinic": "~ يحجز موعد، يغير موعد، يشوف اليوم", "U7@clinic": "=none", "U8@clinic": "=undoable,costly",
             "U12@clinic": "~ شاشة اليوم", "U13": "=ar"}

    def test_draft(self):
        code, out, err = self.draft(self.GIVEN)
        self.assertEqual(code, 0, out + err)
        self.assertEqual([(r["id"], r["name"]) for r in load(self.path("interfaces.json"))["interfaces"]], [("clinic", "لوحة العيادة")])
        profile = load(self.path("understanding", "clinic.profile.json"))
        self.assertEqual(profile["facets"], {"pull": {"tags": ["duty"], "evidence": "answer:U3@clinic"}, "habit": "unknown",
                                             "people": "unknown", "net": {"tags": [], "evidence": "answer:U7@clinic"}})
        self.assertEqual(profile["seed"]["stakes"]["tags"], ["undoable", "costly"])
        with open(self.path("understanding", "clinic.md"), encoding="utf-8") as fh:
            text = fh.read()
        for quote in ("نظام حجز لعيادة أسنان", "يحجز موعد، يغير موعد، يشوف اليوم", "حسب اليوم"):
            self.assertIn(quote, text)

        # The analyst finishes the file; then it passes, and the user's sentence approves it.
        self.fails("check", "s:boards is empty", "--interface", "clinic")
        text = text.replace("(unknown)\n\n<!-- s:boards -->",
                            "(unknown)\n- today: مواعيد اليوم `answer:U12@clinic`\n\n<!-- s:boards -->\n- تأكيد الإلغاء `answer:U8@clinic`")
        save(self.path("understanding", "clinic.md"), text)
        profile["screens"] = [{"id": "today", "part": ["list"], "job": ["track"], "stakes": ["undoable"], "shape": ["periods"],
                               "volume": "unknown", "evidence": "answer:U12@clinic"}]
        save(self.path("understanding", "clinic.profile.json"), profile)
        self.ok(understanding, "check", "--project", self.root, "--interface", "clinic")
        self.approve("موافق على لوحة العيادة", "clinic")
        self.assertEqual(self.state("clinic"), "approved")

        code, out, _ = self.draft(self.GIVEN)
        self.assertIn("kept understanding/clinic", out)
        self.assertEqual(self.state("clinic"), "approved", "a second draft replaces nothing")

    def test_interfaces_in_the_users_words(self):
        code, _, err = self.draft({"U2": "~ لوحة للطبيب وتطبيق للمراجع"})
        self.assertIn("--set understanding --lang ar --only U2,V", err, "a draft from this board would leave empty profiles")
        self.assertNotIn("run draft again", err)
        self.assertEqual(code, 1)
        self.assertIn("interfaces.json", err)

    def test_no_interface_answer(self):
        code, _, err = self.draft({"U2": "?"})
        self.assertEqual(code, 1)
        self.assertIn("U2", err)


if __name__ == "__main__":
    unittest.main()
