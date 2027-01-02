#!/usr/bin/env python3
"""The 19 source checks of a UIX-Map project. It reads sources only and changes nothing.

Exit codes: 0 no error, 1 errors found, 2 the project cannot be read.
Python 3.9 standard library only. No network.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import html
import html.parser
import json
import os
import re
import subprocess

import glyphs
import uixlib
from uixlib import Finding

try:
    import own as OWN
except ImportError:         # the engine copy in a project is the project's own engine
    OWN = None

NATIVE_TAGS = ("select", "details", "dialog", "progress", "meter", "textarea")
NATIVE_INPUTS = ("date", "time", "datetime-local", "month", "week", "file", "checkbox", "radio", "range", "color")
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
COLOUR_ATTRS = ("fill", "stroke", "stop-color", "flood-color", "color", "bgcolor")
HOST_CLASSES = {"wb", "wb-in", "wb-last", "wb-row2", "wb-nav", "wb-list", "wb-link", "wb-check", "wb-badge", "wb-btn", "grp", "seg",
                "wl", "stage", "dev", "dev-h", "dev-chk", "shell", "frame", "spec"}
BOARD_KINDS = ("index", "system", "brand", "texts", "flows", "backend", "screens")
THEME_KINDS = ("light", "dark", "dim")
MOTION_LEVELS = ("none", "light", "expressive")
SAFE_TOUCH = 24
GENERATED_CSS = "tokens/tokens.css"

NAMED_COLOURS = set("""aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet
brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan
darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred
darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue
dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green
greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon
lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon
lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta
maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab
orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum
powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna
silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet
wheat white whitesmoke yellow yellowgreen""".split())

PLACEHOLDER = re.compile(r"__UIX_[A-Z_]+__|\{\{\s*[tdn]:\s*\}\}")
# "todo" is a normal word (a to-do list, "all" in Spanish), so it counts only in capitals or before a colon.
FILLER = re.compile(r"(?<!\w)(?:TODO(?!\w)|(?i:todo(?=\s*:)|(?:tbd|fixme|lorem\s+ipsum)(?!\w)))")
BOARD_TEXT_KEYS = ("title", "label", "name", "text", "why", "try", "what", "trigger", "reduced", "summary",
                   "notApplicable", "does", "how", "goal", "note", "reason", "fix")
HEX = re.compile(r"(?<![\w&#-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
COLOUR_CALL = re.compile(r"(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", re.I)
WORD = re.compile(r"(?<![\w-])[a-z]+(?![\w(-])", re.I)
COLOUR_PROP = re.compile(r"^(?:--.*|(?:.*-)?color|background(?:-image)?|border(?:-[a-z-]+)?|outline|column-rule"
                         r"|(?:box|text)-shadow|filter|fill|stroke|text-decoration|text-emphasis)$")
JS_CSS = re.compile(r"(?<![\w-])(--[\w-]+|(?:[a-z-]+-)?color|background(?:-image)?|border(?:-[a-z]+)*|outline"
                    r"|(?:box|text)-shadow|fill|stroke)\s*:\s*([^;{}\"'<>]+)")
# el.style.color = ..., el.style["color"] = ..., setProperty(...), setAttribute(...), ctx.fillStyle = ..., Object.assign(el.style, ...)
JS_PAINT = re.compile(r"\.\s*style\s*(?:\.\s*(?P<prop>[\w$]+)|\[(?P<key>[^\]\n]*)\])\s*\+?=(?!=)"
                      r"|\.\s*(?P<call>setProperty|setAttribute)\s*\(|\.\s*(?P<canvas>fillStyle|strokeStyle|shadowColor)\s*=(?!=)"
                      r"|\bObject\s*\.\s*(?P<assign>assign)\s*\([^,;\n]*\.\s*style\s*,")
JS_CHOICE = re.compile(r"(?<![\w-])(--[\w-]+|[a-z-]+)\s*:\s*\$\{([^{}]*)\}")     # color:${on ? "#f00" : ""}
JS_QUOTED = re.compile(r"([\"'`])[^\"'`]*\1")
SPOKEN, SILENT = ("aria-label", "alt", "title", "placeholder"), ("data-fixed",)
WORD = re.compile(r"[^\W\d_]{2,}")
WORD_PROPS = re.compile(r"(?i)(?:title|label|text|hint|placeholder|message|heading|description|caption|cta)$")
STRING_KEY = re.compile(r"^@([A-Za-z][\w-]*(?:\.[\w-]+)+)$")
TIME = re.compile(r"(?<![\w.-])(\d*\.?\d+)(ms|s)(?![\w-])", re.I)
LENGTH = re.compile(r"(?<![\w.])-?(\d*\.?\d+)(px|r?em|ex|ch|lh|rlh|[sld]?v(?:w|h|i|b|min|max)|cq(?:w|h|i|b|min|max)"
                    r"|cm|mm|in|pt|pc|q)(?![\w-])", re.I)
RULE_ID = re.compile(r"^P-[A-Z]{2,6}-[0-9]+$")
SIDE_ALLOWED = re.compile(r"/\*\s*rule:\s*(?:P-[A-Z]{2,6}-[0-9]+|[A-Z]{2,3}[0-9]+)\s*\*/\s*(?:\})*\s*$")
BOARD_ID = re.compile(r"^[a-z][a-z0-9-]*/[0-9]{2}(?:-[0-9]{2})?-[a-z0-9][a-z0-9-]*$")

ANY = None
_LABEL = {"id": ANY, "label": ANY, "labels": ANY}
_RULE = dict.fromkeys(("id", "name", "text", "why", "scope", "try", "demo", "ref", "example", "where", "about", "when",
                       "tag_why", "suits", "overrides", "waiver", "status", "approved", "first_board", "created",
                       "retired"))
_RULE["source"] = {"type": ANY, "ref": ANY}
_WAIVER = dict.fromkeys(("id", "check", "target", "reason", "kind", "rules", "scope", "where", "advice", "note",
                         "status", "created", "closed"))
_SAID = {"sha256": ANY, "at": ANY, "by": ANY}
_WAIVER["approved"] = {"words": ANY, "date": ANY, "at": ANY, "said": _SAID}
SCHEMAS = {
    "board.config.json": {
        "v": ANY, "demo": ANY, "project": dict.fromkeys(("id", "name", "barLang", "lang", "style")),
        "langs": [{"id": ANY, "label": ANY, "dir": ANY}], "themes": [{"id": ANY, "label": ANY, "kind": ANY}],
        "systemTheme": ANY, "chrome": ANY,
        "checks": dict.fromkeys(("copyMinNodes", "copyMinChars", "checkAllCap", "strict")),
        "interfaces": ANY, "answers": ANY},
    "interfaces.json": {"v": ANY, "interfaces": [{"id": ANY, "name": ANY, "names": ANY, "tech": ANY, "devices": ANY, "runs": ANY, "behind": ANY,
                                                  "roles": [_LABEL]}]},
    "boards.json": {"v": ANY, "boards": [dict.fromkeys(("id", "interface", "kind", "title", "titles", "purpose", "purposes", "needs", "status",
                                                        "version", "twin"))]},
    "approvals.json": {"v": ANY, "approvals": [dict(dict.fromkeys(("id", "kind", "v", "sha256", "groups", "needs", "words", "carried",
                                                                   "at", "date")), said=_SAID)]},
    "data/viewports.json": {"v": ANY, "devices": [dict.fromkeys(("id", "label", "labels", "w", "h", "touch", "touchMin",
                                                                 "group"))]},
    "data/voice.json": {"v": ANY, "langs": ANY}, "data/text-codes.json": {"v": ANY, "codes": ANY}, "versions.json": {"v": ANY, "boards": ANY},
    "upgrade.json": dict.fromkeys(("v", "from", "to", "at", "rules", "later", "open", "seen", "postponed", "finished")),
    "rules/waivers.json": {"v": ANY, "waivers": [_WAIVER]},
    "rules/retired.json": {"v": ANY, "ids": ANY},
    "tokens/primitives.json": {"v": ANY, "color": ANY},
    "tokens/semantic.json": {"v": ANY, "themes": ANY, "pairs": [{"fg": ANY, "bg": ANY, "min": ANY, "use": ANY}]},
    "tokens/type.json": {"v": ANY, "family": ANY, "leading": ANY, "size": ANY, "weight": ANY,
                         "fonts": [dict.fromkeys(("family", "file", "weight", "langs", "license"))]},
    "tokens/space.json": dict.fromkeys(("v", "space", "radius", "border", "size", "shadow", "breakpoint")),
    "tokens/motion.json": dict.fromkeys(("v", "level", "duration", "easing", "distance", "stagger"))}
RULE_FILE = {"v": ANY, "topic": ANY, "title": ANY, "rules": [_RULE]}
BOARD_FILE = {
    "v": ANY, "id": ANY, "step": ANY, "title": ANY, "titles": ANY, "profile": ANY,
    "screens": [{"id": ANY, "label": ANY, "labels": ANY, "page": ANY, "states": [_LABEL], "notApplicable": ANY, "roles": ANY}],
    "data": ANY, "axes": [dict(_LABEL, values=[_LABEL])], "components": ANY, "sections": ANY,
    "rules": [_RULE], "motion": [dict.fromkeys(("what", "trigger", "duration", "easing", "reduced"))],
    "elements": [dict.fromkeys(("screen", "element", "endpoint", "field", "backend"))], "summary": ANY,
    "behaviour": [{"what": ANY, "does": ANY}], "access": [{"what": ANY, "how": ANY}],
    "texts": {"groups": [{"id": ANY, "title": ANY, "prefix": ANY}], "never": ANY, "limits": ANY},
    "log": [{"version": ANY, "date": ANY, "text": ANY}], "seen": dict.fromkeys(("tool", "date", "build", "issues"))}
COVER_FILE = {"v": ANY, "base": ANY, "items": [dict.fromkeys(("id", "status", "where", "reason"))]}
BRAND_FILE = {
    "v": ANY, "source": ANY, "story": {"text": ANY, "basis": ANY, "ref": ANY},
    "files": [dict.fromkeys(("id", "file", "use", "on", "proposed"))],
    "sections": [dict.fromkeys(("id", "title", "text", "shows"))], "sizes": [{"px": ANY, "file": ANY}],
    "clear": {"unit": ANY, "text": ANY}, "wrong": [{"text": ANY, "shows": ANY, "how": ANY}],
    "ready": [dict.fromkeys(("place", "status", "reason", "fix", "file"))],
    "missing": [{"name": ANY, "size": ANY, "why": ANY}]}
FLOWS_FILE = {
    "v": ANY, "flows": [{"id": ANY, "title": ANY, "goal": ANY, "role": ANY, "steps": [
        dict(dict.fromkeys(("id", "board", "screen", "state", "label", "note", "end")), next=[{"to": ANY, "on": ANY}])]}],
    "outside": [dict.fromkeys(("board", "screen", "reason"))]}
BOARD_SIDE_FILES = {"board.json": BOARD_FILE, "cover.json": COVER_FILE, "brand.json": BRAND_FILE, "flows.json": FLOWS_FILE}
PAGE_FILE = dict.fromkeys(("v", "id", "level", "template", "props", "parts", "css", "js", "html"))
_NATIVE = {"name": ANY, "checked": ANY, "ref": ANY}
META_FILE = dict(dict.fromkeys(("v", "name", "titles", "words", "states", "variants", "strings", "rules", "sample")),
                 a11y=dict(dict.fromkeys(("role", "name", "focus", "announces", "touch", "reduced", "source")),
                           keys=[{"key": ANY, "does": ANY}]),
                 dir={"mirrors": ANY, "fixed": ANY}, starter={"from": ANY, "sha": ANY},
                 native={name: _NATIVE for name in ("web", "swiftui", "compose", "flutter", "react-native")})


# ---------------------------------------------------------------- reading

def rows(value):
    """The objects of a list; [] for anything else. A wrong shape never stops a check."""
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def words(value):
    return [w for w in value if isinstance(w, str)] if isinstance(value, list) else []


def table(value):
    return value if isinstance(value, dict) else {}


def filled(value):
    return isinstance(value, str) and value.strip() != ""


def leaves(value):
    """Every string inside a JSON value."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, (dict, list)):
        for one in value.values() if isinstance(value, dict) else value:
            yield from leaves(one)


