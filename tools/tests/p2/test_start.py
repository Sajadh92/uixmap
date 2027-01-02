"""The start of a project on the index: pages of the understanding, the choices and the rules, and where the boards open."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

PLUGIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "plugins", "uixmap")
sys.path.insert(0, os.path.join(PLUGIN, "scripts"))

import boardconfig
import build
import look
import questions
import scaffold
import start
import uixlib

TEXT = """<!-- uixmap:understanding v1 interface=app -->
<!-- s:what -->
A counter for `seeds` </script><b>.

<!-- s:who -->
- Volunteers, twice a week `apps/app/main.ts:2`

<!-- s:device -->
- The connection (unknown)

<!-- s:ask -->
- The connection: T-net@app
"""


class StartCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uixmap-start-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        patch = mock.patch.dict(os.environ, {"UIXMAP_NOW": "2026-05-01T10:00:00Z"})
        patch.start()
        self.addCleanup(patch.stop)
        scaffold.init(self.tmp, name="Seeds", langs="en,ar")
        self.project = uixlib.find_project(self.tmp)

    def json(self, rel):
        return uixlib.read_json(self.project.path(*rel.split("/")))

    def write(self, rel, data):
        path = self.project.path(*rel.split("/"))
        (uixlib.write_text if isinstance(data, str) else uixlib.write_json)(path, data)

    def change(self, rel, edit):
        data = self.json(rel)
        edit(data)
        self.write(rel, data)

    def understood(self):
        self.write("interfaces.json", {"v": 1, "interfaces": [{"id": "app", "name": "Counter", "names": {"ar": "المنضدة"}, "tech": "web", "devices": [], "roles": []}]})
        self.write("understanding/app.md", TEXT)
        self.write("understanding/app.profile.json", {"v": 1, "interface": "app", "facets": {"net": "unknown", "pull": {"tags": ["duty"], "evidence": "a.ts:1"}}, "screens": []})

    def page(self, name):
        with open(self.project.path("dist", name), encoding="utf-8") as fh:
            return json.loads(re.search(r'id="doc-data">(.*?)</script>', fh.read(), re.S).group(1))

    def spoken(self, name, lang="en"):
        """What the page says in one language."""
        return self.page(name)["pages"][lang]

    def rows(self):
        """The start rows that the built index holds."""
        result = build.run_build(self.project)
        with open(self.project.path("dist/index.html"), encoding="utf-8") as fh:
            data = json.loads(re.search(r'<script[^>]*id="uix-data"[^>]*>(.*?)</script>', fh.read(), re.S).group(1))
        return result, {row["id"]: row for row in data["nav"]["first"]}, data


class FirstDay(StartCase):
    def test_the_index_is_there_before_anything_is_approved(self):
        self.assertEqual([row["id"] for row in self.json("boards.json")["boards"]], ["shared/00-index"])
        result, rows, _ = self.rows()
        self.assertEqual((result.code, result.refused), (0, []))
        self.assertEqual({row["effective"] for row in rows.values()}, {"todo"})
        self.understood()
        result, rows, data = self.rows()
        self.assertEqual((result.code, result.refused), (0, []))
        row = rows["start/understanding-app"]
        self.assertEqual((row["effective"], row["at"], row["kind"]), ("proposed", "2026-05-01T10:00:00Z", "start"))
        self.assertTrue(os.path.isfile(self.project.path("dist", row["file"])))
        self.assertEqual(data["nav"]["boards"], [])             # they are no boards, so nothing counts them as such

    def test_every_other_board_still_waits_for_the_approval(self):
        self.understood()
        scaffold.add_boards(self.project, [{"id": "app/10-list", "title": "List", "purpose": "Every seed"}])
        result, _, data = self.rows()
        self.assertEqual((result.code, [r["id"] for r in result.refused]), (4, ["app/10-list"]))
        row = data["nav"]["boards"][0]
        self.assertEqual((row["effective"], row["purpose"]), ("todo", "Every seed"))

    def test_the_index_in_a_list_of_boards_is_passed_over(self):
        self.understood()
        _, entries = scaffold.add_boards(self.project, [{"id": "shared/00-index", "title": "Index", "kind": "index"},
                                                        {"id": "app/10-list", "title": "List", "purpose": "Every seed", "titles": {"ar": "القائمة"}}])
        self.assertEqual([e["id"] for e in entries], ["app/10-list"])
        self.assertEqual(scaffold._unsaid(self.project, entries)[0].count("app/10-list"), 1)      # no purpose in Arabic yet


class Pages(StartCase):
    def test_the_understanding_in_full(self):
        self.understood()
        self.rows()
        page = self.spoken("start--understanding-app.html")
        parts = {one["id"]: one for one in page["sections"]}
        self.assertEqual(list(parts), ["what", "who", "device", "ask", "profile"])
        self.assertEqual(parts["what"]["items"], [{"text": "A counter for `seeds` </script><b>."}])
        self.assertEqual(parts["who"]["items"], [{"text": "Volunteers, twice a week", "code": ["apps/app/main.ts:2"]}])
        self.assertEqual(parts["device"]["items"], [{"text": "The connection", "tag": "unknown"}])
        self.assertEqual(parts["ask"]["items"], [{"text": "The connection", "code": ["T-net@app"]}])
        self.assertEqual(page["figures"], [[0, "screens"], [1, "not known yet"]])
        self.assertEqual([row[1] for row in parts["profile"]["table"]["rows"]], [{"tag": "unknown"}, "Their work"])

    def test_its_status_follows_the_approval(self):
        self.understood()
        sha = uixlib.understanding_hash(self.project, "app")
        self.change("approvals.json", lambda d: d["approvals"].append({"id": "understanding/app", "kind": "understanding", "v": 1, "sha256": sha, "words": "yes, the app is right", "at": "2026-04-01T08:00:00Z", "date": "2026-04-01"}))
        row = next(row for row, _ in start.Start(self.project).understood())
        self.assertEqual((row["effective"], row["at"]), ("approved", "2026-04-01T08:00:00Z"))
        self.write("understanding/app.md", TEXT + "\n")
        self.assertEqual(next(row for row, _ in start.Start(self.project).understood())["effective"], "stale")

    def test_what_the_owner_decided(self):
        self.understood()
        self.change("board.config.json", lambda d: d.update(answers={"rev": 1, "project": {
            "publish": {"value": "local", "source": "user", "q": "F4", "said": "in Chrome", "rev": 1},
            "colour": {"value": "custom", "detail": {"hex": "#0a7d4f"}, "source": "auto", "q": "B2", "rev": 1}},
            "interfaces": {}, "unanswered": ["T-net@app"], "pending": [{"q": "B3", "text": "something round"}]}))
        self.rows()
        page = self.spoken("start--choices.html")
        rows = page["sections"][0]["table"]["rows"]
        self.assertEqual([[row[1]["text"], row[2], row[3]] for row in rows],
                         [["#0a7d4f", "Our proposal, you left it", {"code": ""}], ["Chrome, on this computer", "You", "in Chrome"]])
        self.assertEqual([row[1] for row in page["sections"][1]["table"]["rows"]], [{"tag": "open"}, {"text": "something round", "note": start.WORDS["en"]["pending"]}])
        self.assertEqual([one[0] for one in page["figures"]], [2, 1, 2, 0])

    def test_rules_notes_and_exceptions(self):
        self.write("rules/notes.json", {"v": 1, "notes": [{"id": "N-1", "words": "bigger numbers", "date": "2026-05-01"}]})
        self.write("rules/waivers.json", {"v": 1, "waivers": [{"id": "W-1", "kind": "break", "rules": ["CL4"], "scope": "project", "reason": "They want red", "advice": "Use green", "status": "active"},
                                                              {"id": "W-2", "kind": "break", "rules": ["CL5"], "scope": "project", "reason": "x", "advice": "y", "status": "closed"}]})
        row, page = start.Start(self.project).ruled({"library": 5, "used": 2, "project_rules": [{"id": "P-A-1", "name": "Big", "text": "T", "why": "W", "status": "proposed"}], "boards": []})
        self.assertEqual((row["effective"], [one[0] for one in page["figures"]]), ("info", [5, 2, 1, 1]))
        self.assertEqual([one["id"] for one in page["sections"]], ["own", "exceptions", "notes"])
        self.assertEqual(page["sections"][0]["cards"][0]["tag"], "proposed")

    def test_the_rules_to_offer_stand_on_a_page_outside_the_numbers(self):
        """One page with a button on the index. It is no board: no number, no approval, and it goes away with the last rule."""
        self.understood()
        _, rows, data = self.rows()
        rule = {"id": "P-A-1", "name": "Big", "text": "T", "why": "W", "first_board": "gone/board", "first_use": "a.json:3"}
        offer = lambda *more: start.write(self.project, data, data["nav"], {"project_rules": list(more)})
        offer(rule, dict(rule, id="P-A-2", overrides=["CL4"]), dict(rule, id="P-A-3", status="proposed"))
        page = self.page("start--offer.html")
        self.assertEqual(page["own"]["id"], "start/offer")
        self.assertNotIn("start/offer", [one["id"] for one in page["nav"]["first"]])
        self.assertNotIn("first_use", json.dumps(page), "never where a rule stands in the project")
        self.assertNotIn("gone/board", json.dumps(page))
        found = self.spoken("start--offer.html")
        self.assertEqual([(one["id"], one["over"]) for one in found["rules"]], [("P-A-1", []), ("P-A-2", ["CL4"])])
        self.assertEqual([one[0] for one in found["figures"]], [2, 1])
        offer(dict(rule, status="proposed"))
        self.assertFalse(os.path.exists(self.project.path("dist", "start--offer.html")))
        self.change("board.config.json", lambda config: config.update(demo=True))
        offer(rule)
        self.assertFalse(os.path.exists(self.project.path("dist", "start--offer.html")), "a demo has nobody to offer it")

    def test_the_questions_stay_until_they_are_answered(self):
        self.write("understanding/questions.json", {"set": "main", "rev": 2, "title": "Questions"})
        self.write("dist/questions.html", "<p>")
        waiting = lambda: [row["file"] for row, _ in start.Start(self.project).waiting()]
        self.assertEqual(waiting(), ["questions.html"])
        self.write("understanding/answers/main-r2.json", {"v": 1})
        self.assertEqual(waiting(), [])

    def test_a_page_without_a_source_goes_away(self):
        self.write("dist/start--understanding-old.html", "x")
        self.write("dist/other.html", "x")
        start.write(self.project, None, None)
        self.assertEqual([name for name in sorted(os.listdir(self.project.path("dist"))) if name.endswith(".html")], ["other.html"])

    def test_every_page_is_one_row_of_numbers_with_the_same_list(self):
        self.understood()
        _, rows, data = self.rows()
        row = data["nav"]["first"] + data["nav"]["boards"]
        self.assertEqual([one["step"] for one in row], list(range(1, len(row) + 1)))
        page = self.page("start--understanding-app.html")
        self.assertEqual([one["id"] for one in page["nav"]["first"]], list(rows))
        self.assertEqual([one["id"] for one in page["nav"]["first"] if one["current"]], ["start/understanding-app"])

    def test_a_name_in_two_languages_shows_the_one_that_is_read(self):
        name = "\u0645\u062a\u062c\u0631 | Store"
        self.assertEqual((start.only(name, "en"), start.only(name, "ar"), start.only("A | B", "en"), start.only("Store", "ar")), ("Store", "\u0645\u062a\u062c\u0631", "A | B", "Store"))

    def test_both_languages_say_the_same(self):
        self.assertEqual(set(start.WORDS["en"]), set(start.WORDS["ar"]))
        self.assertFalse([key for key, text in start.WORDS["ar"].items() if re.search("بورد|توكن|ثيم|موبايل|كارد", text)])


class Draft(StartCase):
    def test_a_draft_is_checked_and_leaves_when_a_look_is_chosen(self):
        self.assertEqual([f.check for f in look.draft(self.project)], ["D01"])
        self.write("look/draft.html", '<!doctype html><title>x</title><script src="https://cdn.example.com/a.js"></script>')
        self.assertEqual([f.check for f in look.draft(self.project)], ["D02", "D03"])
        self.write("look/draft.html", '<!doctype html><title>x</title><meta name="viewport" content="width=device-width"><p>Hi')
        self.assertEqual(look.draft(self.project), [])
        drawn = lambda: {row["id"]: row["effective"] for row, _ in start.Start(self.project).drawn()}
        self.assertEqual(drawn(), {"start/draft": "wip"})
        self.write("look/look.json", {"v": 1, "choice": {"direction": "market", "at": "2026-05-01T10:00:00Z"}})
        self.write("dist/look.html", "x")
        self.assertEqual(drawn(), {"start/look": "approved"})


class WhereItOpens(StartCase):
    def test_the_command_of_each_system(self):
        self.assertEqual(build.open_command("p", "darwin")[0], "open")
        self.assertEqual(build.open_command("p", "win32")[-1], "p")
        with mock.patch.dict(os.environ, {"DISPLAY": ":0"}):
            self.assertEqual(build.open_command("p", "linux", {"chromium": 1, "xdg-open": 1}.get), ["chromium", "p"])
            self.assertIsNone(build.open_command("p", "linux", {}.get))
        with mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}):
            self.assertIsNone(build.open_command("p", "linux", {"chromium": 1}.get))

    def test_it_opens_where_the_owner_said(self):
        self.rows()
        ran = []
        with mock.patch.object(build, "open_command", lambda path: ["chrome", path]):
            opened = lambda name=None: "\n".join(build.open_page(self.project, name, lambda command, **_: ran.append(command))[0])
            self.assertIn("nobody asked the owner", opened())
            self.answer("local")
            said = opened()
            self.assertEqual(said.split("\n")[0], "opened " + self.project.path("dist/index.html"))
            self.assertIn("one private page in Claude", said)           # and the offer to put the boards on the one artifact
            self.answer("artifact")
            self.assertIn("private page", opened())
            self.assertEqual(len(ran), 2)           # nothing opens on this computer when the owner chose Claude
            for name in ("../board.config.json", "none.html"):
                with self.assertRaises(build.BuildError):
                    opened(name)

    def answer(self, value):
        self.assertEqual(boardconfig.main(["set", "--project", self.tmp, "--key", "publish", "--value", value, "--said", "there"]), 0)

    def test_it_is_not_asked_twice(self):
        self.understood()
        out = self.project.path("understanding/questions.json")
        asked = lambda: next(q["ask"] for q in uixlib.read_json(out)["questions"] if q["code"] == "F4")
        make = lambda: questions.main(["new", "--project", self.tmp, "--set", "main", "--lang", "en", "--out", out])
        self.assertEqual(make(), 0)
        self.assertTrue(asked())
        self.answer("artifact")
        self.assertEqual(make(), 0)
        self.assertFalse(asked())


if __name__ == "__main__":
    unittest.main()
