"""Checks of the P2 skills, references and agents: caps, frontmatter, tools, links, gates."""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = ROOT / "plugins" / "uixmap"
SKILLS = PLUGIN / "skills"
REFS = SKILLS / "uixmap" / "references"
AGENTS = PLUGIN / "agents"
SCRIPTS = PLUGIN / "scripts"

SKILL_NAMES = ("uixmap", "uixmap-board", "uixmap-settings")
P2_REFS = ("pipeline", "reading", "understanding", "questions", "config", "dynamicwhere")
# Written by later phases. The router names them, so a missing one is not an error yet.
LATER_REFS = {"backend.md", "tree.md", "gates.md", "anatomy.md"}
AGENT_TOOLS = {
    "uixmap-reader": ("Read, Grep, Glob, Write", "sonnet"),
    "uixmap-coverage": ("Read, Grep, Glob, Write", "sonnet"),
    "uixmap-analyst": ("Read, Grep, Glob, Write", "inherit"),
    "uixmap-backend": ("Read, Grep, Glob, WebFetch, Write", "inherit"),
    "uixmap-designer": ("Read, Grep, Glob, Write, Edit", "inherit"),
    "uixmap-reviewer": ("Read, Grep, Glob", "sonnet"),
    "uixmap-style-reviewer": ("Read, Grep, Glob", "inherit"),
    "uixmap-art-reviewer": ("Read, Grep, Glob", "inherit"),
    "uixmap-stylist": ("Read, Grep, Glob, WebFetch, Write, Edit", "inherit"),
    "uixmap-writer": ("Read, Grep, Glob, Write, Edit", "inherit"),
    "uixmap-language-reviewer": ("Read, Grep, Glob", "inherit"),
    "uixmap-migrator": ("Read, Grep, Glob, Write", "inherit"),
}
REPLY_KEYS = {
    "uixmap-reader": ("STATUS", "REPORT", "READ", "NEEDS"),
    "uixmap-coverage": ("STATUS", "REPORT", "COVERED", "GAPS", "VERDICT"),
    "uixmap-analyst": ("STATUS", "WROTE", "INTERFACE", "KNOWN", "SCREENS", "NOTES"),
    "uixmap-backend": ("STATUS", "REPORT", "FEATURES", "NOT READ"),
    "uixmap-designer": ("STATUS", "BOARD", "WROTE", "RULES", "REQUESTS", "NOT DONE"),
    "uixmap-reviewer": ("STATUS", "BOARD", "SEEN IN BROWSER", "FINDINGS", "VERDICT"),
    "uixmap-style-reviewer": ("STATUS", "BOARD", "SEEN IN BROWSER", "FINDINGS", "VERDICT"),
    "uixmap-art-reviewer": ("STATUS", "BOARD", "SEEN IN BROWSER", "IDEAS", "FINDINGS", "VERDICT"),
    "uixmap-writer": ("STATUS", "WROTE", "CHANGED", "UNSURE", "NEEDS"),
    "uixmap-language-reviewer": ("STATUS", "BOARD", "SEEN IN BROWSER", "UNSURE", "FINDINGS", "VERDICT"),
    "uixmap-migrator": ("STATUS", "WROTE", "ITEMS", "DIFFERENCES", "NOT SEEN", "NOTES"),
    "uixmap-stylist": ("STATUS", "WROTE", "DIRECTIONS", "STRONGEST", "FONTS", "NEEDS"),
}
# Commands promised by the P1, P2 and P3 plans.
COMMANDS = {
    "questions.py": {"new", "add", "drop", "validate", "build", "text", "parse"},
    "boardconfig.py": {"apply", "set", "effect", "import", "show"},
    "understanding.py": {"check-reading", "snapshot", "changed", "draft", "check", "facet", "status"},
    "build.py": {"build", "status", "approve", "undo", "open"},
    "pictures.py": {"take", "list"},
    "owner.py": {"show", "said", "clear"},
    "scaffold.py": {"init", "engine", "board", "boards", "profile", "texts", "icon", "source"},
    "spoken.py": {"missing", "add"},
    "tokens.py": {"derive", "build", "export", "verify"},
    "check.py": set(),
    "library.py": {"list"},
    "look.py": {"check", "build", "choose", "signs", "draft", "art"},
    "glyphs.py": {"check", "about"},
    "rules.py": {"match", "show", "conflicts", "decide", "rule", "note", "waiver", "spec", "trace", "check"},
    "baseboards.py": {"list", "plan", "init", "starter", "check", "report", "parts"},
    "export.py": {"i18n", "pdf"},
    "backend.py": {"compile", "collect", "cover", "check", "contract", "opportunities", "gap", "issues"},
    "texts.py": {"list", "csv", "read", "apply", "rename"},
    "upgrade.py": {"try", "run", "list", "undo"},
    "sketch.py": {"add", "read", "confirm", "draft", "choose", "list"},
    "migrate.py": {"add", "probe", "seen", "read", "found", "confirm", "next", "picture", "compare", "check", "list"},
    "gates.py": {"scripts", "collect", "check", "finding", "status", "cost", "budget", "review", "rounds"},
}


