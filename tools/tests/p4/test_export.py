"""Tests of plugins/uixmap/scripts/export.py. A small script stands in for the browser."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

import export
import uixlib

EN = {"list.title": "Orders", "list.count": "{n} of {total} orders", "form.save": "Save & close", "form.quote": "Don't say \"no\"\nnow",
      "sale.off": "50% off", "sale.left": "{n}% left", "at.sign": "@home", "gap.ends": " end "}
AR = {"list.title": "الطلبات", "list.count": "من {total} طلب: {n}", "form.save": "حفظ", "form.quote": "لا", "sale.off": "50%",
      "sale.left": "{n}%", "at.sign": "بيت", "gap.ends": "نهاية"}


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-p4-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        langs = [{"id": "en", "label": "English", "dir": "ltr"}, {"id": "ar", "label": "ar", "dir": "rtl"},
                 {"id": "ckb", "label": "ckb", "dir": "rtl"}]
        self.p = h.make_min(self.tmp, config={"langs": langs}, files={
            "data/strings.en.json": EN, "data/strings.ar.json": AR, "data/strings.ckb.json": AR})
        self.out = os.path.join(self.tmp, "out")

    def run_it(self, *args, **more):
        return h.run("export", *args, "--project", self.tmp, "--out", more.pop("out", self.out), **more)

    def i18n(self, form, *args):
        code, out, err = self.run_it("i18n", "--format", form, *args)
        self.assertEqual(code, 0, err)
        return out

    def load(self, *parts):
        with open(os.path.join(self.out, *parts), encoding="utf-8") as fh:
            return fh.read()

    def files(self):
        return sorted(os.path.relpath(os.path.join(b, n), self.out).replace(os.sep, "/") for b, _, ns in os.walk(self.out) for n in ns)


class I18nTest(Case):
    def test_json_flat(self):
        self.i18n("json-flat")
        self.assertEqual(self.files(), ["ar.json", "ckb.json", "en.json"])
        self.assertEqual(json.loads(self.load("en.json")), EN)
        self.assertEqual(json.loads(self.load("ar.json")), AR)

    def test_json_nested(self):
        self.i18n("json-nested", "--lang", "en")
        self.assertEqual(self.files(), ["en.json"])
        found = {}

        def walk(node, at):
            for key, value in node.items():
                walk(value, at + [key]) if isinstance(value, dict) else found.update({".".join(at + [key]): value})
        walk(json.loads(self.load("en.json")), [])
        self.assertEqual(found, EN)

    def test_json_nested_says_when_a_text_is_also_a_group(self):
        for more in ({"list": "x"}, {"list.title.big": "x"}):
            uixlib.write_json(self.p.path("data/strings.en.json"), dict(EN, **more))
            code, _, err = self.run_it("i18n", "--format", "json-nested")
            self.assertEqual(code, 1)
            self.assertIn("json-flat", err)
        self.assertFalse(os.path.exists(self.out))

    def test_arb(self):
        self.i18n("arb")
        self.assertEqual(self.files(), ["app_ar.arb", "app_ckb.arb", "app_en.arb"])
        data = json.loads(self.load("app_en.arb"))
        self.assertEqual(data["@@locale"], "en")
        texts = {k: v for k, v in data.items() if not k.startswith("@")}
        self.assertTrue(all(re.fullmatch(r"[a-z][A-Za-z0-9]*", k) for k in texts))      # a method name in Dart
        self.assertEqual({data["@" + k]["x-key"]: v for k, v in texts.items()}, EN)     # every key, one to one
        self.assertEqual(data["@listCount"]["placeholders"], {"n": {}, "total": {}})

    def test_android(self):
        out = self.i18n("android-xml")
        self.assertEqual(self.files(), ["values-ar/strings.xml", "values-b+ckb/strings.xml", "values/strings.xml"])
        rows = {r.get("name"): r for r in ET.fromstring(self.load("values", "strings.xml").encode()).findall("string")}
        self.assertEqual(set(rows), {k.replace(".", "_") for k in EN})
        self.assertEqual(rows["list_count"].text, "%1$s of %2$s orders")
        self.assertEqual(rows["form_save"].text, "Save & close")
        self.assertEqual(rows["form_quote"].text, "Don\\'t say \\\"no\\\"\\nnow")
        self.assertEqual((rows["sale_off"].text, rows["sale_off"].get("formatted")), ("50% off", "false"))
        self.assertEqual(rows["sale_left"].text, "%1$s%% left")
        self.assertEqual((rows["at_sign"].text, rows["gap_ends"].text), ("\\@home", '" end "'))
        arabic = ET.fromstring(self.load("values-ar", "strings.xml").encode())
        self.assertIn("من %2$s طلب: %1$s", [r.text for r in arabic])        # the number follows the variable, not the place
        self.assertIn("list.count: {n} -> %1$s", out)
        self.assertIn("Plural forms are not converted", out)

    def test_ios(self):
        self.i18n("ios-strings")
        self.assertEqual(self.files(), ["%s.lproj/Localizable.strings" % lang for lang in ("ar", "ckb", "en")])
        lines = self.load("en.lproj", "Localizable.strings").splitlines()
        self.assertEqual(len(lines), len(EN))
        self.assertIn('"sale.left" = "%@%% left";', lines)
        self.assertIn('"list.count" = "%1$@ of %2$@ orders";', lines)
        self.assertIn('"form.quote" = "Don\'t say \\"no\\"\\nnow";', lines)

    def test_a_character_that_breaks_the_file_is_refused_with_its_key(self):
        def refused(form, lang, strings, key):
            with open(self.p.path("data/strings.%s.json" % lang), "w", encoding="utf-8") as fh:
                json.dump(strings, fh)          # "\\u0007" and "\\ud800", as a person would have them in the file
            code, out, err = self.run_it("i18n", "--format", form)
            self.assertEqual((code, out), (2, ""), (form, key))
            self.assertIn("strings.%s.json" % lang, err)
            self.assertIn(key, err)
            self.assertNotIn("Traceback", err)
            self.assertFalse(os.path.exists(self.out), "nothing is written, also not for the good languages")
            uixlib.write_json(self.p.path("data/strings.%s.json" % lang), AR)
        for char in "\x00\x07\x0b\x0c\x1b\x1f\ufffe\uffff":
            refused("android-xml", "ar", dict(AR, **{"form.save": "a%sb" % char}), "form.save")
        for form in export.FORMATS:         # half of a pair cannot be written as UTF-8 in any format
            refused(form, "ckb", dict(AR, **{"form.save": "a\ud800b"}), "form.save")
        for form in ("json-flat", "json-nested", "arb", "ios-strings"):
            refused(form, "ckb", dict(AR, **{"bad.\udfffkey": "text"}), "bad.")

    def test_a_control_character_is_safe_where_the_format_can_hold_it(self):
        text = "a\x07\tb"
        uixlib.write_json(self.p.path("data/strings.en.json"), dict(EN, **{"form.save": text}))
        self.i18n("json-flat", "--lang", "en")
        self.assertEqual(json.loads(self.load("en.json"))["form.save"], text)
        self.i18n("arb", "--lang", "en")
        self.assertEqual(json.loads(self.load("app_en.arb"))["formSave"], text)
        self.i18n("android-xml", "--lang", "ar")        # the text with the character is not in this file

    def test_android_keeps_tabs_and_line_ends(self):
        uixlib.write_json(self.p.path("data/strings.en.json"), dict(EN, **{"form.save": "a\tb\r\nc"}))
        self.i18n("android-xml", "--lang", "en")
        rows = {r.get("name"): r.text for r in ET.fromstring(self.load("values", "strings.xml").encode()).findall("string")}
        self.assertEqual(rows["form_save"], "a\\tb\\nc")

    def test_a_file_of_a_wrong_shape_is_exit_2(self):
        for rel, value in (("data/strings.ar.json", ["x"]), ("board.config.json", ["x"]), ("board.config.json", {"langs": ["en"]}),
                           ("board.config.json", {"langs": [{"id": 5}]})):
            good = uixlib.read_json(self.p.path(rel))
            uixlib.write_json(self.p.path(rel), value)
            code, _, err = self.run_it("i18n", "--format", "arb")
            self.assertEqual(code, 2, err)
            self.assertIn(rel, err)
            uixlib.write_json(self.p.path(rel), good)
        for value in ([5], {"boards": [5]}, {"boards": 5}):
            uixlib.write_json(self.p.path("boards.json"), value)
            code, _, err = self.run_it("pdf", "--board", "app/10-sample", "--browser", "none")
            self.assertEqual(code, 2, err)
            self.assertNotIn("Traceback", err)

    def test_missing_text_is_said_and_left_out(self):
        uixlib.write_json(self.p.path("data/strings.ar.json"), dict(AR, **{"form.save": ""}))
        out = self.i18n("json-flat")
        self.assertNotIn("form.save", json.loads(self.load("ar.json")))
        self.assertIn('no text in "ar", left out: form.save', out)

    def test_two_keys_with_one_name(self):
        uixlib.write_json(self.p.path("data/strings.en.json"), {"a.b": "1", "a_b": "2"})
        code, _, err = self.run_it("i18n", "--format", "android-xml")
        self.assertEqual(code, 1)
        self.assertIn('"a.b" and "a_b"', err)

    def test_dist_is_refused(self):
        for out in (self.p.path("dist"), self.p.path("dist", "texts"), self.p.path("data", "..", "dist", "x")):
            code, _, err = self.run_it("i18n", "--format", "json-flat", out=out)
            self.assertEqual(code, 3, err)
        self.assertFalse(os.path.exists(self.p.path("dist")))

    def test_wrong_arguments(self):
        self.assertEqual(self.run_it("i18n", "--format", "json-flat", "--lang", "fr")[0], 2)
        self.assertEqual(self.run_it("i18n", "--format", "yaml")[0], 2)


@unittest.skipIf(os.name == "nt", "the stand-in browser is a shell script")
class PdfTest(Case):
    def setUp(self):
        super().setUp()
        uixlib.write_text(self.p.path("dist/app--10-sample.html"), '<button id="wb-print"></button>\n')

    def browser(self, body):
        path = os.path.join(self.tmp, "browser")
        uixlib.write_text(path, "#!/bin/sh\necho \"$@\" > '%s/args'\nfor a in \"$@\"; do case \"$a\" in --print-to-pdf=*) "
                                "out=${a#--print-to-pdf=};; esac; done\n%s\n" % (self.tmp, body))
        os.chmod(path, 0o755)
        return path

    def pdf(self, *args):
        return self.run_it("pdf", "--board", "app/10-sample", *args)

    def test_without_a_browser(self):
        code, out, err = self.pdf("--browser", "none")
        self.assertEqual((code, out), (3, ""))
        self.assertIn(self.p.path("dist/app--10-sample.html") + "?print=1", err)
        self.assertIn("Open it in a browser and use Print, Save as PDF.", err)
        self.assertFalse(os.path.exists(self.out))

    def test_a_browser_that_does_not_end_is_stopped(self):
        path = self.browser("printf '%%PDF-1.4\\n%%%%EOF\\n' > \"$out\"\necho $$ > '" + self.tmp + "/pid'\nsleep 120")
        start = time.monotonic()
        code, out, err = self.pdf("--browser", path)
        self.assertEqual(code, 0, err)
        self.assertLess(time.monotonic() - start, 30)
        self.assertEqual(self.files(), ["app--10-sample.pdf"])
        with open(os.path.join(self.tmp, "pid")) as fh:
            pid = int(fh.read())
        with self.assertRaises(ProcessLookupError):
            os.kill(pid, 0)
        with open(os.path.join(self.tmp, "args")) as fh:
            args = fh.read()
        for part in ("--headless=new", "--no-pdf-header-footer", "file://", "?print=1"):
            self.assertIn(part, args)
        profile = re.search(r"--user-data-dir=(\S+)", args).group(1)
        self.assertFalse(os.path.exists(profile))
        self.assertIn('not approved. Its status is "wip"', out)

    def test_no_pdf_is_never_called_done(self):
        uixlib.write_text(os.path.join(self.out, "app--10-sample.pdf"), "old")
        for body in ("exit 0", "exit 7", "printf 'not a pdf' > \"$out\"", "printf '%%PDF-1.4 cut' > \"$out\""):
            code, out, err = self.pdf("--browser", self.browser(body))
            self.assertEqual((code, out), (1, ""), body)
            self.assertIn("no PDF", err)
        self.assertEqual(self.load("app--10-sample.pdf"), "old")
        self.assertEqual(self.files(), ["app--10-sample.pdf"])

    def test_time_limit(self):
        code, _, err = self.pdf("--browser", self.browser("sleep 60"), "--timeout", "1")
        self.assertEqual(code, 1)
        self.assertIn("1 seconds", err)

    def test_wrong_arguments(self):
        self.assertEqual(self.pdf("--browser", "/no/such/browser")[0], 2)
        self.assertEqual(self.run_it("pdf", "--board", "app/99-x")[0], 2)
        self.assertEqual(self.run_it("pdf", "--board", "app/10-sample", out=self.p.path("dist"))[0], 3)
        os.unlink(self.p.path("dist/app--10-sample.html"))
        code, _, err = self.pdf()
        self.assertEqual(code, 2)
        self.assertIn("build.py build", err)

    def test_a_board_from_an_older_engine(self):
        uixlib.write_text(self.p.path("dist/app--10-sample.html"), "<p></p>")
        code, _, err = self.pdf("--browser", self.browser("exit 0"))
        self.assertEqual(code, 3)
        self.assertIn("print view", err)


if __name__ == "__main__":
    unittest.main()