def token_leaves(tree, path=()):
    """(dotted name, $value) for every token in a token tree."""
    if isinstance(tree, dict):
        if "$value" in tree:
            yield ".".join(path), tree["$value"]
        else:
            for key, one in tree.items():
                if not key.startswith("$"):
                    yield from token_leaves(one, path + (key,))


class Node:
    __slots__ = ("tag", "attrs", "line", "children")

    def __init__(self, tag, attrs, line):
        self.tag, self.attrs, self.line, self.children = tag, attrs, line, []


class Doc(html.parser.HTMLParser):
    """The elements, texts and style blocks of an HTML fragment. Comments are left out."""

    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node("", [], 0)
        self.nodes, self.texts, self.styles, self.spoken = [], [], [], []     # spoken: the texts a person reads as words
        self._open = [self.root]
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Node(tag, [(name, value or "") for name, value in attrs], self.getpos()[0])
        self._open[-1].children.append(node)
        self.nodes.append(node)
        if not self._silent():
            self.spoken += [(node.line, value) for name, value in node.attrs if name in SPOKEN and not any(n in SILENT for n, _ in node.attrs)]
        if tag not in VOID_TAGS:
            self._open.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self._open.pop()

    def handle_endtag(self, tag):
        for at in range(len(self._open) - 1, 0, -1):
            if self._open[at].tag == tag:
                del self._open[at:]
                break

    def handle_data(self, data):
        inside = self._open[-1].tag
        if inside == "style":
            self.styles.append((self.getpos()[0], data))
        elif inside != "script" and data.strip():
            self.texts.append((self.getpos()[0] + len(data[:len(data) - len(data.lstrip())].split("\n")) - 1, data))
            if not self._silent():
                self.spoken.append(self.texts[-1])

    def _silent(self):
        """True inside code, a drawing, or a part marked as the same in every language."""
        return any(node.tag in ("svg", "code", "pre", "kbd", "samp") or any(name in SILENT for name, _ in node.attrs) for node in self._open)


class Script:
    """A JS file: `code` has comments and texts blanked, `strings` = [(line, value)].

    A ${...} inside a template text is written as "\\0" in the value.
    """

    def __init__(self, text):
        self.text, self.code = text, uixlib.strip_js_strings_comments(text)
        self.strings = [(self.line(at), re.sub(r"\\([\"'`/])", r"\1", value)) for at, value in self._scan()]

    def line(self, at):
        return self.text.count("\n", 0, at) + 1

    def _scan(self):
        code, i, found, stack = self.code, 0, [], []      # stack: [start, parts, open braces or None in the text]
        while i < len(code):
            c = code[i]
            if stack and stack[-1][2] is None:
                start, parts, _ = stack[-1]
                if c == "`":
                    found.append((start, "".join(parts)))
                    stack.pop()
                elif code.startswith("${", i):
                    parts.append("\0")
                    stack[-1][2] = 0
                    i += 1
                else:
                    parts.append(self.text[i])
            elif c in "\"'":
                end = code.find(c, i + 1)
                if end > 0:
                    found.append((i, self.text[i + 1:end]))
                    i = end
            elif c == "`":
                stack.append([i, [], None])
            elif stack and c == "{":
                stack[-1][2] += 1
            elif stack and c == "}":
                stack[-1][2] = stack[-1][2] - 1 if stack[-1][2] else None
            i += 1
        return sorted(found)

    def reads(self, name):
        """True when the code reads ctx.<name>, also as `const {name} = ctx` or `(props, {name}) =>`."""
        return bool(re.search(r"\bctx\s*\.\s*%s\b" % name, self.code)) or self.unpacks(name)

    def unpacks(self, name):
        return bool(re.search(r"\{[^{}]*(?<![\w$.])%s(?![\w$])[^{}]*\}\s*(?:=\s*ctx\b|\)\s*(?:\{|=>))" % name,
                              self.code))


class Ctx:
    """What the checks share: the project, its main files, a cache of parsed sources, and the waivers."""

    def __init__(self, project):
        self.project = project
        self._text, self._json, self._doc, self._script, self._css = {}, {}, {}, {}, None
        self.broken = {}            # rel -> (line, message) of files that cannot be read
        self.not_checked = []       # [{check, reason}]
        self.asked = None           # ids given with --board, or None for the whole project
        self.waived = set()         # findings a waiver turned into a warning; strict leaves them alone
        self.config = self._main("board.config.json", {"langs": list, "themes": list})
        self.interfaces = rows(self._main("interfaces.json", {"interfaces": list})["interfaces"])
        self.boards = [b for b in rows(self._main("boards.json", {"boards": list})["boards"])
                       if isinstance(b.get("id"), str)]
        self.board_ids = [b["id"] for b in self.boards]
        self.langs = [str(lang["id"]) for lang in rows(self.config["langs"]) if lang.get("id")]
        self.files = [f for f in uixlib.iter_source_files(project, None) if f != GENERATED_CSS]
        self.page_users = {}        # page id -> ids of the boards that show it
        for board in self.boards:
            for screen in rows(self.board(board["id"]).get("screens")):
                users = self.page_users.setdefault(str(screen.get("page")), [])
                if board["id"] not in users:
                    users.append(board["id"])
        self.components = self._folders("components")

    def _main(self, rel, shape):
        """One of the three files every check needs. BadJson when it cannot be used."""
        path = self.project.path(rel)
        try:
            data = uixlib.read_json(path)
        except FileNotFoundError:
            raise uixlib.BadJson(path, 1, "the file is missing") from None
        for key, kind in shape.items():
            if not isinstance(data, dict) or not isinstance(data.get(key), kind):
                raise uixlib.BadJson(path, 1, "\"%s\" must be a list" % key)
        self._json[rel] = data
        return data

    def _folders(self, top):
        folder = self.project.path(top)
        names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        return [n for n in names if n[0] not in "._" and os.path.isdir(os.path.join(folder, n))]

    def exists(self, *parts):
        try:
            return os.path.exists(self.project.path(*parts))
        except ValueError:
            return False

    def text(self, rel):
        """Text of a source file, "" when it is not there."""
        if rel not in self._text:
            try:
                with open(self.project.path(*rel.split("/")), "rb") as fh:
                    self._text[rel] = fh.read().decode("utf-8-sig").replace("\r\n", "\n")
            except UnicodeDecodeError:
                self.broken[rel] = (0, "not UTF-8 text")
                self._text[rel] = ""
            except (OSError, ValueError):
                self._text[rel] = ""
        return self._text[rel]

    def json(self, rel):
        """The object in a JSON file. {} when it is missing or broken; C12 reports the broken ones."""
        if rel not in self._json:
            data = {}
            try:
                data = uixlib.read_json(self.project.path(*rel.split("/")))
                if not isinstance(data, dict):
                    self.broken[rel], data = (1, "it must hold one JSON object"), {}
            except uixlib.BadJson as err:
                self.broken[rel] = (err.line, err.message)
            except (OSError, ValueError):
                pass
            self._json[rel] = data
        return self._json[rel]

    def doc(self, rel):
        if rel not in self._doc:
            self._doc[rel] = Doc(self.text(rel))
        return self._doc[rel]

    def script(self, rel):
        if rel not in self._script:
            self._script[rel] = Script(self.text(rel))
        return self._script[rel]

    def named(self, *exts):
        return [f for f in self.files if f.lower().endswith(exts)]

    def css(self):
        """[(rel, selector or None for a style attribute, declarations, at-rules, line)] of every source."""
        if self._css is None:
            self._css = []
            for rel in self.named(".css"):
                self._add_css(rel, self.text(rel), 1)
            for rel in self.named(".html", ".htm", ".svg"):
                for line, text in self.doc(rel).styles:
                    self._add_css(rel, text, line)
                for node in self.doc(rel).nodes:
                    value = dict(node.attrs).get("style")
                    if value:
                        body = re.sub(r"\{\{.*?\}\}", "var(--_d)", value)
                        for _, decls, _, _ in uixlib.css_rules("x{" + body.replace("\n", " ") + "}"):
                            self._css.append((rel, None, [(p, v, node.line) for p, v, _ in decls], [], node.line))
        return self._css

    def _add_css(self, rel, text, first):
        for selector, decls, stack, line in uixlib.css_rules(text):
            self._css.append((rel, selector, [(p, v, n + first - 1) for p, v, n in decls], stack, line + first - 1))

    def line(self, rel, *needles):
        """Line of the last needle: each one is searched after the one before it. 0 when not found."""
        text, at = self.text(rel), 0
        for needle in needles:
            hit = text.find(json.dumps(needle, ensure_ascii=False), at)
            if hit < 0:
                return 0
            at = hit
        return text.count("\n", 0, at) + 1

    # boards

    def board(self, board_id):
        return self.json("boards/%s/board.json" % board_id)

    def board_files(self, board_id):
        """brand.json and flows.json of a board, when they are there."""
        paths = ("boards/%s/%s" % (board_id, name) for name in ("brand.json", "flows.json"))
        return [rel for rel in paths if self.exists(rel)]

    def live(self, *kinds):
        """Boards that are not retired, of these kinds."""
        return [b for b in self.boards if b.get("status") != "retired" and (not kinds or b.get("kind") in kinds)]

    def pages(self):
        """Every page folder as "<interface>/<name>"."""
        found = []
        for interface in self._folders("pages"):
            found += ["%s/%s" % (interface, name) for name in self._folders("pages/" + interface)]
        return found

    def board_of(self, rel):
        """The board a source file belongs to; "" when it is shared or when several boards use it."""
        parts = rel.split("/")
        name = "/".join(parts[1:3])
        if parts[0] == "boards" and name in self.board_ids:
            return name
        users = self.page_users.get(name, []) if parts[0] == "pages" else []
        return users[0] if len(users) == 1 else ""

    def owner(self, rel):
        """(kind, name) of a file: ("component", "button"), ("page", "app/list"), ("base", ""), or None."""
        parts = rel.split("/")
        if parts[0] in ("components", "templates") and len(parts) > 2:
            return parts[0][:-1], parts[1]
        if parts[0] == "pages" and len(parts) > 3:
            return "page", "/".join(parts[1:3])
        return ("base", "") if parts[0] == "shell" else None

    # findings

    def error(self, check, rel, line, message, board=None):
        return Finding(check, "error", rel, line, message, self.board_of(rel) if board is None else board)

    def warning(self, check, rel, line, message, board=None):
        return self.error(check, rel, line, message, board)._replace(level="warning")

    def waive(self, finding, target):
        """The finding, or a warning when a waiver with the user's words and date names this target."""
        for waiver in rows(self.json("rules/waivers.json").get("waivers")):
            approved = table(waiver.get("approved"))
            if waiver.get("check") == finding.check and waiver.get("target") == target \
                    and uixlib.consented(approved):
                finding = finding._replace(level="warning",
                                           message="%s waived (%s)" % (finding.message, waiver.get("id")))
                self.waived.add(finding)
                break
        return finding

    def skip(self, check, reason):
        self.not_checked.append({"check": check, "reason": reason})


