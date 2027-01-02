"""P5: gaps on a board, the axis "Ideal / API today", and board 90 with the whole matrix (p5-p6-backend-gates.md 1.4, 1.5, 1.9).

Run: python3 -m unittest discover -s tools/tests/p5 -p 'test_backend_board.py' -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import p5_helpers as p5  # noqa: E402

import uixlib  # noqa: E402

engine, BOARD, MATRIX, OTHER = p5.engine, p5.BOARD, "app/90-backend", "app/20-empty"
NODE = shutil.which("node")


class BoardCase(p5.BackendCase):
    def add_board(self, name, kind="screens"):
        got, out, err = engine.run("scaffold", "board", "--id", name, "--title", name[7:].capitalize(), "--kind", kind, "--purpose", "P", "--json", "--project", self.root)
        self.assertEqual(got, 0, out + err)
        entry = {"id": name, "interface": "app", "kind": kind, "title": name[7:].capitalize(), "needs": [], "status": "wip", "version": 1}
        engine.edit_json(self.project.path("boards.json"), lambda d: d["boards"].append(entry))

    def build(self, code=0):
        got, out, err = engine.run("build", "build", "--json", "--project", self.root)
        self.assertEqual(got, code, out + err)
        return json.loads(out)

    def data(self, name=BOARD):
        return engine.read_data(self.project.path("dist", uixlib.board_stem(name) + ".html"))

    def backend_data(self):
        found = re.search(r'<script type="application/json"[^>]*>(.*?)</script>', self.data(MATRIX)["frameDoc"], re.S)
        return json.loads(found.group(1))["backend"]

    def hash(self, name):
        return self.json("dist/.manifest.json")["boards"][name]["hash"]


class GapsOnABoard(BoardCase):
    def test_only_the_gaps_of_this_board(self):
        self.add_board(OTHER)
        self.run_script("compile")
        self.build(code=1)       # the second board has no screens yet
        gaps = self.data()["spec"]["gaps"]
        self.assertEqual([(g["key"], g["priority"], g["status"], g["issue"]) for g in gaps], [("accept-order", "high", "open", None)])
        self.assertEqual([f["name"] for f in gaps[0]["fields"]], ["reason", "notify"])
        self.assertEqual(self.data(OTHER)["spec"]["gaps"], [])

    def test_no_gaps_file_is_not_the_same_as_no_gaps(self):
        self.build()
        self.assertIsNone(self.data()["spec"]["gaps"])

    def test_a_closed_gap_stays_and_a_dropped_one_goes(self):
        self.run_script("compile")
        self.run_script("gap", "close", "--n", "1", "--evidence", "openapi.json:20")
        self.build()
        self.assertEqual([g["status"] for g in self.data()["spec"]["gaps"]], ["closed"])
        engine.edit_json(self.project.path("backend/gaps.json"), lambda d: d["gaps"][0].update(status="dropped"))
        self.build()
        self.assertEqual(self.data()["spec"]["gaps"], [])

    def test_an_opened_issue_reaches_the_board_but_not_its_approval(self):
        self.run_script("compile")
        self.build()
        before = self.hash(BOARD)
        engine.edit_json(self.project.path("backend/gaps.json"), lambda d: d["gaps"][0].update(issue="https://git.test/o/r/issues/7"))
        self.assertIn(BOARD, self.build()["built"])
        self.assertEqual(self.data()["spec"]["gaps"][0]["issue"], "https://git.test/o/r/issues/7")
        self.assertEqual(self.hash(BOARD), before)
        self.elements(lambda b: b["elements"][1].update(backend="done", endpoint="GET /orders", field="-"))
        self.build()
        self.assertNotEqual(self.hash(BOARD), before)

    def test_a_wrong_shape_names_the_file(self):
        self.put("backend/gaps.json", {"v": 1, "gaps": "none"})
        got, out, err = engine.run("build", "build", "--project", self.root)
        self.assertEqual(got, 2)
        self.assertIn("backend/gaps.json", out + err)
        self.assertNotIn("Traceback", out + err)


class IdealOrToday(BoardCase):
    def test_the_switch_reaches_the_bar(self):
        self.build()
        axis = next(a for a in self.data()["axes"] if a["id"] == "api")
        self.assertEqual([v["id"] for v in axis["values"]], ["ideal", "today"])

    def test_the_switch_must_be_there_exactly_when_it_is_needed(self):
        self.run_script("compile")
        self.run_script("check", "--board", BOARD)
        self.elements(lambda b: b.update(axes=[]))
        self.assertIn("K08", self.run_script("check", "--board", BOARD, code=1))
        self.elements(lambda b: b.update(axes=[p5.AXIS], elements=b["elements"][:1]))
        self.run_script("collect")
        self.assertIn("K08", self.run_script("check", "--board", BOARD, code=1))


class WholeMatrix(BoardCase):
    def setUp(self):
        super().setUp()
        self.add_board(MATRIX, "backend")

    def test_one_page_with_the_counts_of_the_matrix(self):
        self.run_script("compile")
        self.build()
        data, shown, matrix = self.data(MATRIX), self.backend_data(), self.json("backend/matrix.json")
        self.assertEqual((data["board"]["kind"], data["screens"], data["axes"]), ("backend", [], []))
        self.assertEqual(shown["counts"], matrix["counts"])
        self.assertEqual((shown["rows"], shown["screens"]), (matrix["rows"], matrix["screens"]))
        self.assertEqual([g["key"] for g in shown["gaps"]], ["accept-order", "print-order"])
        self.assertEqual((shown["api"]["endpoints"], shown["api"]["search"]), (3, 1))
        self.assertEqual(shown["boards"][BOARD]["file"], uixlib.board_file({"id": BOARD}))

    def test_an_empty_board_passes_the_check(self):
        self.build()
        self.assertEqual(self.backend_data()["rows"], [])
        got, out, err = engine.run("check", "--json", "--project", self.root)
        self.assertEqual([f for f in json.loads(out)["findings"] if f["level"] == "error" and f.get("board") == MATRIX], [], out + err)

    def test_what_its_approval_binds(self):
        self.run_script("compile")
        self.build()
        before = self.hash(MATRIX)
        engine.edit_json(self.project.path("backend/gaps.json"), lambda d: d["gaps"][0].update(issue="https://git.test/o/r/issues/7"))
        self.put("backend/issues.log.json", {"v": 1, "issues": [{"id": "G1", "gap": 1, "url": "https://git.test/o/r/issues/7", "date": "2026-01-31"}]})
        self.build()
        self.assertEqual(len(self.backend_data()["issues"]["opened"]), 1)
        self.assertEqual(self.hash(MATRIX), before)
        self.elements(lambda b: b["elements"][0].update(backend="partial"))
        self.run_script("collect")
        self.build()
        self.assertNotEqual(self.hash(MATRIX), before)

    def test_a_project_without_a_backend(self):
        engine.edit_json(self.project.path("board.config.json"), lambda c: c["answers"]["project"]["backend_access"].update(value="none"))
        os.remove(self.project.path("backend/api-map.lines.md"))
        self.edit("backend/screens.lines.md", "GET /orders | rows | yes | openapi.json:8 | -", "- | - | missing | - | gap:accept-order")
        self.edit("backend/screens.lines.md", "GET /orders/:orderId | total | partial | openapi.json:12 | no customer phone", "- | - | missing | - | gap:print-order")
        self.edit("backend/screens.lines.md", "| later |", "| missing |")
        self.elements(lambda b: (b.update(axes=[]), b["elements"][0].update(backend="missing", endpoint="-", field="gap:accept-order"))[0])
        self.run_script("compile")
        self.run_script("contract")
        self.assertNotIn("K08", self.run_script("check", "--board", BOARD))
        self.build()
        shown = self.backend_data()
        self.assertEqual(shown["source"], "none")
        self.assertEqual({r["status"] for r in shown["rows"] + shown["screens"]}, {"missing"})
        self.assertTrue(os.path.isfile(self.project.path("backend/CONTRACT.md")))


if __name__ == "__main__":
    unittest.main()
