"""backend.py: the api map, the matrix, the gaps, the checks and the reports."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from p5_helpers import AXIS, BOARD, GAPS, BackendCase, backend, engine, uixlib

import check
import tokens


class Compile(BackendCase):
    def test_openapi_file_to_matrix_and_gaps(self):
        self.assertIn("all %d lines were read" % self.total, self.run_script("cover", "--file", "openapi.json"))
        self.run_script("compile")
        api = self.json("backend/api-map.json")
        self.assertEqual((api["source"], len(api["endpoints"])), ("openapi", 3))
        self.assertEqual(api["endpoints"][0]["out"], [{"name": "rows", "type": "Map<string, Order>"}, {"name": "total", "type": "int"}])
        matrix = self.json("backend/matrix.json")
        rows = matrix["rows"] + matrix["screens"]
        self.assertTrue(all(row["status"] in uixlib.BACKEND_WORDS for row in rows))
        self.assertEqual([(row["element"], row["gap"]) for row in rows],
                         [("rows", None), ("accept button", 1), ("order header", None), ("print", 2)],
                         "the board's own rows replace the lines of its screen")
        self.assertEqual({k: v for k, v in matrix["counts"].items() if v}, {"yes": 1, "partial": 1, "missing": 1, "later": 1})
        gaps = self.json("backend/gaps.json")["gaps"]
        self.assertEqual([(g["n"], g["boards"]) for g in gaps], [(1, [BOARD]), (2, [])])
        text = self.read("backend/GAPS.md")
        self.assertIn("| 1 | Accept an order with one press | `POST /orders/{id}/accept` · reason: string, notify: bool | High "
                      "| app/10-sample: accept button | - |", text)
        self.assertIn("| 2 | A receipt to print |", text)
        self.assertIn("0 errors, 0 warnings", self.run_script("check"))

    def test_the_engine_check_accepts_the_matrix(self):
        self.run_script("compile")
        tokens.build(self.project)
        self.assertEqual([f for f in check.run(self.project) if f.check == "C15"], [])

    def test_cover_names_the_missing_lines(self):
        self.edit("understanding/reading/backend-2.md", "21-", "31-")
        self.assertIn("not read: 21-30 of %d" % self.total, self.run_script("cover", "--file", "openapi.json", code=1))
        os.remove(self.project.path("understanding/reading/backend-2.md"))
        self.assertIn("21-%d" % self.total, self.run_script("cover", "--file", "openapi.json", code=1))
        self.run_script("cover", "--file", "none.json", code=2)

    def test_numbers_stay_with_their_gap(self):
        self.run_script("compile")
        head, first, second = GAPS.splitlines()
        third = first.replace("accept-order", "refund").replace("/accept", "/refund")
        self.put("backend/gaps.lines.md", "\n".join([head, third, second]) + "\n")
        self.run_script("compile")
        gaps = {g["key"]: (g["n"], g["status"]) for g in self.json("backend/gaps.json")["gaps"]}
        self.assertEqual(gaps, {"accept-order": (1, "dropped"), "print-order": (2, "open"), "refund": (3, "open")})
        self.put("backend/gaps.lines.md", "\n".join([head, first]) + "\n")
        self.run_script("compile")
        data = self.json("backend/gaps.json")
        self.assertEqual({g["key"]: g["n"] for g in data["gaps"]}, {"accept-order": 1, "print-order": 2, "refund": 3})
        self.assertEqual((data["next"], data["gaps"][0]["status"]), (4, "open"))

    def test_a_broken_line_writes_nothing(self):
        for old, new, text in (("GET /orders |", "orders |", "is not an endpoint"), (" | list: search, sort, page", "", "7 fields"),
                               ("list: search", "list: filter", "takes only"), ("# uixmap-api v1", "# api", "first line"),
                               ("q:string", "q", "is not <field>:<type>")):
            with self.subTest(text):
                self.setUp()
                self.edit("backend/api-map.lines.md", old, new)
                out = self.run_script("compile", code=1)
                self.assertIn(text, out)
                self.assertFalse(os.path.exists(self.project.path("backend/gaps.json")))

    def test_an_unanswered_question_is_named(self):
        engine.edit_json(self.project.path("board.config.json"), lambda c: c["answers"]["project"].pop("ideal"))
        self.assertIn("D2", self.run_script("compile", code=2))

    def test_closing_a_gap(self):
        self.run_script("compile")
        for evidence in ("user: done", "openapi.json:9999"):
            self.run_script("gap", "close", "--n", "1", "--evidence", evidence, code=2)
        self.assertIn(BOARD, self.run_script("gap", "close", "--n", "1", "--evidence", "openapi.json:20"))
        self.run_script("compile")
        gap = self.json("backend/gaps.json")["gaps"][0]
        self.assertEqual((gap["status"], gap["closed"]["evidence"]), ("closed", "openapi.json:20"))
        self.assertIn("## Closed", self.read("backend/GAPS.md"))
        self.run_script("gap", "close", "--n", "1", "--evidence", "openapi.json:20", code=2)

    def test_arabic_hand_over(self):
        engine.edit_json(self.project.path("board.config.json"), lambda c: c["project"].update(barLang="ar"))
        self.run_script("compile")
        self.assertIn("النواقص في النظام الخلفي", self.read("backend/GAPS.md"))


class Check(BackendCase):
    def setUp(self):
        super().setUp()
        self.run_script("compile")

    def fails(self, code, text="", level="error"):
        self.run_script("compile")
        found = [f for f in backend.check(self.project) if f.check == code and f.level == level]
        self.assertTrue(found and all(text in f.message for f in found), backend.check(self.project))

    def test_made_up_word(self):
        self.elements(lambda b: b["elements"][0].update(backend="maybe"))
        self.fails("K02", "maybe")
        self.run_script("check", code=1)

    def test_endpoint_that_is_not_there(self):
        self.elements(lambda b: b["elements"][0].update(endpoint="GET /customers"))
        self.fails("K03", "GET /customers")

    def test_missing_without_a_gap(self):
        self.elements(lambda b: b["elements"][1].update(field="-"))
        self.fails("K04", "accept button")
        self.elements(lambda b: b["elements"][1].update(field="gap:other"))
        self.fails("K04", "accept button")

    def test_a_proposed_endpoint_names_its_gap(self):
        self.elements(lambda b: b["elements"][1].update(field="-", endpoint="POST /orders/:id/accept"))
        self.run_script("compile")
        self.run_script("check")

    def test_gap_on_no_screen(self):
        self.edit("backend/gaps.lines.md", "app/details", "app/nowhere")
        self.fails("K05", "app/nowhere")

    def test_evidence(self):
        self.edit("backend/api-map.lines.md", "openapi.json:20", "openapi.json:2000")
        self.fails("K06")

    def test_only_what_exists(self):
        engine.edit_json(self.project.path("board.config.json"),
                         lambda c: c["answers"]["project"]["ideal"].update(value="existing-only"))
        self.run_script("compile")
        self.run_script("check")
        self.status("proposed")
        self.fails("K07", "accept button")

    def test_the_api_axis(self):
        self.elements(lambda b: b.update(axes=[]))
        self.fails("K08", "needs the axis")
        self.elements(lambda b: b.update(axes=[AXIS], elements=b["elements"][:1]))
        self.fails("K08", "Remove the axis")

    def test_an_element_without_its_mark(self):
        self.edit("pages/app/sample-list/page.html", "data-el", "data-x")
        self.fails("K08", "data-el", "warning")
        self.run_script("check")

    def test_an_approved_board_that_moved_on(self):
        self.elements(lambda b: b["elements"][0].update(element="all rows"))
        self.assertIn("0 errors, 1 warnings", self.run_script("check"))
        self.status("approved")
        self.assertIn("K09", self.run_script("check", "--board", BOARD, code=1))
        self.run_script("collect")
        self.run_script("check")

    def test_lines_that_changed_after_the_compile(self):
        self.edit("backend/gaps.lines.md", "one press", "one click")
        self.assertIn("Run backend.py compile", self.run_script("check", code=1))

    def test_unknown_board(self):
        self.run_script("check", "--board", "app/99-x", code=2)


class NoBackend(BackendCase):
    def setUp(self):
        super().setUp()
        engine.edit_json(self.project.path("board.config.json"),
                         lambda c: c["answers"]["project"]["backend_access"].update(value="none"))
        for name in ("api-map.lines.md", "screens.lines.md"):
            os.remove(self.project.path("backend", name))
        self.elements(lambda b: b.update(axes=[], elements=[dict(b["elements"][1], endpoint="POST /orders/{id}/accept")]))

    def test_contract(self):
        self.run_script("compile")
        self.run_script("check")
        matrix = self.json("backend/matrix.json")
        self.assertEqual((matrix["source"], {row["status"] for row in matrix["rows"]}), ("none", {"missing"}))
        self.run_script("contract")
        text = self.read("backend/CONTRACT.md")
        for part in ("Proposed, not built", "## app/sample-list", "`POST /orders/{id}/accept`", "| notify | bool |"):
            self.assertIn(part, text)

    def test_nothing_is_served(self):
        self.elements(lambda b: b["elements"][0].update(backend="yes"))
        self.run_script("compile")
        self.assertIn("K03", self.run_script("check", code=1))


class ContractRefused(BackendCase):
    def test_with_a_backend(self):
        self.run_script("compile")
        self.run_script("contract", code=3)


class Opportunities(BackendCase):
    GOOD = """# Opportunities