# ---------------------------------------------------------------- C01 - C06

def c01(ctx):
    found = []

    def report(rel, line, text):
        found.append(ctx.error("C01", rel, line, "Placeholder \"%s\" is left. Write the real text." % text))

    for rel in ctx.named(".html", ".htm", ".svg", ".css", ".js", ".json"):
        if rel.startswith("data/fixtures/"):
            continue
        for number, line in enumerate(ctx.text(rel).split("\n"), 1):
            for hit in PLACEHOLDER.finditer(line):
                report(rel, number, hit.group())
    for rel in ctx.named(".json"):
        if re.match(r"data/strings\.[^/]+\.json$", rel):
            for key, value in ctx.json(rel).items():
                hit = FILLER.search(value) if isinstance(value, str) else None
                if hit:
                    report(rel, ctx.line(rel, key), hit.group())
    for rel in ctx.named(".html", ".htm"):
        if rel.startswith(("pages/", "shell/")):
            doc = ctx.doc(rel)
            texts = doc.texts + [(n.line, v) for n in doc.nodes for k, v in n.attrs
                                 if k in ("alt", "title", "placeholder", "aria-label")]
            for line, text in texts:
                hit = FILLER.search(text)
                if hit:
                    report(rel, line + text.count("\n", 0, hit.start()) - _blank_lines(text), hit.group())
    for board_id in ctx.board_ids:
        rel = "boards/%s/board.json" % board_id
        for text in _board_texts(ctx.board(board_id)):
            hit = FILLER.search(text)
            if hit:
                report(rel, ctx.line(rel, text), hit.group())
        for rel in ctx.board_files(board_id):
            for text in _board_texts(ctx.json(rel)):
                hit = FILLER.search(text)
                if hit:
                    report(rel, ctx.line(rel, text), hit.group())
    return found


def _blank_lines(text):
    return text.count("\n", 0, len(text) - len(text.lstrip()))


def _board_texts(value):
    if isinstance(value, dict):
        for key, one in value.items():
            yield from leaves(one) if key in BOARD_TEXT_KEYS else _board_texts(one)
    elif isinstance(value, list):
        for one in value:
            yield from _board_texts(one)


def colours_in(value, named=True):
    """The literal colours in a CSS value. Texts, url() and var() are taken out first."""
    text, out, i = uixlib.strip_css_comments(value), [], 0
    while i < len(text):                                    # texts and url()
        if text[i] in "\"'":
            end = text.find(text[i], i + 1)
            i = len(text) if end < 0 else end + 1
            out.append(" ")
        elif text[i:i + 4].lower() == "url(":
            end = text.find(")", i)
            i = len(text) if end < 0 else end + 1
            out.append(" ")
        else:
            out.append(text[i])
            i += 1
    text = re.sub(r"(?<![\w-])--[\w-]+", " ", "".join(out))
    found = HEX.findall(text)
    for hit in COLOUR_CALL.finditer(text):
        depth, end = 1, hit.end()
        while end < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[end], 0)
            end += 1
        if re.search(r"\d", text[hit.end():end]):
            found.append(text[hit.start():end])
    if named:
        found += [w for w in WORD.findall(text) if w.lower() in NAMED_COLOURS]
    return found


def c02(ctx):
    found = []

    def report(rel, line, values):
        for text in dict.fromkeys(values):
            found.append(ctx.error("C02", rel, line, "Colour \"%s\" is written here. Use a token (var(--name))." % text))

    def attributes(rel, doc, first=1):
        for node in doc.nodes:
            for name, value in node.attrs:
                if name in COLOUR_ATTRS and node.tag != "uix-c":
                    report(rel, node.line + first - 1, colours_in(value))

    def statement_end(code, start, marks):
        """Where the value that begins at start is over. A line that ends or starts with an operator goes on."""
        for hit in re.compile("[%s\n]" % re.escape(marks)).finditer(code, start):
            before, after = code[max(start - 1, hit.start() - 200):hit.start()].rstrip(), code[hit.end():hit.end() + 200].lstrip()
            goes_on = ")" in marks or before[-1:] in tuple("=?:(,+|&") or after[:1] in tuple("?:+|&")
            if hit.group() != "\n" or not goes_on:
                return hit.start()
        return len(code)

    def quoted(script, start, end):
        """The texts in quotes, without those that are only compared."""
        return [script.text[q.start() + 1:q.end() - 1] for q in JS_QUOTED.finditer(script.code, start, end)
                if not script.code[:q.start()].rstrip().endswith("==")]

    def script_colours(rel, script):
        """Colours that a script writes into a style, an attribute or a canvas."""
        for hit in JS_PAINT.finditer(script.code):
            until = statement_end(script.code, hit.end(), ";)" if hit["assign"] else ";")
            texts = quoted(script, hit.end(), until)
            if not hit["assign"]:           # el.style.color = tone, with var tone = on ? "#f00" : ""
                for word in set(re.findall(r"(?<![\w$.\"'`])[A-Za-z_$][\w$]*(?![\w$(.])(?!\s*(?:\?|[=!]=|&&))", script.code[hit.end():until])):
                    for given in re.finditer(r"(?<![\w$.])%s\s*=(?![=>])" % re.escape(word), script.code):
                        texts += quoted(script, given.end(), statement_end(script.code, given.end(), ";,"))
            name = hit["prop"] or (script.text[hit.start("key"):hit.end("key")].strip("\"'` ") if hit["key"] else "")
            if hit["call"]:
                name, texts = (texts or [""])[0], texts[1:]
                if hit["call"] == "setAttribute" and name not in COLOUR_ATTRS:
                    continue
            name = re.sub(r"[A-Z]", lambda m: "-" + m.group().lower(), name)
            named = bool(hit["canvas"] or hit["assign"] or name in COLOUR_ATTRS or COLOUR_PROP.match(name))
            for text in dict.fromkeys(texts):
                if not JS_CSS.search(text):         # a whole declaration is found in the texts above
                    report(rel, script.line(hit.start()), colours_in(text, named))

        for hit in JS_CHOICE.finditer(script.text):
            if script.code[hit.start(2) - 1] == "{" and COLOUR_PROP.match(hit[1]):
                for text in quoted(script, hit.start(2), hit.end(2)):
                    report(rel, script.line(hit.start()), colours_in(text, True))

    for rel, _, decls, _, _ in ctx.css():
        for prop, value, line in decls:
            report(rel, line, colours_in(value, bool(COLOUR_PROP.match(prop))))
    for rel in ctx.named(".html", ".htm", ".svg"):
        attributes(rel, ctx.doc(rel))
    for rel in ctx.named(".js"):
        for line, text in ctx.script(rel).strings:
            for hit in JS_CSS.finditer(text):
                report(rel, line + text.count("\n", 0, hit.start()), colours_in(hit.group(2)))
            if "<" in text:
                attributes(rel, Doc(text), line)
        script_colours(rel, ctx.script(rel))
    for rel in ctx.named(".json"):
        if not rel.startswith("tokens/") or rel in ("tokens/primitives.json", "tokens/tokens.lock.json"):
            continue
        for name, value in token_leaves(ctx.json(rel).get("themes") if rel == "tokens/semantic.json" else ctx.json(rel)):
            if rel == "tokens/semantic.json":
                ref = value.get("ref") if isinstance(value, dict) else value
                bad = [] if isinstance(ref, str) and re.match(r"^\{[^{}]+\}$", ref) else [str(ref)]
            else:
                bad = [c for text in leaves(value) for c in colours_in(text, named=False)]
            report(rel, ctx.line(rel, *(name.split(".") + bad[:1])) if bad else 0, bad)
    return found


def selector_classes(selector):
    """[(classes of one compound selector)] - attribute texts and the content of :has() are left out."""
    text = re.sub(r"\[(?:\"[^\"]*\"|'[^']*'|[^\]])*\]", "[]", selector)
    out, compound, depth, i, skip = [], "", 0, 0, None
    while i < len(text):
        c = text[i]
        if c == "(":
            depth += 1
            if skip is None and compound.lower().endswith(":has"):
                skip = depth
        if skip is None:
            if depth == 0 and c in " >+~,\n\t":
                out.append(compound)
                compound = ""
            else:
                compound += c
        if c == ")":
            if skip == depth:
                skip = None
            depth -= 1
        i += 1
    out.append(compound)
    return [re.findall(r"\.(-?[A-Za-z_\u0080-\uffff][\w-]*)", one) for one in out]


def _class_rules(ctx):
    """(rel, line, owner, [classes per compound]) of every selector with a class."""
    for rel, selector, _, stack, line in ctx.css():
        if selector and not selector.startswith("@") and "." in selector \
                and not any(re.match(r"@(-\w+-)?keyframes\b", at, re.I) for at in stack):
            yield rel, line, ctx.owner(rel), selector_classes(selector)


def _under(name, prefix):
    return name == prefix or name.startswith((prefix + "-", prefix + "_"))


def _component_of(ctx, name):
    """The component a class "c-..." belongs to: the longest component name that fits."""
    fits = [c for c in ctx.components if _under(name, "c-" + c)]
    return max(fits, key=len) if fits else re.split("__|--", name[2:])[0]


def c03(ctx):
    found, seen = [], set()
    for rel, line, owner, compounds in _class_rules(ctx):
        for name in [n for one in compounds for n in one if n.startswith("c-")]:
            component = _component_of(ctx, name)
            if owner != ("component", component) and (rel, name) not in seen:
                seen.add((rel, name))
                found.append(ctx.error("C03", rel, line, "Class \".%s\" belongs to component \"%s\". Change the "
                                       "component, do not restyle it here." % (name, component)))
    limits = table(ctx.config.get("checks"))
    least_nodes, least_chars = [n if isinstance(n, int) and n > 0 else default for n, default in
                                ((limits.get("copyMinNodes"), 8), (limits.get("copyMinChars"), 400))]
    chunks = {}         # normalised text -> {page id: (rel, line)}

    def walk(node, rel, page):
        """(normalised text, elements, elements that are not <uix-c>) of a subtree."""
        inner, count, own = "", 0, 0
        for child in node.children:
            text, nodes, real = walk(child, rel, page)
            inner, count, own = inner + text, count + nodes, own + real
        if not node.tag:
            return inner, count, own
        text = "<%s>%s</%s>" % (" ".join([node.tag] + sorted(name for name, _ in node.attrs)), inner, node.tag)
        count, own = count + 1, own + (node.tag != "uix-c")
        if own and (count >= least_nodes or len(text) >= least_chars):
            chunks.setdefault(text, {}).setdefault(page, (rel, node.line))
        return text, count, own

    for rel in ctx.named(".html", ".htm"):
        owner = ctx.owner(rel)
        if owner and owner[0] == "page":
            walk(ctx.doc(rel).root, rel, owner[1])
    pairs = set()
    for text in sorted(chunks, key=lambda t: (-len(t), t)):
        pages = sorted(chunks[text])
        for at, first in enumerate(pages):
            for second in pages[at + 1:]:
                if (first, second) in pairs:
                    continue
                pairs.add((first, second))
                rel, line = chunks[text][first]
                other, other_line = chunks[text][second]
                board = ctx.board_of(rel) if ctx.board_of(rel) == ctx.board_of(other) else ""
                found.append(ctx.error("C03", rel, line, "The same block is in %s and %s (line %d). Make it a "
                                       "component." % (first, second, other_line), board))
    return found


