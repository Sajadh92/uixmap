"""Checks of the P4 references and of the edits in the board skill and two agents."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

import baseboards
import build
import check
import uixlib

SKILLS = os.path.join(h.PLUGIN, "skills")
REFS = os.path.join(SKILLS, "uixmap", "references")
NAMES = ("tree", "anatomy", "gates", "components", "page-source", "board-source")
EDITED = {"board": os.path.join(SKILLS, "uixmap-board", "SKILL.md"),
          "designer": os.path.join(h.PLUGIN, "agents", "uixmap-designer.md"),
          "stylist": os.path.join(h.PLUGIN, "agents", "uixmap-stylist.md"),
          "reviewer": os.path.join(h.PLUGIN, "agents", "uixmap-reviewer.md")}
SECTORS = re.compile(r"\b(shops?|stores?|e-?commerce|restaurants?|clinics?|hospitals?|banks?|schools?|hotels?|dashboards?|crm|erp)\b", re.I)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def docs():
    return dict({n: read(os.path.join(REFS, n + ".md")) for n in NAMES}, **{n: read(p) for n, p in EDITED.items()})


class DocsTest(unittest.TestCase):
    def test_size_and_form(self):
        for name in NAMES:
            with self.subTest(ref=name):
                text = docs()[name]
                self.assertLess(len(text.splitlines()), 200)
                self.assertTrue(text.isascii() and text.endswith("\n"))
                self.assertEqual(text.count("```") % 2, 0)

    def test_no_sector_is_used_as_a_product_type(self):
        for name in NAMES:
            self.assertEqual(SECTORS.findall(docs()[name]), [], name)

    def test_named_commands_exist(self):
        helps, seen = {}, 0

        def usage(*parts):
            if parts not in helps:
                code, out, err = h.run(parts[0], *parts[1:], "--help")
                helps[parts] = out if code == 0 else ""
            return helps[parts]

        for name, text in docs().items():
            # `x.py sub --flag`, and `x.py` with `sub --flag`
            for script, rest in re.findall(r"`([a-z]+\.py)(?:` with `| )([^`\n]+)`", text):
                words = rest.split()
                parts = [script]
                while words and re.fullmatch(r"[a-z][a-z0-9-]*", words[0]):
                    parts.append(words.pop(0))
                with self.subTest(doc=name, command=" ".join(parts)):
                    seen += 1
                    self.assertTrue(usage(*parts), "no such command")
                    for flag in re.findall(r"--[a-z-]+", rest):
                        self.assertIn(flag, usage(*parts))
        self.assertGreater(seen, 15)

    def test_every_finding_is_explained(self):
        source = read(h.script("baseboards"))
        codes = sorted(set(re.findall(r'"(B\d\d)"', source)))
        self.assertEqual(codes, ["B%02d" % n for n in range(1, 21)])
        self.assertEqual(re.findall(r"^\| (B\d\d) \|", docs()["gates"], re.M), codes)

    def test_words_of_cover_files_match_the_script(self):
        text = docs()["anatomy"]
        for word in baseboards.STATUS[1:] + baseboards.SPEC_KEYS + baseboards.BRAND_BLOCKS + baseboards.BASIS + baseboards.READY:
            self.assertIn("`%s`" % word, text)

    def test_board_numbers_match_the_data(self):
        rows = re.findall(r"^\| (\d\d) \| ([^:|]+?)(?::| \|)", docs()["tree"].split("## When the others")[0], re.M)
        self.assertEqual([n for n, _ in rows], [b["slug"][:2] for b in baseboards.Contracts().boards[:9]])

    def test_named_references_exist(self):
        for name, text in docs().items():
            for ref in re.findall(r"`(?:\.\./uixmap/)?(?:references/)?([a-z-]+\.md)`", text):
                if not ref.startswith("uixmap-") and (ref not in ("project-rules.md", "opportunities.md") or name == "board"):
                    self.assertTrue(os.path.isfile(os.path.join(REFS, ref)), "%s: %s" % (name, ref))

    def test_edits_of_the_board_skill_and_the_agents(self):
        text = docs()
        self.assertLess(text["board"].index("init --board"), text["board"].index("uixmap:uixmap-designer"))
        self.assertGreater(text["board"].index("`check --board"), text["board"].index("## 6. Build and check"))
        self.assertIn("cover.json", text["designer"])
        self.assertRegex(text["stylist"], r"(?i)starter[^.]*\.[^.]*\. Redesign it")
        self.assertIn("B01 to B20", text["reviewer"])


class PageSourceTest(unittest.TestCase):
    """page-source.md says what the engine does, and its example is built and checked."""

    def setUp(self):
        self.text = docs()["page-source"]
        with open(os.path.join(h.PLUGIN, "templates", "engine", "shell", "frame.js"), encoding="utf-8") as fh:
            self.engine = fh.read()

    def section(self, number):
        return re.split(r"^## \d+\. .*$", self.text, flags=re.M)[number]

    def test_words_match_the_engine(self):
        keys = re.search(r"these keys and no others: ([^\n]+)\.", self.text).group(1)
        self.assertEqual(set(re.findall(r"`(\w+)`", keys)), set(check.PAGE_FILE))
        sets = re.search(r"`data` lists the sets this board shows, from ([^\n]+)\.", self.text).group(1)
        self.assertEqual(re.findall(r"`(\w+)`", sets), list(uixlib.STRESS_WORDS))
        knows = re.search(r"`data-when` knows ([^\n]+)", self.text).group(1)
        for axis in re.search(r"\[('state', 'role'[^\]]+)\]", self.engine).group(1).replace("'", "").split(", "):
            self.assertIn("`%s`" % axis, knows)
        cells = re.findall(r"^\| (`[^|]+) \|", self.section(3), re.M)
        names = re.findall(r"`(\w+)[(`]", " ".join(cells))
        self.assertGreater(len(names), 15)
        self.assertEqual([n for n in names if not re.search(r"\b%s: " % n, self.engine)], [])
        controls = re.search(r"\*\*Controls\.\*\*([^\n]+)", self.text).group(1)
        for tag in set(check.NATIVE_TAGS) - {"meter"}:
            self.assertIn("`%s`" % tag, controls)
        for marker in ("data-each", "data-when", "data-go", "data-act"):
            self.assertIn("`%s=" % marker, self.text)
            self.assertIn("'%s'" % marker, self.engine)

    def example(self):
        """The project of the last section: its commands, then its files."""
        folder = tempfile.mkdtemp(prefix="uixmap-page-")
        self.addCleanup(shutil.rmtree, folder, True)
        part, out = self.section(6), ""
        for line in re.search(r"```\n(scaffold.*?)\n```", part, re.S).group(1).split("\n"):
            words = [w.strip('"') for w in re.findall(r'"[^"]*"|\S+', line)]
            words = words if "--project" in words else words + ["--project", folder]
            code, out, err = h.run(words[0], *[folder if w == "." else w for w in words[1:]])
            self.assertEqual(code, 0, out + err)
        project = uixlib.find_project(folder)
        files = re.findall(r"`([\w./-]+)`\n\n```\w+\n(.*?)\n```", part, re.S)
        self.assertEqual(len(files), 5)
        for rel, body in files:
            if rel.startswith(("boards/", "data/")):
                h.edit_json(project.path(*rel.split("/")), lambda data: data.update(json.loads(body)))
            else:
                uixlib.write_text(project.path(*rel.split("/")), body + "\n")
        return folder, project

    def test_the_example_builds_and_passes_the_check(self):
        folder, project = self.example()
        for args in (("build", "build", "--all"), ("check",)):
            code, out, err = h.run(*args, "--project", folder)
            self.assertEqual(code, 0, out + err)
            self.assertRegex(out, r"errors: 0|, 0 errors")
        data = h.read_data(project.path("dist", "app--20-returns.html"))
        self.assertEqual(data["errors"], [])
        self.assertIn("api", [axis["id"] for axis in data["axes"]])

    def test_the_checks_say_what_the_reference_warns_of(self):
        folder, project = self.example()
        page, style = (project.path("pages", "app", "returns", n) for n in ("page.html", "page.css"))
        source = read(page)
        uixlib.write_text(page, source.replace("returns.title", "returns.none") + '<select></select>\n')
        uixlib.write_text(style, read(style) + ".returns{margin-left:4px;color:red}\n.c-button{opacity:1}\n")
        out = h.run("check", "--project", folder)[1]
        for code in ("C02", "C03", "C04", "C05", "C10", "C13"):
            self.assertRegex(out, r"(?m)^%s error" % code)

    def test_a_gallery_of_several_pages_is_reported_and_one_page_is_not(self):
        folder, project = self.example()
        source = read(project.path("pages", "app", "returns", "page.html"))
        block = "<section>" + "<p><b><i></i></b></p>" * 4 + "</section>\n"
        uixlib.write_text(project.path("pages", "app", "returns", "page.html"),
                          source.replace("</main>", block + block + "</main>"))
        self.assertNotIn("C03", h.run("check", "--project", folder)[1])
        shutil.copytree(project.path("pages", "app", "returns"), project.path("pages", "app", "more"))
        self.assertIn("C03 error", h.run("check", "--project", folder)[1])


def merge(old, new):
    """What "merge it into the file" means: objects key by key, lists of objects one after the other."""
    for key, value in new.items():
        if isinstance(value, dict) and isinstance(old.get(key), dict):
            merge(old[key], value)
        elif key == "pairs":
            old[key] = old[key] + value
        else:
            old[key] = value


class BoardSourceTest(unittest.TestCase):
    """board-source.md says what the scripts want, and every example in it is built and checked."""

    KINDS = {"shared/01-logo": "brand", "shared/02-design-system": "system", "app/07-texts": "texts",
             "app/08-flows": "flows", "shared/90-backend": "backend"}

    def setUp(self):
        self.text = docs()["board-source"]
        self.parts = re.split(r"^## \d+\. .*$", self.text, flags=re.M)

    def test_the_codes_are_those_of_the_script(self):
        self.assertEqual(re.findall(r"^\| (C\d\d) \|", self.parts[8], re.M), [row[0] for row in check.CHECKS])

    def test_the_words_are_those_of_the_scripts(self):
        first = set(re.findall(r"^\| `(\w+)` \|", self.parts[1], re.M))
        self.assertLessEqual(first, set(check.BOARD_FILE))
        for key in ("behaviour", "access", "motion"):
            row = re.search(r"^\| `%s` \| `(\[\{.*?\}\])`" % key, self.parts[1], re.M).group(1)
            self.assertEqual(set(json.loads(row)[0]), set(check.BOARD_FILE[key][0]))
        brand = dict(re.findall(r"^\| `(\w+)` \| (.*) \|$", self.parts[3], re.M))
        self.assertEqual(set(brand), set(check.BRAND_FILE) - {"v"})
        for key, row in brand.items():
            shape = check.BRAND_FILE[key]
            for word in (shape[0] if isinstance(shape, list) else shape) or ():
                self.assertIn("`%s`" % word, row, key)
        style = read(os.path.join(h.PLUGIN, "templates", "engine", "templates", "brand", "template.css"))
        how = re.search(r"`how`: ([^.]+)\.", brand["wrong"]).group(1)
        for word in re.findall(r"`(\w+)`", how):
            self.assertIn(word, style)
        for key in check.FLOWS_FILE["flows"][0]["steps"][0]:
            self.assertIn('"%s"' % key, self.parts[5])
        for tag in ("button", "input", "select", "textarea"):
            self.assertIn("`%s`" % tag, self.parts[8])

    def example(self):
        """The project of section 7: its commands, then every file of the reference."""
        folder = tempfile.mkdtemp(prefix="uixmap-source-")
        self.addCleanup(shutil.rmtree, folder, True)
        for line in re.search(r"```\n(scaffold.*?)\n```", self.parts[7], re.S).group(1).split("\n"):
            words = [w.strip('"') for w in re.findall(r'"[^"]*"|\S+', line)]
            words = [folder if w == "." else w for w in words]
            code, out, err = h.run(words[0], *words[1:], *(() if "--project" in words else ("--project", folder)))
            self.assertEqual(code, 0, out + err)
        project = uixlib.find_project(folder)
        files = re.findall(r"`([\w./-]+)`\n\n```\w+\n(.*?)\n```", self.text, re.S)
        texts = re.search(r"`(data/strings\.en\.json)`:\n\n```json\n(.*?)\n```", self.parts[7], re.S).groups()
        self.assertEqual(len(files), 7)
        self.assertEqual(self.text.count("```json") + self.text.count("```svg"), 8, "a file example that is not built")
        for rel, body in files + [texts]:
            path = project.path(*rel.split("/"))
            if os.path.isfile(path):
                h.edit_json(path, lambda data: merge(data, json.loads(body)))
            else:
                uixlib.write_text(path, body + "\n")
        return folder, project

    def test_every_example_builds_and_passes_the_check(self):
        folder, project = self.example()
        for args in (("build", "build", "--all"), ("check",)):
            code, out, err = h.run(*args, "--project", folder)
            self.assertEqual(code, 0, out + err)
            self.assertRegex(out, r"errors: 0|, 0 errors")
        kinds = {row["id"]: row.get("kind") for row in uixlib.read_json(project.path("boards.json"))["boards"]}
        for board, kind in self.KINDS.items():
            self.assertEqual(kinds[board], kind)
            data = h.read_data(project.path("dist", uixlib.board_stem(board) + ".html"))
            self.assertEqual(data["errors"], [], board)
        style = read(project.path("tokens", "tokens.css"))
        self.assertIn("--bg-raised:", style)

    def test_the_sections_of_the_system_board(self):
        named = sorted(set(re.findall(r"`(DS-\d\d)`", self.parts[2])))
        self.assertEqual(named, baseboards.Check(self.example()[1]).system_sections())

    def test_the_checks_say_what_the_table_warns_of(self):
        folder, project = self.example()
        h.edit_json(project.path("boards", "app", "08-flows", "flows.json"),
                    lambda data: data["flows"][0]["steps"][1].update(screen="none"))
        h.edit_json(project.path("boards", "shared", "01-logo", "brand.json"), lambda data: data.update(more=1))
        h.edit_json(project.path("tokens", "semantic.json"),
                    lambda data: data["themes"]["dark"]["bg"].pop("raised"))
        out = h.run("check", "--project", folder)[1]
        self.assertRegex(out, r"C12 error[^\n]*flows\.json")
        self.assertRegex(out, r"C12 error[^\n]*brand\.json")
        self.assertRegex(out, r"(?m)^C07 error")


class RouteTest(unittest.TestCase):
    """What the skills say about files that a person or an agent writes by hand."""

    def test_the_form_of_interfaces_json_is_valid(self):
        text = read(os.path.join(REFS, "understanding.md"))
        data = json.loads(re.search(r'`(\{"v":1,"interfaces":.*\})`', text).group(1))
        self.assertEqual(list(check.unknown_keys(data, check.SCHEMAS["interfaces.json"])), [])
        router = read(os.path.join(SKILLS, "uixmap", "SKILL.md"))
        line = next(l for l in router.split("\n") if "`interfaces.json` in stage 2" in l)
        for key in check.SCHEMAS["interfaces.json"]["interfaces"][0]:
            self.assertIn("`%s`" % key, line)
        self.assertRegex(router, r"`scaffold\.py board [^`]*--add` writes [^\n]*`boards\.json`")

    def test_the_sprite_form_draws_and_has_no_colour(self):
        body = re.search(r"```\n(<svg.*?</svg>)\n```", docs()["components"], re.S).group(1)
        self.assertEqual([(row["id"], row["mirrors"]) for row in build.sprite_icons(body)], [("arrow-back", True)])
        self.assertEqual(re.findall(r'(?:fill|stroke)="([^"]+)"', body), ["none", "currentColor"])
        self.assertIn("brand/icons/sprite.svg", docs()["components"])

    def test_the_file_of_decisions_is_stored(self):
        text = read(os.path.join(REFS, "project-rules.md"))
        rows = json.loads(re.search(r"```json\n(\[.*?\])\n```", text, re.S).group(1))
        folder = tempfile.mkdtemp(prefix="uixmap-decide-")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertEqual(h.run("scaffold", "init", "--project", folder, "--demo", "--langs", "en")[0], 0)
        project = uixlib.find_project(folder)
        uixlib.write_json(project.path("d.json"), rows)
        args = ("rules", "decide", "--board", "app/10-sample", "--from", project.path("d.json"))
        code, out, err = h.run(*args, cwd=folder)
        self.assertEqual(code, 0, out + err)
        self.assertEqual(set(uixlib.read_json(project.path("rules", "lock.json"))["rules"]), {r["rule"] for r in rows})
        uixlib.write_json(project.path("rules", "lock.json"), {"v": 1, "rules": {}})
        uixlib.write_json(project.path("d.json"), rows + [{"rule": "DT10", "status": "skipped"}])
        self.assertNotEqual(h.run(*args, cwd=folder)[0], 0)
        self.assertEqual(uixlib.read_json(project.path("rules", "lock.json"))["rules"], {}, "one wrong entry stores nothing")

    def test_a_demo_builds_and_approves_nothing(self):
        folder = tempfile.mkdtemp(prefix="uixmap-demo-")
        self.addCleanup(shutil.rmtree, folder, True)
        self.assertEqual(h.run("scaffold", "init", "--project", folder, "--demo", "--langs", "en")[0], 0)
        self.assertEqual(h.run("build", "build", "--all", "--project", folder)[0], 0)
        code, _, err = h.run("build", "approve", "--id", "app/10-sample", "--words", "I approve app/10-sample", "--project", folder)
        self.assertNotEqual(code, 0, err)
        h.edit_json(uixlib.find_project(folder).path("board.config.json"), lambda data: data.update(demo=False))
        self.assertNotEqual(h.run("build", "build", "--all", "--project", folder)[0], 0)
        text = read(os.path.join(REFS, "pipeline.md"))
        self.assertIn('`"demo": true`', text)

    def test_the_designer_gets_the_page_source(self):
        for name in ("board", "designer"):
            self.assertRegex(docs()[name], r"(?m)^SOURCE: .*board-source\.md.*page-source\.md")

    def test_the_agents_do_not_read_the_engine(self):
        for name in ("designer", "reviewer"):
            text = docs()[name]
            line = next(l for l in text.split("\n") if "Never open `_engine" in l)
            for word in ("`_engine/*.py`", "`_engine/**/*.js`", "`scripts/`", "NEEDS"):
                self.assertIn(word, line)
            self.assertRegex(text.split("## Reply")[1], r"(?m)^NEEDS:")
        reply = docs()["reviewer"].split("## Reply")[1]
        self.assertLess(reply.index("NEEDS:"), reply.index("FINDINGS:"), "gates.py reads each line below FINDINGS as a finding")

    def test_the_board_skill_names_the_commands_that_replace_own_scripts(self):
        text = docs()["board"]
        for command in ("scaffold.py boards --from", "scaffold.py profile --board", "scaffold.py texts --from",
                        "gates.py review save --board"):
            self.assertIn(command, text)
        self.assertIn("Write no script of your own", text)

    def test_files_speak_of_the_user(self):
        for folder in (SKILLS, os.path.join(h.PLUGIN, "agents")):
            for top, _, names in os.walk(folder):
                for name in names:
                    self.assertEqual(re.findall(r"\b(?:he|his|him)\b", read(os.path.join(top, name)), re.I), [], name)


if __name__ == "__main__":
    unittest.main()