- Segments | reference: segment | useful: yes | screen: sample-list | Groups of orders to compare | upgrade: no
- Report builder | https://example.com/a | useful: yes | screen: new: Report builder | No report today | upgrade: 3.9.0
- Joins | reference: joins | useful: no | screen: - | One table only | upgrade: no
SECTIONS READ: 34 of 35
NOT READ: limits
"""

    def test_good_report(self):
        self.put("backend/opportunities.md", self.GOOD)
        out = self.run_script("opportunities")
        self.assertIn("not read in full: 34 of 35", out)

    def test_broken_reports(self):
        for old, new, text in ((" | One table only", "", "six fields"), ("screen: sample-list", "screen: -", "names a screen"),
                               ("screen: sample-list", "screen: nowhere", "nowhere"), ("SECTIONS READ: 34 of 35\n", "", "SECTIONS READ"),
                               ("NOT READ: limits\n", "", "NOT READ"), ("upgrade: 3.9.0", "upgrade: soon", "version or no"),
                               ("| reference: segment |", "| - |", "place in the reference")):
            with self.subTest(text):
                self.put("backend/opportunities.md", self.GOOD.replace(old, new, 1))
                self.assertIn(text, self.run_script("opportunities", code=1))

    def test_the_script_ships_no_feature_list(self):
        with open(engine.script("backend"), encoding="utf-8") as fh:
            text = fh.read().lower()
        for word in ("dynamicwhere", "segment", "having", "policysimulator"):
            self.assertNotIn(word, text)


class Process(BackendCase):
    def test_a_file_with_a_wrong_shape_is_named(self):
        board = "boards/%s/board.json" % BOARD
        for rel, data in ((board, {"elements": [{"element": ["x"]}]}), (board, {"elements": "x"}), (board, {"axes": "no"}),
                          (board, {"axes": [{"id": "api", "values": [1]}]}), (board, {"screens": [1]}),
                          ("backend/gaps.json", {"gaps": [{}]}), ("backend/issues.log.json", {"issues": [1]}),
                          ("backend/issues.json", {"list": 1, "issues": [{"id": "G1"}]}),
                          ("backend/issues.json", {"list": "1", "issues": []}), ("backend/matrix.json", {"rows": [1]}),
                          ("boards.json", {"boards": [{"title": {}}]})):
            with self.subTest(rel=rel, data=data):
                self.setUp()
                self.run_script("compile")
                self.run_script("issues", "draft")
                self.put(rel, data)
                command = ("issues", "status") if rel == "backend/issues.json" else ("check",)
                self.assertIn(rel, self.run_script(*command, code=2))

    # Every file backend.py loads -> commands that load it.
    LOADED = {
        "board.config.json": ("check", "compile"), "boards.json": ("check", "compile"), "interfaces.json": ("check", "opportunities"),
        "boards/%s/board.json" % BOARD: ("check", "collect"), "understanding/app.profile.json": ("check", "opportunities"),
        "understanding/questions.json": ("compile",), "backend/gaps.json": ("check", "compile", "contract", "issues draft"),
        "backend/matrix.json": ("check",), "backend/api-map.json": ("check",),
        "backend/issues.json": ("issues status", "issues draft", "issues commands", "issues record --id G1 --url https://example.com/1"),
        "backend/issues.log.json": ("check", "issues draft", "issues status", "issues commands")}

    def test_no_wrong_shape_makes_a_traceback(self):
        """Every value of every loaded file is replaced by values of other types. A command may work or
        refuse, but never crash; run_script lets every exception through."""
        self.run_script("compile")
        self.put("understanding/questions.json", {"v": 1, "lang": "en"})
        self.run_script("issues", "draft")
        self.run_script("issues", "repo", "--name", "shop/api", "--said", "x")
        self.run_script("issues", "approve", "--words", "I approve list %d" % self.json("backend/issues.json")["list"])
        self.run_script("issues", "record", "--id", "G2", "--url", "https://example.com/2")
        clean = {rel: self.json(rel) for rel in self.LOADED}

        def places(value, path=()):
            yield path
            for key, inner in (value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()):
                yield from places(inner, path + (key,))

        def changed(value, path, new):
            if not path:
                return new
            copy = dict(value) if isinstance(value, dict) else list(value)
            copy[path[0]] = changed(value[path[0]], path[1:], new)
            return copy

        def put(rel, data):         # thousands of writes: without the disk sync of the real writer
            with open(self.project.path(rel), "w", encoding="utf-8") as fh:
                json.dump(data, fh)

        crashed = []
        for rel, commands in self.LOADED.items():
            for path in places(clean[rel]):
                for new in (None, 7, "x", [1], {"a": 1}):
                    for command in commands:
                        put(rel, changed(clean[rel], path, new))
                        out = io.StringIO()
                        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                            try:
                                backend.main(command.split() + ["--project", self.root])
                            except Exception as exc:
                                crashed.append((rel, path, new, command, repr(exc)))
                        for other in clean:
                            if other.startswith("backend/"):
                                put(other, clean[other])
            put(rel, clean[rel])
        self.assertEqual(crashed[:12], [], "%d crashes" % len(crashed))

    def test_a_number_is_never_given_twice(self):
        self.run_script("compile")
        engine.edit_json(self.project.path("backend/gaps.json"), lambda d: d.update(next=1))
        self.put("backend/gaps.lines.md", GAPS + GAPS.splitlines()[1].replace("accept-order", "refund") + "\n")
        self.run_script("compile")
        self.assertEqual([g["n"] for g in self.json("backend/gaps.json")["gaps"]], [1, 2, 3])

    def test_no_write_through_a_link(self):
        outside = tempfile.mkdtemp(prefix="uixmap-p5-outside-")
        self.addCleanup(shutil.rmtree, outside, ignore_errors=True)
        self.run_script("compile")
        self.run_script("issues", "draft")
        for rel, command in (("backend", ("compile",)), ("backend/matrix.json", ("collect",)), ("backend/GAPS.md", ("compile",)),
                             ("backend/issue-bodies", ("issues", "draft")),
                             ("backend/issues.json", ("issues", "repo", "--name", "shop/api", "--said", "x"))):
            with self.subTest(rel):
                path, target = self.project.path(rel), os.path.join(outside, os.path.basename(rel))
                shutil.move(path, target)
                try:
                    os.symlink(target, path, target_is_directory=os.path.isdir(target))
                except OSError as exc:
                    self.skipTest("this computer does not allow links: %s" % exc)
                before = self.look(outside)
                self.assertIn("does not write through links", self.run_script(*command, code=2))
                self.assertEqual(self.look(outside), before)
                os.remove(path)
                shutil.move(target, path)

    @staticmethod
    def look(top):
        return {os.path.join(folder, name): os.stat(os.path.join(folder, name)).st_mtime_ns
                for folder, _, names in os.walk(top) for name in names}

    def test_parallel_writers_lose_nothing(self):
        self.run_script("compile")
        self.run_script("issues", "draft")
        runs = [subprocess.Popen([sys.executable, engine.script("backend"), "issues", "similar", "--id", "G1", "--url",
                                  "https://example.com/%d" % n, "--project", self.root], stdout=subprocess.DEVNULL) for n in range(9)]
        self.assertEqual({run.wait() for run in runs}, {0})
        self.assertEqual(len(self.json("backend/issues.json")["issues"][0]["similar"]), 9)

    def test_mistakes_are_one_line(self):
        os.remove(os.path.join(self.root, ".uixmap.json"))
        done = subprocess.run([sys.executable, engine.script("backend"), "check"], cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 2)
        self.assertEqual(len(done.stderr.decode("utf-8").strip().splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