def c04(ctx):
    found, defined, told = [], {}, set()
    prefixes = {"component": "c-%s", "template": "t-%s", "page": "p-%s"}
    for rel, line, owner, compounds in _class_rules(ctx):
        if owner is None:
            continue
        prefix = "b" if owner[0] == "base" else prefixes[owner[0]] % owner[1].split("/")[-1]
        for names in compounds:
            own = [n for n in names if _under(n, prefix)]
            for name in names:
                if name in own:
                    defined.setdefault(name, {}).setdefault(owner, (rel, line))
                elif name.startswith("c-") or (name.startswith("is-") and own) or (rel, name) in told:
                    continue        # C03 reports the classes of other components
                else:
                    told.add((rel, name))
                    why = " The name belongs to the review bar." if name in HOST_CLASSES or _under(name, "uix") else ""
                    found.append(ctx.error("C04", rel, line, "Class \".%s\" in %s must start with \"%s\".%s"
                                           % (name, rel, prefix + ("-" if prefix == "b" else ""), why)))
    for name, owners in defined.items():
        places = list(owners.values())
        for rel, line in places[1:]:
            found.append(ctx.error("C04", rel, line, "Class \".%s\" is defined in %s and in %s."
                                   % (name, places[0][0], rel)))
    for rel, selector, decls, _, line in ctx.css():
        names = [(prop, at) for prop, _, at in decls if prop.startswith("--")]
        names += [(n, line) for n in re.findall(r"^@property\s+(--[\w-]+)", selector or "")]
        for name, at in names:
            if not name.startswith("--_") and (rel, name) not in told:
                told.add((rel, name))
                found.append(ctx.error("C04", rel, at, "Custom property \"%s\" must be a token or start with \"--_\"."
                                       % name))
    return found


def _keys_in_doc(doc):
    """String keys in the attributes of <uix-c>: label="@key" and props='{"label":"@key"}'."""
    for node in doc.nodes:
        for name, value in node.attrs if node.tag == "uix-c" else []:
            values = [value]
            if name == "props":
                try:
                    values = list(leaves(json.loads(value)))
                except ValueError:
                    values = []
            for one in values:
                if one.startswith("@") and len(one) > 1:
                    yield node.line, one[1:]


def _used_keys(ctx):
    """([(key, rel, line)], [(rel, line)] of calls whose key is not written there)."""
    used, open_calls = [], []

    def template_keys(rel, text, first):
        for hit in re.finditer(r"\{\{\s*t:\s*([^{}]*?)\s*\}\}", text):
            line = first + text.count("\n", 0, hit.start())
            if "\0" in hit.group(1):
                open_calls.append((rel, line))
            elif hit.group(1):
                used.append((hit.group(1), rel, line))

    for rel in ctx.named(".html", ".htm"):
        template_keys(rel, re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group()), ctx.text(rel), flags=re.S), 1)
        used += [(key, rel, line) for line, key in _keys_in_doc(ctx.doc(rel))]
    for rel in ctx.named(".js"):
        script = ctx.script(rel)
        for line, text in script.strings:
            template_keys(rel, text, line)
            hit = STRING_KEY.match(text)
            if hit:
                used.append((hit.group(1), rel, line))
            if "<uix-c" in text:
                for at, key in _keys_in_doc(Doc(text)):
                    if "\0" in key:
                        open_calls.append((rel, line + at - 1))
                    else:
                        used.append((key, rel, line + at - 1))
        call = r"(?:\bctx\s*\.\s*t|(?<![\w$.])t)\s*\(\s*" if script.unpacks("t") else r"\bctx\s*\.\s*t\s*\(\s*"
        for hit in re.finditer(call, script.code):
            at, quote = hit.end(), script.code[hit.end():hit.end() + 1]
            end = script.code.find(quote, at + 1) if quote and quote in "\"'`" else -1
            literal = end > 0 and "${" not in script.code[at:end] and script.code[end + 1:].lstrip()[:1] in (",", ")")
            if literal:
                used.append((script.text[at + 1:end], rel, script.line(at)))
            else:
                open_calls.append((rel, script.line(hit.start())))
    for rel in ctx.named("/page.json"):
        for text in leaves(ctx.json(rel).get("props")):
            if text.startswith("@") and len(text) > 1:
                used.append((text[1:], rel, ctx.line(rel, text)))
    for name in ctx.components:
        rel = "components/%s/meta.json" % name
        used += [(key, rel, ctx.line(rel, key)) for key in words(ctx.json(rel).get("strings"))]
        used += [(text[1:], rel, ctx.line(rel, text)) for text in leaves(ctx.json(rel).get("sample")) if STRING_KEY.match(text)]
    for board_id in ctx.board_ids:
        rel = "boards/%s/board.json" % board_id
        for text in _board_texts(ctx.board(board_id)):
            if STRING_KEY.match(text):
                used.append((text[1:], rel, ctx.line(rel, text)))
        for rel in ctx.board_files(board_id):
            used += [(text[1:], rel, ctx.line(rel, text)) for text in leaves(ctx.json(rel)) if STRING_KEY.match(text)]
    return used, open_calls


def _names(ctx):
    """(path, plain name, other languages) of every board, screen, state, choice and role that a reader sees by name."""
    for board in rows(ctx.json("boards.json").get("boards")):
        if board.get("status") != "retired":
            yield "boards.json", board.get("title"), board.get("titles")
            yield "boards.json", board.get("purpose"), board.get("purposes")
    for board_id in ctx.board_ids:
        rel, own = "boards/%s/board.json" % board_id, ctx.board(board_id)
        for screen in rows(own.get("screens")):
            for row in [screen] + rows(screen.get("states")):
                yield rel, row.get("label"), row.get("labels")
        for axis in rows(own.get("axes")):
            for row in [axis] + rows(axis.get("values")):
                yield rel, row.get("label"), row.get("labels")
    for side in rows(ctx.json("interfaces.json").get("interfaces")):
        for role in rows(side.get("roles")):
            yield "interfaces.json", role.get("label"), role.get("labels")


def _missing_names(ctx):
    """One warning per file. The plain name counts for the first language of the project. While no name has another
    language, the project uses plain names on purpose and nothing is said."""
    names = [(rel, name, more if isinstance(more, dict) else {}) for rel, name, more in _names(ctx) if filled(name)]
    if not any(more for _, _, more in names):
        return
    gaps = {}
    for rel, name, more in names:
        for lang in ctx.langs[1:]:
            if not filled(more.get(lang)):
                gaps.setdefault((rel, lang), []).append(name)
    for (rel, lang), lost in gaps.items():
        lost = list(dict.fromkeys(lost))
        yield ctx.warning("C05", rel, ctx.line(rel, lost[0]), "No name in \"%s\" for: %s%s. The plain name is shown there. Add "
                          "\"%s\"." % (lang, ", ".join(lost[:5]), " and %d more" % (len(lost) - 5) if len(lost) > 5 else "",
                                       "titles\" and \"purposes" if rel == "boards.json" else "labels"))


def c05(ctx):
    found, texts = list(_missing_names(ctx)), {}
    for lang in ctx.langs:
        rel = "data/strings.%s.json" % lang
        if ctx.exists(rel):
            texts[lang] = ctx.json(rel)
        else:
            found.append(ctx.error("C05", rel, 0, "The texts for \"%s\" are missing." % lang))
    used, open_calls = _used_keys(ctx)
    places = {}
    for key, rel, line in used:
        places.setdefault(key, []).append((rel, line))
    for key, where in places.items():
        rel, line = where[0]
        boards = {ctx.board_of(r) for r, _ in where}
        board = boards.pop() if len(boards) == 1 else ""
        for lang, strings in texts.items():
            if key not in strings:
                found.append(ctx.error("C05", rel, line, "String \"%s\" is missing in \"%s\"." % (key, lang), board))
    every = dict.fromkeys(key for strings in texts.values() for key in strings)
    # A key that is written out in a script is used, also when a short function of that page fetches it.
    written = {text for rel in ctx.named(".js") for _, text in ctx.script(rel).strings}
    for key in every:
        have = [lang for lang in texts if key in texts[lang]]
        for lang in texts:
            rel = "data/strings.%s.json" % lang
            if key not in texts[lang]:
                if key not in places:
                    found.append(ctx.error("C05", rel, 0, "Key \"%s\" is in %s but not in %s." % (key, have[0], lang)))
            elif not filled(texts[lang][key]):
                found.append(ctx.error("C05", rel, ctx.line(rel, key),
                                       "String \"%s\" is missing in \"%s\": the text is empty." % (key, lang)))
        if key not in places and key not in written and have:
            rel = "data/strings.%s.json" % have[0]
            found.append(ctx.warning("C05", rel, ctx.line(rel, key), "String \"%s\" is not used." % key))
    for rel, line in dict.fromkeys(open_calls):
        owner = ctx.owner(rel)
        if not (owner and owner[0] == "component" and words(ctx.json("components/%s/meta.json" % owner[1]).get("strings"))):
            found.append(ctx.warning("C05", rel, line, "This text key is made while the page runs, so it cannot be "
                                     "checked. Write the keys out, or list them in the component's meta.json."))
    for lang in ctx.langs:
        rel = "data/fixtures/stress.%s.json" % lang
        if not ctx.exists(rel):
            found.append(ctx.error("C05", rel, 0, "Stress data for \"%s\" is missing." % lang))
        else:
            data = ctx.json(rel)
            for variant in uixlib.STRESS_WORDS if rel not in ctx.broken else ():
                if variant not in data:
                    found.append(ctx.error("C05", rel, 0, "Stress data for \"%s\" is missing the set \"%s\"."
                                           % (lang, variant)))
    return found


def _code_points(points):
    shown = " ".join("U+%04X" % p for p in points[:20])
    return shown + (" and %d more" % (len(points) - 20) if len(points) > 20 else "")


def c06(ctx):
    found, rel = [], "tokens/type.json"
    fonts = [f for f in rows(ctx.json(rel).get("fonts")) if filled(f.get("file"))]
    if not fonts:
        ctx.skip("C06", "no font files")
    for font in fonts:
        name, line = font["file"], ctx.line(rel, font["file"])
        if not ctx.exists(*name.split("/")):
            found.append(ctx.error("C06", rel, line, "Font \"%s\" is not there." % name))
            continue
        for lang in words(font.get("langs")) or ctx.langs:
            own = "data/glyphs/%s.json" % lang         # a list the project wrote for its own language
            result = glyphs.check_font(ctx.project.path(*name.split("/")), lang,
                                       list_file=ctx.project.path(own) if ctx.exists(own) else None)
            if result["result"] == "not checked":
                ctx.skip("C06", "%s for \"%s\": %s" % (name, lang, result["reason"]))
            if result["result"] == "missing" and result["missing"]:
                found.append(ctx.error("C06", rel, line, "Font \"%s\" lacks %d characters for \"%s\": %s"
                                       % (name, len(result["missing"]), lang, _code_points(result["missing"]))))
            if result["result"] == "missing" and result["unjoined"]:
                found.append(ctx.error("C06", rel, line, "Font \"%s\" lacks joined forms for \"%s\": %s"
                                       % (name, lang, _code_points(result["unjoined"]))))
        found += _font_itself(ctx, rel, line, font)
    return found


