"""The acceptance points A1 to A11 of p1-engine.md section 6, on the real plugin.

They need every P1 file: tokens.py, colour.py, scaffold.py, check.py and the engine assets.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p1_helpers as h
import uixlib

INDEX, SYSTEM, SAMPLE = "index.html", "shared--02-design-system.html", "app--10-sample.html"
FOOT = {"https://uixmap.com/"}      # the footer names UIX-Map; nothing is loaded from there
NEEDED = ["scripts/tokens.py", "scripts/colour.py", "scripts/scaffold.py", "scripts/check.py", "templates/project",
          "templates/engine/shell/host.js", "templates/engine/shell/frame.js", "templates/engine/shell/selfcheck.js",
          "templates/engine/shell/spec.js", "templates/engine/shell/map.js",
          "templates/engine/templates/system/template.js"]


class Demo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        missing = [rel for rel in NEEDED if not os.path.exists(os.path.join(h.PLUGIN, *rel.split("/")))]
        if missing:
            raise AssertionError("not there yet: %s" % ", ".join(missing))
        cls.base = tempfile.mkdtemp(prefix="uix demo ")
        cls.addClassCleanup(shutil.rmtree, cls.base, True)
        os.mkdir(os.path.join(cls.base, "demo"))
        h.make_demo(os.path.join(cls.base, "demo"))

    def setUp(self):
        self.root = os.path.join(tempfile.mkdtemp(dir=self.base), "a project")
        shutil.copytree(os.path.join(self.base, "demo"), self.root)
        self.project = uixlib.find_project(self.root)

    def path(self, *parts):
        return self.project.path(*parts)

    def tool(self, script, *args, code=0, env=None):
        got, out, err = h.run(script, *args, cwd=self.root, env=env)
        self.assertEqual(got, code, out + err)
        return out + err

    def build(self, *args, code=0):
        return json.loads(self.tool("build", "build", "--json", *args, code=code))

    def raw(self, rel):
        with open(self.path(rel), "rb") as fh:
            return fh.read()

    def pages(self):
        return {name: self.raw("dist/" + name) for name in (INDEX, SYSTEM, SAMPLE)}

    def data(self, name):
        return h.read_data(self.path("dist", name))


class AcceptanceTest(Demo):
    def test_demo_builds(self):                                         # A1
        self.assertIn("demo project: approval gate skipped", self.tool("build"))
        for raw in self.pages().values():
            text = raw.decode("utf-8")
            self.assertTrue(text.startswith("<!doctype html>\n<!-- GENERATED"))
            self.assertNotIn("__UIX_", text)
        for name in self.pages():
            data = self.data(name)
            self.assertEqual([x["id"] for x in data["langs"]], ["en", "ar", "ckb"])
            self.assertEqual([x["id"] for x in data["themes"]], ["light", "dark"])
            self.assertEqual(data["errors"], [])

    def test_demo_has_no_check_error(self):
        self.tool("build")
        self.tool("check")

    def test_token_edit_reaches_all_boards(self):                       # A2
        self.build()
        first = self.pages()
        self.assertEqual(self.build()["built"], [])
        self.assertEqual(self.pages(), first)
        ref = uixlib.read_json(self.path("tokens/semantic.json"))["themes"]["light"]["action"]["bg"]["$value"]
        ramp, step = ref.strip("{}").split(".")[1:]
        old = uixlib.read_json(self.path("tokens/primitives.json"))["color"][ramp][step]["$value"]
        r, g, b, _a = uixlib.rgba_from_hex(old)
        new = uixlib.hex_from_rgba((max(r - 3, 0), max(g - 3, 0), max(b - 3, 0), 255))
        h.edit_json(self.path("tokens/primitives.json"), lambda t: t["color"][ramp][step].update({"$value": new}))
        self.build()
        for name, raw in self.pages().items():
            self.assertNotEqual(raw, first[name])
            self.assertIn(new, raw.decode("utf-8"))
        report = uixlib.read_json(self.path("dist/changes.json"))
        self.assertEqual(len(report["boards"]), 3)
        for row in report["boards"]:
            self.assertIn("tokens", row["why"])
        self.assertIn(("action.bg", old, new), [(t["name"], t["from"], t["to"]) for t in report["tokens"]])

    def test_manual_dist_edit_fails(self):                              # A3
        self.build()
        with open(self.path("dist", INDEX), "ab") as fh:
            fh.write(b" ")
        with open(self.path("dist/questions.html"), "w", encoding="utf-8") as fh:
            fh.write("mine")
        edited = self.raw("dist/" + INDEX)
        out = self.tool("check", code=1)
        self.assertRegex(out, r"C16 error \S*dist/index\.html")
        self.assertNotIn("questions.html", out)
        self.tool("build", code=1)
        self.assertEqual(self.raw("dist/" + INDEX), edited)
        self.tool("build", "--discard-edits")
        files = uixlib.read_json(self.path("dist/.manifest.json"))["files"]
        self.assertEqual(files["dist/" + INDEX]["sha256"], uixlib.sha256_file(self.path("dist", INDEX)))
        self.assertEqual(self.raw("dist/questions.html"), b"mine")
        self.tool("check")

    # A4: one reader per format; each gives {theme or "primitives": {flat name: (r, g, b, a)}}

    def camel(self, name):
        first, *rest = re.split(r"[.-]", name)
        return first + "".join(p[:1].upper() + p[1:] for p in rest)

    def read_css(self):
        found = {"primitives": {}}
        for selector, rows, stack, _line in uixlib.css_rules(self.raw("dist/tokens/tokens.css").decode("utf-8")):
            theme = re.search(r'\[data-theme="?([\w-]+)"?\]$', selector)
            place = theme.group(1) if theme else "primitives" if selector == ":root" and not stack else None
            for prop, value, _at in rows if place else []:
                if re.fullmatch(r"#[0-9a-f]{6}([0-9a-f]{2})?", value):
                    found.setdefault(place, {})[self.camel(prop[2:])] = uixlib.rgba_from_hex(value)
        return found

    def read_blocks(self, rel, block, colour):
        """Colours of a Dart, Kotlin or Swift file: block finds "UixLight", colour finds name and value."""
        found, place = {}, None
        for line in self.raw(rel).decode("utf-8").splitlines():
            head = re.search(block, line)
            if head:
                place = head.group(1)[:1].lower() + head.group(1)[1:]
            for name, value in re.findall(colour, line):
                found.setdefault(place, {})[name] = value
        return found

    def argb(self, blocks):
        turn = lambda s: tuple(int(s[i:i + 2], 16) for i in (2, 4, 6, 0))
        return {place: {name: turn(v) for name, v in rows.items()} for place, rows in blocks.items()}

    def test_exports_agree(self):
        self.build()
        lock = uixlib.read_json(self.path("tokens/tokens.lock.json"))
        want = {theme: {self.camel(n): tuple(v) for n, v in lock["colors"][theme].items()} for theme in ("light", "dark")}
        want["primitives"] = {self.camel(n): tuple(v) for n, v in lock["primitives"].items()}
        plain = uixlib.read_json(self.path("dist/tokens/tokens.json"))
        swift = self.read_blocks("dist/tokens/Tokens.swift", r"enum Uix(\w+)",
                                 r"let (\w+) = Color\(\.sRGB, red: (\d+/255\.0, green: \d+/255\.0, blue: \d+/255\.0, opacity: \d+/255\.0)\)")
        got = {
            "tokens.css": self.read_css(),
            "tokens.json": dict({t: {self.camel(n): tuple(v) for n, v in plain["colors"][t].items()} for t in ("light", "dark")},
                                primitives={self.camel(n): tuple(v) for n, v in plain["primitives"].items()}),
            "tokens.dart": self.argb(self.read_blocks("dist/tokens/tokens.dart", r"class Uix(\w+)", r"Color (\w+) = Color\(0x([0-9A-Fa-f]{8})\)")),
            "Tokens.kt": self.argb(self.read_blocks("dist/tokens/Tokens.kt", r"object Uix(\w+)", r"val (\w+) = Color\(0x([0-9A-Fa-f]{8})\)")),
            "Tokens.swift": {place: {n: tuple(int(x) for x in re.findall(r"(\d+)/255\.0", v)) for n, v in rows.items()}
                             for place, rows in swift.items()}}
        for name, found in got.items():
            for place, colours in want.items():
                with self.subTest("%s %s" % (name, place)):
                    self.assertEqual({n: found.get(place, {}).get(n) for n in colours}, colours)
        # Tailwind for v3 is JavaScript: every literal of the lock must be in the block of its theme.
        text = self.raw("dist/tokens/tailwind.tokens.js").decode("utf-8")
        for theme in ("light", "dark"):
            start = re.search(r"""["']?%s["']?\s*:\s*\{""" % theme, text)
            self.assertTrue(start, "tailwind.tokens.js has no theme %s" % theme)
            block = text[start.end():].split("}")[0]
            literals = [uixlib.rgba_from_hex(c) for c in re.findall(r"""["'](#[0-9a-f]{6}(?:[0-9a-f]{2})?)["']""", block)]
            self.assertEqual(sorted(literals), sorted(want[theme].values()))

    def test_tailwind_css_points_at_the_tokens(self):                   # section 11
        self.build()
        text = self.raw("dist/tokens/tailwind.tokens.css").decode("utf-8")
        self.assertIn("@theme inline", text)
        self.assertFalse(re.search(r"#[0-9a-fA-F]{6}\b", uixlib.strip_css_comments(text)))
        for name, target in re.findall(r"(--[\w-]+)\s*:\s*var\((--[\w-]+)\)", text):
            self.assertNotEqual(name, target)

    def test_exports_verified_or_marked(self):                          # A5
        self.build()
        for env in (None, {"PATH": self.root}):
            lines = [line for line in self.tool("tokens", "verify", env=env).splitlines() if line.strip()]
            for line in lines:
                self.assertRegex(line, r"^[\w./]+: (checked|not checked) \(.+\)$")
            names = {line.split(":")[0].split("/")[-1]: line for line in lines}
            for name in ("tokens.css", "tailwind.tokens.css", "tailwind.tokens.js", "tokens.dart", "Tokens.kt",
                         "Tokens.swift", "tokens.json"):
                self.assertIn(name, names)
            if env:
                for name in ("tailwind.tokens.js", "tokens.dart", "Tokens.kt", "Tokens.swift"):
                    self.assertIn("not checked", names[name])

    def test_dist_is_self_contained(self):                              # A6
        self.build()
        for name in self.pages():
            page = self.raw("dist/" + name).decode("utf-8")
            whole = page + self.data(name)["frameDoc"]
            for word in ("<link", "fetch(", "XMLHttpRequest", "import(", 'type="module"', "@import"):
                self.assertNotIn(word, whole, name)
            self.assertEqual(set(re.findall(r"https?://[\w.-]+[^\s\"'<>\\)]*", whole)) - {"http://www.w3.org/2000/svg"} - FOOT - {"https://github.com/Sajadh92/uixmap/issues/new?template=rule.yml"}, set())
            for target in re.findall(r"""\b(?:src|href)=["']([^"']+)["']""", page.split('id="uix-data"')[0]):
                self.assertRegex(target, r"^(#|[\w-]+\.html$)")

    def test_bar_direction(self):                                       # A7
        self.build()
        for lang, side in (("en", "ltr"), ("ar", "rtl")):
            h.edit_json(self.path("board.config.json"), lambda c: c["project"].update(barLang=lang))
            self.build()
            head = self.raw("dist/" + SAMPLE).decode("utf-8").split("<head>")[0]
            self.assertIn('lang="%s"' % lang, head)
            self.assertIn('dir="%s"' % side, head)
            self.assertEqual(self.data(SAMPLE)["project"]["barDir"], side)

    def real_project(self):
        h.edit_json(self.path("board.config.json"), lambda c: c.update(demo=False))
        h.understanding(self.project)

    def approve(self, name, words, code=0):
        return self.tool("build", "approve", "--id", name, "--words", words, code=code)

    def test_stale_after_base_change(self):                             # A8
        self.real_project()
        self.approve("understanding/app", "Test words: I approve app")
        h.edit_json(self.path("boards/shared/02-design-system/board.json"), lambda b: b.update(profile={"part": ["colour", "type"]}))
        for name in ("shared/02-design-system", "app/10-sample"):       # an approved board needs its safety rules decided
            rows = json.loads(self.tool("rules", "match", "--board", name))["in"]
            for rule in [r["id"] for r in rows if r.get("x")]:
                self.tool("rules", "decide", "--board", name, "--rule", rule, "--status", "applied")
        self.build()
        for name in ("shared/02-design-system", "app/10-sample"):
            self.approve(name, "Test words: I approve %s" % name)

        def approved(data):
            for board in data["boards"]:
                if board["kind"] != "index":
                    board["status"] = "approved"
        h.edit_json(self.path("boards.json"), approved)
        self.assertEqual([b["effective"] for b in self.build()["boards"].values() if b["status"] == "approved"], ["approved"] * 2)
        h.edit_json(self.path("boards/shared/02-design-system/board.json"), lambda b: b["summary"].append("One more line."))
        boards = self.build()["boards"]
        self.assertIsNone(boards["app/10-sample"]["stale"])        # a line on the components board changes no page
        self.assertEqual(boards["shared/02-design-system"]["stale"], {"reason": "own"})
        report = uixlib.read_json(self.path("dist/changes.json"))
        self.assertEqual({s["id"] for s in report["stale"]}, {"shared/02-design-system"})
        h.edit_json(self.path("tokens/primitives.json"), lambda t: t["color"]["neutral"]["50"].update({"$value": "#f4f6f8"}))
        self.assertEqual(self.build()["boards"]["app/10-sample"]["stale"], {"reason": "tokens"})    # but its colours do

    def test_draft_with_errors_builds_with_banner(self):                # A9
        h.edit_json(self.path("data/strings.ar.json"), lambda s: s.pop("list.title") and None)
        self.build(code=1)
        self.assertEqual(len(self.pages()), 3)
        self.assertTrue([e for e in self.data(SAMPLE)["errors"] if e.startswith("C05 error") and "list.title" in e])
        h.edit_json(self.path("boards.json"), lambda d: d["boards"][-1].update(status="proposed"))
        self.assertTrue(self.build(code=1)["blocking"])

    def test_gate_refuses_unapproved(self):                             # A10
        self.assertIn("A demo project has nothing to approve", self.approve("understanding/app", "app is right", code=2))
        self.real_project()
        self.assertIn("refused", self.tool("build", code=4))
        self.assertEqual([n for n in os.listdir(self.path("dist")) if n.endswith(".html") and n != "index.html" and not n.startswith("start--")], [])
        self.approve("understanding/app", "Yes, go on", code=2)
        for words in ("Yes, the app is right", "موافق على تطبيق تجريبي"):
            self.approve("understanding/app", words)
            self.build()
            with open(self.path("understanding/app.md"), "a", encoding="utf-8") as fh:
                fh.write("More.\n")
            self.build(code=4)

    def test_pinned_engine_same_bytes(self):                            # A11
        self.build("--all")
        first = self.pages()
        self.tool("scaffold", "engine", "--upgrade")        # the plugin can be newer than the copy of setUpClass
        self.tool(self.path("_engine", "build.py"), "--all")
        self.assertEqual(self.pages(), first)


if __name__ == "__main__":
    unittest.main()
