"""The board kinds brand, texts and flows, and what the shell gained with them (p4-base-boards.md 7.1)."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import p1_helpers as h
import uixlib

LOGO, TEXTS, FLOWS, SYSTEM, SAMPLE = "shared/01-logo", "app/07-texts", "app/08-flows", "shared/02-design-system", "app/10-sample"
SVG = """<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:edit="urn:edit"
 width="120" height="40" onload="alert(1)" edit:note="x"><metadata>made by hand</metadata><script>alert(2)</script>
<style>.a{fill:url(#g)} .b{fill:url("https://x.test/p")} @import "https://x.test/c.css";</style>
<defs><linearGradient id="g"><stop offset="0" stop-color="#0a5"/></linearGradient></defs>
<a xlink:href="https://x.test/"><path d="M0 0h9v9z"/></a><image xlink:href="https://x.test/i.png" width="9" height="9"/>
<g onclick="alert(3)"><rect class="a" width="120" height="40"/><use xlink:href="#g"/></g><text x="4" y="20">A &amp; B</text></svg>
"""
BRAND = {
    "v": 1, "source": "existing", "story": {"text": "@logo.story", "basis": "reading", "ref": ""},
    "files": [{"id": "full-light", "file": "brand/logo/full-light.svg", "use": "On light surfaces", "on": "light"},
              {"id": "full-dark", "file": "brand/logo/full-dark.png", "use": "On dark surfaces", "on": "dark", "proposed": True}],
    "sections": [{"id": "idea", "title": "@logo.idea.title", "text": "@logo.idea.text", "shows": ["full-light"]}],
    "sizes": [{"px": 64, "file": "full-light"}, {"px": 16, "file": "full-light"}],
    "clear": {"unit": "Height of the letter", "text": "@logo.clear"},
    "wrong": [{"text": "@logo.wrong.stretch", "shows": "full-light", "how": "stretch"}],
    "ready": [{"place": "@logo.place.tab", "status": "ready", "reason": "", "fix": "", "file": "brand/logo/full-light.svg"},
              {"place": "@logo.place.stamp", "status": "needs-version", "reason": "@logo.reason", "fix": "@logo.fix", "file": None}],
    "missing": [{"name": "mark-small.svg", "size": "16 x 16", "why": "@logo.missing"}]}
FLOW = {
    "v": 1, "flows": [{"id": "find", "title": "@flow.find", "goal": "@flow.find.goal", "role": "admin", "steps": [
        {"id": "s1", "board": None, "screen": "", "state": "", "label": "@flow.mail", "note": "", "next": [{"to": "s2", "on": "@flow.on.open"}], "end": False},
        {"id": "s2", "board": SAMPLE, "screen": "list", "state": "default", "label": "@flow.look", "note": "@flow.note", "next": [], "end": True}]}],
    "outside": []}
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360606060000000050001a5f645400000000049454e44ae426082")
WORDS = {"logo.story": "Two people meet at one table.", "logo.idea.title": "The idea", "logo.idea.text": "One line joins two points.",
         "logo.clear": "Leave the height of the letter free.", "logo.wrong.stretch": "Do not stretch it.", "logo.place.tab": "Browser tab",
         "logo.place.stamp": "Stamp", "logo.reason": "It has two colours.", "logo.fix": "Draw it in one colour.", "logo.missing": "The full one is not clear.",
         "flow.find": "Find an order", "flow.find.goal": "Know where an order is.", "flow.mail": "A message arrives", "flow.on.open": "Open the link",
         "flow.look": "Look at the list", "flow.note": "The order is marked.", "error.net": "No connection. {n} tries left.", "texts.errors": "Errors"}


def add_kinds(project, langs=("en",)):
    """Add one board of each new kind, and a design system, to a small project."""
    boards = uixlib.read_json(project.path("boards.json"))
    known = [b["id"] for b in boards["boards"]]
    for name, kind in ((LOGO, "brand"), (SYSTEM, "system"), (TEXTS, "texts"), (FLOWS, "flows")):
        if name in known:
            continue
        side, slug = name.split("/")
        boards["boards"].append({"id": name, "interface": side, "kind": kind, "title": slug[3:].replace("-", " ").capitalize(), "needs": [],
                                 "status": "wip", "version": 1})
        own = {"v": 1, "id": name, "step": int(slug[:2]), "title": slug[3:].capitalize(), "screens": [], "components": [], "rules": [],
               "summary": ["One line."]}
        if kind == "texts":
            own["texts"] = {"groups": [{"id": "errors", "title": "@texts.errors", "prefix": "error."}], "never": ["logo.place.tab"],
                            "limits": {"error.": {"chars": 10, "why": "The narrowest phone"}}}
        uixlib.write_json(project.path("boards/%s/board.json" % name), own)
        uixlib.write_json(project.path("boards/%s/cover.json" % name), {"v": 1, "base": {"brand": "logo", "system": "design-system"}.get(kind, kind),
                                                                       "items": []})
    uixlib.write_json(project.path("boards.json"), boards)
    uixlib.write_json(project.path("boards/%s/brand.json" % LOGO), BRAND)
    uixlib.write_json(project.path("boards/%s/flows.json" % FLOWS), FLOW)
    uixlib.write_text(project.path("brand/logo/full-light.svg"), SVG)
    with open(project.path("brand/logo/full-dark.png"), "wb") as fh:
        fh.write(PNG)
    for lang in langs:
        h.edit_json(project.path("data/strings.%s.json" % lang), lambda s: s.update(WORDS))


class Kinds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="uix kinds ")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.project = h.make_min(self.tmp)
        add_kinds(self.project)

    def path(self, *parts):
        return self.project.path(*parts)

    def edit(self, rel, fn):
        h.edit_json(self.path(rel), fn)

    def build(self, code=0):
        got, out, err = h.run("build", "build", "--json", "--project", self.tmp)
        self.assertEqual(got, code, out + err)
        return json.loads(out)

    def check(self, code=None):
        """[(level, path, message)] of C12."""
        got, out, err = h.run("check", "--json", "--project", self.tmp)
        self.assertEqual("", err)
        if code is not None:
            self.assertEqual(got, code, out)
        return [(f["level"], f["path"], f["message"]) for f in json.loads(out)["findings"] if f["check"] == "C12"]

    def errors(self):
        return [row for row in self.check() if row[0] == "error"]

    def html(self, name):
        with open(self.path("dist", uixlib.board_stem(name) + ".html"), encoding="utf-8") as fh:
            return fh.read()

    def data(self, name):
        return h.read_data(self.path("dist", uixlib.board_stem(name) + ".html"))

    def frame(self, name):
        found = re.search(r'<script type="application/json"[^>]*>(.*?)</script>', self.data(name)["frameDoc"], re.S)
        return json.loads(found.group(1))


class BuildTest(Kinds):
    def test_each_kind_builds_and_passes_the_checks(self):
        result = self.build()
        self.assertEqual([f for f in result["findings"] if f["level"] == "error"], [])
        self.check(code=0)
        files = uixlib.read_json(self.path("dist/.manifest.json"))["files"]
        for name in (LOGO, TEXTS, FLOWS, SYSTEM):
            with self.subTest(board=name):
                self.assertIn("dist/%s.html" % uixlib.board_stem(name), files)
                self.assertIn("UIX.template('%s'" % self.data(name)["board"]["kind"], self.data(name)["frameDoc"])

    def test_the_brand_surface_is_the_same_in_every_theme(self):
        """In the dark theme the button turns light, and a white mark on it could not be read."""
        self.build()
        brand = self.frame(LOGO)["brand"]
        colours = uixlib.read_json(self.path("tokens/tokens.lock.json"))["colors"]["light"]
        self.assertEqual((brand["surfaces"]["brand"], brand["ink"]), tuple(uixlib.hex_from_rgba(colours[k]) for k in ("action.bg", "action.text")))
        with open(os.path.join(h.PLUGIN, "templates", "engine", "templates", "brand", "template.js"), encoding="utf-8") as fh:
            self.assertIn("name === 'brand' && brand.ink", fh.read())

    def test_a_fault_in_the_parts_does_not_stop_the_logo_board(self):
        """Note 28: two errors of the design system refused an approval of a logo that was ready."""
        import check
        self.edit("tokens/semantic.json", lambda d: d["pairs"].append({"fg": "text.gone", "bg": "bg.page", "min": 4.5, "use": "x"}))
        found = {name: [f for f in check.run(uixlib.find_project(os.path.dirname(self.path("boards.json"))), boards=[name]) if f.check == "C07" and f.level == "error"]
                 for name in (LOGO, FLOWS, TEXTS, SYSTEM, SAMPLE)}
        self.assertEqual({name: bool(rows) for name, rows in found.items()}, {LOGO: False, FLOWS: False, TEXTS: False, SYSTEM: True, SAMPLE: True})

    def test_where_the_pages_of_an_interface_run(self):
        for change, wanted in ((dict(tech="vue"), ("browser", False)), (dict(tech="SwiftUI"), ("native", False)), (dict(tech="flutter", behind=True), ("native", True)),
                               (dict(tech="vue", runs="installed"), ("installed", True)), (dict(runs="browser"), ("browser", False))):
            self.edit("interfaces.json", lambda d: d["interfaces"][0].update(change))
            self.build()
            self.assertEqual(self.data(SAMPLE)["surface"], {"runs": wanted[0], "behind": wanted[1]})
        self.edit("interfaces.json", lambda d: d["interfaces"][0].update(runs="tv"))
        import check
        said = [f.message for f in check.run(uixlib.find_project(os.path.dirname(self.path("boards.json")))) if f.check == "C12"]
        self.assertTrue(any('"runs" is "browser", "installed" or "native"' in one for one in said), said)

    def test_empty_files_of_a_new_board_build(self):
        for kind, name, file in (("brand", LOGO, "brand.json"), ("flows", FLOWS, "flows.json")):
            import baseboards
            uixlib.write_json(self.path("boards/%s/%s" % (name, file)), baseboards.skeleton(kind)[1])
        self.build()

    def test_the_logo_file_loses_everything_that_could_run_or_load(self):
        self.build()
        svg = self.frame(LOGO)["brand"]["logos"]["full-light"]["svg"]
        for word in ("<script", "onload", "onclick", "alert", "x.test", "metadata", "edit:", "@import", "<a ", "<image"):
            with self.subTest(word=word):
                self.assertNotIn(word, svg)
        self.assertIn('viewBox="0 0 120 40"', svg)
        self.assertIn("A &amp; B", svg)
        self.assertNotIn("alert(", self.html(LOGO))

    def test_ids_of_two_logo_files_never_meet(self):
        self.build()
        logos = self.frame(LOGO)["brand"]["logos"]
        ids = [set(re.findall(r'\bid="([^"]+)"', one["svg"])) for one in logos.values() if "svg" in one]
        self.assertEqual(len(ids), 2)
        self.assertFalse(ids[0] & ids[1])
        for one in (row["svg"] for row in logos.values() if "svg" in row):
            for used in re.findall(r"url\(#([^)]+)\)", one):
                self.assertIn('id="%s"' % used, one)

    def test_a_picture_becomes_data_and_a_large_one_is_an_error(self):
        self.build()
        self.assertTrue(self.frame(LOGO)["brand"]["logos"]["full-dark"]["uri"].startswith("data:image/png;base64,"))
        with open(self.path("brand/logo/full-dark.png"), "ab") as fh:
            fh.write(b"\0" * (513 * 1024))
        found = [f for f in self.build(code=1)["findings"] if f["path"] == "brand/logo/full-dark.png"]
        self.assertEqual([f["level"] for f in found], ["error"])

    def test_a_flow_knows_the_file_of_each_step(self):
        self.build()
        target = self.frame(FLOWS)["flows"]["targets"][SAMPLE]
        self.assertTrue(os.path.isfile(self.path("dist", target["file"])))
        self.assertEqual([s["id"] for s in target["screens"]], ["list"])
        self.assertEqual([s["id"] for s in target["screens"][0]["states"]], ["default"])

    def test_texts_say_who_uses_them(self):
        self.build()
        texts = self.frame(TEXTS)["texts"]
        self.assertEqual(texts["users"]["list.title"], ["pages/app/sample-list"])
        self.assertEqual(texts["users"]["flow.look"], ["boards/" + FLOWS])
        self.assertNotIn("error.net", texts["users"])
        self.assertEqual((texts["never"], list(texts["limits"])), (["logo.place.tab"], ["error."]))

    def test_the_design_system_gets_what_a_component_promises(self):
        uixlib.write_text(self.path("components/chip/component.js"), "UIX.component('chip', function () { return ''; });\n")
        uixlib.write_text(self.path("components/chip/component.css"), ".c-chip{margin:0}\n")
        sha = uixlib.sha256_bytes(b"UIX.component('chip', function () { return ''; });\n.c-chip{margin:0}\n")
        meta = {"v": 1, "name": "chip", "states": ["default"], "variants": [], "strings": [], "rules": [],
                "a11y": {"role": "button", "name": "its text", "keys": [{"key": "Enter", "does": "press"}]},
                "dir": {"mirrors": ["the arrow"], "fixed": []}, "native": {"web": {"name": "button", "checked": None, "ref": None}},
                "starter": {"from": "button", "sha": sha}}
        uixlib.write_json(self.path("components/chip/meta.json"), meta)
        self.edit("interfaces.json", lambda d: d["interfaces"][0].update(tech="Vue 3"))
        for name in (SYSTEM, SAMPLE):
            self.edit("boards/%s/board.json" % name, lambda b: b.update(components=["chip"]))
        self.build()
        frame = self.frame(SYSTEM)
        row = frame["components"][0]
        self.assertEqual((row["a11y"], row["dir"]), (meta["a11y"], meta["dir"]))
        self.assertEqual(sorted(frame["usage"]["chip"]), [SAMPLE, SYSTEM])
        self.assertTrue(row["starter"]["unchanged"])
        native = [{"platform": "web", "name": "button", "checked": None, "ref": None}]
        self.assertEqual(self.data(SAMPLE)["spec"]["components"][0]["native"], native)
        uixlib.write_text(self.path("components/chip/component.css"), ".c-chip{margin:1px}\n")
        self.build()
        self.assertFalse(self.frame(SYSTEM)["components"][0]["starter"]["unchanged"])


    def test_the_design_system_gets_the_icons_and_what_a_sample_needs(self):
        uixlib.write_text(self.path("brand/icons/sprite.svg"), '<svg xmlns="http://www.w3.org/2000/svg"><symbol id="back" data-mirror="yes" viewBox="0 0 24 24"/>'
                          '<symbol viewBox="0 0 24 24" data-mirror="no" id="clock"/><symbol id="new" viewBox="0 0 24 24"><g id="inside"/></symbol></svg>')
        uixlib.write_text(self.path("components/chip/component.js"), "UIX.component('chip', function () { return ''; });\n")
        uixlib.write_json(self.path("components/chip/meta.json"), {"v": 1, "name": "chip", "states": ["default"], "sample": {"label": "@flow.look"}})
        self.edit("boards/%s/board.json" % SYSTEM, lambda b: b.update(components=["chip"]))
        self.build()
        frame = self.frame(SYSTEM)
        self.assertEqual([(row["id"], row["mirrors"]) for row in frame["icons"]], [("back", True), ("clock", False), ("new", None)])
        self.assertEqual(frame["components"][0]["sample"], {"label": "@flow.look"})
        self.assertEqual(self.errors(), [])

    def test_a_colour_family_that_no_role_uses_is_told_apart(self):
        self.build()
        used = self.frame(SYSTEM)["tokens"]["roles"]
        self.assertIn("neutral", used)
        self.assertNotIn("secondary", used)
        with open(os.path.join(h.PLUGIN, "templates/engine/templates/system/template.js"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertIn("tokens.roles.indexOf(family) === -1", text)

    def test_the_height_of_the_window_never_feeds_a_frame_that_is_as_high_as_its_content(self):
        uixlib.write_text(self.path("components/chip/component.js"), "UIX.component('chip', function () { return ''; });\n")
        uixlib.write_text(self.path("components/chip/component.css"), ".c-chip{min-block-size:100dvh;max-block-size:calc(50vh - 8px);inline-size:20vw}\n")
        uixlib.write_json(self.path("components/chip/meta.json"), {"v": 1, "name": "chip", "states": ["default"]})
        for name in (SYSTEM, SAMPLE):
            self.edit("boards/%s/board.json" % name, lambda b: b.update(components=["chip"]))
        self.build()
        css = {name: re.search(r"\.c-chip\{[^}]*\}", self.data(name)["frameDoc"]).group() for name in (SYSTEM, SAMPLE)}
        self.assertNotRegex(css[SYSTEM], r"\d[sld]?vh")
        self.assertIn("inline-size:20vw", css[SYSTEM])
        self.assertIn("min-block-size:100dvh;max-block-size:calc(50vh - 8px)", css[SAMPLE])

    def test_names_in_the_language_of_the_reader(self):
        self.edit("boards.json", lambda d: next(b for b in d["boards"] if b["id"] == SAMPLE).update(titles={"ar": "BOARD-AR"}))
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b["screens"][0].update(labels={"ar": "SCREEN-AR"}))
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b["screens"][0]["states"][0].update(labels={"ar": "STATE-AR"}))
        self.edit("interfaces.json", lambda d: d["interfaces"][0]["roles"][0].update(labels={"ar": "ROLE-AR"}))
        self.edit("board.config.json", lambda c: c["project"].update(barLang="ar"))
        self.build()
        target = self.frame(FLOWS)["flows"]["targets"][SAMPLE]
        self.assertEqual((target["titles"]["ar"], target["screens"][0]["labels"]["ar"], target["screens"][0]["states"][0]["labels"]["ar"]),
                         ("BOARD-AR", "SCREEN-AR", "STATE-AR"))
        self.assertEqual([r["labels"]["ar"] for r in self.frame(FLOWS)["flows"]["roles"] if r.get("labels")], ["ROLE-AR"])
        data = self.data(SAMPLE)
        self.assertEqual(data["board"]["titles"], {"ar": "BOARD-AR"})
        self.assertEqual([b["titles"] for b in data["nav"]["boards"] if b.get("titles")], [{"ar": "BOARD-AR"}])
        self.assertEqual(data["screens"][0]["labels"], {"ar": "SCREEN-AR"})
        self.assertEqual(data["axes"][0]["values"][0]["labels"], {"ar": "ROLE-AR"})
        self.assertIn("<title>BOARD-AR", self.html(SAMPLE))
        self.assertEqual(self.errors(), [])


class CheckTest(Kinds):
    def names(self):
        out = h.run("check", "--json", "--project", self.tmp)[1]
        return [f for f in json.loads(out)["findings"] if "The plain name" in f["message"]]

    def test_a_name_that_lacks_a_language_is_a_warning(self):
        self.edit("board.config.json", lambda c: c.update(langs=[{"id": "en", "label": "English"}, {"id": "ar", "label": "AR"}, {"id": "ckb", "label": "CKB"}]))
        self.assertEqual(self.names(), [])          # nobody has begun: plain names are fine
        self.edit("boards.json", lambda d: dict(d, boards=[dict(b, titles={"ar": "x", "ckb": "y"}) for b in d["boards"]]))
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b["screens"][0].update(labels={"ar": "z", "ckb": " "}))
        found, own = self.names(), "boards/%s/board.json" % SAMPLE
        self.assertEqual({f["level"] for f in found}, {"warning"})
        self.assertNotIn("boards.json", [f["path"] for f in found])
        screen = uixlib.read_json(self.path(own))["screens"][0]["label"]
        said = {lang: [f["message"] for f in found if f["path"] == own and '"%s"' % lang in f["message"]] for lang in ("ar", "ckb")}
        self.assertEqual([len(said["ar"]), len(said["ckb"])], [1, 1])
        self.assertIn(screen, said["ckb"][0])
        self.assertNotIn(screen, said["ar"][0])

    def test_a_step_on_an_unknown_place_is_named(self):
        for change, words in (({"screen": "gone"}, 'the screen "gone"'), ({"board": "app/99-x"}, 'the board "app/99-x"'), ({"state": "gone"}, 'the state "gone"')):
            flow = json.loads(json.dumps(FLOW))
            flow["flows"][0]["steps"][1].update(change)
            uixlib.write_json(self.path("boards/%s/flows.json" % FLOWS), flow)
            with self.subTest(change=change):
                found = self.errors()
                self.assertEqual(len(found), 1, found)
                self.assertIn('Step "s2" of the flow "find"', found[0][2])
                self.assertIn(words, found[0][2])

    def test_outside_rows_and_next_steps_are_checked(self):
        flow = json.loads(json.dumps(FLOW))
        flow["outside"].append({"board": SAMPLE, "screen": "gone", "reason": "@flow.note"})
        flow["flows"][0]["steps"][0]["next"][0]["to"] = "s9"
        uixlib.write_json(self.path("boards/%s/flows.json" % FLOWS), flow)
        self.assertEqual(len(self.errors()), 2)

    def test_a_missing_logo_file_is_an_error(self):
        os.unlink(self.path("brand/logo/full-dark.png"))
        self.assertEqual([row[1] for row in self.errors()], ["boards/%s/brand.json" % LOGO])
        self.edit("boards/%s/brand.json" % LOGO, lambda b: b["files"][0].update(file="../../secret.svg"))
        self.assertEqual(len([m for _, _, m in self.errors() if "secret.svg" in m]), 1)

    def test_meta_keys(self):
        meta = {"v": 1, "name": "chip", "states": ["default"], "variants": [], "strings": [], "rules": [], "starter": {"from": "badge", "sha": "0" * 64},
                "a11y": {"role": "x", "keys": [{"key": "Tab", "does": "x"}]}, "dir": {"mirrors": [], "fixed": []}, "native": {"web": {"name": "x", "checked": None, "ref": None}}}
        uixlib.write_text(self.path("components/chip/component.js"), "UIX.component('chip', function () { return ''; });\n")
        uixlib.write_json(self.path("components/chip/meta.json"), meta)
        self.assertEqual(self.errors(), [])
        uixlib.write_json(self.path("components/chip/meta.json"), dict(meta, foo=1))
        self.assertEqual([m for _, _, m in self.errors()], ['Unknown key "foo".'])

    def test_unknown_keys_of_the_new_files(self):
        for name, file in ((LOGO, "brand.json"), (FLOWS, "flows.json"), (TEXTS, "cover.json")):
            self.edit("boards/%s/%s" % (name, file), lambda d: d.update(foo=1))
        self.assertEqual([m for _, _, m in self.errors()], ['Unknown key "foo".'] * 3)

    def test_texts_of_the_new_files_count_as_used(self):
        got, out, _ = h.run("check", "--json", "--project", self.tmp)
        idle = [f["message"] for f in json.loads(out)["findings"] if f["check"] == "C05"]
        self.assertEqual(idle, ['String "error.net" is not used.'])
        self.edit("data/strings.en.json", lambda s: s.pop("logo.story") and None)
        got, out, _ = h.run("check", "--json", "--project", self.tmp)
        self.assertIn('String "logo.story" is missing in "en".', out.replace('\\"', '"'))


class RebuildTest(Kinds):
    def rebuilt(self):
        return sorted(self.build()["built"])

    def test_own_files_rebuild_only_their_board(self):
        self.build()
        self.assertEqual(self.rebuilt(), [])
        for name, file in ((FLOWS, "cover.json"), (LOGO, "cover.json"), (FLOWS, "flows.json")):
            with open(self.path("boards/%s/%s" % (name, file)), "a", encoding="utf-8") as fh:
                fh.write("\n")
            with self.subTest(file=file, board=name):
                rest = {TEXTS} if file != "cover.json" else set()       # the texts board says who uses a text
                self.assertEqual(set(self.rebuilt()) - rest, {name})

    def test_a_logo_file_belongs_to_its_board(self):
        """Every page shows the logo beside the name of the project, so all are written again. Only the logo board changed."""
        rows = lambda: {n: r["hash"] for n, r in uixlib.read_json(self.path("dist/.manifest.json"))["boards"].items()}
        self.build()
        before = rows()
        with open(self.path("boards/%s/brand.json" % LOGO), "a", encoding="utf-8") as fh:
            fh.write("\n")
        self.build()
        self.assertLessEqual({name for name, sha in rows().items() if sha != before[name]}, {LOGO, TEXTS})
        before = rows()
        uixlib.write_text(self.path("brand/logo/full-light.svg"), SVG.replace("A &amp; B", "C"))
        result = self.build()
        self.assertEqual([name for name, sha in rows().items() if sha != before[name]], [LOGO])
        self.assertEqual(result["report"]["boards"][[r["id"] for r in result["report"]["boards"]].index(LOGO)]["why"], ["own"])

    def test_another_board_does_not_change_the_hash_that_an_approval_binds(self):
        def hashes():
            self.build()
            rows = uixlib.read_json(self.path("dist/.manifest.json"))["boards"]
            return {n: rows[n]["hash"] for n in (LOGO, SYSTEM, FLOWS)}
        first = hashes()
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b["summary"].append("More."))
        self.assertEqual(hashes(), first)
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b["screens"][0].update(label="Another name"))
        now = hashes()
        self.assertEqual((now[LOGO], now[SYSTEM]), (first[LOGO], first[SYSTEM]))
        self.assertNotEqual(now[FLOWS], first[FLOWS])


class FontTest(Kinds):
    def font(self, licence):
        import test_p1_glyphs as fonts
        raw = fonts.font([ord(c) for c in "abc"])
        os.makedirs(self.path("vendor/fonts"), exist_ok=True)
        with open(self.path("vendor/fonts/Own.ttf"), "wb") as fh:
            fh.write(raw)
        row = {"family": "Own Sans", "file": "vendor/fonts/Own.ttf", "weight": 400, "langs": [], "license": licence}
        self.edit("tokens/type.json", lambda t: t.update(fonts=[row]))
        h.run("build", "build", "--project", self.tmp)
        return self.data(SAMPLE)

    def test_a_closed_licence_stays_out_of_the_file(self):
        for licence in ("owned", "", "unknown", "Commercial, one desk", "MITRE internal"):
            data = self.font(licence)
            with self.subTest(licence=licence):
                self.assertNotIn("base64", data["frameDoc"])
                self.assertIn('local("Own Sans', data["frameDoc"])
                self.assertEqual([f["embedded"] for f in data["spec"]["fonts"]], [False])
                self.assertIn("{n}", data["bar"]["font.withheld"])

    def test_an_open_licence_is_embedded(self):
        for licence in ("OFL", "OFL-1.1", "Apache-2.0"):
            data = self.font(licence)
            with self.subTest(licence=licence):
                self.assertIn("base64,", data["frameDoc"])
                self.assertNotIn('local("', data["frameDoc"])
                self.assertEqual([f["embedded"] for f in data["spec"]["fonts"]], [True])


class ShellTest(Kinds):
    def test_print_view_and_the_new_parts_of_the_specification(self):
        self.edit("boards/%s/board.json" % SAMPLE, lambda b: b.update(behaviour=[{"what": "Press a row", "does": "It opens."}],
                                                                     access=[{"what": "Keyboard", "how": "Tab reaches every row."}]))
        self.build()
        text, spec = self.html(SAMPLE), self.data(SAMPLE)["spec"]
        self.assertIn("wb-print", text)
        self.assertIn("@media print", text)
        self.assertEqual(spec["behaviour"][0]["does"], "It opens.")
        self.assertEqual(spec["access"][0]["how"], "Tab reaches every row.")

    def test_wrong_shapes_name_the_file(self):
        for name, file, change in ((LOGO, "brand.json", {"files": "x"}), (FLOWS, "flows.json", {"flows": [{"steps": "x"}]})):
            before = uixlib.read_json(self.path("boards", *name.split("/"), file))
            self.edit("boards/%s/%s" % (name, file), lambda d: d.update(change))
            got, out, err = h.run("build", "build", "--project", self.tmp)
            with self.subTest(file=file):
                self.assertEqual(got, 2, out + err)
                self.assertIn("boards/%s/%s: " % (name, file), err)
            uixlib.write_json(self.path("boards", *name.split("/"), file), before)


if __name__ == "__main__":
    unittest.main()