def _font_itself(ctx, rel, line, font):
    """What the file says about its licence, and whether its digits stand in columns the way the CSS asks."""
    name, found = font["file"], []
    said = glyphs.about(ctx.project.path(*name.split("/")))
    if "problem" in said:
        return found
    if said["licence"]["result"] == "closed" and re.match(r"(?i)\s*(?:SIL )?(?:OFL|Open Font|Apache|MIT|CC0)", str(font.get("license") or "")):
        found.append(ctx.warning("C06", rel, line, "Font \"%s\" is written down as \"%s\", but the file says: %s"
                                 % (name, font["license"], said["licence"]["says"][:120])))
    row = said["digits"].get("0-9")
    asked = [f for f in uixlib.iter_source_files(ctx.project, (".css",)) if "tabular-nums" in ctx.text(f)] if row and row["result"] in ("css", "no") else []
    wrong = [f for f in asked if row["result"] == "no" or "lining-nums" in row["css"] and "lining-nums" not in ctx.text(f)]
    if wrong:
        found.append(ctx.warning("C06", rel, line, "The digits of \"%s\" %s: %s" % (
            name, "never stand in columns, also not with tabular-nums. Take another font for amounts" if row["result"] == "no"
            else "need \"%s\". With tabular-nums alone they go up and down" % row["css"], ", ".join(wrong[:5]))))
    return found


# ---------------------------------------------------------------- C07 - C12

def c07(ctx):
    found, rel, lock_rel = [], "tokens/semantic.json", "tokens/tokens.lock.json"
    themes = {name: dict(token_leaves(tree)) for name, tree in table(ctx.json(rel).get("themes")).items()}
    every = list(dict.fromkeys(key for tokens in themes.values() for key in tokens))
    for name, tokens in themes.items():
        for key in [k for k in every if k not in tokens]:
            other = [t for t in themes if key in themes[t]][0]
            found.append(ctx.error("C07", rel, ctx.line(rel, name), "Theme \"%s\" has no \"%s\", but theme \"%s\" has "
                                   "it." % (name, key, other)))
    pairs = rows(ctx.json(rel).get("pairs"))
    if not pairs:
        found.append(ctx.error("C07", rel, 0, "No colour pairs are declared. Write the pairs that are used together."))
    for pair in pairs:
        for side in ("fg", "bg"):
            if pair.get(side) not in every:
                found.append(ctx.error("C07", rel, ctx.line(rel, "pairs", pair.get(side)),
                                       "A pair names the token \"%s\", which does not exist." % pair.get(side)))
        if pair.get("min") not in (3, 4.5):
            found.append(ctx.error("C07", rel, ctx.line(rel, "pairs", pair.get("fg")), "The pair %s on %s needs \"min\" "
                                   "4.5 or 3." % (pair.get("fg"), pair.get("bg"))))
    paired = {pair.get("fg") for pair in pairs}
    if "action.edge" in paired:         # the edge draws the shape of the button, so its fill may be light
        paired.add("action.bg")
    for key in every if pairs else []:
        if re.match(r"^(?:text|action|link)\.|^status\.[^.]+\.(?:text|on)$", key) and key not in paired:
            found.append(ctx.error("C07", rel, 0, "Token \"%s\" is in no pair, so its contrast is not known." % key))
    if ctx.exists(lock_rel):
        lock = ctx.json(lock_rel)
        for pair in rows(lock.get("pairs")):
            ratio, least = pair.get("ratio"), pair.get("min")
            if isinstance(ratio, (int, float)) and isinstance(least, (int, float)) and ratio < least:
                names = (pair.get("fg"), pair.get("bg"), pair.get("theme"))
                shown = int(ratio * 100) / 100      # cut, not rounded: 4.499 must not read 4.50
                found.append(ctx.waive(ctx.error(
                    "C07", rel, ctx.line(rel, "pairs", names[0]), "Contrast of %s on %s in \"%s\" is %.2f:1. It needs "
                    "%s:1." % (names + (shown, least))), "%s/%s@%s" % names))
        for source, digest in table(lock.get("inputs")).items():
            if ctx.exists(source) and uixlib.sha256_file(ctx.project.path(source)) != digest:
                found.append(ctx.warning("C07", source, 0, "This file changed after the tokens were built, so the "
                                         "contrast numbers are old. Build again."))
    else:
        ctx.skip("C07", "contrast: the tokens are not built yet")
    derive = table(table(ctx.json("tokens/primitives.json").get("$extensions")).get("derive"))
    for clash in rows(derive.get("collisions")):
        found.append(ctx.warning("C07", "tokens/primitives.json", ctx.line("tokens/primitives.json", "collisions"),
                                 "\"%s\" and \"%s\" look alike (dE %s). Never tell them apart by colour alone: use an "
                                 "icon and text." % (clash.get("a"), clash.get("b"), clash.get("dE"))))
    return found


def c08(ctx):
    found, planned = [], []
    for board in ctx.live("screens"):
        rel = "boards/%s/board.json" % board["id"]
        if not ctx.exists(rel):
            continue                # C12 reports it
        screens = rows(ctx.board(board["id"]).get("screens"))
        if not screens and board.get("status") == "todo":
            planned.append(board["id"])  # it is only in the plan; an error for each one would hide the real ones
        elif not screens:
            found.append(ctx.error("C08", rel, 0, "Board \"%s\" has no screens." % board["id"]))
        for screen in screens:
            name, line = screen.get("id"), ctx.line(rel, "screens", screen.get("id"))
            states = [s.get("id") for s in rows(screen.get("states"))]
            reasons = table(screen.get("notApplicable"))
            if not states:
                found.append(ctx.error("C08", rel, line, "Screen \"%s\" has no states." % name))
            for state in dict.fromkeys(s for s in states if states.count(s) > 1):
                found.append(ctx.error("C08", rel, line, "Screen \"%s\" declares state \"%s\" twice." % (name, state)))
            for state in ("loading", "empty", "error"):
                reason = reasons.get(state)
                if state not in states and not (isinstance(reason, str) and len(reason.strip()) >= 10):
                    found.append(ctx.error("C08", rel, line, "Screen \"%s\" does not declare state \"%s\". Add it, or "
                                           "write why it does not apply." % (name, state)))
    planned = [name for name in planned if ctx.asked is None or name in ctx.asked]
    if planned:
        ctx.skip("C08", "not started yet, so nothing to check: %s" % ", ".join(planned))
    return found


def _project_rules(ctx):
    """(rel, rule, is inline) of every project rule that is written out, not only named."""
    for rel in ctx.named(".json"):
        if rel.startswith("rules/project/"):
            for rule in rows(ctx.json(rel).get("rules")):
                yield rel, rule, False
    for board_id in ctx.board_ids:
        for rule in rows(ctx.board(board_id).get("rules")):
            if not rule.get("ref"):
                yield "boards/%s/board.json" % board_id, rule, True


def c09(ctx):
    found, count = [], 0
    for rel, rule, inline in _project_rules(ctx):
        count += 1
        name, line, source = rule.get("id"), ctx.line(rel, "rules", rule.get("id")), table(rule.get("source"))
        if not filled(rule.get("why")):
            found.append(ctx.error("C09", rel, line, "Rule %s has no reason." % name))
        if source.get("type") not in ("file", "page", "user") or not filled(source.get("ref")):
            found.append(ctx.error("C09", rel, line, "Rule %s has no source." % name))
        if inline and not filled(rule.get("try")):
            found.append(ctx.warning("C09", rel, line, "Rule %s does not say what to try on the board." % name))
    if not count:
        ctx.skip("C09", "0 items")
    return found


def _native(doc):
    for node in doc.nodes:
        kind = dict(node.attrs).get("type", "").strip().lower()
        if node.tag in NATIVE_TAGS or (node.tag == "input" and kind in NATIVE_INPUTS):
            yield node


def _targets(selector):
    """The last part of each selector in a list, with :is() and :where() written out."""
    out = []
    for hit in re.split(r",(?![^()]*\))", re.sub(r":not\([^()]*\)", "", selector)):
        last = re.split(r"[\s>+~]+(?![^()]*\))", hit.strip())[-1]
        group = re.search(r":(?:is|where)\(([^()]*)\)", last)
        out += [last.replace(group.group(), one.strip()) for one in group.group(1).split(",")] if group else [last]
    return out


def _tag(target):
    hit = re.match(r"[A-Za-z][\w-]*", target)
    return hit.group().lower() if hit else ""


def _base_layer(ctx, rel):
    """The names of the required base rules that shell/base.css does not have."""
    empty = {"", "auto", "initial", "revert", "revert-layer", "unset"}
    props, selectors, cursors, reset, font = set(), {}, set(), set(), set()
    for name, selector, decls, stack, _ in ctx.css():
        if name != rel or not selector or any(at.lower().startswith("@media print") for at in stack):
            continue
        good = [(p, re.sub(r"\s*!important$", "", v).lower()) for p, v, _ in decls]
        good = [(p, v) for p, v in good if v not in empty]
        targets = _targets(selector)
        # The bar of the page belongs to the root: on the body or a box it colours only the bars inside.
        rooted = any(re.match(r":root|html\b|\*(?!:)", t) for t in targets)
        props |= {p for p, _ in good if p not in ("scrollbar-color", "scrollbar-width") or rooted}
        for target in targets:
            tag = _tag(target)
            for part in ("::selection", ":focus-visible", "::-webkit-scrollbar-thumb", "::placeholder"):
                if part in target:
                    selectors.setdefault(part, set()).update(p for p, v in good if v not in ("none", "0"))
            if re.search(r"::-webkit-scrollbar(?![\w-])", target):
                selectors.setdefault("::-webkit-scrollbar", set()).update(p for p, _ in good)
            for prop, value in good:
                if prop == "cursor":
                    cursors |= {tag} | ({"[disabled]"} if re.search(r"\[disabled|:disabled", target) else set())
                if prop in ("appearance", "-webkit-appearance") and value == "none":
                    reset.add(tag)
                if prop == "font" and value == "inherit":
                    font.add(tag)
    missing = [s for s in ("::selection", ":focus-visible", "::-webkit-scrollbar", "::-webkit-scrollbar-thumb",
                           "::placeholder") if not selectors.get(s)]
    missing += [p for p in ("scrollbar-color", "scrollbar-width", "accent-color", "caret-color",
                            "-webkit-tap-highlight-color", "color-scheme") if p not in props]
    missing += ["cursor on " + t for t in ("a", "button", "[disabled]") if t not in cursors]
    missing += [] if cursors & {"input", "textarea"} else ["cursor on text inputs"]
    controls = ("button", "input", "select", "textarea")
    missing += ["appearance:none on " + t for t in controls if t not in reset]
    return missing + ["font:inherit on " + t for t in controls if t not in font]


def c10(ctx):
    found = []
    message = "Native <%s> is used outside a component. Use or make a component."
    for rel in ctx.named(".html", ".htm", ".js"):
        owner = ctx.owner(rel)
        if not owner or owner[0] not in ("page", "template"):
            continue
        docs = [(1, ctx.doc(rel))] if not rel.endswith(".js") else \
            [(line, Doc(text)) for line, text in ctx.script(rel).strings if "<" in text]
        for first, doc in docs:
            found += [ctx.error("C10", rel, first + node.line - 1, message % node.tag) for node in _native(doc)]
    rel = "shell/base.css"
    if not ctx.exists(rel):
        return found + [ctx.error("C10", rel, 0, "shell/base.css is missing. Nothing may be left at the browser default.")]
    return found + [ctx.error("C10", rel, 0, "shell/base.css has no rule for %s. Nothing may be left at the browser "
                              "default." % name) for name in _base_layer(ctx, rel)]


