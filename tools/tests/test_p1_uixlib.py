"""Tests of the shared base (uixlib.py) and of the P1 test helpers."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import p1_helpers as h
import uixlib


class Temp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uix test ")     # every path in these tests has spaces
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def put(self, rel, content):
        path = os.path.join(self.tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as fh:
            fh.write(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path


class ProjectTest(Temp):
    def test_found_from_a_folder_and_a_file_below(self):
        project = h.make_min(self.tmp)
        deep = project.path("pages", "app", "sample-list")
        for start in (self.tmp, deep, os.path.join(deep, "page.json")):
            found = uixlib.find_project(start)
            self.assertEqual((found.root, found.design), (self.tmp, os.path.join(self.tmp, "design")))

    def test_default_start_is_the_current_folder(self):
        h.make_min(self.tmp)
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(os.path.join(self.tmp, "design"))
        self.assertTrue(os.path.samefile(uixlib.find_project().root, self.tmp))

    def test_no_marker(self):
        with self.assertRaises(uixlib.NoProject):
            uixlib.find_project(self.tmp)

    def test_other_root_name(self):
        project = h.make_min(self.tmp, root="ui boards")
        self.assertEqual(project.design, os.path.join(self.tmp, "ui boards"))
        self.assertTrue(os.path.isfile(project.path("boards.json")))

    def test_bad_marker(self):
        for text in ("{", "[]", "{}", '{"root":""}', '{"root":"."}', '{"root":"../x"}', '{"root":"/x"}', '{"root":7}'):
            self.put(".uixmap.json", text)
            with self.subTest(text), self.assertRaises(uixlib.BadJson):
                uixlib.find_project(self.tmp)

    def test_paths_stay_inside_the_design_folder(self):
        project = h.make_min(self.tmp)
        self.assertEqual(project.path("a/b", "c.css"), os.path.join(project.design, "a", "b", "c.css"))
        self.assertEqual(project.rel(project.path("a", "b.css")), "a/b.css")
        self.assertTrue(project.rel(os.path.join(self.tmp, "x")).startswith("../"))
        for bad in ("../x", "a/../../x", "/etc/x", "../design-two/x"):
            with self.subTest(bad), self.assertRaises(ValueError):
                project.path(bad)

    @unittest.skipIf(os.name == "nt", "links need extra rights on Windows")
    def test_rel_through_a_link(self):
        h.make_min(os.path.join(self.tmp, "real"))
        os.symlink(os.path.join(self.tmp, "real"), os.path.join(self.tmp, "link"))
        project = uixlib.find_project(os.path.join(self.tmp, "link"))
        self.assertEqual(project.rel(os.path.join(self.tmp, "real", "design", "boards.json")), "boards.json")

    def test_project_cannot_be_changed(self):
        project = h.make_min(self.tmp)
        with self.assertRaises(AttributeError):
            project.root = "x"

    def test_engine_folders(self):
        self.assertEqual(uixlib.assets_dir(), os.path.join(h.PLUGIN, "templates", "engine"))
        self.assertEqual(uixlib.data_dir(), os.path.join(h.PLUGIN, "data"))
        with mock.patch.dict(os.environ, {"UIXMAP_ASSETS": self.tmp}):
            self.assertEqual(uixlib.assets_dir(), self.tmp)

    def test_pinned_copy_uses_its_own_folders(self):
        engine = os.path.join(self.tmp, "_engine")
        for name in ("assets", "data"):
            os.makedirs(os.path.join(engine, name))
        shutil.copy(h.script("uixlib"), engine)
        code = "import uixlib; print(uixlib.assets_dir()); print(uixlib.data_dir())"
        out = subprocess.run([sys.executable, "-c", code], cwd=engine, stdout=subprocess.PIPE, check=True).stdout
        found = [os.path.realpath(line) for line in out.decode("utf-8").splitlines()]
        self.assertEqual(found, [os.path.realpath(os.path.join(engine, n)) for n in ("assets", "data")])
        self.assertFalse(os.path.exists(os.path.join(engine, "__pycache__")))


class FileTest(Temp):
    def test_json_round_trip(self):
        path = os.path.join(self.tmp, "new", "x.json")
        uixlib.write_json(path, {"v": 1, "b": "العربية", "a": [1]})
        with open(path, "rb") as fh:
            raw = fh.read()
        self.assertEqual(raw.decode("utf-8"), '{\n  "v": 1,\n  "b": "العربية",\n  "a": [\n    1\n  ]\n}\n')
        self.assertEqual(uixlib.read_json(path), {"v": 1, "b": "العربية", "a": [1]})

    def test_bad_json_names_the_line(self):
        for raw, line in ((b'{\n"a":1,\n"b" 2}', 3), (b'{"a":\n"\xff"}', 2), (b'{"a":NaN}', 1), (b"", 1)):
            path = self.put("bad.json", raw)
            with self.subTest(raw), self.assertRaises(uixlib.BadJson) as caught:
                uixlib.read_json(path)
            self.assertEqual((caught.exception.path, caught.exception.line), (path, line))
            self.assertTrue(caught.exception.message)

    def test_json_with_a_byte_order_mark(self):
        self.assertEqual(uixlib.read_json(self.put("x.json", b'\xef\xbb\xbf{"a":1}')), {"a": 1})

    def test_write_replaces_and_leaves_no_temp_file(self):
        path = self.put("a.txt", "old")
        uixlib.write_text(path, "new\nline\n")
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), b"new\nline\n")
        self.assertEqual(os.listdir(self.tmp), ["a.txt"])

    def test_failed_write_keeps_the_old_file(self):
        path = self.put("a.json", "old")
        with mock.patch.object(uixlib.os, "replace", side_effect=OSError("disk")), self.assertRaises(OSError):
            uixlib.write_text(path, "new")
        with self.assertRaises(ValueError):
            uixlib.write_json(path, {"a": float("nan")})
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), "old")
        self.assertEqual(os.listdir(self.tmp), ["a.json"])

    @unittest.skipIf(os.name == "nt", "file modes")
    def test_write_keeps_the_file_mode(self):
        path = self.put("a.sh", "x")
        os.chmod(path, 0o755)
        uixlib.write_text(path, "y")
        self.assertEqual(os.stat(path).st_mode & 0o777, 0o755)

    def test_hash_changes_on_a_one_byte_edit(self):
        path = self.put("a.bin", b"x" * 3000000)
        first = uixlib.sha256_file(path)
        self.assertEqual(first, uixlib.sha256_bytes(b"x" * 3000000))
        self.put("a.bin", b"x" * 2999999 + b"y")
        self.assertNotEqual(uixlib.sha256_file(path), first)

    def test_group_hash(self):
        one = uixlib.group_hash({"a": "1", "b": "2"})
        self.assertEqual(one, uixlib.group_hash({"b": "2", "a": "1"}))
        self.assertEqual(one, uixlib.sha256_bytes(b"a\x001\nb\x002\n"))
        self.assertNotEqual(one, uixlib.group_hash({"a": "2", "b": "1"}))

    def test_script_json(self):
        value = {"t": "</script><!-- & \u2028\u2029 العربية"}
        text = uixlib.script_json(value)
        self.assertIsNone(re.search("[<>&\u2028\u2029]", text))
        self.assertIn("العربية", text)
        self.assertEqual(json.loads(text), value)
        page = self.put("x.html", '<script type="application/json" id="uix-data">%s</script><p>after</p>' % text)
        self.assertEqual(h.read_data(page), value)


class ReaderTest(Temp):
    def test_records_every_read_and_lookup(self):
        project = h.make_min(self.tmp)
        reader = uixlib.Reader(project)
        self.assertEqual(reader.json("data/strings.en.json"), {"list.title": "Orders"})
        self.assertIn("p-sample-list", reader.text("pages/app/sample-list/page.css"))
        self.assertEqual(reader.bytes("./shell/note.html"), b"<p>Sample note.</p>\n")
        self.assertTrue(reader.exists("tokens"))
        self.assertFalse(reader.exists("brand/icons/sprite.svg"))
        self.assertEqual(reader.listdir("pages/app/sample-list"), ["page.css", "page.html", "page.json"])
        self.assertEqual(reader.listdir("components"), [])
        listing = reader.inputs.pop("pages/app/sample-list/?")
        self.assertRegex(listing, "^[0-9a-f]{64}$")
        files = ("data/strings.en.json", "pages/app/sample-list/page.css", "shell/note.html")
        expected = {rel: uixlib.sha256_file(project.path(rel)) for rel in files}
        expected.update({"tokens/?": "1", "brand/icons/sprite.svg/?": "0", "components/?": "0"})
        self.assertEqual(reader.inputs, expected)

    def test_listing_hash_follows_the_names(self):
        project = h.make_min(self.tmp)

        def listing():
            reader = uixlib.Reader(project)
            reader.listdir("shell")
            reader.exists("shell")
            return reader.inputs["shell/?"]
        first = listing()
        self.put("design/shell/.DS_Store", "x")
        self.assertEqual(listing(), first)
        self.put("design/shell/bar.en.json", "{}")
        self.assertNotEqual(listing(), first)

    def test_missing_and_bad_files(self):
        reader = uixlib.Reader(h.make_min(self.tmp, files={"data/x.json": '{\n"a"'}))
        with self.assertRaises(FileNotFoundError):
            reader.text("nothing.css")
        self.assertEqual(reader.inputs, {"nothing.css/?": "0"})
        with self.assertRaises(uixlib.BadJson) as caught:
            reader.json("data/x.json")
        self.assertEqual((caught.exception.path, caught.exception.line), ("data/x.json", 2))
        with self.assertRaises(ValueError):
            reader.text("../.uixmap.json")


class LockTest(Temp):
    def setUp(self):
        super().setUp()
        self.project = h.make_min(self.tmp)
        self.path = self.project.path("dist", ".build.lock")

    def test_second_build_is_refused(self):
        with uixlib.BuildLock(self.project):
            with open(self.path, encoding="ascii") as fh:
                pid, stamp, _computer = fh.read().split()
            self.assertEqual(int(pid), os.getpid())
            self.assertLess(abs(float(stamp) - time.time()), 60)
            with self.assertRaises(uixlib.LockHeld) as caught:
                with uixlib.BuildLock(self.project):
                    self.fail("two builds hold the lock")
            self.assertEqual(str(caught.exception), "another build is running (pid %d)" % os.getpid())
            self.assertTrue(os.path.exists(self.path))
        self.assertFalse(os.path.exists(self.path))

    def test_released_after_an_error(self):
        with self.assertRaises(KeyError), uixlib.BuildLock(self.project):
            raise KeyError("x")
        self.assertFalse(os.path.exists(self.path))

    def test_only_one_of_many_gets_it(self):
        count = 12
        gate, done, results = threading.Barrier(count), threading.Barrier(count), []

        def build():
            gate.wait()
            try:
                with uixlib.BuildLock(self.project):
                    results.append("held")
                    done.wait(30)
            except uixlib.LockHeld:
                results.append("refused")
                done.wait(30)
        threads = [threading.Thread(target=build) for _ in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), ["held"] + ["refused"] * (count - 1))
        self.assertFalse(os.path.exists(self.path))

    def test_age_decides(self):
        for age, free in ((60, False), (121, True)):
            uixlib.write_text(self.path, "4242 %d" % (time.time() - age))
            with self.subTest(age):
                if free:
                    with uixlib.BuildLock(self.project):
                        pass
                    self.assertFalse(os.path.exists(self.path))
                else:
                    with self.assertRaises(uixlib.LockHeld) as caught:
                        uixlib.BuildLock(self.project).__enter__()
                    self.assertEqual(caught.exception.pid, 4242)

    def test_empty_lock_uses_the_file_time(self):
        uixlib.write_text(self.path, "")
        with self.assertRaises(uixlib.LockHeld):
            uixlib.BuildLock(self.project).__enter__()
        os.utime(self.path, (time.time() - 300,) * 2)
        with uixlib.BuildLock(self.project):
            pass

    def test_a_lock_taken_over_by_another_build_stays(self):
        with uixlib.BuildLock(self.project):
            uixlib.write_text(self.path, "4242 %d" % time.time())
        self.assertTrue(os.path.exists(self.path))


class NameTest(unittest.TestCase):
    def test_board_names(self):
        self.assertEqual(uixlib.board_stem("app/10-sample"), "app--10-sample")
        self.assertEqual(uixlib.board_file({"id": "app/10-sample", "kind": "screens"}), "app--10-sample.html")
        self.assertEqual(uixlib.board_file({"id": "shared/00-index", "kind": "index"}), "index.html")

    def test_lang_dir(self):
        config = {"langs": [{"id": "ar", "dir": "ltr"}, {"id": "ckb"}]}
        found = [uixlib.lang_dir(lang, config) for lang in ("ar", "ckb", "en", "fa-IR")]
        self.assertEqual(found, ["ltr", "rtl", "ltr", "rtl"])

    def test_format_finding(self):
        one = uixlib.Finding("C02", "error", "pages/app/home/page.css", 12, "Bad colour.", "app/10-sample")
        self.assertEqual(uixlib.format_finding(one), "C02 error pages/app/home/page.css:12 Bad colour.")
        self.assertEqual(uixlib.format_finding(one._replace(line=0)), "C02 error pages/app/home/page.css Bad colour.")

    def test_hex(self):
        self.assertEqual(uixlib.rgba_from_hex("#3D6bd6"), (61, 107, 214, 255))
        for text in ("#3d6bd6", "#00000080", "#ffffff00"):
            self.assertEqual(uixlib.hex_from_rgba(uixlib.rgba_from_hex(text)), text)
        self.assertEqual(uixlib.hex_from_rgba([1, 2, 3, 255]), "#010203")
        for bad in ("#fff", "3d6bd6", "#3d6bdg", "#3d6bd6\n", None):
            with self.subTest(bad), self.assertRaises(ValueError):
                uixlib.rgba_from_hex(bad)
        for bad in ((256, 0, 0, 255), (0.5, 0, 0, 255), (1, 2)):
            with self.subTest(bad), self.assertRaises(ValueError):
                uixlib.hex_from_rgba(bad)

    def test_time(self):
        self.assertEqual((uixlib.now_iso(), uixlib.today()), (h.NOW, "2026-01-01"))
        with mock.patch.dict(os.environ):
            del os.environ["UIXMAP_NOW"]
            self.assertRegex(uixlib.now_iso(), r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")


class CssTest(unittest.TestCase):
    def rules(self, text):
        return list(uixlib.css_rules(text))

    def test_comments_keep_the_place(self):
        text = 'a{/* x\n y */color:red}\nb{content:"/* no */";background:url(//x/*y)}/* open'
        clean = uixlib.strip_css_comments(text)
        self.assertEqual(len(clean), len(text))
        self.assertEqual(clean.index("\nb"), text.index("\nb"))
        self.assertNotIn("x\n y", clean)
        self.assertNotIn("open", clean)
        self.assertIn('"/* no */"', clean)
        self.assertIn("url(//x/*y)", clean)

    def test_declarations_and_lines(self):
        text = "/* top\n*/\n.a,\n.b > c {\n  COLOR: Red;\n  margin:\n    0  auto\n}\n#face{}\n"
        self.assertEqual(self.rules(text), [
            (".a, .b > c", [("color", "Red", 5), ("margin", "0 auto", 6)], [], 3), ("#face", [], [], 9)])

    def test_at_rules(self):
        text = ('@charset "utf-8";@import url(x;y.css);\n@media (min-width:1px){\n@supports (gap: 1px){.a{gap:1px}}\n'
                '.b{gap:2px}}\n@container box (width > 1px){.c{gap:3px}}.d{gap:4px}')
        found = [(s, d[0][1], stack, line) for s, d, stack, line in self.rules(text)]
        self.assertEqual(found, [
            (".a", "1px", ["@media (min-width:1px)", "@supports (gap: 1px)"], 3),
            (".b", "2px", ["@media (min-width:1px)"], 4),
            (".c", "3px", ["@container box (width > 1px)"], 5), (".d", "4px", [], 5)])

    def test_keyframes_and_font_face(self):
        text = "@keyframes k{from{opacity:0}50%{opacity:1}}@font-face{font-family:X;src:url(data:a;base64,b)}"
        self.assertEqual(self.rules(text), [
            ("from", [("opacity", "0", 1)], ["@keyframes k"], 1), ("50%", [("opacity", "1", 1)], ["@keyframes k"], 1),
            ("@font-face", [("font-family", "X", 1), ("src", "url(data:a;base64,b)", 1)], [], 1)])

    def test_strings_and_escapes(self):
        text = '.a::before{content:"}  {;\\"";color:red}.md\\:b\\{{gap:0}.c[title="a{b"]{gap:1px}'
        self.assertEqual(self.rules(text), [
            (".a::before", [("content", '"}  {;\\""', 1), ("color", "red", 1)], [], 1),
            (".md\\:b\\{", [("gap", "0", 1)], [], 1), ('.c[title="a{b"]', [("gap", "1px", 1)], [], 1)])

    def test_custom_properties(self):
        text = ":root{--A-b: 1px;--empty:;--set:{a:b;c:d};color:red}"
        self.assertEqual(self.rules(text)[0][1],
                         [("--A-b", "1px", 1), ("--empty", "", 1), ("--set", "{a:b;c:d}", 1), ("color", "red", 1)])

    def test_nested_rules(self):
        text = ".a,.b{gap:0;&:hover{gap:1px}\n.c{gap:2px}@media print{gap:3px}color:red}"
        self.assertEqual(self.rules(text), [
            (".a,.b", [("gap", "0", 1), ("color", "red", 2)], [], 1),
            (".a:hover, .b:hover", [("gap", "1px", 1)], [], 1), (".a .c, .b .c", [("gap", "2px", 2)], [], 2),
            (".a,.b", [("gap", "3px", 2)], ["@media print"], 2)])

    def test_broken_css_does_not_hide_the_next_rule(self):
        for text in (".x{width:calc(1px;}.a{gap:0}", ".x{content:\"open\n}.a{gap:0}", "}.a{gap:0}", ".a{gap:0"):
            with self.subTest(text):
                self.assertEqual(self.rules(text)[-1][:2], (".a", [("gap", "0", text.count("\n") + 1)]))
        self.assertEqual(self.rules(""), [])


class JsTest(unittest.TestCase):
    def check(self, text, expected):
        found = uixlib.strip_js_strings_comments(text)
        self.assertEqual((len(found), found.count("\n")), (len(text), text.count("\n")))
        self.assertEqual(re.sub(" +", " ", found), expected)

    def test_strings_and_comments(self):
        self.check("a('x\\'y'); // b\nc(\"//\") /* d\ne */ f", "a(' '); \nc(\" \") \n f")

    def test_template_keeps_the_code(self):
        self.check("`a ${f({x:`b ${g} c`})} d`; h", "` ${f({x:` ${g} `})} `; h")

    def test_regular_expression_and_division(self):
        self.check("x = /['\"/]/g; y = 'q'", "x = / /g; y = ' '")
        self.check("return /a'b/.test(z)", "return / /.test(z)")
        self.check("a = b / 2; c = 'd' / e", "a = b / 2; c = ' ' / e")
        self.check("i++ / 2 + 'x'", "i++ / 2 + ' '")


class SourceTest(Temp):
    def test_skips_generated_and_outside_folders(self):
        project = h.make_min(self.tmp)
        for top in ("dist", "_engine", ".dirty", "vendor", "brand", "understanding", "backend"):
            self.put("design/%s/x.css" % top, "a{}")
        self.put("design/components/brand/x.CSS", "a{}")
        self.assertEqual(list(uixlib.iter_source_files(project, (".css",))),
                         ["components/brand/x.CSS", "pages/app/sample-list/page.css", "shell/base.css"])
        self.assertEqual(list(uixlib.iter_source_files(project, "html")),
                         ["pages/app/sample-list/page.html", "shell/note.html"])
        self.assertIn("boards.json", list(uixlib.iter_source_files(project, None)))


class ApprovalTest(Temp):
    def setUp(self):
        super().setUp()
        self.project = h.make_min(self.tmp, files={
            "understanding/app.md": "# App\n", "understanding/app.profile.json": {"v": 1}},
            interfaces={"interfaces": [{"id": "app", "name": "Sample shop", "names": {"ar": "تطبيق تجريبي"}}]})

    def ok(self, words, id="understanding/app", sha="s1"):
        entries = {"v": 1, "approvals": [{"id": id, "sha256": "s1", "words": words, "date": "2026-01-01"}]}
        return uixlib.approval(self.project, entries, id, sha) is not None

    def test_dies_when_the_file_changes(self):
        for rel in ("understanding/app.md", "understanding/app.profile.json"):
            sha = uixlib.understanding_hash(self.project, "app")
            entry = {"id": "understanding/app", "sha256": sha, "words": "Yes, app is right", "date": "2026-01-01"}
            self.assertIs(uixlib.approval(self.project, [entry], "understanding/app", sha), entry)
            with open(self.project.path(rel), "ab") as fh:
                fh.write(b" ")
            now = uixlib.understanding_hash(self.project, "app")
            self.assertNotEqual(now, sha)
            self.assertIsNone(uixlib.approval(self.project, [entry], "understanding/app", now))

    def test_understanding_hash_needs_both_files(self):
        raw = b""
        for tail in (".md", ".profile.json"):
            with open(self.project.path("understanding", "app" + tail), "rb") as fh:
                raw += fh.read()
        self.assertEqual(uixlib.understanding_hash(self.project, "app"), uixlib.sha256_bytes(raw))
        os.unlink(self.project.path("understanding", "app.profile.json"))
        self.assertIsNone(uixlib.understanding_hash(self.project, "app"))
        self.assertFalse(self.ok("app", sha=None))

    def test_sentence_names_the_interface(self):
        for words in ("I approve App.", "موافق على app", "Sample  SHOP is good", "اوافق على لتطبيق تجريبي", "ＡＰＰ ok"):
            with self.subTest(words):
                self.assertTrue(self.ok(words))
        for words in ("I approve this", "approved, go on", "the admin-app is good", "app-two is good", "كمل", "", None):
            with self.subTest(words):
                self.assertFalse(self.ok(words))

    def test_sentence_names_the_board(self):
        board = "app/10-sample"
        self.assertEqual(uixlib.names_for(self.project, board), [board, "10-sample", "Sample list"])
        for words in ("app/10-sample yes", "10-sample yes", "the sample list is good"):
            with self.subTest(words):
                self.assertTrue(self.ok(words, board))
        path = self.project.path("boards.json")
        data = uixlib.read_json(path)
        next(b for b in data["boards"] if b["id"] == board)["titles"] = {"ar": "قائمة المنتجات"}
        uixlib.write_json(path, data)
        self.assertTrue(self.ok("أوافق على قائمة المنتجات", board))
        for words in ("yes", "110-sample", "app/10-sample-two", "app"):
            with self.subTest(words):
                self.assertFalse(self.ok(words, board))

    def test_short_names_do_not_count(self):
        h.edit_json(self.project.path("interfaces.json"), lambda o: o["interfaces"][0].update(name="A", names={"ar": "م"}))
        self.assertEqual(uixlib.names_for(self.project, "understanding/app"), ["app"])

    def test_only_the_newest_entry_counts(self):
        def entry(sha, words="app"):
            return {"id": "understanding/app", "sha256": sha, "words": words}
        get = lambda rows: uixlib.approval(self.project, {"approvals": rows}, "understanding/app", "s1")
        self.assertIsNotNone(get([entry("s0"), entry("s1")]))
        self.assertIsNone(get([entry("s1"), entry("s0")]))
        self.assertIsNone(get([entry("s1"), entry("s1", "no name")]))
        self.assertIsNone(get([]))


class HelperTest(Temp):
    def test_min_project_is_whole(self):
        project = h.make_min(self.tmp)
        board = uixlib.read_json(project.path("boards/app/10-sample/board.json"))
        for screen in board["screens"]:
            self.assertTrue(os.path.isfile(project.path("pages", screen["page"], "page.json")))
        stress = uixlib.read_json(project.path("data/fixtures/stress.en.json"))
        self.assertEqual(tuple(stress), uixlib.STRESS_WORDS)

    def test_min_project_colours_reach_their_contrast(self):
        project = h.make_min(self.tmp)
        ramps = uixlib.read_json(project.path("tokens/primitives.json"))["color"]
        semantic = uixlib.read_json(project.path("tokens/semantic.json"))

        def light(name):
            node = semantic["themes"]["light"]
            for key in name.split("."):
                node = node[key]
            _, ramp, step = node["$value"].strip("{}").split(".")
            parts = [c / 255 for c in uixlib.rgba_from_hex(ramps[ramp][step]["$value"])[:3]]
            parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
            return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]
        for pair in semantic["pairs"]:
            low, high = sorted((light(pair["fg"]), light(pair["bg"])))
            with self.subTest("%s on %s" % (pair["fg"], pair["bg"])):
                self.assertGreaterEqual((high + 0.05) / (low + 0.05), pair["min"])

    def test_min_project_overrides(self):
        project = h.make_min(self.tmp, config={"demo": False}, files={"shell/note.html": None, "x.txt": "x"})
        config = uixlib.read_json(project.path("board.config.json"))
        self.assertEqual((config["demo"], config["project"]["id"]), (False, "sample"))
        self.assertFalse(os.path.exists(project.path("shell/note.html")))
        self.assertTrue(os.path.exists(project.path("x.txt")))

    def test_stand_in_assets_have_the_placeholders(self):
        assets = h.stand_in_assets(self.tmp)
        wanted = {"board.html": "TITLE BARLANG BARDIR SHELL_CSS FILTERS DATA HOST_JS",
                  "frame.html": "FRAME_CSS FONTS SPRITE FRAME_JS PARTS_JS"}
        for name, words in wanted.items():
            with open(os.path.join(assets, "shell", name), encoding="utf-8") as fh:
                text = fh.read()
            self.assertEqual(sorted(re.findall("__UIX_([A-Z_]+)__", text)), sorted(words.split()))
            self.assertEqual(text.count("\n"), 3)

    def test_run(self):
        tool = self.put("tool.py", "import os, sys\nprint(sys.stdin.read(), os.environ['UIXMAP_NOW'], sys.argv[1:])\n"
                                   "sys.exit(3)\n")
        code, out, _err = h.run(tool, "a b", stdin={"x": 1}, cwd=self.tmp)
        self.assertEqual((code, out.strip()), (3, '{"x": 1} %s [\'a b\']' % h.NOW))

    def test_plugin_json(self):
        plugin = uixlib.read_json(os.path.join(h.PLUGIN, ".claude-plugin", "plugin.json"))
        # The engine has its own number. It rises only when the files that go into _engine/ change: a new one asks every
        # project for an upgrade and sends its approved boards back to review.
        number = lambda text: tuple(int(n) for n in text.split("."))
        self.assertEqual(plugin["name"], "uixmap")
        self.assertLessEqual(number(uixlib.ENGINE_VERSION), number(plugin["version"]))
        self.assertNotIn("email", plugin["author"])


if __name__ == "__main__":
    unittest.main()
