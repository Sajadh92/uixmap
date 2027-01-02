"""texts.py: the codes of the texts, the version of a board, the table that goes out and comes back."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import p1_helpers as helpers

import texts
import uixlib

BOARD, MORE = "app/10-sample", "app/20-more"
LANGS = [{"id": "en", "label": "English", "dir": "ltr"}, {"id": "ar", "label": "العربية", "dir": "rtl"}, {"id": "tr", "label": "Türkçe", "dir": "ltr"}]
EN = {"list.title": "Orders", "list.note": "Hello {name}, \"welcome\"", "list.sum": "=1+1", "more.lead": "Two\nlines"}
AR = {"list.title": "الطلبات", "list.note": "أهلا {name}", "list.sum": "المجموع", "more.lead": "سطران"}
TR = {"list.title": "Siparişler", "list.note": "Merhaba {name}", "list.sum": "Toplam", "more.lead": "İki satır"}
REASON = "Not part of this small test project."


def screen(page):
    return {"id": "list", "label": "1 · List", "page": page, "states": [{"id": "default", "label": "Default"}],
            "notApplicable": {"loading": REASON, "empty": REASON, "error": REASON}, "roles": ["admin"]}


class Case(unittest.TestCase):
    """A project with three languages and two boards that share one text, built once."""

    @classmethod
    def setUpClass(cls):
        cls.first = os.path.realpath(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.first)
        page = lambda name: {"v": 1, "id": "app/" + name, "level": "full", "template": None, "props": {}, "parts": {}, "html": "page.html", "css": None, "js": None}
        entry = lambda name, title: {"id": name, "interface": "app", "kind": "screens", "title": title, "needs": [], "status": "wip", "version": 1, "twin": None}
        board = dict(helpers._min_files()["boards/app/10-sample/board.json"], id=MORE, step=20, title="More", screens=[screen("app/more")])
        helpers.make_min(cls.first, config={"langs": LANGS}, boards={"boards": [entry(BOARD, "Sample list"), entry(MORE, "More")]}, files={
            "data/strings.en.json": EN, "data/strings.ar.json": AR, "data/strings.tr.json": TR,
            "data/fixtures/stress.ar.json": helpers._min_files()["data/fixtures/stress.en.json"], "data/fixtures/stress.tr.json": helpers._min_files()["data/fixtures/stress.en.json"],
            "tokens/type.json": dict(helpers._min_files()["tokens/type.json"], family=dict(helpers._min_files()["tokens/type.json"]["family"], ar={"$value": ["sans-serif"]}, tr={"$value": ["sans-serif"]}),
                                     leading={k: {"$value": 1.5} for k in ("en", "ar", "tr")}),
            "pages/app/sample-list/page.html": '<main class="p-sample-list"><h1>{{t:list.title}}</h1><p>{{t:list.note}}</p><p>{{t:list.sum}}</p></main>\n',
            "boards/app/20-more/board.json": board, "pages/app/more/page.json": page("more"),
            "pages/app/more/page.html": '<main class="p-more"><h1>{{t:list.title}}</h1><p>{{t:more.lead}}</p></main>\n'})
        code, out, err = helpers.run("build", "build", "--all", "--project", cls.first)
        if code:
            raise AssertionError(out + err)

    def setUp(self):
        self.tmp = os.path.join(os.path.realpath(tempfile.mkdtemp()), "p")
        self.addCleanup(shutil.rmtree, os.path.dirname(self.tmp))
        shutil.copytree(self.first, self.tmp)
        self.project = uixlib.find_project(self.tmp)

    def table(self, boards=None, langs=None):
        return texts.make(texts.Texts(self.project), boards, langs)

    def read(self, text):
        return texts.read_table(self.project, text.encode("utf-8") if isinstance(text, str) else text)

    def strings(self, lang):
        return uixlib.read_json(self.project.path("data", "strings.%s.json" % lang))

    def put(self, lang, **keys):
        rel = self.project.path("data", "strings.%s.json" % lang)
        uixlib.write_json(rel, dict(uixlib.read_json(rel), **{k.replace("_", "."): v for k, v in keys.items()}))


class Codes(Case):
    def test_every_text_has_a_code_and_keeps_it(self):
        codes = texts.read_codes(self.project)
        self.assertEqual(codes, {"list.title": "T001", "list.note": "T002", "list.sum": "T003", "more.lead": "T004"})
        table = self.strings("en")
        del table["list.sum"]
        after = texts.ensure_codes(self.project, {"en": dict({"a.new": "New"}, **table)})
        self.assertEqual((after["a.new"], after["list.sum"], after["list.title"]), ("T005", "T003", "T001"))

    def test_a_rename_keeps_the_code(self):
        texts.rename(self.project, "list.note", "list.hello")
        self.assertEqual(texts.read_codes(self.project)["list.hello"], "T002")
        self.assertEqual([list(self.strings(lang)) [1] for lang in ("en", "ar", "tr")], ["list.hello"] * 3)
        for old, new in (("list.gone", "a.b"), ("list.hello", "list.title"), ("list.hello", "no key")):
            with self.assertRaises(texts.TextsError):
                texts.rename(self.project, old, new)

    def test_a_file_with_one_code_for_two_texts_is_refused(self):
        uixlib.write_json(self.project.path("data", "text-codes.json"), {"v": 1, "codes": {"a": "T001", "b": "T001"}})
        with self.assertRaises(texts.TextsError):
            texts.read_codes(self.project)


class Limits(unittest.TestCase):
    KEYS = ("c.desk.late", "c.desk.late-count", "c.desk.late.named", "c.desk")

    def limited(self, limits):
        return sorted(key for key in self.KEYS if texts.limit_of(limits, key) == 5)

    def test_a_limit_matches_whole_parts_between_dots(self):
        self.assertEqual(self.limited({"c.desk.late": {"chars": 5}}), ["c.desk.late", "c.desk.late.named"])
        self.assertEqual(self.limited({"c.desk.late.": {"chars": 5}}), ["c.desk.late", "c.desk.late.named"])

    def test_the_closest_limit_counts(self):
        self.assertEqual(self.limited({"c.desk": {"chars": 5}, "c.desk.late": {"chars": 90}}), ["c.desk", "c.desk.late-count"])


class Versions(unittest.TestCase):
    def test_a_new_number_only_after_the_owner_saw_the_last_one(self):
        rows = texts.next_versions({}, {"a": ("h1", 1)})
        self.assertEqual(rows["a"]["version"], 1)
        rows = texts.next_versions(rows, {"a": ("h2", 1)})
        self.assertEqual(rows["a"]["version"], 1)
        rows["a"]["shown"] = True
        self.assertEqual(texts.next_versions(rows, {"a": ("h2", 1)})["a"], {"version": 1, "design": "h2", "shown": True})
        rows = texts.next_versions(rows, {"a": ("h3", 1)})
        self.assertEqual(rows["a"], {"version": 2, "design": "h3", "shown": False})
        self.assertEqual(texts.next_versions(rows, {"a": ("h3", 5)})["a"]["version"], 5)


class RoundTrip(Case):
    def test_an_untouched_table_changes_nothing(self):
        found = self.read(self.table())
        self.assertEqual((found["changes"], found["clashes"], found["problems"], found["same"]), ([], [], [], 15))
        self.assertTrue(found["from"].startswith("UIX-Map texts 1,Sample project,boards: app/10-sample v1; app/20-more v1,languages: en ar tr"))

    def test_three_languages_and_two_boards_come_back(self):
        text = self.table().replace("الطلبات", "طلباتي").replace("İki satır", "Iki satir")
        found = self.read(text)
        self.assertEqual([(c["code"], c["lang"]) for c in found["changes"]], [("T001", "ar"), ("T004", "tr")])
        self.assertEqual([(b["id"], b["keys"]) for b in found["boards"]], [(BOARD, 1), (MORE, 2)])
        self.assertEqual(self.strings("ar"), AR)                   # reading writes nothing into the texts
        done = texts.apply(self.project)
        self.assertEqual(len(done["changed"]), 2)
        self.assertEqual(self.strings("ar"), dict(AR, **{"list.title": "طلباتي"}))
        self.assertEqual(self.strings("tr"), dict(TR, **{"more.lead": "Iki satir"}))
        self.assertEqual(self.strings("en"), EN)

    def test_chosen_boards_and_languages(self):
        lines = self.table([MORE], ["ar"]).split("\r\n")
        self.assertEqual(lines[1], "code,board,version,name,where,limit,variables,ar,check")
        self.assertEqual([line[:4] for line in lines[2:] if line[:1] == "T"], ["T001", "T004"])
        for boards, langs in ((["app/99-gone"], None), (None, ["fr"])):
            with self.assertRaises(texts.TextsError):
                self.table(boards, langs)

    def test_a_formula_is_shown_as_text_and_comes_back_as_it_was(self):
        self.assertIn(",'=1+1,", self.table())
        self.assertEqual(self.read(self.table().replace("'=1+1", "'=2+2"))["changes"][0]["new"], "=2+2")

    def test_what_table_programs_and_chats_do_to_a_file(self):
        base = "code;name;en\r\nT001;list.title;My orders\r\n"
        shapes = {"semicolons": base, "tabs": base.replace(";", "\t"), "a chat": "```csv\n%s```" % base.replace(";", ","), "a mark in front": "\ufeff" + base}
        for name, text in shapes.items():
            with self.subTest(name):
                self.assertEqual([c["new"] for c in self.read(text)["changes"]], ["My orders"])
        self.assertEqual(len(self.read(base.encode("utf-16"))["changes"]), 1)
        with self.assertRaises(texts.TextsError):
            self.read("code;name;ar\r\nT001;list.title;طلبات".encode("cp1256"))
        with self.assertRaises(texts.TextsError):
            self.read("a letter without a table")

    def test_a_text_that_changed_on_both_sides_is_a_question(self):
        text = self.table().replace("الطلبات", "طلباتي")
        self.put("ar", list_title="كل الطلبات")
        found = self.read(text)
        self.assertEqual((found["changes"], [c["code"] for c in found["clashes"]]), ([], ["T001"]))
        with self.assertRaises(texts.TextsError):
            texts.apply(self.project)
        texts.apply(self.project, take=["T001:ar"])
        self.assertEqual(self.strings("ar")["list.title"], "طلباتي")

    def test_a_cell_nobody_touched_does_not_undo_newer_work(self):
        text = self.table()
        self.put("en", list_title="All orders")
        self.assertEqual((lambda f: (f["changes"], f["clashes"]))(self.read(text)), ([], []))

    def test_what_is_not_taken(self):
        head = "code,name,en,ar\r\n"
        rows = {"variable": "T002,list.note,Hello,", "unknown": "T099,x.y,Text,", "moved": "T001,list.note,Text,", "twice": "T001,list.title,One,\r\nT001,list.title,Two,"}
        for kind, line in rows.items():
            with self.subTest(kind):
                found = self.read(head + line)
                self.assertEqual(([p["kind"] for p in found["problems"]], found["changes"]), ([kind], []))
        found = self.read(head + "T002,list.note,Hi {name} {x},")
        self.assertIn("does not know {x}", found["problems"][0]["why"])

    def test_a_line_of_another_board_is_not_taken(self):
        code = texts.Texts(self.project).codes["more.lead"]
        found = self.read("code,board,version,name,tr\n%s,%s,1,more.lead,Baska\n" % (code, BOARD))
        self.assertEqual((found["changes"], [p["kind"] for p in found["problems"]]), ([], ["elsewhere"]))
        self.assertIn(MORE, found["problems"][0]["why"])
        self.assertEqual(len(self.read("code,board,version,name,tr\n%s,%s,1,more.lead,Baska\n" % (code, MORE))["changes"]), 1)

    def test_a_bare_table_whose_lines_slipped(self):
        codes = texts.Texts(self.project).codes
        keys = ["list.title", "list.note", "list.sum", "more.lead"]
        slipped = "code,tr\n" + "".join('%s,"%s"\n' % (codes[k], TR[keys[(n + 1) % 4]]) for n, k in enumerate(keys))
        found = self.read(slipped)
        self.assertEqual((found["changes"], {p["kind"] for p in found["problems"]}), ([], {"moved"}))
        good = self.read("code,tr\n%s,Yeni\n%s,Tutar\n" % (codes["list.title"], codes["list.sum"]))
        self.assertEqual(len(good["changes"]), 2, "a short table of codes and texts is still welcome")

    def test_a_text_longer_than_its_place(self):
        some = texts.Texts(self.project)
        some.limits = {"list": {"chars": 8}, "list.note": 30}
        rows, _, _ = texts.parse("code,name,en\nT001,list.title,A long title\nT002,list.note,Hi {name} again", ["en"])
        found = texts.compare(some, rows)
        self.assertEqual(([p["kind"] for p in found["problems"]], [c["code"] for c in found["changes"]]), (["long"], ["T002"]))

    def test_an_empty_cell_deletes_nothing(self):
        found = self.read("code,name,en,ar\r\nT001,list.title,,")
        self.assertEqual((found["changes"], found["empty"]), ([], 2))

    def test_texts_that_changed_after_the_reading(self):
        self.read(self.table().replace("Siparişler", "Emirler"))
        self.put("tr", list_title="Baska")
        with self.assertRaises(texts.TextsError):
            texts.apply(self.project)
        self.assertEqual(self.strings("tr")["list.title"], "Baska")

    def test_the_command(self):
        code, out, _ = helpers.run("texts", "csv", "--boards", MORE, "--project", self.tmp)
        self.assertEqual((code, out.count("\n") > 4), (0, True))
        code, out, _ = helpers.run("texts", "read", "--from", "-", "--project", self.tmp, stdin=out.replace("Orders", "My orders"))
        self.assertIn("1 to change", out)
        code, out, err = helpers.run("texts", "apply", "--skip", "T044", "--project", self.tmp)
        self.assertEqual((code, "Traceback" in err), (2, False))
        code, out, _ = helpers.run("texts", "apply", "--project", self.tmp, "--json")
        self.assertEqual((code, json.loads(out)["changed"][0]["code"]), (0, "T001"))


class PageAndScript(Case):
    def test_the_page_makes_the_same_file(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        data = helpers.read_data(self.project.path("dist", "app--10-sample.html"))
        some = texts.Texts(self.project)
        with open(os.path.join(helpers.PLUGIN, "templates", "engine", "shell", "texts.js"), encoding="utf-8") as fh:
            code = fh.read()
        tail = """; var d = require('fs').readFileSync(0, 'utf8'); process.stdout.write(window.UIXTEXTS.csv(JSON.parse(d).project.name, window.UIXTEXTS.boardsOf(JSON.parse(d)), ['en', 'ar', 'tr'], %s));""" % json.dumps(helpers.NOW)
        done = subprocess.run([node, "-e", "global.window = { UIXHOST: {}, UIXLOOK: {} }; global.document = {};" + code + tail], input=json.dumps(data).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(done.returncode, 0, done.stderr.decode())
        self.assertEqual(done.stdout.decode("utf-8").lstrip("\ufeff"), texts.make(some, [BOARD], None))


if __name__ == "__main__":
    unittest.main()
