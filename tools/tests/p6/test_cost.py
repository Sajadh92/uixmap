"""Tests of the cost ledger and the limit in gates.py."""
import sys

sys.dont_write_bytecode = True

import json
import os
import subprocess
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from p6_helpers import BOARD, OTHER, Case, h, uixlib

import gates
import hook

SAID = "stop after that many runs"


def answer(name, model="model-large-1", **usage):
    return {"type": "assistant", "message": {"id": name, "model": model, "usage": usage, "content": []}}


def usage(tokens_in, tokens_out, read=0, write=0):
    return {"input_tokens": tokens_in, "output_tokens": tokens_out, "cache_read_input_tokens": read,
            "cache_creation_input_tokens": write}


class Cost(Case):
    def transcript(self, *rows, prompt="BOARD: %s\nINTERFACE: app" % BOARD, name="run.jsonl"):
        path = os.path.join(self.tmp, name)
        first = {"type": "user", "message": {"role": "user", "content": prompt}}
        uixlib.write_text(path, "".join(json.dumps(row) + "\n" for row in ({"type": "attachment"}, first) + rows))
        return path

    def stop(self, path=None, agent="uixmap:uixmap-designer", run="r1", **more):
        """What Claude Code sends when an agent stops. The command must be silent and end with 0."""
        data = {"hook_event_name": "SubagentStop", "session_id": "s1", "cwd": self.tmp, "agent_id": run,
                "agent_type": agent}
        if path:
            data["agent_transcript_path"] = path
        data.update(more)
        self.assertEqual(h.run("gates", "cost", "hook", env={"CLAUDE_PROJECT_DIR": self.tmp}, stdin=data), (0, "", ""))

    def ledger(self):
        try:
            with open(self.path("costs/ledger.jsonl"), encoding="utf-8") as fh:
                return [json.loads(line) for line in fh]
        except FileNotFoundError:
            return []

    def runs(self, count, board=BOARD, tokens=True, first=0):
        for n in range(first, first + count):
            gates.append_run(self.project, {
                "session": "s", "run": "%s-%d" % (board, n), "agent": "uixmap-designer", "board": board,
                "model": "model-large-1", "source": "transcript" if tokens else "none",
                "tokens": {"in": 10, "out": 5, "cache_read": 100, "cache_write": 20} if tokens else None})

    # the hook

    def test_a_run_with_usage_numbers(self):
        path = self.transcript(answer("m1", **usage(10, 4, 100, 7)), answer("m1", **usage(10, 4, 100, 7)),
                               answer("m1", **usage(10, 9, 100, 7)), answer("m2", **usage(3, 1, 200, 0)))
        self.stop(path)
        self.assertEqual(self.ledger(), [{
            "v": 1, "at": h.NOW, "session": "s1", "run": "r1", "agent": "uixmap-designer", "board": BOARD,
            "model": "model-large-1", "tokens": {"in": 13, "out": 10, "cache_read": 300, "cache_write": 7},
            "source": "transcript"}])

    def test_a_transcript_without_numbers(self):
        self.stop(self.transcript({"type": "assistant", "message": {"id": "m", "content": "hello"}}))
        row = self.ledger()[0]
        self.assertEqual((row["tokens"], row["source"], row["board"]), (None, "none", BOARD))

    def test_a_malformed_number_makes_the_run_not_measured(self):
        good = answer("m1", **usage(10, 4))
        for n, wrong in enumerate(("12", 1.5, -3, True, [7], {"n": 7})):
            for rows in ((good, answer("m2", **dict(usage(3, 1), output_tokens=wrong))),
                         (good, answer("m2", input_tokens=wrong)), (answer("m1", **dict(usage(3, 1), input_tokens=wrong)), good)):
                self.stop(self.transcript(*rows), run="r%d" % n)
                row = self.ledger()[-1]
                self.assertEqual((row["tokens"], row["source"], row["model"]), (None, "none", "model-large-1"), rows)

    def test_a_number_that_is_not_there_is_not_malformed(self):
        self.stop(self.transcript(answer("m1", input_tokens=10, output_tokens=4, cache_read_input_tokens=None)))
        self.assertEqual(self.ledger()[0]["tokens"], {"in": 10, "out": 4, "cache_read": 0, "cache_write": 0})

    def test_a_strange_message_id_does_not_lose_the_run(self):
        self.stop(self.transcript(answer(["m1"], **usage(10, 4)), answer({}, **usage(1, 1))))
        self.assertEqual(self.ledger()[0]["tokens"]["in"], 11)

    def test_no_transcript_in_the_hook_data_is_still_a_run(self):
        self.stop()
        self.assertEqual([(r["tokens"], r["board"]) for r in self.ledger()], [(None, None)])

    def test_a_path_that_is_not_there_writes_nothing(self):
        self.stop(os.path.join(self.tmp, "gone.jsonl"))
        self.assertEqual(self.ledger(), [])

    def test_only_agents_of_this_plugin(self):
        path = self.transcript()
        for agent in ("Explore", "abofles:uiux", "other:my-uixmap-designer", "", None):
            self.stop(path, agent=agent)
        self.assertEqual(self.ledger(), [])

    def test_bad_input_is_silent(self):
        for text in ("", "{", "[]", "null", "{\"agent_type\": 3}"):
            self.assertEqual(h.run("gates", "cost", "hook", cwd=self.tmp, stdin=text), (0, "", ""))
        with tempfile.TemporaryDirectory() as empty:
            data = {"agent_type": "uixmap-reader", "cwd": empty}
            self.assertEqual(h.run("gates", "cost", "hook", cwd=empty, stdin=data), (0, "", ""))
            self.assertEqual(os.listdir(empty), [])

    def test_the_board_is_the_line_of_the_prompt_and_must_exist(self):
        blocks = [{"type": "text", "text": "Work on this.\n  BOARD: %s\nFOLDER: x" % OTHER}]
        self.stop(self.transcript(prompt=blocks), run="a")
        self.stop(self.transcript(prompt="BOARD: app/77-unknown"), run="b")
        self.stop(self.transcript(prompt="Read the code."), run="c")
        self.assertEqual([r["board"] for r in self.ledger()], [OTHER, None, None])

    def test_an_agent_that_stops_twice_is_one_run(self):
        self.stop(self.transcript(answer("m1", **usage(1, 1))))
        self.stop(self.transcript(answer("m1", **usage(1, 1)), answer("m2", **usage(5, 5))))
        self.stop(self.transcript(answer("m1", **usage(1, 1))), run="r2")
        self.assertEqual(len(self.ledger()), 3)
        report = self.ok("cost", "report")
        self.assertEqual((report["runs"], report["tokens"]["total"]), (2, 14))

    def test_a_file_that_is_not_read_to_the_end_gives_no_number(self):
        path = self.transcript(*[answer("m%d" % n, **usage(1, 1)) for n in range(50)])
        self.addCleanup(setattr, gates, "READ_BYTES", gates.READ_BYTES)
        self.assertEqual(gates.read_transcript(path)[2]["in"], 50)
        gates.READ_BYTES = 2000
        first, _, tokens = gates.read_transcript(path)
        self.assertEqual((first.split("\n")[0], tokens), ("BOARD: " + BOARD, None))
        gates.READ_BYTES = 10 ** 9
        self.addCleanup(setattr, gates, "READ_SECONDS", gates.READ_SECONDS)
        gates.READ_SECONDS = -1
        self.assertIsNone(gates.read_transcript(path)[2])

    def test_agents_that_stop_together(self):
        path, count = self.transcript(answer("m1", **usage(1, 1))), 12
        jobs = []
        for n in range(count):
            data = {"session_id": "s", "agent_id": "r%d" % n, "agent_type": "uixmap-reader", "cwd": self.tmp,
                    "agent_transcript_path": path}
            job = subprocess.Popen([sys.executable, h.script("gates"), "cost", "hook", "--project", self.tmp],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE)
            job.stdin.write(json.dumps(data).encode("utf-8"))
            job.stdin.close()
            jobs.append(job)
        for job in jobs:
            self.assertEqual((job.stdout.read(), job.wait(60)), (b"", 0))
            job.stdout.close()
        self.assertEqual({r["run"] for r in self.ledger()}, {"r%d" % n for n in range(count)})

    def test_a_held_lock_does_not_lose_the_run(self):
        self.addCleanup(setattr, gates, "LEDGER_WAIT", gates.LEDGER_WAIT)
        gates.LEDGER_WAIT = 0.1
        uixlib.write_text(self.path("costs/.lock"), "1 %.3f\n" % time.time())
        self.runs(1)
        self.assertEqual(len(self.ledger()), 1)

    @unittest.skipIf(os.name == "nt", "links need a right on Windows")
    def test_nothing_is_written_through_a_link(self):
        outside = os.path.join(self.tmp, "outside.txt")
        uixlib.write_text(outside, "mine\n")
        os.makedirs(self.path("costs"))
        os.symlink(outside, self.path("costs/ledger.jsonl"))
        self.stop()
        self.refuse("cost", "add", "--board", BOARD, "--agent", "uiux", "--tokens-in", "1", "--tokens-out", "1")
        with open(outside, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "mine\n")

    # The owner of hook.py adds the event. These two run as soon as it is there.

    @unittest.skipUnless("cost" in hook.EVENTS, "hook.py has no cost event yet")
    def test_the_event_of_the_hook_script(self):
        path = self.transcript(answer("m1", **usage(1, 2)))
        for data in ({"agent_type": "uixmap:uixmap-designer", "agent_transcript_path": path}, {"agent_type": 3}):
            self.assertEqual(h.run("hook", "cost", env={"CLAUDE_PROJECT_DIR": self.tmp}, stdin=data), (0, "", ""))
        self.assertEqual([r["tokens"]["out"] for r in self.ledger()], [2])

    @unittest.skipUnless("reviews/" in hook.NOT_SOURCE, "hook.py does not know reviews/ and costs/ yet")
    def test_reviews_and_costs_mark_no_board(self):
        for rel in ("reviews/app--10-sample/uixmap-reviewer.md", "costs/budget.json"):
            data = {"tool_name": "Write", "tool_input": {"file_path": self.path(rel)}, "cwd": self.tmp, "session_id": "s"}
            h.run("hook", "post", env={"CLAUDE_PROJECT_DIR": self.tmp}, stdin=data)
        self.assertFalse(os.path.exists(self.path(".dirty")))

    # receipts and the report

    def test_a_receipt_of_a_helper(self):
        self.ok("cost", "add", "--board", BOARD, "--agent", "uiux", "--source", "abofles", "--tokens-in", "7",
                "--tokens-out", "3")
        self.assertEqual((self.ledger()[0]["source"], self.ledger()[0]["tokens"]["in"]), ("abofles", 7))
        self.ok("cost", "add", "--board", BOARD, "--agent", "uiux", "--tokens-in", "7", "--tokens-out", "3")
        self.assertEqual(self.ok("cost", "report")["runs"], 2)
        for change in (("--agent", "uixmap-designer"), ("--board", "app/99-x"), ("--tokens-in", "-1")):
            args = {"--board": BOARD, "--agent": "uiux", "--tokens-in": "1", "--tokens-out": "1"}
            args.update([change])
            self.refuse("cost", "add", *[part for item in args.items() for part in item])

    def test_the_report_says_what_it_leaves_out(self):
        self.assertIn("main session: not measured", self.ok("cost", "report")["leaves_out"])
        self.runs(3)
        self.runs(1, board=OTHER, tokens=False)
        self.runs(1, board=None)
        report = self.ok("cost", "report")
        self.assertEqual((report["runs"], report["runs_not_measured"], report["money"]), (5, 1, None))
        self.assertEqual(report["tokens"]["total"], 4 * 135)
        self.assertEqual({k: v["runs"] for k, v in report["boards"].items()}, {BOARD: 3, OTHER: 1, "no board": 1})
        self.assertIsNone(report["boards"][OTHER]["tokens"])
        self.assertEqual(report["boards"][BOARD]["agents"]["uixmap-designer"]["runs"], 3)
        for text in ("1 of 5 runs (20%): tokens not measured", "money: no prices were given"):
            self.assertIn(text, report["leaves_out"])
        self.assertEqual(self.ok("cost", "report", "--board", OTHER)["runs"], 1)
        code, text, _ = h.run("gates", "cost", "report", "--project", self.tmp)
        self.assertEqual(code, 0)
        self.assertIn("%s: 1 run(s), tokens not measured" % OTHER, text)

    def test_money_only_with_prices(self):
        self.runs(2)
        self.runs(1, tokens=False, first=2)
        self.ok("budget", "set", "--price", "model=1000,1000", "--price", "model-large=3000,6000", "--said", "use these prices")
        report = self.ok("cost", "report")
        self.assertAlmostEqual(report["money"], 2 * (10 * 3000 + 5 * 6000) / 1e6)
        self.assertIn("money: cache tokens have no price here", report["leaves_out"])
        self.assertIn("money: 1 of 3 runs have no price or no tokens", report["leaves_out"])

    def test_a_broken_line_is_named_and_does_not_join_the_next(self):
        self.runs(1)
        with open(self.path("costs/ledger.jsonl"), "a", encoding="utf-8") as fh:
            fh.write("{\"v\":1,\"agent\"")
        self.runs(1, first=1)
        report = self.ok("cost", "report")
        self.assertEqual(report["runs"], 2)
        self.assertIn("1 ledger line(s) cannot be read", report["leaves_out"])

    # the limit

    def check(self, code, *args):
        got, data, err = self.gates("budget", "check", *args)
        self.assertEqual(got, code, data or err)
        return data

    def test_no_file_means_no_limit(self):
        self.runs(5)
        self.assertIn("no limit is set", self.check(0)["notes"])

    def test_the_run_limit(self):
        self.ok("budget", "set", "--runs", "3", "--said", SAID)
        self.runs(2)
        self.assertEqual(self.check(0)["numbers"]["runs"], 2)
        self.runs(1, first=2)
        data = self.check(3)
        self.assertEqual(data["reached"], ["runs"])
        self.assertIn("LIMIT REACHED", data["notes"][0])

    def test_the_limit_of_one_board(self):
        self.ok("budget", "set", "--per-board-runs", "2", "--said", SAID)
        self.runs(2)
        self.check(3, "--board", BOARD)
        self.check(0, "--board", OTHER)
        self.assertIn("the limit for each board was not looked at: no --board", self.check(0)["notes"])

    def test_the_token_limit(self):
        self.ok("budget", "set", "--tokens", "200", "--said", SAID)
        self.runs(1)
        self.check(0)
        self.runs(1, first=1)
        self.assertEqual(self.check(3)["reached"], ["tokens"])

    def test_a_token_limit_with_runs_that_are_not_measured(self):
        self.ok("budget", "set", "--tokens", "200", "--said", SAID)
        self.runs(2, tokens=False)
        self.assertTrue([n for n in self.check(0)["notes"] if "2 of 2 runs" in n and "no run limit" in n])
        self.ok("budget", "set", "--runs", "2", "--said", SAID)
        data = self.check(3)
        self.assertEqual(data["reached"], ["runs"])
        self.assertTrue([n for n in data["notes"] if "the run limit counts" in n])

    def test_only_the_words_of_the_user_set_a_limit(self):
        self.refuse("budget", "set", "--runs", "3")
        self.refuse("budget", "set", "--runs", "3", "--said", " ")
        self.refuse("budget", "set", "--said", SAID)
        for wrong in (("--runs", "0"), ("--runs", "many"), ("--price", "model=1")):
            self.refuse("budget", "set", *wrong, "--said", SAID)
        self.assertFalse(os.path.exists(self.path("costs/budget.json")))

    def test_a_new_limit_keeps_the_others(self):
        self.ok("budget", "set", "--runs", "3", "--price", "large=1,2", "--said", SAID)
        data = self.ok("budget", "set", "--tokens", "500", "--said", "five hundred tokens")
        self.assertEqual(data, {"v": 1, "runs": 3, "tokens": 500, "per_board_runs": None, "said": "five hundred tokens",
                                "prices": {"large": {"in": 1.0, "out": 2.0}}, "date": h.NOW[:10]})
        self.assertIsNone(self.ok("budget", "set", "--runs", "none", "--said", "no run limit any more")["runs"])

    def test_a_broken_limit_is_not_no_limit(self):
        for content in ("{", "{\"runs\": \"3\"}", "{\"runs\": 0}", "{\"prices\": {\"a\": 1}}"):
            uixlib.write_text(self.path("costs/budget.json"), content)
            self.assertIn("budget set", self.refuse("budget", "check"))
            data = self.ok("budget", "set", "--runs", "7", "--said", SAID)      # the way out that the message names
            self.assertEqual((data["runs"], data["tokens"], data["prices"]), (7, None, {}))
            self.assertIn("not kept", data["note"])
            self.assertEqual(self.ok("budget", "check")["limits"]["runs"], 7)
            self.assertNotIn("note", uixlib.read_json(self.path("costs/budget.json")))
        uixlib.write_text(self.path("costs/budget.json"), "{")
        self.assertIn("not kept", h.run("gates", "budget", "set", "--runs", "7", "--said", SAID, "--project", self.tmp)[1])


if __name__ == "__main__":
    unittest.main()
