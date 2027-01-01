"""Tests of plugins/uixmap/scripts/scaffold.py and of templates/project/."""
import sys

sys.dont_write_bytecode = True

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree

import p1_helpers as h

import build
import scaffold
import tokens
import uixlib


def tree(folder):
    return sorted(os.path.relpath(os.path.join(base, name), folder).replace(os.sep, "/")
                  for base, _, names in os.walk(folder) for name in names)


class ScaffoldCase(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.join(tempfile.mkdtemp(), "My Shop")
        os.mkdir(self.tmp)
        self.addCleanup(shutil.rmtree, os.path.dirname(self.tmp), ignore_errors=True)

    def init(self, *args, script="scaffold"):
        return h.run(script, "init", "--project", self.tmp, *args)

    def ok(self, *args, script="scaffold"):
        code, out, err = self.init(*args, script=script)
        self.assertEqual(code, 0, err)
        return uixlib.find_project(self.tmp)

    def config(self, project):
        return uixlib.read_json(project.path("board.config.json"))


class InitTest(ScaffoldCase):
    def test_tree(self):
        project = self.ok("--langs", "en,ar", "--brand", "#3d6bd6")
        self.assertEqual(uixlib.read_json(os.path.join(self.tmp, ".uixmap.json")), {"v": 1, "root": "design"})
        files = [f for f in tree(project.design) if not f.startswith("_engine/")]
        self.assertEqual(files, sorted((
            ".gitattributes", "approvals.json", "board.config.json", "boards.json", "boards/shared/00-index/board.json", "interfaces.json",
            "brand/icons/README.md", "brand/icons/sprite.svg", "data/fixtures/stress.ar.json", "data/fixtures/stress.en.json", "data/strings.ar.json", "data/strings.en.json",
            "data/viewports.json", "rules/waivers.json", "shell/base.css", "shell/note.html", "tokens/motion.json",
            "tokens/primitives.json", "tokens/semantic.json", "tokens/space.json", "tokens/tokens.css",
            "tokens/tokens.lock.json", "tokens/type.json")))
        for empty in ("understanding", "dist"):
            self.assertEqual(os.listdir(project.path(empty)), [])
        self.assertEqual(os.listdir(self.tmp).count("design"), 1)
        self.assertEqual(sorted(os.listdir(self.tmp)), [".uixmap.json", "design"])      # no temp folder is left
        with open(project.path(".gitattributes"), encoding="utf-8") as fh:
            self.assertIn("dist/** -text", fh.read())

    def test_values_go_into_the_config(self):
        project = self.ok("--langs", "ckb,fr", "--themes", "dim,light", "--id", "shop", "--name", "متجر")
        config = self.config(project)
        self.assertEqual(config["project"], {"id": "shop", "name": "متجر", "barLang": "en"})
        self.assertEqual([(row["id"], row["dir"]) for row in config["langs"]], [("ckb", "rtl"), ("fr", "ltr")])
        self.assertEqual([(row["id"], row["kind"]) for row in config["themes"]], [("dim", "dim"), ("light", "light")])
        self.assertFalse(config["systemTheme"])
        self.assertIs(config["demo"], False)
        self.assertEqual(sorted(f for f in os.listdir(project.path("data")) if f.startswith("strings")),
                         ["strings.ckb.json", "strings.fr.json"])
        self.assertEqual(list(uixlib.read_json(project.path("tokens/semantic.json"))["themes"]), ["dim", "light"])

    def test_defaults_come_from_the_folder_name(self):
        code, out, _ = self.init()
        self.assertEqual(code, 0)
        self.assertEqual(self.config(uixlib.find_project(self.tmp))["project"]["id"], "my-shop")
        self.assertIn("no --brand was given", out)
        self.assertEqual(out.strip().split("\n")[-1], "Next: python3 design/_engine/build.py")

    def test_language_without_stress_data_is_said(self):
        code, out, _ = self.init("--langs", "en,fr")
        self.assertEqual(code, 0)
        self.assertIn('no stress data for "fr"', out)

    def test_existing_folder_is_not_touched(self):
        os.mkdir(os.path.join(self.tmp, "design"))
        uixlib.write_text(os.path.join(self.tmp, "design", "mine.txt"), "mine")
        code, _, err = self.init()
        self.assertEqual(code, 3)
        self.assertEqual(err.strip(), 'Folder "design" exists and is not a UIX-Map project. Pick another name with --root.')
        self.assertEqual(tree(self.tmp), ["design/mine.txt"])

    def test_existing_project_is_not_touched(self):
        project = self.ok()
        h.edit_json(project.path("board.config.json"), lambda c: c["project"].update(name="Changed"))
        before = {f: uixlib.sha256_file(os.path.join(self.tmp, f)) for f in tree(self.tmp)}
        for args in ((), ("--root", "other")):
            code, _, err = self.init(*args)
            self.assertEqual((code, err.strip()), (3, "Already a UIX-Map project."))
        self.assertEqual({f: uixlib.sha256_file(os.path.join(self.tmp, f)) for f in tree(self.tmp)}, before)

    def test_config_without_a_marker_is_a_project(self):
        uixlib.write_text(os.path.join(self.tmp, "design", "board.config.json"), "{}")
        self.assertEqual(self.init()[0], 3)
        self.assertEqual(tree(self.tmp), ["design/board.config.json"])

    def test_another_root_works_end_to_end(self):
        project = self.ok("--root", "ui")
        self.assertEqual(project.design, os.path.join(self.tmp, "ui"))
        code, out, err = h.run("tokens", "export", "--project", self.tmp)
        self.assertEqual(code, 0, err)
        code, _, err = h.run(os.path.join(project.design, "_engine", "tokens.py"), "build", cwd=project.design)
        self.assertEqual(code, 0, err)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "design")))

    def test_bad_arguments_write_nothing(self):
        for args in (("--root", "../out"), ("--root", "/abs"), ("--root", "."), ("--root", ".hidden"), ("--langs", "EN us"),
                     ("--themes", "sepia"), ("--brand", "blue"), ("--id", "My Id")):
            with self.subTest(args=args):
                self.assertEqual(self.init(*args)[0], 2)
                self.assertEqual(os.listdir(self.tmp), [])

    def test_hard_brands(self):
        for brand in ("#fffde7", "#050505", "#808080", "#39ff14", "#ff0000"):
            with self.subTest(brand=brand):
                folder = os.path.join(self.tmp, brand[1:])
                os.mkdir(folder)
                code, out, err = h.run("scaffold", "init", "--project", folder, "--brand", brand, "--themes", "light,dark,dim")
                self.assertEqual((code, err), (0, ""))
                self.assertNotIn("Contrast of", out)

    def test_demo(self):
        project = h.make_demo(self.tmp)
        config = self.config(project)
        self.assertIs(config["demo"], True)
        self.assertEqual([row["id"] for row in config["langs"]], ["en", "ar", "ckb"])
        self.assertTrue(uixlib.read_json(project.path("boards.json"))["boards"])
        keys = [set(uixlib.read_json(project.path("data/strings.%s.json" % lang))) for lang in ("en", "ar", "ckb")]
        self.assertTrue(keys[0] and keys[0] == keys[1] == keys[2])
        # Acceptance point A2 changes brand.600 and expects action.bg to follow.
        semantic = uixlib.read_json(project.path("tokens/semantic.json"))["themes"]["light"]
        self.assertEqual(semantic["action"]["bg"]["$value"], "{color.brand.600}")

    def test_demo_with_other_languages(self):
        project = self.ok("--demo", "--langs", "en,fr", "--themes", "dark")
        self.assertEqual([row["id"] for row in self.config(project)["langs"]], ["en", "fr"])
        self.assertEqual(uixlib.read_json(project.path("data/strings.fr.json")),
                         uixlib.read_json(project.path("data/strings.en.json")))
        self.assertFalse(os.path.exists(project.path("data/strings.ar.json")))

    def test_demo_keeps_its_own_values(self):
        config = self.config(self.ok("--demo"))
        self.assertEqual((config["project"]["id"], len(config["langs"])), ("sample", 3))

    def test_json_output(self):
        code, out, _ = self.init("--json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertIn("design/board.config.json", data["wrote"])
        self.assertEqual(sorted(data["wrote"]), tree(self.tmp))


class TemplateTest(unittest.TestCase):
    base = os.path.join(h.PLUGIN, "templates", "project")

    def test_shipped_colours_are_the_derived_ones(self):
        source = uixlib.read_json(os.path.join(self.base, "tokens", "primitives.json"))["$extensions"]["derive"]["source"]
        with tempfile.TemporaryDirectory() as tmp:
            scaffold.init(tmp, brand=source)
            for name in ("primitives", "semantic"):
                self.assertEqual(uixlib.read_json(os.path.join(tmp, "design", "tokens", name + ".json")),
                                 uixlib.read_json(os.path.join(self.base, "tokens", name + ".json")), name)

    def test_base_css_uses_only_tokens(self):
        with open(os.path.join(self.base, "shell", "base.css"), encoding="utf-8") as fh:
            text = fh.read()
        with tempfile.TemporaryDirectory() as tmp:
            scaffold.init(tmp)
            with open(os.path.join(tmp, "design", "tokens", "tokens.css"), encoding="utf-8") as fh:
                have = {p for _, rows, _, _ in uixlib.css_rules(fh.read()) for p, _, _ in rows}
        self.assertLessEqual(set(re.findall(r"var\((--[\w-]+)\)", text)), have)
        self.assertNotRegex(text, r"#[0-9a-fA-F]{3,8}\b|\brgb|\bleft\b|\bright\b")
        for name in (".b-n", ".b-ic"):
            self.assertIn(name + "{", text)

    def test_stress_data_has_six_sets_of_one_shape(self):
        for lang in ("en", "ar", "ckb"):
            data = uixlib.read_json(os.path.join(uixlib.data_dir(), "stress", lang + ".json"))
            self.assertEqual(tuple(data), uixlib.STRESS_WORDS)
            self.assertEqual(data["empty"]["items"], [])
            self.assertEqual(len(data["one"]["items"]), 1)
            self.assertGreaterEqual(data["many"]["items"]["$repeat"], 1000)
            self.assertIn("{i}", data["many"]["items"]["item"]["name"])
            keys = set(data["normal"]["items"][0])
            rows = [r for name in ("normal", "long", "big", "one") for r in data[name]["items"]]
            for row in rows + [data["many"]["items"]["item"]]:
                self.assertEqual(set(row), keys)
            self.assertGreater(len(data["long"]["items"][0]["name"]), 3 * len(data["normal"]["items"][0]["name"]))

    def test_touch_floors(self):
        for device in uixlib.read_json(os.path.join(uixlib.data_dir(), "viewports.json"))["devices"]:
            self.assertGreaterEqual(device["touchMin"], 24)


class EngineTest(ScaffoldCase):
    def lock(self, project):
        return uixlib.read_json(project.path("_engine/engine.lock.json"))

    def test_lock_matches_the_copied_files(self):
        project = self.ok()
        lock = self.lock(project)
        files = [f for f in tree(project.path("_engine")) if f != "engine.lock.json"]
        self.assertEqual(sorted(lock["files"]), files)
        for rel, digest in lock["files"].items():
            self.assertEqual(uixlib.sha256_file(project.path("_engine", *rel.split("/"))), digest)
        self.assertEqual((lock["engine"], lock["hash"]), (uixlib.ENGINE_VERSION, uixlib.group_hash(lock["files"])))
        for name in ("uixlib.py", "colour.py", "tokens.py", "data/colour-defaults.json", "data/viewports.json"):
            self.assertIn(name, lock["files"])
        for name in ("hook.py", "scaffold.py"):
            self.assertNotIn(name, lock["files"])

    def test_same_version_repairs_and_other_version_needs_upgrade(self):
        project = self.ok()
        good = self.lock(project)
        uixlib.write_text(project.path("_engine/colour.py"), "broken")
        uixlib.write_text(project.path("_engine/extra.py"), "extra")
        self.assertEqual(h.run("scaffold", "engine", "--project", self.tmp)[0], 0)
        self.assertEqual(uixlib.sha256_file(project.path("_engine/colour.py")), good["files"]["colour.py"])
        self.assertFalse(os.path.exists(project.path("_engine/extra.py")))
        h.edit_json(project.path("_engine/engine.lock.json"), lambda lock: lock.update(engine="0.0.9"))
        before = tree(project.design)
        code, _, err = h.run("scaffold", "engine", "--project", self.tmp)
        self.assertEqual(code, 3)
        self.assertIn("0.0.9", err)
        self.assertIn(uixlib.ENGINE_VERSION, err)
        self.assertEqual(self.lock(project)["engine"], "0.0.9")
        self.assertIn("upgrade.py try", err)
        self.assertEqual(h.run("scaffold", "engine", "--upgrade", "--project", self.tmp)[0], 3, "no way around the copy and the approvals")
        self.assertEqual(tree(project.design), before)

    def test_only_scripts_that_exist_are_copied(self):
        plugin = os.path.join(os.path.dirname(self.tmp), "plugin")
        shutil.copytree(h.PLUGIN, plugin, ignore=shutil.ignore_patterns("rules.py", "glyphs.py", "demo", "skills"))
        script = os.path.join(plugin, "scripts", "scaffold.py")
        code, _, err = self.init("--demo", script=script)
        self.assertEqual((code, os.listdir(self.tmp)), (2, []), err)
        project = self.ok(script=script)
        self.assertNotIn("rules.py", self.lock(project)["files"])
        uixlib.write_text(os.path.join(plugin, "scripts", "rules.py"), "# stand-in\n")
        self.assertEqual(h.run(script, "engine", "--project", self.tmp)[0], 0)
        self.assertIn("rules.py", self.lock(project)["files"])


class BoardTest(ScaffoldCase):
    def setUp(self):
        super().setUp()
        self.p = h.make_min(self.tmp)

    def board(self, *args):
        return h.run("scaffold", "board", "--project", self.tmp, *args)

    def test_new_board(self):
        before = uixlib.sha256_file(self.p.path("boards.json"))
        code, out, err = self.board("--id", "app/20-orders", "--title", "الطلبات", "--needs", "app/10-sample", "--purpose", "All of  them")
        self.assertEqual(code, 0, err)
        entry = json.loads(out.strip().split("\n")[-1])
        self.assertEqual(entry, {"id": "app/20-orders", "interface": "app", "kind": "screens", "title": "الطلبات",
                                 "needs": ["app/10-sample"], "status": "todo", "version": 1, "twin": None, "purpose": "All of them"})
        board = uixlib.read_json(self.p.path("boards/app/20-orders/board.json"))
        self.assertEqual((board["id"], board["step"], board["title"], board["seen"]), ("app/20-orders", 20, "الطلبات", None))
        self.assertEqual(uixlib.sha256_file(self.p.path("boards.json")), before)

    def test_used_number_is_refused(self):
        h.edit_json(self.p.path("boards.json"), lambda b: b["boards"].append(
            {"id": "app/30-old", "interface": "app", "kind": "screens", "title": "Old", "needs": [], "status": "retired",
             "version": 1}))
        for board in ("app/10-other", "app/30-new"):
            code, _, err = self.board("--id", board, "--title", "X")
            self.assertEqual(code, 3)
            self.assertIn("already used", err)
            self.assertFalse(os.path.exists(self.p.path("boards", *board.split("/"))))
        self.assertEqual(self.board("--id", "shared/10-brand", "--title", "X", "--purpose", "P", "--kind", "brand")[0], 0)
        self.assertEqual(self.board("--id", "shared/10-again", "--title", "X")[0], 3)       # the folder counts too
        self.assertEqual(self.board("--id", "app/10-20-child", "--title", "X", "--purpose", "P")[0], 0)

    def test_bad_arguments(self):
        for args in (("--id", "app/5-x", "--title", "X"), ("--id", "nope/20-x", "--title", "X"),
                     ("--id", "app/20-x", "--title", " "), ("--id", "app/20-x", "--title", "X", "--kind", "page"),
                     ("--id", "app/20-x", "--title", "X", "--needs", "app/99-y"), ("--id", "../20-x", "--title", "X")):
            with self.subTest(args=args):
                self.assertEqual(self.board(*args)[0], 2)

    def test_no_project(self):
        empty = tempfile.mkdtemp()
        self.addCleanup(os.rmdir, empty)
        for command in (("board", "--id", "app/20-x", "--title", "X"), ("engine",)):
            self.assertEqual(h.run("scaffold", *command, "--project", empty)[0], 2)


class ContentCase(ScaffoldCase):
    """Commands that write project content from JSON."""

    def setUp(self):
        super().setUp()
        self.p = h.make_min(self.tmp, config={"langs": [{"id": "en", "label": "English", "dir": "ltr"},
                                                        {"id": "ar", "label": "Arabic", "dir": "rtl"}]},
                            files={"data/strings.en.json": {"list.title": "Products", "list.empty": ""},
                                   "data/strings.ar.json": {"list.title": "المنتجات", "list.empty": ""}})

    def call(self, *args, data=None, code=0):
        """Exit code checked. (output, error). data: given on standard input; an object becomes JSON."""
        raw = data if data is None or isinstance(data, bytes) else (data if isinstance(data, str) else json.dumps(data)).encode("utf-8")
        got, out, err = h.run("scaffold", *args, "--project", self.tmp, stdin=raw)
        self.assertEqual(got, code, out + err)
        self.assertNotIn("Traceback", err)
        return out, err

    def json(self, rel):
        return uixlib.read_json(self.p.path(rel))

    def state(self):
        """Every file of the project with its bytes."""
        return {rel: uixlib.sha256_file(os.path.join(self.p.design, *rel.split("/"))) for rel in tree(self.p.design)}

    def file(self, data):
        path = os.path.join(os.path.dirname(self.tmp), "given.json")
        uixlib.write_text(path, data if isinstance(data, str) else json.dumps(data))
        return path


class ProfileTest(ContentCase):
    GOOD = {"part": ["list", "search"], "job": [], "stakes": "unknown"}
    BOARD = "boards/app/10-sample/board.json"

    def test_a_new_board_gets_its_profile(self):
        out, _ = self.call("board", "--id", "app/20-orders", "--title", "Orders", "--purpose", "P", "--profile", "-", "--add", data=self.GOOD)
        self.assertEqual(self.json("boards/app/20-orders/board.json")["profile"],
                         {"part": ["list", "search"], "job": [], "stakes": "unknown", "shape": "unknown", "volume": "unknown"})
        self.assertIn("app/20-orders", [b["id"] for b in self.json("boards.json")["boards"]])
        self.assertIn("unknown: stakes, shape, volume", out)
        code, _, err = h.run("rules", "match", "--board", "app/20-orders", "--design", self.p.design)
        self.assertEqual(code, 0, err)

    def test_an_existing_board_changes_only_in_its_profile(self):
        before, rest = self.json(self.BOARD), self.state()
        self.call("profile", "--board", "app/10-sample", "--from", self.file(self.GOOD))
        self.assertEqual(self.json(self.BOARD), dict(before, profile=dict(before["profile"], **self.GOOD)))
        after = self.state()
        self.assertEqual({rel for rel in after if after[rel] != rest.get(rel)}, {self.BOARD})
        out, _ = self.call("profile", "--board", "app/10-sample", "--from", "-", data=self.GOOD)
        self.assertIn("nothing to change", out)
        self.assertEqual(self.state(), after)

    def test_an_own_tag_of_the_project_counts(self):
        self.call("profile", "--board", "app/10-sample", "--from", "-", data={"job": ["x-weigh"]}, code=2)
        uixlib.write_json(self.p.path("tags.json"), {"v": 1, "tags": [{"facet": "job", "key": "x-weigh", "en": "Weigh", "means": "m"}]})
        self.call("profile", "--board", "app/10-sample", "--from", "-", data={"job": ["x-weigh"]})
        self.assertEqual(self.json(self.BOARD)["profile"]["job"], ["x-weigh"])

    def test_a_wrong_profile_writes_nothing(self):
        before = self.state()
        for data, words in (({"part": ["lists"]}, "lists"), ({"parts": ["list"]}, "parts"), ({"part": "list"}, "part"), ({"part": [1]}, "part"),
                            ({"part": None}, "part"), ([], "object"), ({}, "facet"), ("{", "standard input"), (b"\xff", "UTF-8")):
            for command in (("profile", "--board", "app/10-sample", "--from", "-"), ("board", "--id", "app/20-x", "--title", "X", "--add", "--profile", "-")):
                with self.subTest(data=data, command=command[0]):
                    self.assertIn(words, self.call(*command, data=data, code=2)[1])
        for board in ("app/20-none", "../10-sample", "nope"):
            self.assertIn(board, self.call("profile", "--board", board, "--from", "-", data=self.GOOD, code=2)[1])
        self.assertIn("no-such", self.call("profile", "--board", "app/10-sample", "--from", os.path.join(self.tmp, "no-such"), code=2)[1])
        self.assertEqual(self.state(), before)


class BoardsTest(ContentCase):
    def rows(self):
        return [{"id": "shared/02-design-system", "title": "Design system", "purpose": "One", "titles": {"ar": "النظام"}, "kind": "system"},
                {"id": "app/30-order", "title": "الطلب", "purpose": "Two", "purposes": {"ar": "اثنان"}, "needs": ["shared/02-design-system"], "profile": {"part": ["form"]}},
                {"id": "app/20-orders", "title": "Orders", "purpose": "Three", "needs": ["app/10-sample", "app/30-order"]}]

    def test_one_call_gives_what_single_calls_give(self):
        twin = os.path.join(os.path.dirname(self.tmp), "twin")
        shutil.copytree(self.tmp, twin)
        out, _ = self.call("boards", "--from", self.file(self.rows()))
        for row in self.rows():
            args = ["--id", row["id"], "--title", row["title"], "--kind", row.get("kind", "screens"), "--purpose", row["purpose"], "--needs", ",".join(row.get("needs", []))]
            more = ["--profile", self.file(row["profile"])] if "profile" in row else []
            for name in ("title", "purpose"):
                more += ["--%s-in=%s=%s" % (name, lang, text) for lang, text in row.get(name + "s", {}).items()]
            self.assertEqual(h.run("scaffold", "board", "--add", *args, *more, "--project", twin)[0], 0)
        mine = self.p.design
        self.assertEqual([b["id"] for b in self.json("boards.json")["boards"]],
                         ["shared/02-design-system", "app/10-sample", "app/20-orders", "app/30-order"])
        self.assertEqual(tree(mine), tree(os.path.join(twin, "design")))
        for rel in tree(mine):
            self.assertEqual(uixlib.sha256_file(os.path.join(mine, rel)), uixlib.sha256_file(os.path.join(twin, "design", rel)), rel)
        self.assertEqual(out.count("wrote "), 4)

    def test_one_bad_row_stops_all(self):
        before = self.state()
        good = self.rows()
        for bad, code, words in ((dict(id="app/10-again", title="X"), 3, "already used"), (dict(id="app/20-again", title="X"), 3, "already used"),
                                 (dict(id="app/40-x", title=" "), 2, "title"), (dict(id="app/40-x"), 2, "title"), (dict(id="app/40-x", title=5), 2, "title"),
                                 (dict(title="X"), 2, "id"), (dict(id="app/40-x", title="X", kind="page"), 2, "kind"), (dict(id="nope/40-x", title="X"), 2, "nope"),
                                 (dict(id="app/40-x", title="X", needs=["app/50-y"]), 2, "app/50-y"), (dict(id="app/40-x", title="X", needs="app/10-sample"), 2, "needs"),
                                 (dict(id="app/40-x", title="X", needs=["app/40-x"]), 2, "app/40-x"), (dict(id="app/40-x", title="X", status="approved"), 2, "status"),
                                 (dict(id="app/40-x", title="X", profile={"part": ["lists"]}), 2, "lists"), (dict(id="app/40-x", title="X"), 2, "purpose"),
                                 (dict(id="app/40-x", title="X", purpose="P", titles={"ar": " "}), 2, "titles"), ("app/40-x", 2, "object")):
            with self.subTest(bad=bad):
                err = self.call("boards", "--from", "-", data=good + [bad], code=code)[1]
                self.assertIn(words, err)
                self.assertIn("4", err)         # which row
                self.assertEqual(self.state(), before)
        for data in ([], {}, {"boards": good}, "x"):
            self.call("boards", "--from", "-", data=data, code=2)
        self.assertEqual(self.state(), before)
        self.assertEqual(sorted(os.listdir(self.p.path("boards"))), ["app"])

    def test_a_need_comes_before_the_board_that_needs_it(self):
        err = self.call("boards", "--from", "-", data=self.rows()[::-1], code=2)[1]
        self.assertIn("app/30-order", err)

    def test_a_failed_write_is_taken_back(self):
        before, real = self.state(), uixlib.write_text

        def fail(path, text):
            if path.endswith("boards.json"):
                raise OSError("the disk is full")
            real(path, text)
        self.addCleanup(setattr, uixlib, "write_text", real)
        uixlib.write_text = fail
        with self.assertRaises(OSError):
            scaffold.add_boards(self.p, self.rows())
        uixlib.write_text = real
        self.assertEqual(self.state(), before)
        self.assertEqual(sorted(os.listdir(self.p.path("boards"))), ["app"])

    def test_calls_at_the_same_time_lose_nothing(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        runs = []
        for at in range(2, 7):
            rows = [{"id": "app/%d%d-b" % (at, n), "title": "B", "purpose": "P"} for n in range(3)]
            path = os.path.join(os.path.dirname(self.tmp), "rows%d.json" % at)
            uixlib.write_json(path, rows)
            runs.append(subprocess.Popen([sys.executable, h.script("scaffold"), "boards", "--from", path, "--project", self.tmp], env=env,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        self.assertEqual([run.wait() for run in runs], [0] * 5)
        self.assertEqual([b["id"] for b in self.json("boards.json")["boards"]][1:],
                         ["app/%d%d-b" % (at, n) for at in range(2, 7) for n in range(3)])


class TextsTest(ContentCase):
    def texts(self):
        return [self.json("data/strings.%s.json" % lang) for lang in ("en", "ar")]

    def test_added_changed_and_same_are_told_apart(self):
        given = {"list.title": {"en": "Products", "ar": "المنتجات"}, "list.empty": {"en": "Nothing here", "ar": "لا شيء هنا"},
                 "list.add": {"en": "Add {name}", "ar": "أضف {name}"}}
        shown = json.loads(self.call("texts", "--from", "-", "--json", data=given)[0])
        self.assertEqual((shown["added"], shown["changed"], shown["same"]), (["list.empty", "list.add"], [], ["list.title"]))
        self.assertEqual(self.texts(), [{key: row[lang] for key, row in given.items()} for lang in ("en", "ar")])
        before = self.state()
        out, _ = self.call("texts", "--from", self.file(given))
        self.assertIn("same: 3", out)
        self.assertEqual(self.state(), before)

    def test_texts_by_language_are_the_same(self):
        self.call("texts", "--from", "-", data={"en": {"a.b": "A", "a.c": "C"}, "ar": {"a.b": "أ", "a.c": "ج"}})
        self.assertEqual([(row["a.b"], row["a.c"]) for row in self.texts()], [("A", "C"), ("أ", "ج")])
        self.assertIn("ar", self.call("texts", "--from", "-", data={"en": {"a.d": "A"}}, code=2)[1])

    def test_another_value_needs_replace(self):
        before, given = self.state(), {"list.title": {"en": "Goods", "ar": "المنتجات"}, "a.b": {"en": "A", "ar": "أ"}}
        err = self.call("texts", "--from", "-", data=given, code=3)[1]
        self.assertIn("list.title", err)
        self.assertIn("--replace", err)
        self.assertEqual(self.state(), before)
        out, _ = self.call("texts", "--from", "-", "--replace", data=given)
        self.assertIn("changed: 1 (list.title)", out)
        self.assertIn("added: 1 (a.b)", out)
        self.assertEqual(self.texts()[0], {"list.title": "Goods", "list.empty": "", "a.b": "A"})

    def test_wrong_texts_write_nothing(self):
        before, ok = self.state(), {"en": "A", "ar": "أ"}
        for data, words in (({"a.b": {"en": "A"}}, "ar"), ({"a.b": {"en": "A", "ar": " "}}, "ar"), ({"a.b": dict(ok, fr="A")}, "fr"), ({"a.b": "A"}, "a.b"),
                            ({"a.b": dict(ok, ar=5)}, "ar"), ({"a b": ok}, "a b"), ({"": ok}, "key"), ({}, "no texts"), ([ok], "object"), ("{", "standard input")):
            with self.subTest(data=data):
                self.assertIn(words, self.call("texts", "--from", "-", "--replace", data={"x.y": ok, **data} if isinstance(data, dict) and data else data, code=2)[1])
        self.assertEqual(self.state(), before)
        uixlib.write_json(self.p.path("data/strings.ar.json"), [])
        self.assertIn("data/strings.ar.json", self.call("texts", "--from", "-", data={"a.b": ok}, code=2)[1])

    def test_a_missing_file_of_a_language_is_made(self):
        os.unlink(self.p.path("data/strings.ar.json"))
        self.call("texts", "--from", "-", data={"a.b": {"en": "A", "ar": "أ"}})
        self.assertEqual(self.texts()[1], {"a.b": "أ"})


class IconTest(ContentCase):
    BACK = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'class="set set-back"><title>Back</title><path d="M20 12H4M10 6l-6 6l6 6"/></svg>')
    DOT = '<svg viewBox="0 0 24 24"><g><circle cx="12" cy="12" r="4"/></g></svg>'

    def icon(self, *more, data=None, code=0, id="back", mirror="yes"):
        return self.call("icon", "--id", id, "--mirror", mirror, "--svg", "-", "--source", "Own drawing", "--licence", "Made for this project",
                         *more, data=data or self.BACK, code=code)

    def text(self, name):
        with open(self.p.path("brand/icons", name), encoding="utf-8") as fh:
            return fh.read()

    def test_an_icon_is_added_with_its_source(self):
        self.icon()
        self.icon(id="dot", mirror="no", data=self.DOT)
        self.assertEqual(build.sprite_icons(self.text("sprite.svg")), [{"id": "back", "mirrors": True}, {"id": "dot", "mirrors": False}])
        root = xml.etree.ElementTree.fromstring(self.text("sprite.svg"))
        self.assertEqual([one.get("viewBox") for one in root], ["0 0 24 24"] * 2)
        drawn = root[0][0]
        self.assertEqual((drawn.get("fill"), drawn.get("stroke"), drawn[0].get("d")), ("none", "currentColor", "M20 12H4M10 6l-6 6l6 6"))
        self.assertNotIn("class", self.text("sprite.svg"))
        self.assertIn("- `back`: Own drawing. Licence: Made for this project", self.text("README.md"))
        before = self.state()
        self.assertIn("same: 1", self.icon()[0])
        self.assertEqual(self.state(), before)
        code, out, err = h.run("build", "--project", self.tmp)
        self.assertNotIn("sprite", out + err)

    def test_many_icons_in_one_call(self):
        rows = [{"id": name, "mirror": "no", "svg": self.DOT, "source": "Set A 1.0", "licence": "ISC"} for name in ("one", "two")]
        self.call("icon", "--from", "-", data=rows)
        self.assertEqual([i["id"] for i in build.sprite_icons(self.text("sprite.svg"))], ["one", "two"])
        before = self.state()
        self.call("icon", "--from", "-", data=[dict(rows[0], id="three"), dict(rows[0], id="four", svg="<svg/>")], code=2)
        self.call("icon", "--from", "-", data=[dict(rows[0], id="three")] * 2, code=2)
        self.call("icon", "--from", "-", data=[dict(rows[0], id="three", licence="")], code=2)
        self.call("icon", "--from", "-", data=[dict(rows[0], id="three", more=1)], code=2)
        self.assertEqual(self.state(), before)

    def test_another_drawing_needs_replace_and_the_rest_stays(self):
        old = '<svg xmlns="http://www.w3.org/2000/svg">\n<!-- <symbol id="back"/> ours -->\n<symbol id="x" viewBox="0 0 24 24"><path d="M0 0h1"/></symbol>\n' \
              '<symbol viewBox="0 0 24 24" id="back"><path d="M1 1h1"/></symbol>\n<symbol id="e" viewBox="0 0 24 24"/></svg>\n'
        uixlib.write_text(self.p.path("brand/icons/sprite.svg"), old)
        self.assertIn("--replace", self.icon(code=3)[1])
        self.assertEqual(self.text("sprite.svg"), old)
        self.icon("--replace")
        new = self.text("sprite.svg")
        self.assertEqual([i["id"] for i in build.sprite_icons(new)], ["x", "back", "e"])
        self.assertIn("M20 12H4", new)
        self.assertNotIn("M1 1h1", new)
        for part in ('<!-- <symbol id="back"/> ours -->', '<symbol id="x" viewBox="0 0 24 24"><path d="M0 0h1"/></symbol>', '<symbol id="e" viewBox="0 0 24 24"/>'):
            self.assertIn(part, new)
        self.icon("--replace", data=self.DOT)
        self.assertEqual(self.text("README.md").count("`back`:"), 1)

    def test_an_unsafe_or_coloured_drawing_is_refused(self):
        self.icon()
        before = self.state()
        box = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">%s</svg>'
        for bad in (box % "<script>alert(1)</script>", box % '<path d="M0 0h1" onclick="a()"/>', box % '<path d="M0 0h1" style="fill:red"/>',
                    box % '<path d="M0 0h1" fill="#ff0000"/>', box % '<path d="M0 0h1" fill="url(#a)"/>', box % '<use href="https://example.com/a.svg#b"/>',
                    box % '<image href="a.png"/>', box % "<foreignObject/>", box % '<path d="M0 0h1"><animate attributeName="d"/></path>', box % "", box % "<g/>",
                    box % "<text>Hi</text>", '<svg><path d="M0 0h1"/></svg>', '<svg viewBox="0 0 24"><path d="M0 0h1"/></svg>', '<svg viewBox="0 0 0 24"><path d="M0 0h1"/></svg>',
                    '<!DOCTYPE svg [<!ENTITY a "b">]>' + self.DOT, "<html/>", "not xml", box % ("<g>" * 60 + '<path d="M0 0h1"/>' + "</g>" * 60)):
            with self.subTest(bad=bad[:120]):
                self.icon(id="bad", data=bad, code=2)
        for args in ({"id": "Bad"}, {"id": 'a"b'}, {"mirror": "maybe"}):
            self.icon(**args, code=2)
        self.call("icon", "--id", "bad", "--svg", "-", data=self.DOT, code=2)
        self.assertEqual(self.state(), before)

    def test_another_grid_is_said(self):
        self.icon()
        out, _ = self.icon(id="big", data=self.DOT.replace("0 0 24 24", "0 0 256 256"))
        self.assertIn("note: ", out)
        self.assertIn("256", out)

    def test_a_broken_sprite_is_not_touched(self):
        uixlib.write_text(self.p.path("brand/icons/sprite.svg"), "<svg><symbol></svg>")
        self.assertIn("brand/icons/sprite.svg", self.icon(code=2)[1])
        self.assertEqual(self.text("sprite.svg"), "<svg><symbol></svg>")

if __name__ == "__main__":
    unittest.main()