def c11(ctx):
    found, places = [], {}
    retired = words(ctx.json("rules/retired.json").get("ids"))
    for rel, rule, _ in _project_rules(ctx):
        name, line = str(rule.get("id")), ctx.line(rel, "rules", rule.get("id"))
        if not RULE_ID.match(name):
            found.append(ctx.error("C11", rel, line, "Rule id \"%s\" is not valid. Write it like P-INV-12." % name))
        if name in places:
            found.append(ctx.error("C11", rel, line, "Rule id %s is used twice: %s and %s." % (name, places[name], rel)))
        places.setdefault(name, rel)
        if name in retired and rule.get("status") != "retired":     # a retired rule stays in its file
            found.append(ctx.error("C11", rel, line, "Rule id %s was retired and cannot be used again." % name))
    return found


def unknown_keys(value, schema, path=()):
    """Paths of the keys the schema does not name. Keys starting "x-" and "$extensions" are free."""
    if isinstance(schema, list):
        for one in rows(value):
            yield from unknown_keys(one, schema[0], path)
    elif schema is not ANY and isinstance(value, dict):
        for key, one in value.items():
            if key in schema:
                yield from unknown_keys(one, schema[key], path + (key,))
            elif key != "$extensions" and not key.startswith("x-"):
                yield path + (key,)


def _json_files(ctx):
    """The JSON files C12 looks at. A folder that starts with "_" is put aside."""
    return [rel for rel in ctx.named(".json") if not any(part.startswith("_") for part in rel.split("/")[:-1])]


def _schemas(ctx):
    for rel in _json_files(ctx):
        parts = rel.split("/")
        if rel in SCHEMAS:
            yield rel, SCHEMAS[rel]
        elif rel.startswith("rules/project/"):
            yield rel, RULE_FILE
        elif parts[0] == "boards" and parts[-1] in BOARD_SIDE_FILES:
            yield rel, BOARD_SIDE_FILES[parts[-1]]
        elif parts[0] == "pages" and parts[-1] == "page.json" and len(parts) == 4:
            yield rel, PAGE_FILE
        elif parts[0] == "components" and parts[-1] == "meta.json":
            yield rel, META_FILE


def c12(ctx):
    found, rel = [], "boards.json"
    ids = ctx.board_ids
    status = {b["id"]: b.get("status") for b in ctx.boards}
    known = [str(i.get("id")) for i in ctx.interfaces]
    devices = [d.get("id") for d in rows(ctx.json("data/viewports.json").get("devices"))]
    numbers = {}

    def report(message, *needles, path=rel, board=None):
        found.append(ctx.error("C12", path, ctx.line(path, *needles), message, board))

    for name in dict.fromkeys(i for i in ids if ids.count(i) > 1):
        report("Board \"%s\" is listed twice." % name, name, board=name)
    for board in ctx.boards:
        name, interface = board["id"], board.get("interface")
        if not BOARD_ID.match(name):
            report("Board id \"%s\" is not valid. Write it like app/10-orders." % name, name, board=name)
        if interface != "shared" and interface not in known:
            report("Board \"%s\" names the interface \"%s\", which does not exist." % (name, interface), name, board=name)
        elif name.split("/")[0] != interface:
            report("Board \"%s\" must be in the interface \"%s\"." % (name, name.split("/")[0]), name, board=name)
        if board.get("kind") not in BOARD_KINDS:
            report("Board \"%s\" has the kind \"%s\". Use one of: %s."
                   % (name, board.get("kind"), ", ".join(BOARD_KINDS)), name, board=name)
        number = re.match(r"[0-9]{2}(?:-[0-9]{2})?(?=-)", name.split("/")[-1])
        if number:
            first = numbers.setdefault((name.split("/")[0], number.group()), name)
            if first != name:
                report("Number %s is used twice: %s and %s." % (number.group(), first, name), name, board=name)
        for need in words(board.get("needs")):
            if need not in ids:
                report("Board \"%s\" needs \"%s\", which does not exist." % (name, need), name, need, board=name)
            elif board.get("status") == "proposed" and status[need] != "approved":
                found.append(ctx.warning("C12", rel, ctx.line(rel, name), "Board \"%s\" is proposed, but \"%s\" is not "
                                         "approved yet." % (name, need), name))
        if board.get("twin") and board["twin"] not in ids:
            report("Board \"%s\" has the twin \"%s\", which does not exist." % (name, board["twin"]), name, board=name)
        path = "boards/%s/board.json" % name
        if not ctx.exists(path):
            report("Board \"%s\" has no file %s." % (name, path), name, board=name)
            continue
        if path not in ctx.broken and ctx.board(name).get("id") != name:
            report("The id in %s is \"%s\", but the folder is \"%s\"." % (path, ctx.board(name).get("id"), name),
                   "id", path=path)
        for screen in rows(ctx.board(name).get("screens")):
            page = screen.get("page")
            if not filled(page) or not ctx.exists("pages/%s/page.json" % page):
                report("Screen \"%s\" uses the page \"%s\", which does not exist." % (screen.get("id"), page),
                       "screens", screen.get("id"), path=path)
        if board.get("kind") == "brand":
            path = "boards/%s/brand.json" % name
            for row in rows(ctx.json(path).get("files")) + [r for r in rows(ctx.json(path).get("ready")) if r.get("file")]:
                file = row.get("file")
                if not (filled(file) and file.startswith("brand/logo/") and ctx.exists(file)):
                    report("Logo file \"%s\" does not exist in brand/logo/." % file, "file", file, path=path)
        if board.get("kind") == "flows":
            found += _flow_places(ctx, "boards/%s/flows.json" % name)
    found += _loops(ctx)
    for interface in ctx._folders("boards"):
        for name in ctx._folders("boards/" + interface):
            if "%s/%s" % (interface, name) not in ids:
                report("Folder \"boards/%s/%s\" is not in boards.json." % (interface, name))
    for page in ctx.pages():
        if page not in ctx.page_users:
            report("Page \"%s\" is not used by any board." % page, path="pages/%s/page.json" % page)
    for interface in ctx.interfaces:
        if interface.get("runs") not in (None, "browser", "installed", "native"):
            report("Interface \"%s\": \"runs\" is \"browser\", \"installed\" or \"native\"." % interface.get("id"), "runs", path="interfaces.json")
        for device in words(interface.get("devices")):
            if device not in devices:
                report("Interface \"%s\" names the device \"%s\", which does not exist." % (interface.get("id"), device),
                       interface.get("id"), device, path="interfaces.json")
    used = {c for b in ctx.boards for c in words(ctx.board(b["id"]).get("components"))}
    for name in [c for c in ctx.components if c not in used]:
        found.append(ctx.warning("C12", "components/%s/meta.json" % name, 0, "Component \"%s\" is not used by any board."
                                 % name))
    for path, schema in _schemas(ctx):
        for keys in dict.fromkeys(unknown_keys(ctx.json(path), schema)):
            report("Unknown key \"%s\"." % ".".join(keys), *keys, path=path)
    for path in [p for p in _json_files(ctx) if p not in ctx._json]:
        try:
            uixlib.read_json(ctx.project.path(path))
        except uixlib.BadJson as err:
            ctx.broken[path] = (err.line, err.message)
        except OSError:
            pass
    for path, (line, message) in sorted(ctx.broken.items()):
        found.append(ctx.error("C12", path, line, "The file cannot be read: %s." % message))
    return found


def _flow_places(ctx, path):
    """Steps and "outside" rows of a flows.json that name a board, screen or state that is not there."""
    data = ctx.json(path)
    places = []
    for flow in rows(data.get("flows")):
        steps = rows(flow.get("steps"))
        known = [s.get("id") for s in steps]
        for step in steps:
            places.append(("Step \"%s\" of the flow \"%s\"" % (step.get("id"), flow.get("id")), step,
                           ("flows", flow.get("id"), step.get("id"))))
            for name in [n.get("to") for n in rows(step.get("next")) if n.get("to") not in known]:
                yield ctx.error("C12", path, ctx.line(path, "flows", flow.get("id"), step.get("id")), "Step \"%s\" of the "
                                "flow \"%s\" leads to \"%s\", which does not exist." % (step.get("id"), flow.get("id"), name))
    for at, row in enumerate(rows(data.get("outside")), 1):
        places.append(("Row %d of \"outside\"" % at, row, ("outside", row.get("board"))))
    for who, place, needles in places:
        board, screen, state = place.get("board"), place.get("screen"), place.get("state")
        if board is None:
            continue                # a thing outside the product, for example an e-mail
        wrong = ""
        if board not in ctx.board_ids:
            wrong = "the board \"%s\"" % board
        elif screen:
            row = next((s for s in rows(ctx.board(board).get("screens")) if s.get("id") == screen), None)
            if row is None:
                wrong = "the screen \"%s\" of the board \"%s\"" % (screen, board)
            elif state and state not in [s.get("id") for s in rows(row.get("states"))]:
                wrong = "the state \"%s\" of the screen \"%s\"" % (state, screen)
        if wrong:
            yield ctx.error("C12", path, ctx.line(path, *needles), "%s names %s, which does not exist." % (who, wrong))


def _loops(ctx):
    """Each loop in `needs` once: a depth-first walk without recursion."""
    needs = {b["id"]: words(b.get("needs")) for b in ctx.boards}
    found, done = [], set()
    for start in needs:
        path, todo = [], [(start, False)]
        while todo:
            name, leave = todo.pop()
            if leave:
                path.pop()
                done.add(name)
            elif name in path:
                loop = path[path.index(name):] + [name]
                found.append(ctx.error("C12", "boards.json", ctx.line("boards.json", name),
                                       "Boards form a loop: %s." % " -> ".join(loop), name))
            elif name not in done and name in needs:
                path.append(name)
                todo.append((name, True))
                todo += [(need, False) for need in reversed(needs[name])]
    return found


# ---------------------------------------------------------------- C13 - C17

_SIDES = {"left": "inline-start", "right": "inline-end"}
_CORNERS = {"top-left": "start-start", "top-right": "start-end", "bottom-left": "end-start",
            "bottom-right": "end-end"}
_SIDE_VALUES = {"float": True, "clear": True, "text-align": False, "text-align-last": False, "caption-side": True}
_POSITION_PROPS = ("background-position", "background-position-x", "transform-origin", "object-position")


def logical_form(prop, value):
    """The logical way to write a declaration that fixes left or right, or None when it is fine."""
    corner = re.match(r"^(-webkit-)?border-(top|bottom)-(left|right)-radius$", prop)
    if corner:
        return "border-%s-radius" % _CORNERS["%s-%s" % corner.group(2, 3)]
    if prop in _SIDES:
        return "inset-" + _SIDES[prop]
    side = re.match(r"^(margin|padding|border|scroll-margin|scroll-padding)-(left|right)(-(?:width|style|color))?$", prop)
    if side:
        return "%s-%s%s" % (side.group(1), _SIDES[side.group(2)], side.group(3) or "")
    hit = re.search(r"(?<![\w-])(left|right)(?![\w-])", re.sub(r"var\([^()]*\)", " ", value), re.I)
    if hit and prop in _SIDE_VALUES:
        word = _SIDES[hit.group(1).lower()]
        return "%s: %s" % (prop, word if _SIDE_VALUES[prop] else word.replace("inline-", ""))
    if hit and prop in _POSITION_PROPS:
        return "a value that follows the direction, such as center, or a rule under [dir]"
    return None


def c13(ctx):
    found = []
    for rel, selector, decls, _, _ in ctx.css():
        if selector and selector.startswith("@page"):
            continue                # paper has no logical sides
        lines = ctx.text(rel).split("\n")
        for prop, value, line in decls:
            better = logical_form(prop, value)
            if better and not (0 < line <= len(lines) and SIDE_ALLOWED.search(lines[line - 1])):
                found.append(ctx.error("C13", rel, line, "\"%s: %s\" fixes a side. Use the logical form (%s)."
                                       % (prop, value, better)))
    return found + list(_turning(ctx))


