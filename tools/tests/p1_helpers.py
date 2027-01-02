"""Shared helpers for the P1 tests. Python 3.9, standard library only.

Importing this file fixes the clock (UIXMAP_NOW) and puts the plugin scripts on sys.path.
"""
import sys

sys.dont_write_bytecode = True

import atexit
import html.parser
import json
import os
import shutil
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(ROOT, "plugins", "uixmap")
NOW = "2026-01-01T00:00:00Z"

os.environ["UIXMAP_NOW"] = NOW
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["CLAUDE_CONFIG_DIR"] = tempfile.mkdtemp(prefix="uix claude ")      # no test writes into the folder of the user
atexit.register(shutil.rmtree, os.environ["CLAUDE_CONFIG_DIR"], True)
if os.path.join(PLUGIN, "scripts") not in sys.path:
    sys.path.insert(0, os.path.join(PLUGIN, "scripts"))

import uixlib

_OUTSIDE_ENV = ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "UIXMAP_ASSETS", "UIXMAP_SCRIPTS")


def script(name):
    """Path of a plugin script: "build" or "build.py"."""
    return os.path.join(PLUGIN, "scripts", name if name.endswith(".py") else name + ".py")


def run(script_name, *args, cwd=None, env=None, stdin=None):
    """Run a plugin script (name or absolute path). Returns (code, stdout text, stderr text).

    env adds to the current environment; a value of None removes the name. stdin: text, bytes,
    or an object that is sent as JSON.
    """
    full = {k: v for k, v in os.environ.items() if k not in _OUTSIDE_ENV}
    for key, value in (env or {}).items():
        if value is None:
            full.pop(key, None)
        else:
            full[key] = str(value)
    if stdin is not None and not isinstance(stdin, (str, bytes)):
        stdin = json.dumps(stdin, ensure_ascii=False)
    if isinstance(stdin, str):
        stdin = stdin.encode("utf-8")
    path = script_name if os.path.isabs(script_name) else script(script_name)
    done = subprocess.run([sys.executable, path] + [str(a) for a in args], cwd=cwd or ROOT, env=full,
                          input=stdin or b"", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def make_demo(tmp):
    """The demo project of p1-engine.md section 5, made by scaffold.py."""
    code, out, err = run("scaffold", "init", "--project", tmp, "--demo", "--langs", "en,ar,ckb",
                         "--themes", "light,dark", "--brand", "#3d6bd6", "--id", "sample",
                         "--name", "Sample project")
    if code != 0:
        raise AssertionError("scaffold.py init failed with exit %d\n%s%s" % (code, out, err))
    return uixlib.find_project(tmp)


# ---------------------------------------------------------------- smallest project

_STEPS = (50, 100, 200, 300, 400, 500, 600, 700, 800, 900, 950)
_BASES = {"brand": (61, 107, 214), "neutral": (112, 116, 124), "danger": (200, 53, 47), "warning": (168, 100, 20),
          "success": (34, 132, 84), "info": (28, 120, 160), "link": (50, 96, 200), "secondary": (120, 84, 170)}


def _ramp(base):
    """11 steps from light to dark; the base colour is step 500."""
    out = {}
    for at, step in enumerate(_STEPS):
        end, share = (255, (5 - at) * 0.188) if at < 5 else (0, (at - 5) * 0.16)
        out[str(step)] = {"$value": uixlib.hex_from_rgba([round(c + (end - c) * share) for c in base] + [255])}
    return out


def _ref(name):
    return {"$value": "{color.%s}" % name}


def _semantic():
    theme = {
        "bg": {"page": _ref("neutral.50"), "surface": _ref("fixed.white")},
        "text": {"main": _ref("neutral.900"), "muted": _ref("neutral.700")},
        "border": {"main": _ref("neutral.500")},
        "action": {"bg": _ref("brand.600"), "text": _ref("fixed.white")},
        "status": {role: {"bg": _ref(role + ".50"), "text": _ref(role + ".800"), "solid": _ref(role + ".700"),
                          "on": _ref("fixed.white")} for role in ("danger", "warning", "success", "info")},
        "link": {"text": _ref("link.700")},
        "focus": {"ring": _ref("brand.500")}}
    pairs = [("text.main", "bg.page", 4.5), ("text.main", "bg.surface", 4.5), ("text.muted", "bg.page", 4.5),
             ("action.text", "action.bg", 4.5), ("action.bg", "bg.page", 3), ("link.text", "bg.page", 4.5),
             ("border.main", "bg.page", 3), ("focus.ring", "bg.page", 3)]
    for role in ("danger", "warning", "success", "info"):
        pairs += [("status.%s.text" % role, "status.%s.bg" % role, 4.5),
                  ("status.%s.on" % role, "status.%s.solid" % role, 4.5)]
    return {"v": 1, "themes": {"light": theme},
            "pairs": [{"fg": fg, "bg": bg, "min": low, "use": "test"} for fg, bg, low in pairs]}


def _values(**numbers):
    return {key.lstrip("_"): {"$value": value} for key, value in numbers.items()}


_BASE_CSS = """:root{color-scheme:light;accent-color:var(--action-bg);caret-color:var(--action-bg);scrollbar-color:var(--border-main) var(--bg-page);scrollbar-width:thin;-webkit-tap-highlight-color:transparent}
body{margin:0;background:var(--bg-page);color:var(--text-main);font-family:var(--type-family);line-height:var(--type-leading)}
::selection{background:var(--action-bg);color:var(--action-text)}
:focus-visible{outline:var(--border-thick) solid var(--focus-ring);outline-offset:var(--border-thick)}
::-webkit-scrollbar{inline-size:var(--size-scrollbar);block-size:var(--size-scrollbar)}
::-webkit-scrollbar-thumb{background:var(--border-main);border-radius:var(--radius-full)}
button,input,select,textarea{appearance:none;font:inherit;color:inherit}
a{color:var(--link-text);cursor:pointer}
button{cursor:pointer}
input,textarea{cursor:text}
[disabled]{cursor:not-allowed}
::placeholder{color:var(--text-muted)}
.b-n{unicode-bidi:isolate;font-variant-numeric:tabular-nums}
.b-ic{inline-size:var(--size-icon-md);block-size:var(--size-icon-md)}
"""


def _min_files():
    reason = "Not part of this small test project."
    row = {"name": "Desk lamp", "price": 25000, "note": "In stock"}
    return {
        ".gitattributes": "dist/** -text\n",
        "board.config.json": {
            "v": 1, "demo": True, "project": {"id": "sample", "name": "Sample project", "barLang": "en"},
            "langs": [{"id": "en", "label": "English", "dir": "ltr"}],
            "themes": [{"id": "light", "label": "Light", "kind": "light"}],
            "systemTheme": False, "chrome": "same",
            "checks": {"copyMinNodes": 8, "copyMinChars": 400, "checkAllCap": 200, "strict": False},
            "answers": {}},
        "interfaces.json": {"v": 1, "interfaces": [
            {"id": "app", "name": "Sample app", "tech": "unknown", "devices": ["phone-ios"],
             "roles": [{"id": "admin", "label": "Admin"}]}]},
        "boards.json": {"v": 1, "boards": [
            {"id": "app/10-sample", "interface": "app", "kind": "screens", "title": "Sample list",
             "needs": [], "status": "wip", "version": 1, "twin": None}]},
        "approvals.json": {"v": 1, "approvals": []},
        "rules/waivers.json": {"v": 1, "waivers": []},
        "data/viewports.json": {"v": 1, "devices": [
            {"id": "phone-ios", "label": "iPhone", "w": 402, "h": 874, "touch": True, "touchMin": 44,
             "group": "hand"}]},
        "data/strings.en.json": {"list.title": "Orders"},
        "data/fixtures/stress.en.json": {
            "normal": {"items": [row]}, "long": {"items": [dict(row, name="Adjustable desk lamp " * 4)]},
            "big": {"items": [dict(row, price=10000000)]}, "empty": {"items": []}, "one": {"items": [row]},
            "many": {"items": {"$repeat": 1000, "item": dict(row, name="Item {i}")}}},
        "tokens/primitives.json": {"v": 1, "color": dict(
            {"$type": "color", "fixed": _values(white="#ffffff", black="#000000")},
            **{name: _ramp(base) for name, base in _BASES.items()})},
        "tokens/semantic.json": _semantic(),
        "tokens/type.json": {
            "v": 1, "family": _values(en=["system-ui", "sans-serif"], mono=["ui-monospace", "monospace"]),
            "leading": _values(en=1.4), "size": _values(sm=14, md=16, lg=20),
            "weight": _values(regular=400, bold=700), "fonts": []},
        "tokens/space.json": {
            "v": 1, "space": _values(_1=4, _2=8, _4=16), "radius": _values(md=8, full=999),
            "border": _values(thin=1, thick=2),
            "size": {"touch": _values(min=44), "icon": _values(md=24), "scrollbar": {"$value": 10}},
            "shadow": _values(sm={"x": 0, "y": 1, "blur": 2, "spread": 0, "color": "{color.fixed.black}",
                                  "alpha": 31}),
            "breakpoint": _values(tablet=640, desktop=1024)},
        "tokens/motion.json": {
            "v": 1, "level": "light", "duration": _values(fast=120, normal=240),
            "easing": _values(out=[0.2, 0, 0, 1]), "distance": _values(sm=4), "stagger": {"$value": 30}},
        "shell/base.css": _BASE_CSS,
        "shell/note.html": "<p>Sample note.</p>\n",
        "boards/app/10-sample/board.json": {
            "v": 1, "id": "app/10-sample", "step": 10, "title": "Sample list",
            "profile": {"part": [], "job": [], "stakes": [], "shape": [], "volume": []},
            "screens": [{"id": "list", "label": "1 · List", "page": "app/sample-list",
                         "states": [{"id": "default", "label": "Default"}],
                         "notApplicable": {"loading": reason, "empty": reason, "error": reason},
                         "roles": ["admin"]}],
            "data": ["normal"], "axes": [], "components": [], "rules": [], "motion": [], "elements": [],
            "summary": ["One list screen."], "log": [], "seen": None},
        "pages/app/sample-list/page.json": {
            "v": 1, "id": "app/sample-list", "level": "full", "template": None, "props": {}, "parts": {},
            "html": "page.html", "css": "page.css", "js": None},
        "pages/app/sample-list/page.html": '<main class="p-sample-list"><h1>{{t:list.title}}</h1></main>\n',
        "pages/app/sample-list/page.css": ".p-sample-list{padding-inline:var(--space-4)}\n"}


_SHORT = {"config": "board.config.json", "interfaces": "interfaces.json", "boards": "boards.json",
          "approvals": "approvals.json", "waivers": "rules/waivers.json", "viewports": "data/viewports.json",
          "strings": "data/strings.en.json", "stress": "data/fixtures/stress.en.json",
          "board": "boards/app/10-sample/board.json", "page": "pages/app/sample-list/page.json",
          "primitives": "tokens/primitives.json", "semantic": "tokens/semantic.json", "type": "tokens/type.json",
          "space": "tokens/space.json", "motion": "tokens/motion.json"}


def make_min(tmp, **overrides):
    """The smallest valid project: one language, one theme, one board (app/10-sample), demo on.

    Needs only uixlib; tokens.css and tokens.lock.json are not written. Overrides:
      root="ui"                      name of the design folder
      config={"demo": False}         keys set in that JSON file (names: see _SHORT)
      files={"data/x.json": {...}}   extra or replaced files: text, an object, or None for "not there"
    """
    root = overrides.pop("root", "design")
    files = _min_files()
    extra = overrides.pop("files", {})
    for name, keys in overrides.items():
        files[_SHORT[name]].update(keys)
    files.update(extra)
    uixlib.write_json(os.path.join(tmp, uixlib.MARKER), {"v": 1, "root": root})
    project = uixlib.find_project(tmp)
    for rel, content in files.items():
        if isinstance(content, str):
            uixlib.write_text(project.path(rel), content)
        elif content is not None:
            uixlib.write_json(project.path(rel), content)
    return project


# ---------------------------------------------------------------- reading and editing

class _DataScript(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.inside, self.found, self.text = False, False, []

    def handle_starttag(self, tag, attrs):
        if tag == "script" and dict(attrs).get("id") == "uix-data":
            self.inside = self.found = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False

    def handle_data(self, data):
        if self.inside:
            self.text.append(data)


def read_data(html_path):
    """The object in <script type="application/json" id="uix-data"> of a built board."""
    parser = _DataScript()
    with open(html_path, encoding="utf-8") as fh:
        parser.feed(fh.read())
    parser.close()
    if not parser.found:
        raise AssertionError("no uix-data script in %s" % html_path)
    return json.loads("".join(parser.text))


def edit_text(path, fn):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    uixlib.write_text(path, fn(text))


def edit_json(path, fn):
    """Change a JSON file: fn(obj) edits it in place, or returns the new object."""
    obj = uixlib.read_json(path)
    new = fn(obj)
    obj = obj if new is None else new
    uixlib.write_json(path, obj)
    return obj


def understanding(project, interface="app"):
    """Write understanding files of an interface that understanding.py accepts: everything is still unknown."""
    parts = ("who", "tasks", "device", "mistake", "data", "people", "screens", "boards")
    lines = ["<!-- uixmap:understanding v1 interface=%s -->" % interface, "<!-- s:what -->", "A sample product."]
    for name in parts:
        lines += ["<!-- s:%s -->" % name, "- Nobody said it yet (unknown)"]
    lines += ["<!-- s:ask -->"] + ["- U%d@%s asks this" % (n, interface) for n in range(1, len(parts) + 1)]
    uixlib.write_text(project.path("understanding", interface + ".md"), "\n".join(lines + ["<!-- s:unread -->", ""]))
    uixlib.write_json(project.path("understanding", interface + ".profile.json"), {
        "v": 1, "interface": interface, "facets": dict.fromkeys(("pull", "habit", "people", "net"), "unknown"), "screens": []})


def stand_in_assets(tmp):
    """A small engine assets folder for UIXMAP_ASSETS; returns its path.

    shell/board.html and shell/frame.html hold exactly the placeholders of p1-engine.md 3.4. The
    other asset files are there with almost no content.
    """
    base = os.path.join(tmp, "assets")
    files = {
        "shell/board.html":
            '<!doctype html><html lang="__UIX_BARLANG__" dir="__UIX_BARDIR__"><head><meta charset="utf-8">'
            "<title>__UIX_TITLE__</title><style>__UIX_SHELL_CSS__</style></head>\n"
            '<body>__UIX_FILTERS__<script type="application/json" id="uix-data">__UIX_DATA__</script>\n'
            "<script>__UIX_HOST_JS__</script></body></html>\n",
        "shell/frame.html":
            '<!doctype html><html><head><meta charset="utf-8"><style>__UIX_FONTS__ __UIX_FRAME_CSS__</style></head>\n'
            "<body>__UIX_SPRITE__<script>__UIX_FRAME_JS__</script>\n"
            "<script>__UIX_PARTS_JS__</script></body></html>\n",
        "shell/shell.css": ".uix-host{margin:0}\n",
        "shell/look.css": ".uix-ui{margin:0}\n",
        "shell/font.css": "",
        "shell/filters.svg": '<svg xmlns="http://www.w3.org/2000/svg" hidden></svg>\n',
        "shell/bar.en.json": '{"step":"Step"}\n',
        "shell/bar.ar.json": '{"step":"خطوة"}\n'}
    for name in ("host", "big", "spec", "texts", "frame", "selfcheck", "look", "read", "devices", "panel", "map", "spot", "pages"):
        files["shell/%s.js" % name] = "/* stand-in %s */\n" % name
    for name in ("system", "brand", "texts", "flows", "backend"):
        files["templates/%s/template.js" % name] = "/* stand-in %s */\n" % name
        files["templates/%s/template.css" % name] = ".t-%s-page{margin:0}\n" % name
    for rel, text in files.items():
        uixlib.write_text(os.path.join(base, *rel.split("/")), text)
    return base