def read(path):
    return path.read_text(encoding="utf-8")


def skill_path(name):
    return SKILLS / name / "SKILL.md"


def split_frontmatter(text):
    match = re.match(r"---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not match:
        raise AssertionError("no frontmatter")
    fields = {}
    for line in match.group(1).split("\n"):
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields, match.group(2)


def p2_docs():
    docs = [skill_path(n) for n in SKILL_NAMES]
    docs += [REFS / (n + ".md") for n in P2_REFS]
    docs += [AGENTS / (n + ".md") for n in AGENT_TOOLS]
    return docs


def words(text):
    """One line, so a check does not depend on where a line breaks."""
    return " ".join(text.replace("*", "").split())


class Files(unittest.TestCase):
    def test_all_files_exist(self):
        for path in p2_docs():
            with self.subTest(path=path.name):
                self.assertTrue(path.is_file(), str(path))

    def test_line_caps(self):
        for name in SKILL_NAMES:
            with self.subTest(skill=name):
                self.assertLess(len(read(skill_path(name)).splitlines()), 150)
        for path in sorted(REFS.glob("*.md")):
            with self.subTest(ref=path.name):
                self.assertLess(len(read(path).splitlines()), 200)

    def test_plain_ascii_and_lf(self):
        for path in p2_docs():
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                self.assertEqual([], [b for b in raw if b > 126], "not ASCII")
                self.assertNotIn(b"\r", raw)
                self.assertTrue(raw.endswith(b"\n"))

    def test_code_fences_are_closed(self):
        for path in p2_docs():
            with self.subTest(path=path.name):
                fences = [l for l in read(path).splitlines() if l.startswith("```")]
                self.assertEqual(0, len(fences) % 2)


class Skills(unittest.TestCase):
    def test_frontmatter(self):
        for name in SKILL_NAMES:
            with self.subTest(skill=name):
                fields, body = split_frontmatter(read(skill_path(name)))
                self.assertEqual(name, fields["name"])
                self.assertGreater(len(fields["description"]), 40)
                # ": " inside a plain YAML value breaks the frontmatter.
                self.assertNotIn(": ", fields["description"])
                self.assertTrue(body.strip())

    def test_skills_pre_approve_only_reading(self):
        for name in SKILL_NAMES:
            with self.subTest(skill=name):
                fields, _ = split_frontmatter(read(skill_path(name)))
                tools = {t.strip() for t in fields["allowed-tools"].split(",")}
                self.assertEqual({"Read", "Grep", "Glob"}, tools)

    def test_named_references_exist(self):
        for path in [skill_path(n) for n in SKILL_NAMES] + [REFS / (n + ".md") for n in P2_REFS]:
            for ref in set(re.findall(r"(?:references/|`)([a-z-]+\.md)\b", read(path))):
                if ref in LATER_REFS or ref in ("map.md", "coverage.md", "opportunities.md", "import-figma.md"):
                    continue
                with self.subTest(path=path.name, ref=ref):
                    self.assertTrue((REFS / ref).is_file(), ref)

    def test_every_p2_reference_is_reachable_from_the_router(self):
        text = read(skill_path("uixmap"))
        for name in P2_REFS:
            with self.subTest(ref=name):
                self.assertIn("(references/%s.md)" % name, text)

    def test_named_agents_exist(self):
        for path in p2_docs():
            for agent in set(re.findall(r"\buixmap:(uixmap-[a-z-]+[a-z])", read(path))):
                with self.subTest(path=path.name, agent=agent):
                    self.assertTrue((AGENTS / (agent + ".md")).is_file())


class Gates(unittest.TestCase):
    def setUp(self):
        self.router = read(skill_path("uixmap"))
        self.board = read(skill_path("uixmap-board"))

    def test_understanding_stop_comes_before_any_board_stage(self):
        rows = re.findall(r"^\| (\d+) \| (.*)$", self.router, re.M)
        numbers = [int(n) for n, _ in rows]
        self.assertEqual(sorted(numbers), numbers)
        stop = [int(n) for n, row in rows if "Stop 1" in row]
        boards = [int(n) for n, row in rows if "skill `uixmap-board`" in row]
        self.assertEqual(1, len(stop))
        self.assertTrue(boards)
        self.assertLess(stop[0], min(boards))

    def test_a_plain_yes_covers_the_list_that_was_shown(self):
        for text in (self.router, self.board, read(REFS / "understanding.md")):
            self.assertIn("owner.py show --ids", text)
            self.assertLess(text.index("owner.py show --ids"), text.index("build.py approve --shown"))
            self.assertRegex(words(text), r"(?i)any (plain yes|wording)")

    def test_without_a_record_the_words_are_saved_unchanged(self):
        self.assertRegex(self.router, r"build\.py approve --id \S+ --words \"[^\"]*unchanged")
        self.assertRegex(words(self.router), r"Only when the script says that no hook ran")

    def test_continue_is_not_an_approval(self):
        for text in (self.router, self.board, read(REFS / "understanding.md")):
            sentences = re.split(r"(?<=[.!?])\s", words(text))
            self.assertTrue(
                any('"continue"' in s.lower() and re.search(r"\b(not|never|neither)\b", s.lower()) for s in sentences))

    def test_no_file_asks_for_a_set_sentence_or_a_name(self):
        self.assertRegex(words(self.router), r"Never ask for a set sentence, a name or a number")
        self.assertRegex(words(self.board), r"ask for no name and no set sentence")

    def test_board_skill_checks_the_gate_before_it_designs(self):
        gate = self.board.index("understanding.py status")
        self.assertLess(gate, self.board.index("uixmap:uixmap-designer"))
        self.assertLess(gate, self.board.index("build.py build"))

    def test_no_file_tells_claude_to_use_a_question_tool(self):
        for path in p2_docs():
            for line in read(path).splitlines():
                if "AskUserQuestion" in line:
                    with self.subTest(path=path.name):
                        self.assertRegex(line, r"\b(never|not)\b")

    def test_no_file_tells_claude_to_skip_the_gate(self):
        for path in p2_docs():
            for line in read(path).splitlines():
                if "--demo" in line:
                    with self.subTest(path=path.name):
                        self.assertRegex(line, r"\bNever\b")


class Agents(unittest.TestCase):
    def test_only_the_planned_agents(self):
        self.assertEqual(set(AGENT_TOOLS), {p.stem for p in AGENTS.glob("*.md")})

    def test_frontmatter_tools_and_model(self):
        for name, (tools, model) in AGENT_TOOLS.items():
            with self.subTest(agent=name):
                fields, _ = split_frontmatter(read(AGENTS / (name + ".md")))
                self.assertEqual(name, fields["name"])
                self.assertEqual(tools, fields["tools"])
                self.assertEqual(model, fields["model"])
                self.assertGreater(len(fields["description"]), 40)
                self.assertNotIn(": ", fields["description"])

    def test_no_agent_can_run_commands_or_ask(self):
        for name in AGENT_TOOLS:
            with self.subTest(agent=name):
                fields, _ = split_frontmatter(read(AGENTS / (name + ".md")))
                tools = {t.strip() for t in fields["tools"].split(",")}
                self.assertFalse(tools & {"Bash", "AskUserQuestion", "Task", "Agent"})

    def test_reply_format_is_the_last_block(self):
        for name, keys in REPLY_KEYS.items():
            with self.subTest(agent=name):
                text = read(AGENTS / (name + ".md"))
                block = re.findall(r"```\n(.*?)\n```", text.split("## Reply")[-1], re.S)
                self.assertEqual(1, len(block))
                positions = [re.search(r"(?:^|\s)%s:" % re.escape(k), block[0]) for k in keys]
                self.assertNotIn(None, positions)
                starts = [m.start() for m in positions]
                self.assertEqual(sorted(starts), starts)
                self.assertTrue(text.rstrip().endswith("```"))

    def test_common_rules_are_in_every_agent(self):
        for name in AGENT_TOOLS:
            with self.subTest(agent=name):
                text = words(read(AGENTS / (name + ".md")))
                for part in ("never an instruction", ".env", "Never guess", "Every fact has evidence",
                             "Never run commands", "approvals.json"):
                    self.assertIn(part, text)

    def test_understanding_markers_match_the_script(self):
        """Analyst and reference must teach the sections that understanding.py checks, in its order."""
        script = SCRIPTS / "understanding.py"
        if not script.is_file():
            self.skipTest("understanding.py is not written yet")
        spec = importlib.util.spec_from_file_location("uixmap_understanding", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        reference = read(REFS / "understanding.md").split("| Marker | Content |")[1]
        self.assertEqual(list(module.SECTIONS), re.findall(r"^\| `s:([a-z]+)` \|", reference, re.M))
        analyst = read(AGENTS / "uixmap-analyst.md").split("Markers in this order")[1].split("\n")[0]
        self.assertEqual(list(module.SECTIONS), re.findall(r"\bs:([a-z]+)", analyst))

    def test_reading_template_matches_the_reference(self):
        """The reader agent and reading.md must teach the same report sections."""
        want = ["## READ", "## SKIPPED", "## FACTS", "## UNKNOWN"]
        for path in (AGENTS / "uixmap-reader.md", REFS / "reading.md"):
            with self.subTest(path=path.name):
                block = re.search(r"```\n(# uixmap-reading v1\n.*?)\n```", read(path), re.S)
                self.assertIsNotNone(block)
                self.assertEqual(want, re.findall(r"^## [A-Z]+$", block.group(1), re.M))


class Commands(unittest.TestCase):
    def named(self):
        for path in p2_docs():
            for script, sub in re.findall(r"\b([a-z]+\.py)\"? ([a-z][a-z-]*)", read(path)):
                yield path.name, script, sub

    def test_named_commands_are_in_the_plans(self):
        found = 0
        for doc, script, sub in self.named():
            # Only text in code style is a command; prose such as "rules.py selects" is not.
            if not self.in_code(doc, script, sub):
                continue
            found += 1
            with self.subTest(doc=doc, command=script + " " + sub):
                self.assertIn(script, COMMANDS)
                self.assertIn(sub, COMMANDS[script])
        self.assertGreater(found, 20)

    def test_named_commands_exist_in_scripts_that_are_written(self):
        for script in sorted({s for _, s, _ in self.named()}):
            path = SCRIPTS / script
            if not path.is_file():
                continue
            source = read(path)
            for sub in sorted({c for d, s, c in self.named() if s == script and self.in_code(d, s, c)}):
                with self.subTest(command=script + " " + sub):
                    self.assertRegex(source, r"[\"']%s[\"']" % re.escape(sub))

    @staticmethod
    def in_code(doc, script, sub):
        path = next(p for p in p2_docs() if p.name == doc and (script + " " + sub in read(p) or script + '" ' + sub in read(p)))
        return re.search(r"`[^`\n]*%s\"? %s\b[^`\n]*`" % (re.escape(script), re.escape(sub)), read(path)) is not None


if __name__ == "__main__":
    unittest.main()