TURNS = re.compile(r"scale|rotate|matrix")
RTL = re.compile(r"\[dir=[\"']?rtl[\"']?\]|:dir\(\s*rtl\s*\)", re.I)
DRAWN = re.compile(r"class=\\?[\"']([^\"'<>\\]*)\\?[\"'][^<>]*>[\"'`]?\s*(?:\+\s*|\$\{\s*)ctx\s*\.\s*icon\(\s*[\"']([\w-]+)[\"']")


def _turning(ctx):
    """Three places say what turns around from right to left: the sprite (data-mirror), "dir.mirrors" of a component, and
    its CSS. A warning for each one that says something else. Notes in words are not compared."""
    css, turned, drawn = {}, set(), {}
    for rel, selector, decls, _, line in ctx.css():
        owner = ctx.owner(rel)
        if owner and owner[0] == "component" and selector and RTL.search(selector) and any(
                prop in ("rotate", "scale", "transform") and (prop != "transform" or TURNS.search(value) or value == "none")
                for prop, value, _ in decls):
            for name in re.findall(r"\.(c-[\w-]+)", selector):
                css.setdefault(owner[1], {}).setdefault(name, (rel, line))
    for name in ctx.components:
        rel, own = "components/%s/meta.json" % name, css.get(name, {})
        given = ctx.json(rel).get("dir")
        said = words(given.get("mirrors")) if isinstance(given, dict) else []
        named = [one for one in said if re.fullmatch(r"c-[\w-]+", one)]
        for one in named:
            if one not in own:
                yield ctx.warning("C13", rel, ctx.line(rel, one), "\"dir.mirrors\" names \"%s\", but no [dir=\"rtl\"] rule in the CSS "
                                  "turns it around." % one)
        for one, (path, line) in own.items():
            if len(named) == len(said) and one not in named:
                yield ctx.warning("C13", path, line, "The CSS turns \".%s\" around from right to left, but \"dir.mirrors\" in "
                                  "meta.json does not name it." % one)
        script = "components/%s/component.js" % name
        for classes, icon in DRAWN.findall(ctx.text(script)) if ctx.exists(script) else ():
            drawn.setdefault(icon, name)
            turned.update({icon} if set(classes.split()) & set(own) else ())
    rel = "brand/icons/sprite.svg"
    marks = {}
    for hit in re.finditer(r"<symbol\b[^>]*>", ctx.text(rel) if ctx.exists(rel) else ""):
        given = {key: value for key, _, value in re.findall(r"""([\w:-]+)\s*=\s*(["'])(.*?)\2""", hit.group(), re.S)}
        if given.get("id"):
            marks[given["id"]] = given.get("data-mirror"), ctx.text(rel).count("\n", 0, hit.start()) + 1
    if not any(mark for mark, _ in marks.values()):
        return                      # nobody has begun to mark the icons
    for icon, (mark, line) in marks.items():
        if mark not in (None, "yes", "no"):
            text = "The icon \"%s\" has data-mirror=\"%s\". Write yes or no." % (icon, mark)
        elif icon in turned and mark != "yes":
            text = "A component turns the icon \"%s\" around from right to left, but the sprite %s." % (
                icon, "says data-mirror=\"no\"" if mark else "does not say it (data-mirror=\"yes\")")
        elif icon in drawn and icon not in turned and mark == "yes":
            text = "The sprite says that the icon \"%s\" turns around, but the component \"%s\" draws it without turning it." % (icon, drawn[icon])
        else:
            continue
        yield ctx.warning("C13", rel, line, text)


def _without_vars(value):
    """The value with every var(...) taken out, also nested ones."""
    out, depth, i = [], 0, 0
    while i < len(value):
        if not depth and value[i:i + 4].lower() == "var(":
            depth, i = 1, i + 4
            continue
        if depth:
            depth += {"(": 1, ")": -1}.get(value[i], 0)
        else:
            out.append(value[i])
        i += 1
    return "".join(out)


def c14(ctx):
    found = []
    for rel, _, decls, stack, _ in ctx.css():
        media = " ".join(stack).lower()
        if re.search(r"prefers-reduced-motion\s*:\s*no-preference", media):
            continue
        reduced = re.search(r"prefers-reduced-motion\s*(?::\s*reduce\s*)?\)", media)
        moving = re.search(r"@(?:-\w+-)?keyframes\b", media)
        for prop, value, line in decls:
            name, plain = re.sub(r"^-(?:webkit|moz)-", "", prop), _without_vars(value)
            if name in ("transition", "animation", "transition-duration", "animation-duration"):
                times = [float(n) * (1 if unit.lower() == "ms" else 1000) for n, unit in TIME.findall(plain)]
                # Under "reduce" the usual near-zero time is the alternative itself.
                if any(t > (1 if reduced else 0) for t in times):
                    found.append(ctx.error("C14", rel, line, "Motion time is written as a number. Use a motion token, or "
                                           "put it in a no-preference block."))
            if moving and name in ("transform", "translate", "scale") \
                    and any(float(n) for n, _ in LENGTH.findall(plain)):
                found.append(ctx.error("C14", rel, line, "Motion distance is written as a number. Use "
                                       "var(--motion-distance-...), or put it in a no-preference block."))
    for board in ctx.live():
        rel = "boards/%s/board.json" % board["id"]
        for row in rows(ctx.board(board["id"]).get("motion")):
            if not filled(row.get("reduced")):
                found.append(ctx.error("C14", rel, ctx.line(rel, "motion", row.get("what")),
                                       "Motion \"%s\" has no reduced-motion alternative." % row.get("what")))
    for rel in ctx.named(".js"):
        script = ctx.script(rel)
        hit = re.search(r"\.\s*animate\s*\(|\brequestAnimationFrame\s*\(", script.code)
        if hit and not script.reads("motion"):
            found.append(ctx.error("C14", rel, script.line(hit.start()), "Script motion must read ctx.motion."))
    return found


def c15(ctx):
    found = []
    for board in ctx.live():
        rel = "boards/%s/board.json" % board["id"]
        elements = rows(ctx.board(board["id"]).get("elements"))
        for row in elements:
            if row.get("backend") not in uixlib.BACKEND_WORDS:
                found.append(ctx.error("C15", rel, ctx.line(rel, "elements", row.get("element")), "Element \"%s\" on "
                                       "screen \"%s\" has no backend decision." % (row.get("element"), row.get("screen"))))
            if re.search(r"[^\x00-\x7f]", str(row.get("field") or "")):
                found.append(ctx.warning("C15", rel, ctx.line(rel, "elements", row.get("element")), "The field of \"%s\" is a "
                                         "phrase. Write the name that the backend uses, such as draft.step, and put words "
                                         "in the note of its gap." % row.get("element")))
        if board.get("kind") == "screens" and board.get("status") in ("proposed", "approved") and not elements \
                and ctx.exists(rel):
            found.append(ctx.error("C15", rel, 0, "Board \"%s\" is %s, but its list of elements is empty."
                                   % (board["id"], board["status"])))
    rel = "backend/matrix.json"
    if ctx.exists(rel):
        for part in ctx.json(rel).values():
            for row in rows(part):
                if row.get("status") not in uixlib.BACKEND_WORDS:
                    found.append(ctx.error("C15", rel, ctx.line(rel, row.get("element")), "Element \"%s\" has the unknown "
                                           "status \"%s\"." % (row.get("element"), row.get("status"))))
    return found


def c16(ctx):
    found, rel = [], "dist/.manifest.json"

    def compare(path, digest, board):
        try:
            same = uixlib.sha256_file(ctx.project.path(*path.split("/"))) == digest
        except (OSError, ValueError):
            same = False
        if not same:
            repair = "Run scaffold.py engine to repair the engine copy." if path.startswith("_engine/") else \
                "Edit the source and build again (or build.py --discard-edits)."
            found.append(ctx.error("C16", path, 0, "Generated file \"%s\" was edited by hand. %s" % (path, repair), board))

    if ctx.exists(rel):
        files = table(ctx.json(rel).get("files"))
        for path, entry in files.items():
            compare(path, table(entry).get("sha256"), table(entry).get("board") or "")
        if rel in ctx.broken:
            line, message = ctx.broken.pop(rel)
            found.append(ctx.warning("C16", rel, line, "The build record cannot be read (%s), so edits cannot be seen. "
                                     "Delete the file and build again." % message))
    else:
        ctx.skip("C16", "nothing built yet")
    lock = "_engine/engine.lock.json"
    for path, digest in table(ctx.json(lock).get("files")).items():
        compare("_engine/" + path, digest, "")
    return found


def c17(ctx):
    found = []

    def word(rel, line, what, value, allowed, board=None):
        if value not in allowed:
            found.append(ctx.error("C17", rel, line, "%s \"%s\" is not one of: %s." % (what, value, ", ".join(allowed)),
                                   board))

    rel = "tokens/space.json"
    size = dict(token_leaves(ctx.json(rel))).get("size.touch.min")
    devices = {d.get("id"): d for d in rows(ctx.json("data/viewports.json").get("devices"))}
    used = {name for i in ctx.interfaces for name in words(i.get("devices"))}
    floors = {name: d["touchMin"] for name, d in devices.items() if isinstance(d.get("touchMin"), (int, float))}
    if isinstance(size, (int, float)):
        line = ctx.line(rel, "size", "touch", "min")
        wanted = max([n for name, n in floors.items() if name in used and devices[name].get("touch")] or [0])
        if size < SAFE_TOUCH:
            found.append(ctx.waive(ctx.error("C17", rel, line, "Touch size token is %s. The safe minimum is %d."
                                             % (size, SAFE_TOUCH)), "size.touch.min"))
        elif size < wanted:
            found.append(ctx.warning("C17", rel, line, "Touch size token is %s. The devices of this project ask for %s."
                                     % (size, wanted)))
    for name, floor in floors.items():
        if floor < SAFE_TOUCH:
            found.append(ctx.error("C17", "data/viewports.json", ctx.line("data/viewports.json", name),
                                   "Touch size of device \"%s\" is %s. The safe minimum is %d." % (name, floor, SAFE_TOUCH)))
    approved = {a.get("id") for a in rows(ctx.json("approvals.json").get("approvals"))}
    for board in ctx.boards:
        name, line = board["id"], ctx.line("boards.json", board["id"])
        word("boards.json", line, "Status", board.get("status"), uixlib.STATUS_WORDS, name)
        if board.get("status") == "approved" and name not in approved:
            found.append(ctx.error("C17", "boards.json", line, "\"%s\" is approved but has no approval in approvals.json."
                                   % name, name))
        path = "boards/%s/board.json" % name
        for variant in words(ctx.board(name).get("data")):
            word(path, ctx.line(path, "data", variant), "Data set", variant, uixlib.STRESS_WORDS)
        for row in rows(ctx.board(name).get("elements")):
            if filled(row.get("backend")):
                word(path, ctx.line(path, "elements", row["backend"]), "Backend word", row["backend"],
                     uixlib.BACKEND_WORDS)
    for lang in ctx.langs:
        path = "data/fixtures/stress.%s.json" % lang
        for variant in ctx.json(path):
            if variant != "v" and not variant.startswith("x-"):
                word(path, ctx.line(path, variant), "Data set", variant, uixlib.STRESS_WORDS)
    for theme in rows(ctx.config.get("themes")):
        word("board.config.json", ctx.line("board.config.json", "themes", theme.get("id")), "Theme kind",
             theme.get("kind"), THEME_KINDS)
    if ctx.exists("tokens/motion.json") and "tokens/motion.json" not in ctx.broken:
        level = ctx.json("tokens/motion.json").get("level")
        word("tokens/motion.json", ctx.line("tokens/motion.json", "level"), "Motion level", level, MOTION_LEVELS)
    return found


