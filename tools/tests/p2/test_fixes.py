"""Faults an independent check found in the P2 scripts. Each test failed before its fix."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from p2_helpers import ROOT, SCRIPTS, ProjectCase, boardconfig, load, paste, questions, save, understanding

sys.path.insert(0, os.path.join(ROOT, "tools", "tests"))
import p1_helpers as engine  # noqa: E402

import build  # noqa: E402
import tokens  # noqa: E402
import uixlib  # noqa: E402

SKILLS = os.path.join(ROOT, "plugins", "uixmap", "skills")


def start(script, *args):
    return subprocess.Popen([sys.executable, os.path.join(SCRIPTS, script)] + list(args),
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)


class Parallel(ProjectCase):
    def finish(self, runs):
        for run in runs:
            out, err = run.communicate(timeout=60)
            self.assertEqual(run.returncode, 0, (out + err).decode("utf-8", "replace"))

    def test_nine_answers_at_once_are_all_kept(self):
        wanted = {"colour": "neutral", "fonts": "system", "icons": "tabler", "query": "simple", "design_system": "material3",
                  "bar_language": "en", "rules_review": "important", "abofles": "skip", "publish": "local"}
        self.finish([start("boardconfig.py", "set", "--project", self.root, "--key", key, "--value", value, "--said", "x")
                     for key, value in wanted.items()])
        answers = load(self.path("board.config.json"))["answers"]
        self.assertEqual({key: answers["project"].get(key, {}).get("value") for key in wanted}, wanted)
        self.assertEqual(answers["rev"], len(wanted))
        with open(self.path("understanding", "answers", "history.jsonl"), encoding="utf-8") as fh:
            self.assertEqual(sorted(json.loads(line)["rev"] for line in fh), list(range(1, len(wanted) + 1)))

    def test_facets_at_once_are_all_kept(self):
        tags = {"pull": "errand", "habit": "rare", "people": "tenants", "net": "weak"}
        for _ in range(3):
            self.finish([start("understanding.py", "facet", "--project", self.root, "--interface", "merchant", "--facet", facet,
                               "--tags", tag, "--evidence", "user: x") for facet, tag in tags.items()])
            facets = load(self.path("understanding", "merchant.profile.json"))["facets"]
            self.assertEqual({facet: facets[facet]["tags"] for facet in tags}, {facet: [tag] for facet, tag in tags.items()})
            tags = {"pull": "duty", "habit": "heavy", "people": "roles", "net": "offline"}

    def test_boards_made_at_once_get_their_own_number(self):
        self.finish([start("questions.py", "new", "--project", self.root, "--set", "settings", "--lang", "en", "--only", code)
                     for code in ("B2", "B3", "B4", "E1", "E3")])
        names = [name for name in os.listdir(self.path("understanding")) if name.startswith("questions-settings-")]
        self.assertEqual(sorted(load(self.path("understanding", name))["rev"] for name in names), [1, 2, 3, 4, 5])

    def test_the_lock_is_gone_after_a_mistake(self):
        self.run_script(boardconfig, "set", "--project", self.root, "--key", "colour", "--value", "gold", "--said", "x")
        self.ok(boardconfig, "set", "--project", self.root, "--key", "colour", "--value", "neutral", "--said", "x")
        left = [name for _, _, files in os.walk(self.design) for name in files if name.endswith(".lock")]
        self.assertEqual(left, [])


class Forecast(unittest.TestCase):
    """The forecast of boardconfig.py against what build.py really says after the change."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="uixmap-p2-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

        def board(name, kind, needs=()):
            return {"id": name, "interface": name.split("/")[0], "kind": kind, "title": name, "needs": list(needs),
                    "status": "approved", "version": 1}

        def screens(name):
            row = engine._min_files()["boards/app/10-sample/board.json"]
            return dict(row, id=name, screens=[dict(row["screens"][0], roles=[])])
        plain = {"v": 1, "step": 1, "title": "T", "screens": [], "rules": [], "elements": [], "log": [], "seen": None}
        semantic = engine._semantic()
        semantic["themes"]["dark"] = semantic["themes"]["light"]
        interface = {"tech": "unknown", "roles": []}
        self.project = engine.make_min(self.root, semantic=semantic, config={"demo": False, "answers": {}}, interfaces={"interfaces": [
            dict(interface, id="app", name="App", devices=["phone-ios"]), dict(interface, id="shop", name="Shop", devices=["phone-ios"])]},
            boards={"boards": [board("shared/01-parts", "system"), board("shared/02-system", "system"),
                               board("app/10-sample", "screens", ["shared/02-system"]), board("app/11-other", "screens"),
                               board("shop/10-home", "screens"), board("shop/11-bag", "screens", ["shared/01-parts"])]},
            files={"boards/app/10-sample/board.json": screens("app/10-sample"),
                   "boards/app/11-other/board.json": screens("app/11-other"),
                   "boards/shop/10-home/board.json": screens("shop/10-home"),
                   "boards/shop/11-bag/board.json": screens("shop/11-bag"),
                   "boards/shared/01-parts/board.json": dict(plain, id="shared/01-parts"),
                   "boards/shared/02-system/board.json": dict(plain, id="shared/02-system", step=2),
                   "data/viewports.json": {"v": 1, "devices": [
                       {"id": name, "label": name, "w": 402, "h": 874, "touch": True, "touchMin": 44, "group": "hand"}
                       for name in ("phone-ios", "phone-android", "tablet", "laptop", "tv")]}})
        self.set("app", "screens", "phone")
        self.set("shop", "screens", "phone")
        self.set(None, "languages", "en")
        self.set(None, "themes", "light,dark")
        self.set(None, "bar_language", "en")
        tokens.build(self.project)
        self.approve()

    def set(self, interface, key, value, *more):
        done = engine.run("boardconfig", "set", "--project", self.root, "--key", key, "--value", value, "--said", "x",
                          *(["--interface", interface] if interface else []), *more)
        self.assertEqual(done[0], 0, done[1] + done[2])
        return json.loads(done[1].splitlines()[0])

    def approve(self):
        """Approvals as build.py writes them, for the content as it is now."""
        source, rows = build.Source(self.project), []
        now = {b["id"]: build.Content(self.project, source, b, uixlib.Reader(self.project), []) for b in source.boards}
        for board in source.boards:
            content = now[board["id"]]
            rows.append({"id": board["id"], "kind": "board", "sha256": content.hash, "groups": content.groups,
                         "needs": {n: now[n].hash for n in source.needs(board)}, "words": "yes " + board["id"], "date": "2026-01-01"})
        uixlib.write_json(self.project.path("approvals.json"), {"v": 1, "approvals": rows})
        self.assertEqual(self.stale(), [])

    def stale(self):
        return [row["id"] for row in build.status(self.project)["boards"] if row["effective"] == "stale"]

    def same(self, interface, key, value, *more, work=None):
        """Change one answer, do the work it asks for, and compare the forecast with the build."""
        forecast = self.set(interface, key, value, *more)
        if work:
            work()
            tokens.build(self.project)
        self.assertEqual(forecast["review"], self.stale(), key)
        self.approve()
        return forecast

    def token(self, rel, change):
        return lambda: engine.edit_json(self.project.path(rel), change)

    def test_answers_that_change_the_config_only(self):
        self.assertEqual(self.same(None, "bar_language", "ar")["review"], [])
        self.assertEqual(len(self.same(None, "languages", "en,ar")["review"]), 6)
        self.assertEqual(len(self.same(None, "languages", "en")["review"]), 6, "a removal is a change too")
        self.assertEqual(len(self.same(None, "themes", "light")["review"]), 6)
        self.assertEqual(self.same(None, "abofles", "skip")["review"], [])

    def test_answers_that_change_the_tokens(self):
        colour = self.token("tokens/primitives.json", lambda d: d["color"]["brand"]["500"].update({"$value": "#0a7d4f"}))
        size = self.token("tokens/type.json", lambda d: d["size"]["md"].update({"$value": 17}))
        motion = self.token("tokens/motion.json", lambda d: d["duration"]["fast"].update({"$value": 90}))
        self.assertEqual(len(self.same(None, "colour", "custom", "--detail", '{"hex":"#0a7d4f"}', work=colour)["review"]), 6)
        self.same(None, "fonts", "system", work=size)
        self.assertEqual(self.same("app", "motion", "none", work=motion)["rebuild"], "all", "all interfaces share the tokens")

    def test_screens_of_one_interface(self):
        added = self.same("app", "screens", "phone,tablet")
        self.assertNotIn("shop/10-home", added["review"])
        self.assertNotIn("shop/11-bag", added["review"], "a change of the components board alone asks for no page again")
        self.assertEqual(self.same("app", "screens", "phone")["review"], added["review"])

    def test_preview_tells_the_same(self):
        rows = boardconfig.preview(understanding.find_project(self.root))["effects"]
        self.assertEqual((rows["C1"]["review"], rows["F3"]["review"]), (6, 0))


