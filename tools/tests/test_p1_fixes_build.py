"""Regression tests for faults an independent reviewer found in build.py, check.py and scaffold.py."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree

import p1_helpers as h
import build
import check
import scaffold
import uixlib

BOARD = "app/10-sample"
OWN = "boards/app/10-sample/board.json"


class FixCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uix fix ")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.project = h.make_min(self.tmp)

    def path(self, *parts):
        return self.project.path(*parts)

    def edit(self, rel, fn):
        h.edit_json(self.path(rel), fn)

    def tool(self, name, *args, code=0):
        done = subprocess.run([sys.executable, h.script(name)] + list(args) + ["--project", self.tmp],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        text = done.stdout.decode("utf-8")
        self.assertEqual(done.returncode, code, text)
        self.assertNotIn("Traceback", text)
        return text

    def content(self):
        source = build.Source(self.project)
        return build.Content(self.project, source, source.by_id[BOARD], uixlib.Reader(self.project), [])

    def real(self):
        self.edit("board.config.json", lambda c: c.update(demo=False))
        h.understanding(self.project)


class NewBoardTest(FixCase):
    def test_a_new_project_has_an_empty_icon_file_and_its_note(self):
        folder = os.path.join(self.tmp, "fresh")
        os.mkdir(folder)
        written = scaffold.init(folder, langs="en,ar")
        self.assertTrue({"design/brand/icons/sprite.svg", "design/brand/icons/README.md"} <= set(written))
        with open(os.path.join(folder, "design/brand/icons/sprite.svg"), encoding="utf-8") as fh:
            root = xml.etree.ElementTree.fromstring(fh.read())
        self.assertEqual((root.tag, len(root)), ("{http://www.w3.org/2000/svg}svg", 0))
        with open(os.path.join(folder, "design/brand/icons/README.md"), encoding="utf-8") as fh:
            note = fh.read()
        for word in ("data-mirror", "Licence", "Grid", "Line"):
            self.assertIn(word, note)

    def test_a_new_board_asks_for_every_facet(self):
        scaffold.new_board(self.project, "app/20-orders", "Orders")
        profile = uixlib.read_json(self.path("boards/app/20-orders/board.json"))["profile"]
        self.assertEqual(set(profile.values()), {"unknown"})
        self.assertEqual(set(profile), {"part", "job", "stakes", "shape", "volume"})


class AddBoardTest(FixCase):
    def add(self, id, *more, code=0):
        got, out, err = h.run("scaffold", "board", "--id", id, "--title", "T", "--purpose", "P", "--add", *more, "--project", self.project.root)
        self.assertEqual(got, code, out + err)
        return out + err

    def ids(self):
        return [b["id"] for b in uixlib.read_json(self.path("boards.json"))["boards"]]

    def test_the_entry_is_written_at_its_place(self):
        for id in ("app/30-c", "app/20-b", "shared/02-x", "app/05-a", "app/20-01-part"):
            self.add(id)
        self.assertEqual([i for i in self.ids() if i.startswith("app/")], ["app/05-a", BOARD, "app/20-b", "app/20-01-part", "app/30-c"])
        self.assertLess(self.ids().index("shared/02-x"), self.ids().index("app/05-a"))
        entry = [b for b in uixlib.read_json(self.path("boards.json"))["boards"] if b["id"] == "app/20-b"][0]
        self.assertEqual((entry["title"], entry["status"], entry["version"]), ("T", "todo", 1))

    def test_other_entries_stay_and_an_id_is_never_there_twice(self):
        self.edit("boards.json", lambda d: d["boards"][0].update(titles={"ar": "x"}))
        before = uixlib.read_json(self.path("boards.json"))["boards"]
        self.add("app/20-b")
        now = uixlib.read_json(self.path("boards.json"))["boards"]
        self.assertEqual([b for b in now if b["id"] != "app/20-b"], before)
        self.add("app/20-b", code=3)
        self.add("app/20-other", code=3)
        self.assertEqual(self.ids().count("app/20-b"), 1)

    def together(self, commands):
        """Runs commands at the same time. [(exit code, output)]"""
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        runs = [subprocess.Popen([sys.executable, h.script(name), *args, "--project", self.project.root], env=env, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT) for name, *args in commands]
        return [(run.communicate()[0].decode("utf-8", "replace"), run.returncode)[::-1] for run in runs]

    def test_boards_added_at_the_same_time_are_all_kept(self):
        for turn in range(6):
            ids = ["app/%d-t" % (20 + turn * 5 + n) for n in range(5)]
            done = self.together([("scaffold", "board", "--id", id, "--title", "T", "--purpose", "P", "--add") for id in ids])
            self.assertEqual([code for code, _ in done], [0] * 5, done)
            self.assertEqual(set(ids) - set(self.ids()), set(), "turn %d" % turn)
        self.assertEqual([i for i in os.listdir(self.path("understanding")) if "lock" in i], [])

    def test_one_number_is_given_once(self):
        for turn in range(4):
            done = self.together([("scaffold", "board", "--id", "app/%d-%s" % (20 + turn, name), "--title", "T", "--purpose", "P") for name in "abcde"])
            self.assertEqual(sorted(code for code, _ in done), [0, 3, 3, 3, 3], done)

    def test_a_wrong_shape_names_the_file_and_the_key(self):
        boards, sides = uixlib.read_json(self.path("boards.json")), uixlib.read_json(self.path("interfaces.json"))
        for rel, key, value, words in (
                ("boards.json", "boards", [], '"boards"'), ("boards.json", "boards", {"boards": {}}, '"boards"'), ("boards.json", "boards", {"v": 1}, '"boards"'),
                ("boards.json", "boards", {"boards": ["x"]}, '"boards[0]"'), ("boards.json", "boards", {"boards": boards["boards"] + [{"title": "x"}]}, "id"),
                ("interfaces.json", "interfaces", [], '"interfaces"'), ("interfaces.json", "interfaces", {"interfaces": [None]}, '"interfaces[0]"'),
                ("interfaces.json", "interfaces", {"interfaces": None}, '"interfaces"'), ("interfaces.json", "interfaces", {"interfaces": [{"id": 5}]}, "id")):
            uixlib.write_json(self.path("boards.json"), boards)
            uixlib.write_json(self.path("interfaces.json"), sides)
            uixlib.write_json(self.path(rel), value)
            for more in ((), ("--add",)):
                with self.subTest(rel=rel, value=value, more=more):
                    code, out, err = h.run("scaffold", "board", "--id", "app/20-b", "--title", "T", "--purpose", "P", *more, "--project", self.project.root)
                    self.assertEqual((code, err.count("\n")), (2, 1), err)
                    self.assertIn(rel, err)
                    self.assertIn(words, err)
            self.assertFalse(os.path.exists(self.path("boards/app/20-b")))
        for rel in ("boards.json", "interfaces.json"):
            uixlib.write_json(self.path("boards.json"), boards)
            uixlib.write_json(self.path("interfaces.json"), sides)
            os.unlink(self.path(rel))
            code, out, err = h.run("scaffold", "board", "--id", "app/20-b", "--title", "T", "--purpose", "P", "--project", self.project.root)
            self.assertEqual((code, err.count("\n")), (2, 1), err)
            self.assertIn(rel, err)

    def test_a_board_that_was_only_printed_can_be_added_later(self):
        scaffold.new_board(self.project, "app/20-b", "B")
        self.edit("boards/app/20-b/board.json", lambda b: b.update(summary=["mine"]))
        self.add("app/20-b")
        self.assertIn("app/20-b", self.ids())
        self.assertEqual(uixlib.read_json(self.path("boards/app/20-b/board.json"))["summary"], ["mine"])


class TokenTest(FixCase):
    def test_a_new_language_stops_the_build_and_says_what_to_add(self):
        self.tool("build")
        self.edit("board.config.json", lambda c: c["langs"].append({"id": "ar", "label": "Arabic", "dir": "rtl"}))
        self.assertTrue(build.tokens_are_new(self.project))
        text = self.tool("build", code=2)
        self.assertIn('the language "ar" has no "family.ar"', text)
        self.assertIn('the language "ar" has no "leading.ar"', text)

    def test_the_named_lines_are_enough(self):
        self.tool("build")
        self.edit("board.config.json", lambda c: c["langs"].append({"id": "ar", "label": "Arabic", "dir": "rtl"}))
        for line in build.token_gaps(self.project).split("\n"):
            group = line.split('Add it under "')[1].split('"')[0]
            value = json.loads(line.split('"%s": ' % "ar")[1].rstrip("."))
            self.edit("tokens/type.json", lambda t: t[group].update(ar=value))
        self.assertEqual(build.token_gaps(self.project), "")
        build._refresh_tokens(self.project, {}, force=False)
        self.assertFalse(build.tokens_are_new(self.project))
        self.assertIn("--type-family-ar", uixlib.Reader(self.project).text("tokens/tokens.css"))

    def test_a_new_theme_is_named(self):
        self.tool("build")
        self.edit("board.config.json", lambda c: c["themes"].append({"id": "dusk", "label": "Dusk", "kind": "dark"}))
        self.assertIn('the theme "dusk" has no colours', self.tool("build", code=2))

    def test_chrome_makes_the_tokens_new(self):
        self.edit("tokens/semantic.json", lambda s: s["themes"].update(chrome=s["themes"]["light"]))
        self.tool("build")
        self.assertFalse(build.tokens_are_new(self.project))
        self.edit("board.config.json", lambda c: c.update(chrome="dark"))
        self.assertTrue(build.tokens_are_new(self.project))
        self.tool("build")
        self.assertFalse(build.tokens_are_new(self.project))


class ApproveTest(FixCase):
    def approve(self, words, code=0):
        return self.tool("build", "approve", "--id", "understanding/app", "--words", words, code=code)

    def saved(self):
        return uixlib.read_json(self.path("approvals.json"))["approvals"]

    def test_a_good_understanding_is_approved(self):
        self.real()
        good = ("Yes, app is right", "موافق على app", "بەڵێ app باشە", "I approve app, no changes needed", "أوافق على app، لا مانع عندي",
                "app is approved, I have no comments", "oui, j'approuve app")
        for words in good:
            self.approve(words)
        self.assertEqual(len(self.saved()), len(good))

    def test_broken_files_are_refused(self):
        for name, text in (("app.profile.json", "{ broken"), ("app.profile.json", "{}"), ("app.md", "# App\n")):
            self.real()
            uixlib.write_text(self.path("understanding", name), text)
            with self.subTest(name=name, text=text):
                self.assertIn("cannot be approved", self.approve("app is right", code=1))
        self.assertEqual(self.saved(), [])

    def rules(self, *args):
        code, out, err = h.run("rules", *args, "--design", self.project.design)
        self.assertEqual(code, 0, out + err)
        return out

    def test_approvals_at_the_same_time_are_stored_or_refused(self):
        self.real()
        stored, command = 0, [sys.executable, h.script("build"), "approve", "--id", "understanding/app", "--words", "I approve app", "--project", self.tmp]
        for _ in range(4):
            runs = [subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for _ in range(5)]
            for run in runs:
                text = run.communicate()[0].decode("utf-8")
                self.assertIn(run.returncode, (0, 3), text)
                if run.returncode:
                    self.assertIn("another build is running", text)
                stored += run.returncode == 0
            self.assertEqual(len(self.saved()), stored)

    def test_a_board_in_work_needs_its_safety_rules_decided(self):
        self.real()
        self.approve("I approve app")
        self.edit("boards.json", lambda d: next(b for b in d["boards"] if b["id"] == BOARD).update(status="wip"))
        self.edit(OWN, lambda b: b.update(elements=[{"screen": "list", "element": "list", "endpoint": "-", "field": "list", "backend": "later"}]))
        self.tool("build")
        def ask(code):
            return self.tool("build", "approve", "--id", BOARD, "--words", "I approve %s" % BOARD, code=code)
        text = ask(1)
        self.assertEqual([row["id"] for row in self.saved()], ["understanding/app"])
        rows = json.loads(self.rules("match", "--board", BOARD))["in"]
        open_ = [r["id"] for r in rows if r.get("x")]
        self.assertTrue(open_)
        for rule in open_:
            self.assertRegex(text, r"\b%s\b" % rule)
        for rule in open_[1:]:
            self.rules("decide", "--board", BOARD, "--rule", rule, "--status", "applied")
        text = ask(1)
        self.assertRegex(text, r"\b%s\b" % open_[0])
        self.assertNotRegex(text, r"\b%s\b" % open_[1])
        self.rules("decide", "--board", BOARD, "--rule", open_[0], "--status", "applied")
        ask(0)
        self.assertEqual(self.saved()[-1]["id"], BOARD)

    def test_a_board_whose_rules_cannot_be_matched_is_not_approved(self):
        self.real()
        self.approve("I approve app")
        self.edit(OWN, lambda b: b.update(profile={"part": ["no-such-word"]}))
        self.tool("build", "approve", "--id", BOARD, "--words", "I approve %s" % BOARD, code=1)
        self.assertEqual(len(self.saved()), 1)

    def test_a_board_in_work_is_checked_like_a_proposed_one(self):
        self.edit(OWN, lambda b: b.update(elements=[]))
        for given, wanted in ((None, 0), ({BOARD}, 1)):
            found = [f for f in check.run(self.project, boards=[BOARD], proposed=given or ()) if f.check == "C15" and f.level == "error"]
            self.assertEqual(len(found), wanted, found)

    def test_a_refusal_or_a_question_is_no_approval(self):
        self.real()
        for words in ("No, app is wrong", "app is not right", "I don't like app", "app is right?", "لا، app غلط", "app ليس صحيحا",
                      "ما أوافق على app", "app صحيح؟", "نا، app هەڵەیە", "ne, app", "Na app",
                      "I know app, and it is noted", "app is not approved"):
            with self.subTest(words=words):
                self.assertIn("Nothing is recorded", self.approve(words, code=2))
        self.assertEqual(self.saved(), [])

    def test_a_refusing_word_in_the_name_does_not_count(self):
        self.real()
        self.edit("interfaces.json", lambda d: d["interfaces"][0].update(name="No limits"))
        self.approve("Yes, No limits is right")
        self.assertEqual(len(self.saved()), 1)


class ShapeTest(FixCase):
    def test_wrong_shapes_name_the_file(self):
        good = uixlib.read_json(self.path(OWN))
        for change, words in (({"rules": "x"}, '"rules" must be a list'), ({"motion": ["x"]}, '"motion[0]" must be an object'),
                              ({"components": ["../../../x"]}, '"components[0]" must be the name of a folder'),
                              ({"screens": {"a": 1}}, '"screens" must be a list'), ({"log": [None]}, '"log" holds an empty entry'),
                              ({"components": [["x"]]}, '"components[0]" must be a text')):
            uixlib.write_json(self.path(OWN), dict(good, **change))
            with self.subTest(change=change):
                self.assertIn("%s: %s" % (OWN, words), self.tool("build", code=2))

    def test_wrong_shapes_in_other_files(self):
        for rel, change in (("pages/app/sample-list/page.json", {"parts": "x"}), ("interfaces.json", {"interfaces": [{"id": "app", "devices": "x"}]}),
                            ("tokens/type.json", {"fonts": ["x"]})):
            before = uixlib.read_json(self.path(rel))
            uixlib.write_json(self.path(rel), dict(before, **change))
            with self.subTest(rel=rel):
                self.assertIn(rel, self.tool("build", code=2))
            uixlib.write_json(self.path(rel), before)


class LogoTest(unittest.TestCase):
    HEAD = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 9 9">'

    def clean(self, inner):
        return build.clean_svg((self.HEAD + inner + "</svg>").encode("utf-8"), "l0-")

    def test_nothing_outside_is_loaded(self):
        address = "http://x.test/p"
        for inner in ("<style>.a{fill:u\\72l(%s)}</style>", "<style>.a{fill:\\75 rl(%s)}</style>", "<style>.a{fill:image-set('%s')}</style>",
                      "<style>.a{fill:-webkit-image-set('%s' 1x)}</style>", "<style>.a{mask:src('%s')}</style>", "<style>.a{fill:url(\\2f\\2fx.test/p)}</style>",
                      "<style>.a{fill:url(//x.test/p)}</style>", "<style>.a{fill:ur/**/l(%s)}</style>", "<style>@import '%s';.a{fill:red}</style>",
                      "<style>@\\69mport '%s';</style>", "<style>@font-face{font-family:a;src:url(%s)}</style>", "<style>@media x{@import '%s';}</style>",
                      "<style>.a{--p:url(%s);fill:var(--p)}</style>", "<style>.a{background-image:url(%s)}</style>", "<style>.a{fill:&#117;rl(%s)}</style>",
                      "<path style='fill:u\\72l(%s)' d='M0 0'/>", "<path fill='url(%s)' d='M0 0'/>", "<path fill='&#x75;rl(%s)' d='M0 0'/>",
                      "<path fill='url(&quot;%s&quot;)' d='M0 0'/>", "<path cursor='url(%s)' d='M0 0'/>", "<use href='%s#a'/>", "<use xlink:href='//x.test/p#a'/>",
                      "<image href='%s' width='9' height='9'/>", "<image href='data:image/svg+xml,%s' width='9' height='9'/>", "<feImage href='%s'/>",
                      "<filter id='f'><feImage xlink:href='%s'/></filter>", "<foreignObject><img src='%s'/></foreignObject>", "<a href='%s'><path d='M0 0'/></a>",
                      "<path id='p' d='M0 0'><animate attributeName='href' to='%s'/></path>", "<use href='#p'><set attributeName='href' to='%s'/></use>",
                      "<use href='#p'><animate attributeName='xlink:href' values='%s;%s'/></use>", "<linearGradient id='g' href='%s'/>",
                      "<x:script xmlns:x='http://www.w3.org/2000/svg' href='%s'/>", "<path data-u='%s' d='M0 0'/>", "<style>.a{fill:red}/*</style><style>*/ .b{fill:url(%s)}</style>",
                      "<path filter='url(%s#f)' d='M0 0'/>", "<style>.a[id='%s']{fill:red}</style>"):
            with self.subTest(inner=inner):
                got = self.clean(inner.replace("%s", address)).lower()
                for bad in ("x.test", "//", "http", "image-set", "@import", "\\", "<animate", "<set", "foreignobject", "<script", "svg+xml"):
                    self.assertNotIn(bad, got)

    def test_nothing_runs(self):
        got = self.clean("<path onclick='a()' ONLOAD='b()' d='M0 0'/><path style='fill:expression(c())' d='M0 0'/><use href='javascript:d()'/>"
                         "<style>.a{behavior:url(#x);fill:red}</style><g><script>e()</script></g>")
        for bad in ("onclick", "onload", "a()", "b()", "c()", "d()", "e()", "javascript", "behavior"):
            self.assertNotIn(bad, got.lower())
        self.assertIn("fill:red", got)

    def test_a_normal_drawing_stays_as_it_was(self):
        got = self.clean("<defs><linearGradient id='g' gradientTransform='rotate(45 1 1)'><stop offset='0' stop-color='#0a5'/></linearGradient>"
                         "<clipPath id='c'><circle cx='4' cy='4' r='4'/></clipPath></defs><style>.a{fill:url(#g);stroke:rgba(1, 2, 3, .5)}"
                         "@media (prefers-color-scheme: dark){.a{fill:#fff}}</style><g clip-path='url(#c)' transform='translate(1,1) scale(2)'>"
                         "<path class='a' d='M0 0h9v9z' style='fill-rule:evenodd;opacity:.9'/><use xlink:href='#c'/></g>"
                         "<image href='data:image/png;base64,iVBORw0KGgo=' width='9' height='9'/><a href='https://x.test'><path d='M1 1'/></a>"
                         "<text x='1' y='2' font-family='Noto Sans, \"Noto Kufi Arabic\"'>شعار &amp; A</text>")
        for part in ('id="l0-g"', "fill:url(#l0-g)", "rgba(1, 2, 3, .5)", "rotate(45 1 1)", 'clip-path="url(#l0-c)"', "translate(1,1) scale(2)", "fill-rule:evenodd",
                     'href="#l0-c"', "data:image/png;base64,iVBORw0KGgo=", 'd="M1 1"', "شعار &amp; A", "Noto Kufi Arabic", "prefers-color-scheme"):
            self.assertIn(part, got)

    def test_a_file_that_could_hang_the_build_or_the_browser(self):
        bomb = ('<!DOCTYPE svg [<!ENTITY a "aaaaaaaaaa">' + "".join('<!ENTITY %s "%s">' % (b, ("&%s;" % a) * 10) for a, b in zip("abcdef", "bcdefg"))
                + "]>" + self.HEAD + "<text>&g;</text></svg>")
        plain = '<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" "http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">' + self.HEAD + "</svg>"
        copies = "".join("<g id='a%d'>%s</g>" % (n, ("<use href='#a%d'/>" % (n - 1)) * 10 if n else "<path d='M0 0'/>") for n in range(12))
        big = "<path d='%s'/>" % ("M0 0" * build.LOGO_LIMIT)
        for name, raw in (("utf-8", bomb.encode("utf-8")), ("utf-16", bomb.encode("utf-16")), ("utf-16 no mark", bomb.encode("utf-16-le")),
                          ("utf-32", bomb.encode("utf-32")), ("utf-7", b'<?xml version="1.0" encoding="utf-7"?>' + bomb.encode("utf-7")), ("doctype", plain.encode()),
                          ("deep", (self.HEAD + "<g>" * 5000 + "</g>" * 5000 + "</svg>").encode()), ("copies", (self.HEAD + copies + "</svg>").encode()),
                          ("style", (self.HEAD + "<style>" + "@media x{" * 40000 + "</style></svg>").encode()),
                          ("big", (self.HEAD + big + "</svg>").encode())):
            with self.subTest(name=name):
                start = time.monotonic()
                with self.assertRaises(ValueError):
                    build.clean_svg(raw, "l0-")
                self.assertLess(time.monotonic() - start, 2)

    def test_utf_16_with_a_mark_is_read(self):
        self.assertIn('d="M0 0"', build.clean_svg((self.HEAD + "<path d='M0 0'/></svg>").encode("utf-16"), "l0-"))


class RulesTest(FixCase):
    def test_a_board_never_loses_its_exceptions_in_silence(self):
        self.edit("rules/waivers.json", lambda d: d.update(waivers="x"))
        found = []
        source = build.Source(self.project)
        old, build.call_rules = build.call_rules, lambda *a: (None, "The waivers cannot be read.")
        self.addCleanup(setattr, build, "call_rules", old)
        build.Content(self.project, source, source.by_id[BOARD], uixlib.Reader(self.project), found)
        self.assertEqual([(f.level, f.board) for f in found if f.check == "R:spec"], [("error", BOARD)])
        self.assertIn("The waivers cannot be read.", found[0].message)


class HashTest(FixCase):
    def setUp(self):
        super().setUp()
        build._refresh_tokens(self.project, {}, force=False)
        self.first = self.content().hash

    def after(self, rel, fn):
        self.edit(rel, fn)
        build._refresh_tokens(self.project, {}, force=False)
        return self.content().hash

    def test_what_does_not_count(self):
        for rel, fn in (("board.config.json", lambda c: c["project"].update(barLang="ar")),
                        ("board.config.json", lambda c: c.update(answers={"x": 1}, checks={"checkAllCap": 5})),
                        ("boards.json", lambda d: d["boards"][0].update(status="proposed", version=2)),
                        (OWN, lambda b: b.update(log=[{"version": 1, "date": "2026-01-01", "text": "x"}], seen={"tool": "x"})),
                        ("data/strings.en.json", lambda s: s.update({"other.key": "Not on this board"}))):
            with self.subTest(rel=rel):
                self.assertEqual(self.after(rel, fn), self.first)

    def test_a_bar_file_of_the_project_does_not_count(self):
        uixlib.write_json(self.path("shell/bar.en.json"), {"step": "Stage"})
        self.assertEqual(self.content().hash, self.first)

    def test_what_counts(self):
        last = self.first
        for rel, fn in (("tokens/primitives.json", lambda t: t["color"]["fixed"]["white"].update({"$value": "#fefefe"})),
                        ("tokens/space.json", lambda t: t["space"]["4"].update({"$value": 18})),
                        ("board.config.json", lambda c: c["langs"][0].update(label="British English")),
                        ("data/strings.en.json", lambda s: s.update({"list.title": "All orders"})),
                        ("interfaces.json", lambda d: d["interfaces"][0].update(tech="vue")),
                        (OWN, lambda b: b["summary"].append("One more line."))):
            now = self.after(rel, fn)
            with self.subTest(rel=rel):
                self.assertNotEqual(now, last)
            last = now


class CheckTest(FixCase):
    def turns(self, marks, css, mirrors, js=None):
        """The C13 warnings of a component that draws the icon "back" in .c-chip-arrow."""
        uixlib.write_text(self.path("brand/icons/sprite.svg"), '<svg xmlns="http://www.w3.org/2000/svg">%s</svg>' % "".join(
            '<symbol id="%s"%s viewBox="0 0 24 24"/>' % (name, ' data-mirror="%s"' % mark if mark else "") for name, mark in marks.items()))
        uixlib.write_text(self.path("components/chip/component.js"), js or
                          "UIX.component('chip', function (p, ctx) { return '<b class=\"c-chip-arrow\">' + ctx.icon('back') + '</b>'; });\n")
        uixlib.write_text(self.path("components/chip/component.css"), css)
        uixlib.write_json(self.path("components/chip/meta.json"), {"v": 1, "name": "chip", "states": ["default"], "dir": {"mirrors": mirrors, "fixed": []}})
        out = h.run("check", "--json", "--project", self.project.root)[1]
        found = [f for f in json.loads(out)["findings"] if f["check"] == "C13"]
        self.assertEqual({f["level"] for f in found} - {"warning"}, set())
        return [(f["path"], f["message"]) for f in found]

    def test_what_turns_around_is_said_the_same_way_everywhere(self):
        turning, still, arrow = '[dir="rtl"] .c-chip-arrow{transform:scaleX(-1)}\n', ".c-chip-arrow{margin:0}\n", ["c-chip-arrow"]
        self.assertEqual(self.turns({"back": "yes", "clock": "no"}, turning, arrow), [])
        sprite, css, meta = "brand/icons/sprite.svg", "components/chip/component.css", "components/chip/meta.json"
        for given, paths, word in (
                (({"back": "no"}, turning, arrow), [sprite], '"back"'),
                (({"back": None, "clock": "no"}, turning, arrow), [sprite], '"back"'),
                (({"back": "yes"}, still, []), [sprite], '"back"'),
                (({"back": "maybe", "clock": "no"}, still, []), [sprite], "maybe"),
                (({"back": "yes"}, turning, []), [css], "c-chip-arrow"),
                (({"back": "no"}, still, arrow), [meta], "c-chip-arrow")):
            with self.subTest(given=given):
                found = self.turns(*given)
                self.assertEqual([path for path, _ in found], paths, found)
                self.assertIn(word, found[0][1])

    def test_notes_and_a_sprite_without_marks_are_not_compared(self):
        turning = '[dir="rtl"] .c-chip-arrow{scale:-1 1}\n'
        self.assertEqual(self.turns({"back": None}, turning, ["the arrow"]), [])

    def colours(self, code):
        uixlib.write_text(self.path("pages/app/sample-list/page.js"), code)
        return [f for f in check.run(self.project, only=["C02"]) if f.path.endswith("page.js")]

    def test_colours_that_a_script_paints(self):
        for code in ("el.style.color = '#f00';", "el.style.color='#f00'", 'el.style["background"] = on ? "red" : "";',
                     "el.style.setProperty('--x', 'rgb(1, 2, 3)');", "el.setAttribute('fill', 'red');", "pen.fillStyle = '#123456';",
                     "Object.assign(el.style, {\n  color: 'red'\n});"):
            with self.subTest(code=code):
                self.assertEqual([(f.level, f.line) for f in self.colours("var a;\n" + code + "\n")], [("error", 2)])

    def test_a_colour_that_a_condition_chooses(self):
        for code in ("el.style.color = on ? '#f00' : 'var(--text-main)';", "el.style.color = kind === 'bad' ? '#f00' : '';", "el.style.color =\n on ? '#f00' : '';",
                     "el.style.color = on\n  ? '#f00'\n  : '';", "el.style.setProperty('color', on ? '#f00' : '');", "el.style.color = pick(on) ? '#f00' : '';",
                     "el.style.setProperty('color', pick(on) ? '#f00' : '');", "var tone = on ? '#f00' : '#0f0'; el.style.color = tone;",
                     "return UIX.html`<b style=\"color:${on ? '#f00' : 'red'}\">x</b>`;"):
            with self.subTest(code=code):
                self.assertIn("#f00", " ".join(f.message for f in self.colours(code + "\n")))

    def test_what_is_no_painted_colour(self):
        for code in ("el.style.color = 'var(--text-main)';", "if (el.style.color === '#f00') go();", "location.hash = '#fab';",
                     "el.setAttribute('data-kind', 'red');", "go(on ? '#fab' : '#list');", "var kind = on ? 'red' : 'blue';",
                     "var link = on ? '#add' : '';", "el.style.display = 'block';", "/* el.style.color = '#f00' */"):
            with self.subTest(code=code):
                self.assertEqual(self.colours(code + "\n"), [])

    def test_an_edited_engine_names_its_own_repair(self):
        scaffold.install_engine(self.project)
        self.tool("build")
        with open(self.path("_engine", "build.py"), "ab") as fh:
            fh.write(b"# by hand\n")
        text = self.tool("build", code=1)
        self.assertIn("scaffold.py engine", text)
        self.assertNotIn("--discard-edits", text)


if __name__ == "__main__":
    unittest.main()