def _fixed_words(ctx):
    """What stays the same in every language on purpose: the name of the product and the list of the texts board."""
    names = [table(ctx.config.get("project")).get("name")]
    for board in ctx.live("texts"):
        for one in words(table(ctx.board(board["id"]).get("texts")).get("never")):
            names += [one] + [ctx.json("data/strings.%s.json" % lang).get(one) for lang in ctx.langs]
    return sorted({n.strip() for n in names if filled(n)}, key=len, reverse=True)


def _word_props(value, name=""):
    """(name, text) of the values that name themselves a text: title, label, hint."""
    if isinstance(value, dict):
        for key, one in value.items():
            yield from _word_props(one, key)
    elif isinstance(value, list):
        for one in value:
            yield from _word_props(one, name)
    elif isinstance(value, str) and WORD_PROPS.search(name):
        yield name, value


def _whole_tags(text):
    """A piece of markup from a script, without the tag that the piece before began or the next one ends: '" id="a"><b>' and '<div class="x'."""
    head = text.partition("<")[0]
    if ">" in head:
        text = text[head.rindex(">") + 1:]
    return re.sub(r"<[a-zA-Z/!][^<>]*$", "", text)


def c18(ctx):
    """A text that is written in the source has no code: no table shows it, nobody can send it out, no language replaces it."""
    found, fixed = [], _fixed_words(ctx)

    def left(text):
        text = re.sub(r"\{\{[^{}]*\}\}", " ", text)
        for name in fixed:
            text = text.replace(name, " ")
        return " ".join(text.replace("\0", " ").split()) if WORD.search(text.replace("\0", " ")) else ""
    for rel in ctx.named(".html", ".htm", ".js"):
        owner = ctx.owner(rel)
        if not owner or owner[0] == "base":
            continue
        docs = [(1, ctx.doc(rel))] if not rel.endswith(".js") else \
            [(line, Doc(_whole_tags(text))) for line, text in ctx.script(rel).strings if re.search(r"<[a-zA-Z][\w-]*[\s>/\0]", text)]
        for first, doc in docs:
            for line, text in doc.spoken:
                words_left = "" if re.fullmatch(r"@[\w-]+(\.[\w-]+)*", text.strip()) else left(text)
                if words_left:
                    found.append(ctx.error("C18", rel, first + line - 1, "\"%s\" is written in the source. Put it in data/strings.*.json and "
                                           "use its key, or mark the part with data-fixed when it is the same in every language." % words_left[:60]))
    for rel in ctx.named("/page.json"):
        for name, text in _word_props(ctx.json(rel).get("props")):
            if not text.startswith("@") and left(text):
                found.append(ctx.warning("C18", rel, ctx.line(rel, text), "\"%s\" (%s) has no key. If the product says it, write a key "
                                         "with @. If a user wrote it, it is sample data." % (text[:60], name)))
    return found


VOICE_CARD = {"dialect": str, "why": str, "formality": str, "address": str, "human": str, "laws": ("for", "how"), "use": ("word", "for"),
              "avoid": ("word", "use", "why"), "examples": ("wrong", "right", "why")}
ARABIC_FRONT = "(?:[\u0648\u0641]?(?:\u0628\u0627\u0644|\u0643\u0627\u0644|\u0627\u0644|\u0644\u0644|[\u0628\u0644\u0643])?)"     # and, the, with, for: written on the word


def says(word, text):
    """True when the text holds this word, whole. An Arabic word also counts with "the" or "and" written on it."""
    front = ARABIC_FRONT if re.match("[\u0600-\u06ff]", word) else ""
    return bool(re.search(r"(?<!\w)%s%s(?!\w)" % (front, re.escape(word)), text, re.I))


def c19(ctx):
    """The voice card: one way of speaking for each language, and no text that uses a word the card forbids."""
    rel, found = "data/voice.json", []
    cards = table(ctx.json(rel).get("langs")) if ctx.exists(rel) else {}
    answers = table(table(ctx.config.get("answers")).get("project"))
    asked = [lang for lang in ctx.langs if answers.get("voice_" + lang)]
    lost = [lang for lang in (ctx.langs if cards else asked) if lang not in cards]
    if lost and any(ctx.json("data/strings.%s.json" % lang) for lang in lost):
        found.append(ctx.warning("C19", rel, 0, "No voice card for: %s. Write it before the texts: which dialect, how the reader is addressed, "
                                 "which words are used and which are not." % ", ".join(lost)))
    if not cards:
        ctx.skip("C19", "no voice card")
    for lang, card in cards.items():
        line = ctx.line(rel, lang)
        if lang not in ctx.langs:
            found.append(ctx.error("C19", rel, line, "The project has no language \"%s\"." % lang))
            continue
        card = table(card)
        for name, value in card.items():
            shape = VOICE_CARD.get(name)
            if shape is None and not name.startswith("x-"):
                found.append(ctx.error("C19", rel, line, "\"%s\" is no part of a voice card. It has: %s." % (name, ", ".join(VOICE_CARD))))
            elif isinstance(shape, tuple) and (not isinstance(value, list) or not all(filled(table(row).get(shape[0])) for row in value)):
                found.append(ctx.error("C19", rel, line, "\"%s\" is a list of {%s}." % (name, ", ".join(shape))))
        if not filled(card.get("dialect")) or not filled(card.get("address")):
            found.append(ctx.error("C19", rel, line, "The voice card of \"%s\" needs \"dialect\" and \"address\"." % lang))
        path = "data/strings.%s.json" % lang
        for row in rows(card.get("avoid")):
            word = row.get("word")
            for key, text in ctx.json(path).items() if filled(word) else ():
                if isinstance(text, str) and says(word, text):
                    found.append(ctx.error("C19", path, ctx.line(path, key), "\"%s\" uses \"%s\", which the voice card forbids%s." % (
                        key, word, ". Say \"%s\"" % row["use"] if filled(row.get("use")) else "")))
    return found


CHECKS = [("C01", c01, "Placeholder left"), ("C02", c02, "Colour outside the tokens"), ("C03", c03, "Copied component"),
          ("C04", c04, "Class and property names"), ("C05", c05, "Texts and stress data"), ("C06", c06, "Font characters"),
          ("C07", c07, "Token contrast"), ("C08", c08, "Undeclared states"), ("C09", c09, "Rule without reason or source"),
          ("C10", c10, "Browser defaults"), ("C11", c11, "Rule ids"), ("C12", c12, "Links, loops, folders, keys"),
          ("C13", c13, "Left and right in CSS"), ("C14", c14, "Reduced motion"), ("C15", c15, "Backend decisions"),
          ("C16", c16, "Edited generated files"), ("C17", c17, "Touch size and fixed words"),
          ("C18", c18, "Texts without a code"), ("C19", c19, "The way the texts speak")]


# ---------------------------------------------------------------- rules.py and the run

def rules_report(ctx):
    """What `rules.py check` says, as findings. The script is optional: a project engine may not have it."""
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rules.py")
    if not os.path.isfile(script):
        ctx.skip("rules", "not checked (rules.py not present)")
        return []
    try:
        done = subprocess.run([sys.executable, "-B", script, "check", "--design", ctx.project.design],
                              cwd=ctx.project.root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=60)
        out, err = done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace").strip()
        data = json.loads(out) if done.returncode in (0, 1) else None
    except (OSError, ValueError, subprocess.TimeoutExpired) as problem:
        data, err = None, str(problem)
    if not isinstance(data, dict):
        try:
            err = json.loads(err)["error"]["message"]
        except (ValueError, KeyError, TypeError):
            err = (err.splitlines() or ["no answer"])[0]
        return [Finding("R:run", "error", "rules", 0, "rules.py could not run: %s" % err, "")]
    found = []
    for level, items in (("error", data.get("errors")), ("warning", data.get("warnings"))):
        for item in rows(items):
            where = str(item.get("where"))
            hit = re.search(r"@ (\S+)$|^boards/(.+)/board\.json", where)
            board = (hit.group(1) or hit.group(2)) if hit else ""
            found.append(Finding("R:%s" % item.get("code"), level, where, 0, str(item.get("message")),
                                 board if board in ctx.board_ids else ""))
    return found


def run_all(project, boards=None, only=None, strict=False, proposed=()):
    """(findings, not checked). See run()."""
    ctx = Ctx(project)
    ctx.boards = [dict(b, status="proposed") if b["id"] in proposed and b.get("status") != "approved" else b for b in ctx.boards]
    unknown = [b for b in boards or [] if b not in ctx.board_ids]
    if unknown:
        raise ValueError("Board \"%s\" is not in boards.json." % unknown[0])
    ctx.asked = boards
    found = []
    for name, check, _ in CHECKS:
        if only is None or name in only:
            found += sorted(dict.fromkeys(check(ctx)), key=lambda f: (f.path, f.line))
    if only is None or "R" in only:
        found += rules_report(ctx)
    found = uixlib.for_later(project, found)
    if boards is not None:
        mine = [b for b in ctx.boards if b["id"] in boards]
        found = [f for f in found if any(uixlib.concerns(f, b) for b in mine) or not mine and not f.board]
    if strict or table(ctx.config.get("checks")).get("strict") is True:
        found = [f if f in ctx.waived else f._replace(level="error") for f in found]
    return found, ctx.not_checked


def run(project, boards=None, only=None, strict=False, proposed=()):
    """Findings of the checks. boards: ids to look at (shared sources always count). only: ids like ["C16"].
    proposed: ids to judge as if their status were already "proposed" (the rules of rules.py read the real status).

    Raises uixlib.BadJson when board.config.json, interfaces.json or boards.json cannot be used.
    """
    return run_all(project, boards, only, strict, proposed)[0]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="check.py", description="Run the 19 source checks of a UIX-Map project.")
    parser.add_argument("--project", metavar="DIR", help="project folder (default: the current folder)")
    parser.add_argument("--board", action="append", metavar="ID", help="look at shared sources and this board only")
    parser.add_argument("--only", metavar="C02,C13", help="run these checks only; R is the rules check")
    parser.add_argument("--strict", action="store_true", help="count warnings as errors")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    only = [c.strip().upper() for c in args.only.split(",") if c.strip()] if args.only is not None else None
    names = [name for name, _, _ in CHECKS] + ["R"]
    bad = [c for c in only or [] if c not in names]
    if bad or only == []:
        print("Unknown check \"%s\". Use C01 to C19, or R." % (bad[0] if bad else ""), file=sys.stderr)
        return 2
    try:
        project = uixlib.find_project(args.project)
        code = OWN.hand_over(project, "check", sys.argv[1:] if argv is None else argv, changes=False) if OWN else None
        if code is not None:
            return code
        found, not_checked = run_all(project, args.board, only, args.strict)
    except (uixlib.NoProject, uixlib.BadJson, OSError, ValueError) as err:
        print("UIX-Map check: %s" % err, file=sys.stderr)
        return 2
    errors = sum(f.level == "error" for f in found)
    if args.json:
        print(json.dumps({"errors": errors, "warnings": len(found) - errors, "findings": [f._asdict() for f in found],
                          "notChecked": not_checked}, ensure_ascii=False))
    else:
        for finding in found:
            print(uixlib.format_finding(finding))
        for item in not_checked:
            print("%s not checked: %s" % (item["check"], item["reason"]))
        count = len(only) if only else len(CHECKS)
        print("UIX-Map check: %d checks, %d errors, %d warnings" % (count, errors, len(found) - errors))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