class Links(ProjectCase):
    """No script writes through a link inside the project."""

    def setUp(self):
        super().setUp()
        self.outside = tempfile.mkdtemp(prefix="uixmap-p2-outside-")
        self.addCleanup(shutil.rmtree, self.outside, ignore_errors=True)

    def link(self, *parts):
        """The project's own file or folder moves outside and a link takes its place."""
        path, target = self.path(*parts), os.path.join(self.outside, parts[-1])
        if os.path.exists(path):
            shutil.move(path, target)
        else:
            os.makedirs(target)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            os.symlink(target, path, target_is_directory=os.path.isdir(target))
        except OSError as exc:
            self.skipTest("this computer does not allow links: %s" % exc)

    def look(self):
        found = {}
        for top in (self.outside, self.design):
            for folder, _, names in os.walk(top):
                for name in names:
                    with open(os.path.join(folder, name), "rb") as fh:
                        found[os.path.join(folder, name)] = fh.read()
        return found

    def refuses(self, module, *args):
        before = self.look()
        code, _, err = self.run_script(module, *args)
        self.assertEqual(code, 2, err)
        self.assertIn("does not write through links", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertEqual(self.look(), before, "nothing changed, inside or outside")

    def test_understanding(self):
        facet = ("facet", "--project", self.root, "--interface", "merchant", "--facet", "pull", "--tags", "errand", "--evidence", "user: x")
        self.ok(understanding, *facet)
        self.link("understanding", "merchant.profile.json")
        self.refuses(understanding, *facet[:-3], "duty", "--evidence", "user: x")
        os.remove(self.path("understanding", "merchant.profile.json"))
        self.link("understanding", "reading")
        self.refuses(understanding, "snapshot", "--project", self.root)

    def test_understanding_folder(self):
        self.link("understanding")
        self.refuses(understanding, "snapshot", "--project", self.root)

    def test_boardconfig(self):
        change = ("set", "--project", self.root, "--key", "colour", "--said", "x", "--value")
        self.ok(boardconfig, *change, "neutral")
        for parts in (("understanding", "answers"), ("understanding", "answers", "history.jsonl"), ("board.config.json",)):
            with self.subTest(parts):
                self.link(*parts)
                self.refuses(boardconfig, *change, "auto")
                os.remove(self.path(*parts))
                shutil.move(os.path.join(self.outside, parts[-1]), self.path(*parts))
        self.ok(boardconfig, *change, "auto")
        with open(self.path("understanding", "answers", "history.jsonl"), encoding="utf-8") as fh:
            self.assertEqual(len(fh.readlines()), 2)

    def test_boardconfig_interfaces(self):
        self.link("interfaces.json")
        self.refuses(boardconfig, "set", "--project", self.root, "--key", "colour", "--value", "neutral", "--said", "x")

    def test_questions(self):
        self.link("understanding", "out")
        out = self.path("understanding", "out", "q.json")
        self.refuses(questions, "new", "--project", self.root, "--set", "main", "--lang", "en", "--out", out)
        data = self.path("understanding", "q.json")
        self.ok(questions, "new", "--project", self.root, "--set", "main", "--lang", "en", "--out", data)
        given = self.path("understanding", "paste.txt")
        uixlib.write_text(given, paste(load(data)))
        self.refuses(questions, "parse", data, "--paste", given, "--out", out)
        self.refuses(questions, "build", data, "--out", self.path("understanding", "out", "q.html"))


class Texts(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(SKILLS, *parts), encoding="utf-8") as fh:
            return fh.read()

    def test_the_profile_is_filled_before_the_rules_are_matched(self):
        text = self.read("uixmap-board", "SKILL.md")
        self.assertIn("Fill the board profile", text)
        self.assertLess(text.index("Fill the board profile"), text.index("rules.py match"))
        self.assertLess(len(text.splitlines()), 150)

    def test_a_new_language_needs_its_type_tokens(self):
        row = next(line for line in self.read("uixmap", "references", "config.md").splitlines() if line.startswith("| `strings`"))
        for word in ("`family`", "`leading`", "tokens/type.json"):
            self.assertIn(word, row)


if __name__ == "__main__":
    unittest.main()
