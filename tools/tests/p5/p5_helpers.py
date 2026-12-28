"""Shared project of the P5 tests: an openapi file, two reading reports, the analyst's lines files and one board."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import p1_helpers as engine  # noqa: E402

import backend  # noqa: E402
import uixlib  # noqa: E402

BOARD = "app/10-sample"

REPORT = """# uixmap-reading v1
part: backend
reader: %d of 2
interface: app
root: .
## READ
- openapi.json | %s
## SKIPPED
- none
## FACTS
- endpoint | orders | List of orders | openapi.json:8
## UNKNOWN
- none
"""
API = """# uixmap-api v1
- GET /orders | List of orders | in: q:string, sort:string, page:int | out: rows:Map<string, Order>, total:int | roles: any | list: search, sort, page | openapi.json:8-9
- GET /orders/{id} | One order | in: id:string | out: id:string, total:number | roles: any | list: - | openapi.json:12
- PUT /orders/{id}/status | Change the status | in: status:string | out: - | roles: owner | list: - | openapi.json:20
"""
SCREENS = """# uixmap-screens v1
- app | sample-list | rows of the list | GET /orders | rows | yes | openapi.json:8 | -
- app | details | order header | GET /orders/:orderId | total | partial | openapi.json:12 | no customer phone
- app | details | print | - | - | later | - | gap:print-order
"""
GAPS = """# uixmap-gaps v1
- accept-order | Accept an order with one press | POST /orders/{id}/accept | reason:string, notify:bool | high | app/sample-list | Two steps today, on every order | openapi.json:1-20
- print-order | A receipt to print | GET /orders/{id}/receipt | - | low | app/details | The shop gives paper | openapi.json:12
"""
ELEMENTS = [
    {"screen": "list", "element": "rows", "endpoint": "GET /orders", "field": "rows", "backend": "yes"},
    {"screen": "list", "element": "accept button", "endpoint": "-", "field": "gap:accept-order", "backend": "missing"}]
AXIS = {"id": "api", "label": "API", "values": [{"id": "ideal", "label": "Ideal"}, {"id": "today", "label": "API today"}]}
PAGE = ('<main class="p-sample-list"><h1>{{t:list.title}}</h1>'
        '<p data-el="accept button" data-when="api:ideal">{{t:list.title}}</p></main>\n')


class BackendCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="uixmap-p5-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.project = engine.make_min(self.root, config={"answers": {"project": {
            "ideal": {"value": "ideal-issues", "source": "user", "q": "D2", "rev": 1},
            "backend_access": {"value": "auto", "source": "auto", "q": "D1", "rev": 1}}}},
            board={"elements": ELEMENTS, "axes": [AXIS]}, files={"pages/app/sample-list/page.html": PAGE})
        shutil.copy(os.path.join(HERE, "fixtures", "openapi.json"), self.root)
        with open(os.path.join(self.root, "openapi.json"), encoding="utf-8") as fh:
            self.total = len(fh.read().splitlines())
        for name, text in (("reading/backend-1.md", REPORT % (1, "1-20 of %d" % self.total)),
                           ("reading/backend-2.md", REPORT % (2, "21-%d of %d" % (self.total, self.total)))):
            self.put("understanding/" + name, text)
        for name, text in ((backend.API, API), (backend.SCREENS, SCREENS), (backend.GAPS, GAPS)):
            self.put("backend/" + name, text)
        screen = {"part": ["list"], "job": ["track"], "stakes": [], "shape": [], "volume": [], "evidence": "user: x"}
        self.put("understanding/app.profile.json", {"v": 1, "interface": "app", "facets": {}, "screens": [
            dict(screen, id="sample-list"), dict(screen, id="details")]})

    def put(self, rel, content):
        (uixlib.write_text if isinstance(content, str) else uixlib.write_json)(self.project.path(rel), content)

    def read(self, rel):
        with open(self.project.path(rel), encoding="utf-8") as fh:
            return fh.read()

    def json(self, rel):
        return uixlib.read_json(self.project.path(rel))

    def edit(self, rel, old, new):
        text = self.read(rel)
        self.assertIn(old, text)
        self.put(rel, text.replace(old, new, 1))

    def run_script(self, *args, code=0):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            got = backend.main(list(args) + ["--project", self.root])
        self.assertEqual(got, code, out.getvalue())
        return out.getvalue()

    def elements(self, change):
        engine.edit_json(self.project.path("boards/%s/board.json" % BOARD), change)

    def status(self, word):
        engine.edit_json(self.project.path("boards.json"), lambda d: d["boards"][0].update(status=word))
