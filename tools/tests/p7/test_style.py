"""style.py: what a new style must keep, and the files a visitor of the repository reads."""
import sys

sys.dont_write_bytecode = True

import importlib.util
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOL = ROOT / "site/tools/style.py"


def load(site):
    spec = importlib.util.spec_from_file_location("style_tool", site / "tools/style.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


class Style(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="uixmap-style-"))
        for part in ("library", "app", "tools"):
            shutil.copytree(ROOT / "site" / part, cls.tmp / part)
        cls.tool = load(cls.tmp)
        cls.good = (ROOT / "site/library/styles/clean.css").read_text(encoding="utf-8")
        (cls.tmp / "library/styles/clean.css").unlink()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def check(self, change=lambda s: s, id="fresh"):
        path = self.tmp / "library/styles" / (id + ".css")
        css = change(self.good.replace("data-style=clean", "data-style=" + id).replace('"id":"clean","en":"Clean","ar":"نظيف"', '"id":"%s","en":"Fresh","ar":"منعش"' % id))
        path.write_text(css, encoding="utf-8")
        self.addCleanup(lambda: path.exists() and path.unlink())
        return self.tool.check(id)[0]

    def refused(self, words, change):
        must = self.check(change)
        self.assertTrue(any(words in m for m in must), "%s not in %s" % (words, must))

    def end(self, more):
        return lambda s: s.rstrip()[:-1] + more + "\n}\n"

    def test_good(self):
        self.assertEqual(self.check(), [])

    def test_all_styles_here(self):
        done = subprocess.run([sys.executable, str(TOOL), "check", "--all"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout)

    def test_no_new_class(self):
        self.refused("no component has the class .my-hero", self.end("[data-style=fresh] .my-hero{color:red}"))

    def test_not_outside_itself(self):
        self.refused("does not start with", self.end(".btn{color:red}"))
        self.refused("does not start with", self.end("[data-style=fresh] .btn,.card{color:red}"))
        self.refused("names another style", self.end("[data-style=fresh] [data-style=play] .btn{color:red}"))
        self.refused("inside one @layer", lambda s: s + "body{color:red}")

    def test_rules_that_never_work(self):
        self.refused("never works", self.end("[data-style=fresh]{[data-mode=dark] .btn{color:red}}"))
        self.refused("never works", self.end("[data-style=fresh]{[dir=rtl] .btn{color:red}}"))
        self.assertEqual(self.check(self.end("[data-style=fresh]{.btn:dir(rtl){color:red}}")), [])

    def test_nothing_is_loaded(self):
        self.refused("loads a file", self.end("[data-style=fresh] .btn{background:url(a.png)}"))
        self.refused("network", self.end("[data-style=fresh] .btn{background:url('https://x.example/a.png')}"))
        self.refused("@import", lambda s: '@import "a.css";' + s)
        self.refused("@font-face", self.end("@font-face{font-family:x;src:local(y)}"))

    def test_nothing_is_hidden_from_the_check(self):
        for bad in ("background:URL(//x.example/a.png)", 'background:image-set("//x.example/a.png" 1x)', "background:u\\72l(//x.example/a.png)"):
            self.assertTrue(any("not allowed" in m for m in self.check(self.end("[data-style=fresh] .btn{%s}" % bad))), bad)
        self.refused("position:fixed", self.end("[data-style=fresh] .btn{POSITION:FIXED}"))
        self.refused("left and right", self.end("[data-style=fresh] .btn{MARGIN-LEFT:4px}"))
        self.refused("beside the style", self.end("[data-style=fresh] ~ *{gap:0}"))
        self.refused("an #id", self.end("[data-style=fresh] #app{gap:0}"))
        self.refused("plain words", lambda s: s.replace("One white sheet", "<b>One white sheet") if "One white sheet" in s else s.replace('"idea":{"en":"', '"idea":{"en":"<b>'))
        self.refused("less than 80", lambda s: s + "/*%s*/" % ("x" * 80000))

    def test_sizes_and_fonts(self):
        self.refused("--h-control is 18px", lambda s: re.sub(r"--h-control:[^;]*;", "--h-control:18px;", s))
        self.refused("--fs-md is 8px", lambda s: re.sub(r"--fs-md:[^;]*;", "--fs-md:8px;", s))
        self.refused("two at most", lambda s: s.replace('"fonts":"Figtree:wght@400..700', '"fonts":"Rubik:wght@400..700&family=Figtree:wght@400..700'))

    def test_nothing_is_set_again_out_of_sight(self):
        self.refused("set again for the whole page", self.end("[data-style=fresh][data-style]{--ink:#ececec;--fs-md:7px}"))
        self.refused("set again for the whole page", self.end("[data-style=fresh]{&[data-style]{--ink:#ececec}}"))
        self.assertEqual(self.check(self.end("[data-style=fresh]:lang(ar){--lh:1.9}")), [])
        self.refused("--fs-md is 6px", lambda s: s.replace("[data-mode=dark]{", "[data-mode=dark]{--fs-md:6px;", 1))
        self.refused("no variable", self.end("[data-style=fresh] .btn{--p:fixed;position:var(--p)}"))

    def test_a_theme_is_not_a_style(self):
        names = ".btn,.ctl,.check,.switch,.range,.card,.item,.badge,.chip,.note,.tab,.cho-seg,.tb,.cal-day,.st-dot,.meter,.pop,.g-top"
        cut = lambda more: (lambda s: s[:s.index("/* words:")] + "}\n[data-style=fresh]{" + more + "}}")
        for only in ("color:inherit;background:#fff", "font-kerning:auto", "--x:1", "border-color:#000;outline-color:#000"):
            self.refused("it is a theme", cut(names + "{%s}" % only))
        self.assertFalse([m for m in self.check(cut(names + "{border-radius:3px}")) if "it is a theme" in m])

    def test_direction_and_words(self):
        self.refused("left and right", self.end("[data-style=fresh] .btn{margin-left:4px}"))
        self.refused("cannot be translated", self.end('[data-style=fresh] .btn::before{content:"New"}'))
        self.assertEqual(self.check(self.end('[data-style=fresh] .btn::before{content:"✓"}[data-style=fresh] .btn{justify-content:start}')), [])

    def test_contrast(self):
        self.refused("light: --ink-2 on --page", lambda s: s.replace("--ink-2:#525a66", "--ink-2:#b5bac2"))
        self.refused("light: --ink on --page", lambda s: s.replace("--ink:#14171c", "--ink:rgb(225 225 225)"))
        self.refused("cannot be measured", lambda s: s.replace("--ink:#14171c", "--ink:oklch(.9 0 0)"))
        self.refused("dark: --ink on --page", lambda s: s.replace("--ink:#f1f3f6", "--ink:#33363c"))

    def test_complete(self):
        self.refused("--accent is not set", lambda s: re.sub(r"--accent:#0b5fe0;", "", s))
        self.refused("--accent has no value for the dark theme", lambda s: re.sub(r"--accent:#74abff;", "", s))
        self.refused("scroll bar", lambda s: re.sub(r"--sb[\w-]*:[^;}]*;?", "", s))
        self.refused("it is a theme", lambda s: s[:s.index("/* words:")] + "}}" + s[s.index("/* the scroll bar"):][:0])

    def test_first_line(self):
        self.refused("no idea.ar", lambda s: re.sub(r'(One white sheet[^"]*","ar":")[^"]*', r"\1", s))
        self.refused("not written in its language", lambda s: s.replace('"ar":"منعش"', '"ar":"Fresh"'))
        self.refused("already the name", lambda s: s.replace('"en":"Fresh"', '"en":"Play"'))
        self.refused("FONTS.md", lambda s: s.replace("Figtree:wght", "Inter:wght"))
        self.refused("the first line must hold", lambda s: s.replace('"id":"fresh"', '"id":"other"'))

    def test_too_close(self):
        (self.tmp / "library/styles/clean.css").write_text(self.good, encoding="utf-8")
        self.addCleanup((self.tmp / "library/styles/clean.css").unlink)
        self.assertTrue(any("too close to Clean" in m for m in self.check()))

    def test_broken_file(self):
        self.refused("cannot be read", lambda s: s + "{")
        self.refused("the first line must hold", lambda s: s.replace('"light":true}', '"light":true'))
        for id in ("../x", "A", "my-style"):
            self.assertTrue(self.tool.check(id)[0])

    def test_new_file(self):
        self.tool.new("sample")
        path = self.tmp / "library/styles/sample.css"
        self.addCleanup(path.unlink)
        must = self.tool.check("sample")[0]
        self.assertFalse([m for m in must if "cannot be read" in m or "is not set" in m], must)
        self.assertTrue([m for m in must if "is empty" in m])
        with self.assertRaises(SystemExit):
            self.tool.new("sample")

    def test_files(self):
        one = "site/library/styles/fresh.css"
        self.assertEqual(self.tool.files([one]), 0)
        self.assertEqual(self.tool.files([one, "site/library/FONTS.md"]), 0)
        for more in ("site/library/parts/01-buttons.html", "site/library/base.css", "site/library/styles/two.css", "site/library/styles/x/y.css"):
            self.assertEqual(self.tool.files([one, more]), 1, more)


class Component(unittest.TestCase):
    """A component is there for every style, or it is refused."""
    def setUp(self):
        self.tool, lib = load(ROOT / "site"), ROOT / "site/library"
        self.old = {p.relative_to(lib).as_posix(): p.read_text(encoding="utf-8") for p in lib.rglob("*") if p.suffix in (".css", ".html")}
        self.now = dict(self.old)
        self.styles = [n for n in self.old if n.startswith("styles/")]

    def add(self, css="", body='<div class="btn-orbit"><button class="btn">{{Go|اذهب}}</button></div>'):
        self.now["parts/01-buttons.html"] += '\n<x-item id="button-orbit" en="Orbit" ar="مدار">%s</x-item>' % body
        self.now["parts/01-buttons.css"] += "\n@layer parts{.btn-orbit{%s}}" % (css or "color:var(--ink)")

    def dress(self, names):
        for name in names:
            self.now[name] += "\n@layer style{[data-style=%s] .btn-orbit{gap:4px}}" % name[7:-4]

    def judge(self):
        return self.tool.component(self.old, self.now)

    def test_nothing_new(self):
        self.assertEqual(self.judge(), ([], []))

    def test_for_all_by_the_shared_classes(self):
        self.add()
        self.assertEqual(self.judge(), (["button-orbit"], []))

    def test_for_all_dressed_in_each(self):
        self.add()
        self.dress(self.styles)
        self.assertEqual(self.judge(), (["button-orbit"], []))

    def test_for_one_style_is_refused(self):
        self.add()
        self.dress(["styles/play.css"])
        must = self.judge()[1]
        self.assertTrue(any("only in play" in m and "clean" in m for m in must), must)

    def test_one_style_left_out_is_refused(self):
        self.add()
        self.dress([n for n in self.styles if n != "styles/clean.css"])
        self.assertTrue(all(m.endswith("Missing: clean") for m in self.judge()[1]) and self.judge()[1])

    def test_with_its_own_style_is_refused(self):
        self.add()
        self.now["styles/fresh.css"] = "@layer style{[data-style=fresh]{--ink:#000}}"
        self.assertTrue(any("two pull requests" in m for m in self.judge()[1]))

    def test_a_style_named_in_the_group_is_refused(self):
        self.add()
        self.now["parts/01-buttons.css"] += "\n@layer parts{[data-style=play] .btn-orbit{gap:4px}}"
        self.assertTrue(any("names one style" in m for m in self.judge()[1]))

    def test_colours_and_sides(self):
        self.add("color:#ff0000;margin-left:4px")
        must = " ".join(self.judge()[1])
        self.assertIn("a colour of its own", must)
        self.assertIn("left or right", must)

    def test_no_way_round(self):
        self.add("display:var(--orbit,none)")
        self.now["styles/play.css"] += "\n@layer style{[data-style=play]{--orbit:flex}}"
        self.assertTrue(any("--orbit is set only in play" in m for m in self.judge()[1]))
        self.setUp()
        self.add()
        self.now["styles/play.css"] += "\n@layer style{[data-style=play] [class$=orbit]{display:none}}"
        self.assertTrue(any("only some styles" in m for m in self.judge()[1]))

    def test_an_old_rule_may_be_mended(self):
        name = next(n for n in sorted(self.old) if n.endswith("05-sliders.css"))
        self.assertIn("24px", self.old[name])
        self.now[name] = self.old[name].replace("24px", "26px")
        self.assertEqual(self.judge(), ([], []))

    def test_nothing_is_removed(self):
        self.now["parts/01-buttons.html"] = re.sub(r'<x-item id="button-main".*?</x-item>', "", self.now["parts/01-buttons.html"], flags=re.S)
        self.assertTrue(any("button-main was here" in m for m in self.judge()[1]))


class Repository(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_text(encoding="utf-8")

    def test_one_version(self):
        self.assertEqual(json.loads(self.read(".claude-plugin/marketplace.json"))["plugins"][0]["version"], json.loads(self.read("plugins/uixmap/.claude-plugin/plugin.json"))["version"])

    def test_the_page_has_no_script_that_the_site_refuses(self):
        """uixmap.com runs only the scripts named in its headers, so no element may carry one."""
        for path in (ROOT / "site/library/parts").glob("*.html"):
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"<[^>]*\son[a-z]+=", path.name)

    def test_links_to_files(self):
        for page in ("README.md", "CONTRIBUTING.md"):
            for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", self.read(page)):
                self.assertTrue((ROOT / link).exists(), "%s names %s" % (page, link))

    def test_conditions_and_script_agree(self):
        tool, page = load(ROOT / "site"), self.read("CONTRIBUTING.md")
        self.assertIn("at least %d of these %d parts" % (tool.NEEDED, len(tool.PARTS)), page)
        for part in tool.PARTS:
            self.assertIn(part, page)

    def test_numbers(self):
        """The numbers in the readme and in llms.txt are the ones that the build counts."""
        out = Path(tempfile.mkdtemp(prefix="uixmap-dist-"))
        self.addCleanup(shutil.rmtree, out, ignore_errors=True)
        done = subprocess.run([sys.executable, str(ROOT / "site/build.py"), "--out", str(out)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        text = (out / "llms.txt").read_text(encoding="utf-8")
        self.assertNotIn("{{", text)
        components, screens, looks = re.search(r"(\d+) components and (\d+) finished screens, each one drawn in (\d+) styles", text).groups()
        rules = re.search(r"(\d+) design rules", text).group(1)
        page = self.read("README.md")
        self.assertNotRegex(page, r"\d+ styles")   # a new style may not touch the readme, so the readme counts neither styles nor components
        self.assertEqual(int(looks), len(list((ROOT / "site/library/styles").glob("*.css"))))
        for words in ("about %d00 components" % round(int(components) / 100), rules + " design rules"):
            self.assertIn(words, page)


if __name__ == "__main__":
    unittest.main()
