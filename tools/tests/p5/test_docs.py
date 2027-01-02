"""Checks of the texts of P5 and P6: the backend reference, the gates, four agents and the board skill."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

import backend
import gates
import uixlib

REFS = os.path.join(h.PLUGIN, "skills", "uixmap", "references")
AGENTS = os.path.join(h.PLUGIN, "agents")
PATHS = dict({n: os.path.join(REFS, n + ".md") for n in ("backend", "gates", "dynamicwhere", "pipeline")},
             board=os.path.join(h.PLUGIN, "skills", "uixmap-board", "SKILL.md"),
             **{n: os.path.join(AGENTS, "uixmap-%s.md" % n) for n in ("analyst", "designer", "reviewer")},
             specialist=os.path.join(AGENTS, "uixmap-backend.md"))
TOOLS = {"analyst": "Read, Grep, Glob, Write", "specialist": "Read, Grep, Glob, WebFetch, Write",
         "designer": "Read, Grep, Glob, Write, Edit", "reviewer": "Read, Grep, Glob"}


def text_of(name):
    with open(PATHS[name], encoding="utf-8", newline="") as fh:
        return fh.read()


def blocks(text):
    return re.findall(r"^```[a-z]*\n(.*?)\n```$", text, re.S | re.M)


def commands(text):
    """Every named command: `x.py sub --flag`, `x.py` with `sub --flag`, and the lines of a code block."""
    found = re.findall(r"`([a-z]+\.py)(?:` with `| )([^`\n]+)`", text)
    for block in blocks(text):
        found += re.findall(r"^([a-z]+\.py) (.+)$", block, re.M)
    return found


def sample(line):
    """A line of the taught format with real values in the place of the <...>."""
    values = {"<METHOD> <path>": "GET /orders", "<field:type, ...>": "id:string, rows:Map<string, int>", "<a, b or any>": "any",
              "<search, sort, page or ->": "search, page", "<evidence>": "a.cs:1", "<METHOD path or ->": "GET /orders",
              "<proposed METHOD path>": "POST /orders", "<status word>": "yes", "<high|medium|low>": "high",
              "<key>": "accept-order", "<interface>/<screen id>[, ...]": "app/list, app/details"}
    for name, value in values.items():
        line = line.replace(name, value)
    return re.sub(r"<[a-z][^<>|]*>(?!,)", "x", line)


class FormTest(unittest.TestCase):
    def test_size_and_form(self):
        for name in PATHS:
            with self.subTest(doc=name):
                text = text_of(name)
                self.assertLess(len(text.splitlines()), 150 if name == "board" else 200)
                self.assertTrue(text.isascii() and text.endswith("\n") and "\r" not in text)
                self.assertEqual(len(re.findall(r"^```", text, re.M)) % 2, 0)

    def test_agent_tools_did_not_change(self):
        for name, tools in TOOLS.items():
            self.assertIn("\ntools: %s\n" % tools, text_of(name), name)

    def test_the_plugin_stays_under_the_file_limit(self):
        self.assertLessEqual(sum(len(names) for _, _, names in os.walk(h.PLUGIN)), 512)


class CommandTest(unittest.TestCase):
    def test_named_commands_and_options_exist(self):
        helps, seen = {}, set()

        def usage(*parts):
            if parts not in helps:
                code, out, _ = h.run(parts[0][:-3], *parts[1:], "--help")
                helps[parts] = out if code == 0 else ""
            return helps[parts]

        for name in PATHS:
            for script, rest in commands(text_of(name)):
                words, parts = rest.split(), [script]
                while words and re.fullmatch(r"[a-z][a-z0-9-]*", words[0]):
                    parts.append(words.pop(0))
                with self.subTest(doc=name, command=" ".join(parts)):
                    seen.add(tuple(parts))
                    self.assertTrue(usage(*parts), "no such command")
                    for flag in re.findall(r"(?<!\S)--[a-z][a-z-]*", rest):
                        self.assertRegex(usage(*parts), r"%s(?![a-z-])" % re.escape(flag))
        for needed in (("backend.py", "compile"), ("backend.py", "gap", "close"), ("backend.py", "issues", "approve"),
                       ("gates.py", "cost", "report"), ("gates.py", "finding")):
            self.assertIn(needed, seen)

    def test_commands_of_every_skill_reference_and_agent_exist(self):
        helps, seen = {}, 0

        def usage(*parts):
            if parts not in helps:
                code, out, _ = h.run(parts[0][:-3], *parts[1:], "--help")
                helps[parts] = out if code == 0 else ""
            return helps[parts]

        for folder in (os.path.join(h.PLUGIN, "skills"), AGENTS):
            for top, _, names in os.walk(folder):
                for name in (n for n in names if n.endswith(".md")):
                    with open(os.path.join(top, name), encoding="utf-8") as fh:
                        named = commands(fh.read())
                    for script, rest in named:
                        words, parts = rest.split(), [script]
                        while words and re.fullmatch(r"[a-z][a-z0-9-]*", words[0]) and usage(*parts, words[0]):
                            parts.append(words.pop(0))
                        seen += 1
                        with self.subTest(doc=name, command="%s %s" % (script, rest)):
                            self.assertTrue(usage(*parts))
                            if len(parts) == 1 and words:
                                self.assertNotRegex(words[0], r"^[a-z][a-z-]*$", "no such command")
                            for flag in re.findall(r"(?<!\S)\[?(--[a-z][a-z-]*)", rest):
                                self.assertRegex(usage(*parts), r"%s(?![a-z-])" % re.escape(flag))
        self.assertGreater(seen, 150)

    def test_the_board_skill_asks_the_limit_and_the_result_in_time(self):
        text = text_of("board")
        order = ["Fill the board profile", "gates.py budget check --board", "uixmap:uixmap-designer", "gates.py scripts --board",
                 "uixmap:uixmap-reviewer", "gates.py collect --board", "gates.py check --board", "set the board to `proposed`"]
        places = [text.index(part) for part in order]
        self.assertEqual(places, sorted(places))
        self.assertRegex(text[places[4] - 60:places[4]], "limit")

    def test_script_gates_and_reviewers_have_the_names_of_the_script(self):
        for name in ("board", "gates"):
            line = next(rest for script, rest in commands(text_of(name)) if script == "gates.py" and rest.startswith("scripts --board"))
            self.assertEqual(re.findall(r"--set ([a-z]+)=", line), list(gates.SCRIPT_GATES), name)
        self.assertLessEqual(set(re.findall(r"`((?:abofles|UIX-Map|better)-[a-z]+)`", text_of("gates")))
                             - {"uixmap-analyst"}, set(gates.REVIEWERS))


class ContractTest(unittest.TestCase):
    def test_the_line_formats_are_the_ones_the_script_reads(self):
        for doc in ("specialist", "backend"):
            taught = {block.split("\n")[0]: block.split("\n")[1] for block in blocks(text_of(doc)) if block.startswith("# uixmap-")}
            for name, (head, count) in backend.HEADS.items():
                with self.subTest(doc=doc, file=name):
                    self.assertIn(name, text_of(doc))
                    self.assertEqual(taught[head].count(" | "), count - 1)
                    self.assertTrue(backend.ROWS[name]([cell.strip() for cell in sample(taught[head])[2:].split(" | ")]))

    def test_the_opportunity_format_is_the_one_the_script_reads(self):
        for doc in ("specialist", "dynamicwhere"):
            line = next(l for l in text_of(doc).split("\n") if l.startswith("`- <feature>"))
            cells = line.strip("`").split(" | ")
            self.assertEqual([len(cells)] + [cells[i].split(":")[0] for i in (2, 3, 5)], [6, "useful", "screen", "upgrade"])
            self.assertIn("SECTIONS READ: <n> of <m>\nNOT READ: <list or none>", text_of(doc))

    def test_modes_are_named(self):
        self.assertRegex(text_of("analyst"), r"MODE: understanding \| proposals \| parts")
        self.assertIn("MODE: map | contract | link", text_of("specialist"))
        self.assertIn("`MODE: link`", text_of("backend"))
        self.assertIn("`MODE: contract`", text_of("dynamicwhere"))

    def test_status_words_and_findings_are_all_explained(self):
        text = text_of("backend")
        words = text.split("## 4. The status words")[1].split("No other word")[0]
        self.assertEqual(re.findall(r"^\| `([a-z]+)` \|", words, re.M), list(uixlib.BACKEND_WORDS))
        with open(h.script("backend"), encoding="utf-8") as fh:
            codes = sorted(set(re.findall(r'"(K\d\d)"', fh.read())))
        self.assertEqual(re.findall(r"^\| (K\d\d) \|", text, re.M), codes)
        for mode in backend.MODES:
            self.assertIn("| `%s` |" % mode, text)

    def test_axis_and_element_row_are_real_json(self):
        for doc in ("backend", "designer"):
            text = text_of(doc)
            axis = json.loads(re.search(r'`(\{"id":"api".*?\]\})`', text).group(1))
            self.assertEqual([v["id"] for v in axis["values"]], ["ideal", "today"])
            row = json.loads(re.search(r'`(\{"screen":.*?\})`', text).group(1))
            self.assertEqual(set(row), {"screen", "element", "endpoint", "field", "backend"})
            self.assertTrue(row["backend"] in backend.WITH_GAP and backend.GAP_REF.search(row["field"]))
            for mark in ("data-el=", 'data-when="api:ideal"', 'data-when="api:today"'):
                self.assertIn(mark, text)

    def test_the_first_line_of_a_review_is_read_by_the_script(self):
        line = re.search(r"`(# uixmap-review v1 [^`]+)`", text_of("gates")).group(1)
        for name, value in (("<by>", "uixmap-reviewer"), ("<board hash>", "ab12"), ("<YYYY-MM-DD>", "2026-01-01")):
            line = line.replace(name, value)
        reply = blocks(text_of("reviewer"))[-1].split("FINDINGS:")[0].replace("done | partial", "done").replace(
            "<id>", "app/10-a").replace("yes | no", "no")
        found = gates.parse_review(line + "\n" + reply + "FINDINGS:\n- none\nVERDICT: pass\n", "uixmap-reviewer", "app/10-a")
        self.assertEqual((found["build"], found["verdict"]), ("ab12", "pass"))

    def test_gates_has_the_helpers_table_and_honest_words(self):
        text = text_of("gates")
        self.assertIn("| Gate | With the helper | Without it |", text)
        self.assertRegex(text, r"\| Tokens or money [^|]*\| not measured \|")
        self.assertRegex(text, r"main session is never measured")

    def test_an_issue_waits_for_the_users_yes(self):
        text = text_of("backend").split("## 7.")[1].split("## 8.")[0]
        order = ["issues draft", "issues repo", "gh issue list", "**Stop.**", "issues approve", "issues commands", "issues record"]
        places = [text.index(part) for part in order]
        self.assertEqual(places, sorted(places))
        self.assertNotIn("gh issue create", text)
        for word in ('"Continue"', '"do not ask me"', "questions board is not a yes"):
            self.assertIn(word, text)

    def test_the_reviewer_reads_the_matrix_and_the_gaps(self):
        line = next(l for l in text_of("reviewer").split("\n") if "**Backend.**" in l)
        self.assertTrue("matrix.json" in line and "gaps.json" in line)


if __name__ == "__main__":
    unittest.main()
