"""Later fixes of rules.py: fingerprint per board, the write lock, full coverage, facets in the config."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

import _util as u

BASE, A, B = "shared/02-design-system", "m/20-orders", "m/21-returns"
TABLE = {"part": ["paging"], "job": ["find"], "stakes": ["costly"], "shape": ["records"], "volume": ["many"]}


class Fixes(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = u.make_design(temp.name, "m", [dict(TABLE, id="orders")], [
            {"id": BASE, "kind": "system", "profile": {"part": ["colour"]}},
            {"id": A, "needs": [BASE], "profile": TABLE}, {"id": B, "needs": [BASE], "profile": TABLE}])

    def path(self, *parts):
        return os.path.join(self.cwd, "design", *parts)

    def ok(self, *args, **kw):
        code, out, err = u.run(*args, cwd=self.cwd, **kw)
        self.assertEqual(code, 0, err)
        return out

    def apply(self, board, rule="DT9", *more):
        return self.ok("decide", "--board", board, "--rule", rule, "--status", "applied", *more)

    # fingerprint per board

    def stale(self):
        return [(s["id"], s["old_h"], s["boards"]) for s in self.ok("check")["stale"]]

    def test_a_new_decision_keeps_the_other_board_stale(self):
        self.apply(A)
        self.apply(B)
        lock = u.load(self.path("rules", "lock.json"))
        for board in (A, B):
            lock["rules"]["DT9"]["boards"][board]["h"] = "0" * 12
        u.save(self.path("rules", "lock.json"), lock)
        self.assertEqual(self.stale(), [("DT9", "0" * 12, [A, B])])
        self.apply(A)
        self.assertEqual(self.stale(), [("DT9", "0" * 12, [B])])
        self.apply(B)
        self.assertEqual(self.stale(), [])

    def test_a_lock_with_the_fingerprint_on_the_rule_only(self):
        self.apply(A)
        self.apply(B)
        lock = u.load(self.path("rules", "lock.json"))
        lock["rules"]["DT9"]["h"] = "1" * 12
        for state in lock["rules"]["DT9"]["boards"].values():
            del state["h"], state["library"]
        u.save(self.path("rules", "lock.json"), lock)
        self.assertEqual(self.stale(), [("DT9", "1" * 12, [A, B])])
        self.apply(A)
        self.assertEqual(self.stale(), [("DT9", "1" * 12, [B])])

    # the lock

    def test_parallel_writers_lose_nothing(self):
        count, jobs = 12, []
        for n in range(count):
            jobs.append(["note", "add", "--words", "note %d" % n, "--date", "2026-12-24"])
        rules = [r["id"] for r in u.load(os.path.join(u.DATA, "rules", "index.json"))["rules"][:count]]
        jobs += [["decide", "--board", A, "--rule", r, "--status", "applied"] for r in rules]
        running = [subprocess.Popen([sys.executable, u.RULES] + job, cwd=self.cwd, stdout=subprocess.PIPE,
                                    stderr=subprocess.PIPE) for job in jobs]
        for one in running:
            _, err = one.communicate(timeout=120)
            self.assertEqual(one.returncode, 0, err)
        notes = u.load(self.path("rules", "notes.json"))["notes"]
        self.assertEqual(sorted(n["words"] for n in notes), sorted("note %d" % n for n in range(count)))
        self.assertEqual(len({n["id"] for n in notes}), count)
        self.assertEqual(set(u.load(self.path("rules", "lock.json"))["rules"]), set(rules))
        self.assertEqual([n for n in os.listdir(self.path("rules")) if n.startswith(".") or ".tmp" in n], [])

    def hold(self, age):
        os.makedirs(self.path("rules"), exist_ok=True)
        with open(self.path("rules", ".rules.lock"), "w", encoding="ascii") as fh:
            fh.write("4242 %.3f abcd\n" % (time.time() - age))

    def test_an_old_lock_is_taken_over(self):
        self.hold(121)
        self.apply(A)
        self.assertFalse(os.path.exists(self.path("rules", ".rules.lock")))

    def test_a_held_lock_is_a_clear_error(self):
        self.hold(0)
        code = ("import sys; sys.path.insert(0, %r); import rules; rules.LOCK_WAIT = 0.2; sys.exit(rules.main(%r))"
                % (os.path.dirname(u.RULES), ["decide", "--board", A, "--rule", "DT9", "--status", "applied"]))
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=self.cwd, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=60)
        error = json.loads(done.stderr.decode("utf-8"))["error"]
        self.assertEqual((done.returncode, error["code"]), (2, "E_LOCKED"))
        self.assertIn("4242", error["message"])
        self.assertFalse(os.path.exists(self.path("rules", "lock.json")))
        self.assertTrue(os.path.exists(self.path("rules", ".rules.lock")))
        self.ok("match", "--board", A)      # reading never waits

    # links: nothing is written outside the design folder

    def link(self, target, *parts):
        """A link inside the design folder, made in place of what is there."""
        path = self.path(*parts)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            os.symlink(target, path)
        except (OSError, NotImplementedError):
            self.skipTest("this system cannot make symbolic links")

    def test_a_note_about_the_plugin_has_its_own_file(self):
        self.ok("note", "add", "--words", "the list is too long")
        first = self.ok("note", "add", "--about", "uixmap", "--words", "the bar takes too much room")
        second = self.ok("note", "add", "--about", "uixmap", "--words", "open it in Chrome", "--board", A)
        self.assertEqual((first["id"], second["id"]), ("U-1", "U-2"))
        self.assertIn("U-2 in uixmap-notes.json, 2 in all", second["tell"])
        self.assertEqual([n["words"] for n in self.ok("note", "list")["notes"]], ["the list is too long"])
        self.assertEqual(len(self.ok("note", "list", "--about", "uixmap")["notes"]), 2)
        self.assertTrue(os.path.isfile(self.path("uixmap-notes.json")))
        self.assertNotIn("tell", u.load(self.path("uixmap-notes.json"))["notes"][0])

    def refused(self, *args, **kw):
        code, out, err = u.run(*args, cwd=self.cwd, **kw)
        self.assertEqual((code, out, u.error_code(err)), (2, None, "E_UNSAFE_PATH"))
        return err["error"]

    def outside(self, content=None):
        """A folder (or a file with `content`) next to the design folder."""
        path = os.path.join(self.cwd, "outside")
        if content is None:
            os.mkdir(path)
        else:
            u.save(path, content)
        return path

    def test_a_linked_file_is_not_written_through(self):
        target = self.outside({"v": 1, "notes": []})
        self.link(target, "rules", "notes.json")
        error = self.refused("note", "add", "--words", "x", "--date", "2026-12-24")
        self.assertTrue(error["items"][0].endswith("notes.json"))
        self.assertEqual(u.load(target), {"v": 1, "notes": []})
        self.assertEqual(os.listdir(self.path("rules")), ["notes.json"])     # no lock and no temporary file stays

    def test_a_link_to_a_file_inside_the_design_folder_is_refused_too(self):
        u.save(self.path("rules", "real.json"), {"v": 1, "notes": []})
        self.link("real.json", "rules", "notes.json")
        self.refused("note", "add", "--words", "x", "--date", "2026-12-24")

    def test_a_dangling_link_is_refused(self):
        self.link(os.path.join(self.cwd, "new.json"), "rules", "lock.json")
        self.refused("decide", "--board", A, "--rule", "DT9", "--status", "applied")
        self.assertFalse(os.path.exists(os.path.join(self.cwd, "new.json")))

    def test_a_linked_rules_folder_is_refused_before_the_lock(self):
        target = self.outside()
        self.link(target, "rules")
        self.refused("decide", "--board", A, "--rule", "DT9", "--status", "applied")
        self.assertEqual(os.listdir(target), [])

    def test_a_linked_lock_is_refused(self):
        target = os.path.join(self.cwd, "victim")
        self.link(target, "rules", ".rules.lock")
        self.refused("note", "add", "--words", "x", "--date", "2026-12-24")
        self.assertFalse(os.path.exists(target))
        self.assertTrue(os.path.islink(self.path("rules", ".rules.lock")))

    def test_a_linked_design_folder_is_refused(self):
        target = os.path.join(self.cwd, "moved")
        os.rename(self.path(), target)
        self.link(target)
        self.refused("note", "add", "--words", "x", "--date", "2026-12-24")
        self.assertFalse(os.path.exists(os.path.join(target, "rules")))
        self.ok("match", "--board", A)      # reading still works

    def test_a_link_above_the_project_is_fine(self):
        short = self.cwd + "-short"
        try:
            os.symlink(self.cwd, short)
        except (OSError, NotImplementedError):
            self.skipTest("this system cannot make symbolic links")
        self.addCleanup(os.remove, short)
        self.ok("note", "add", "--words", "x", "--date", "2026-12-24", "--design", os.path.join(short, "design"))
        self.assertEqual(len(u.load(self.path("rules", "notes.json"))["notes"]), 1)

    def test_retiring_a_rule_writes_both_files_or_none(self):
        rule = self.ok("rule", "add", "--file", "-", "--topic", "ORD", stdin={
            "text": "Own paging.", "why": "The user asked.", "source": {"type": "file", "ref": "a.vue:1"},
            "scope": "board", "where": A, "about": {"part": ["paging"]}})
        folder, name = next((d, n) for d, _, names in os.walk(self.path("rules")) for n in names)
        moved = os.path.join(self.cwd, "topic.json")
        os.rename(os.path.join(folder, name), moved)
        self.link(moved, os.path.relpath(folder, self.path()), name)
        self.refused("rule", "set-status", "--id", rule["id"], "--status", "retired", "--reason", "old")
        self.assertFalse(os.path.exists(self.path("rules", "retired.json")))
        self.assertEqual(u.load(moved)["rules"][0]["status"], "proposed")

    def test_a_path_outside_the_design_folder_is_refused(self):
        code = ("import sys; sys.path.insert(0, %r); import rules\n"
                "for name in ('../x.json', 'rules/../../x.json', '.'):\n"
                "    try: rules.write_json(rules.os.path.join('design', name), {}, 'design')\n"
                "    except rules.Fail as err: print(err.code)" % os.path.dirname(u.RULES))
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=self.cwd, stdout=subprocess.PIPE, timeout=60)
        self.assertEqual(done.stdout.decode().split(), ["E_UNSAFE_PATH"] * 3)
        self.assertFalse(os.path.exists(os.path.join(self.cwd, "x.json")))

    # coverage

    def test_a_finished_board_reaches_100(self):
        self.apply(BASE, "CL4", "--as", "token")
        self.ok("rule", "add", "--file", "-", "--topic", "ORD", stdin={
            "text": "Own paging.", "why": "The user asked.", "source": {"type": "file", "ref": "a.vue:1"},
            "scope": "board", "where": A, "about": {"part": ["paging"]}, "overrides": ["DT9"]})
        out = self.ok("match", "--board", A)
        self.assertEqual((len(out["inherited"]), len(out["overridden"])), (1, 1))
        rows = [{"rule": r["id"], "status": "applied"} for r in out["in"] + out["ask"]]
        self.ok("decide", "--board", A, "--from", "-", stdin=rows[1:])
        nearly = self.ok("spec", "--board", A)["coverage"]
        self.assertEqual((nearly["undecided"], nearly["percent"] < 100), (1, True))
        self.ok("decide", "--board", A, "--from", "-", stdin=rows[:1])
        done = self.ok("spec", "--board", A)["coverage"]
        self.assertEqual((done["undecided"], done["percent"], done["inherited"], done["overridden"]), (0, 100, 1, 1))

    # facets in board.config.json

    def config(self, **keys):
        base = {"v": 1, "demo": False, "project": {"id": "test", "name": "Test", "barLang": "en"}, "answers": {}}
        u.save(self.path("board.config.json"), dict(base, **keys))
        out = self.ok("match", "--interface", "m", "--board", A)
        return {f: out["profile"][f] for f in u.CONFIG_FACETS}

    def test_both_shapes_of_a_config_facet(self):
        wanted = {"input": ["touch"], "screen": ["phone", "desktop"], "host": [], "lang": "unknown"}
        with_value = {f: {"value": v, "from": ["x"]} for f, v in wanted.items()}
        self.assertEqual(self.config(interfaces={"m": with_value}), wanted)
        self.assertEqual(self.config(interfaces={"m": wanted}), wanted)
        self.assertEqual(self.config(answers={"interfaces": {"m": with_value}}), wanted)

    def test_the_interface_comes_first_and_answers_last(self):
        got = self.config(project={"id": "test", "name": "Test", "lang": {"value": ["rtl"], "from": ["languages"]}},
                          interfaces={"m": {"input": {"value": ["touch"]}}},
                          answers={"interfaces": {"m": {"input": {"value": ["keys"]}, "host": {"value": ["web"]}}},
                                   "project": {"lang": {"value": ["bidi"]}}})
        self.assertEqual(got, {"input": ["touch"], "screen": "unknown", "host": ["web"], "lang": ["rtl"]})

    def test_v_and_seed_are_not_facets(self):
        profile = dict(TABLE, v=1, seed={"stakes": {"tags": ["final"], "evidence": "x"}})
        u.save(self.path("boards", *(A.split("/") + ["board.json"])), {"v": 1, "id": A, "profile": profile})
        self.assertEqual(self.ok("match", "--board", A)["profile"]["stakes"], ["costly"])
        u.save(os.path.join(self.cwd, "flat.json"), profile)
        self.assertEqual(self.ok("match", "--profile", "flat.json")["profile"]["part"], ["paging"])


if __name__ == "__main__":
    unittest.main()
