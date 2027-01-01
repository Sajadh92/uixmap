"""Base boards: the contracts of data/base-boards.json, the cover files, the starters, their checks and a report.

A contract says what a board must cover and ask. It never says how the board looks.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile

import look
import uixlib
from uixlib import Finding

_HERE = os.path.dirname(os.path.abspath(__file__))
STARTERS = os.path.join(os.path.dirname(_HERE), "templates", "starters")
FILES = {"components": ("component.js", "component.css", "meta.json"), "templates": ("template.js", "template.css")}
STATUS = ("open", "covered", "not-applicable")
DRAFT = ("todo", "wip")
INTERACTIVE = ("button", "link", "checkbox", "radio", "switch", "tab", "menuitem", "option", "textbox", "combobox",
               "searchbox", "dialog")
CONTROL = re.compile(r"<(?:button|a|input|select|textarea)(?=[\s>])")
READY = ("ready", "needs-version", "unfit")
WRITTEN = ("screens", "system", "brand")            # boards with a full text: references/full-text.md
PARTS, FROM = "parts.json", ("library", "project", "new")          # what the product needs: references/parts.md
BASIS = ("file", "user", "reading")
SCREEN_FACETS = ("part", "job", "stakes", "shape", "volume")        # one answer for each screen of the profile
SPEC_KEYS = ("behaviour", "access", "motion", "elements", "components", "summary")
BRAND_BLOCKS = ("story", "files", "sizes", "clear", "wrong", "ready", "missing")
HOOKS = {"hover": r":hover", "focus": r":focus(?:-visible|-within)?(?![\w-])", "pressed": r":active|\[aria-pressed",
         "disabled": r":disabled|\[(?:aria-)?disabled", "readonly": r":read-only|\[(?:aria-)?readonly",
         "loading": r"\[aria-busy", "error": r"\[aria-invalid|:invalid", "checked": r":checked|\[aria-checked",
         "open": r"\[(?:open|aria-expanded)", "current": r"\[aria-current", "selected": r"\[aria-selected"}
# Words of the "tech" answer -> key of "native" in meta.json. The first one that fits wins.
PLATFORMS = (("react-native", ("react native", "react-native", "expo")), ("flutter", ("flutter", "dart")),
             ("swiftui", ("swiftui", "swift")), ("compose", ("compose", "kotlin")),
             ("web", ("web", "vue", "nuxt", "react", "next", "angular", "svelte", "astro", "html", "blazor", "razor")))


class UsageError(Exception):
    """A wrong argument or a wrong file: exit 2."""


class Refused(Exception):
    """The target is there already: exit 3."""


# ---------------------------------------------------------------- reading

def rows(value):
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def words(value):
    return [w for w in value if isinstance(w, str)] if isinstance(value, list) else []


def table(value):
    return value if isinstance(value, dict) else {}


def name_of(value):
    """A value that should be a name. One of a wrong type becomes its JSON text, so that a message can show it."""
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def filled(value):
    return isinstance(value, str) and value.strip() != ""


def code_only(text):
    """A script without its comments. The first line of a component lists its props, which is not code."""
    return re.sub(r"(?m)(^|[\s;{}),])//.*$", r"\1", re.sub(r"/\*.*?\*/", " ", text, flags=re.S))


def icons_in(code):
    """Icon ids written in a source: ctx.icon('x'), and an icon given to a component as icon="x" or icon: 'x'."""
    return set(re.findall(r"""\bctx\s*\.\s*icon\(\s*["']([^"']+)["']\s*\)""", code)
               + re.findall(r"""(?<![\w-])["']?icon["']?\s*[:=]\s*["']([A-Za-z][\w-]*)["']""", code))


def starter_hash(*texts):
    return uixlib.sha256_bytes("".join(t.replace("\r\n", "\n") for t in texts).encode("utf-8"))


class Contracts:
    """data/base-boards.json by base name."""

    def __init__(self):
        data = uixlib.read_json(os.path.join(uixlib.data_dir(), "base-boards.json"))
        self.boards, self.templates = data["boards"], data["templates"]
        self.by_base = {row["base"]: row for row in self.boards + self.templates}

    def board_id(self, row, interface):
        return "%s/%s" % ("shared" if row["scope"] == "shared" else interface, row["slug"])

    def of_board(self, board_id):
        """The contract that the number and name of a board stand for, or None."""
        head, _, slug = board_id.partition("/")
        for row in self.boards:
            if row["slug"] == slug and (row["scope"] == "shared") == (head == "shared"):
                return row
        return None


class Facts:
    """The project files that the commands read, each one once."""

    def __init__(self, project):
        self.project, self._text, self._json = project, {}, {}
        self.config = self.json("board.config.json")
        self.langs = [str(row["id"]) for row in rows(self.config.get("langs")) if row.get("id")]
        self.interfaces = rows(self.json("interfaces.json").get("interfaces"))
        self.boards = [b for b in rows(self.json("boards.json").get("boards")) if isinstance(b.get("id"), str)]
        self.live = [b for b in self.boards if b.get("status") != "retired"]
        self.strings = {lang: self.json("data/strings.%s.json" % lang) for lang in self.langs}
        self.components = self.folders("components")
        self.templates = self.folders("templates")
        self._uses = {}

    def text(self, rel):
        if rel not in self._text:
            try:
                with open(self.project.path(*rel.split("/")), "rb") as fh:
                    self._text[rel] = fh.read().decode("utf-8-sig").replace("\r\n", "\n")
            except (OSError, ValueError):
                self._text[rel] = ""
        return self._text[rel]

    def json(self, rel):
        if rel not in self._json:
            try:
                self._json[rel] = table(uixlib.read_json(self.project.path(*rel.split("/"))))
            except FileNotFoundError:
                self._json[rel] = {}
        return self._json[rel]

    def exists(self, rel):
        try:
            return os.path.exists(self.project.path(*rel.split("/")))
        except ValueError:
            return False

    def folders(self, top):
        base = self.project.path(top)
        names = sorted(os.listdir(base)) if os.path.isdir(base) else []
        return [n for n in names if n[0] not in "._" and os.path.isdir(os.path.join(base, n))]

    def line(self, rel, *needles):
        """Line of the last needle; each one is looked for after the one before it. 0 when it is not there."""
        text, at = self.text(rel), 0
        for needle in needles:
            at = text.find(json.dumps(needle, ensure_ascii=False), at)
            if at < 0:
                return 0
        return text.count("\n", 0, at) + 1

    def own(self, board_id):
        return self.json("boards/%s/board.json" % board_id)

    def cover(self, board_id):
        return self.json("boards/%s/cover.json" % board_id)

    def pages(self, board_id):
        return list(dict.fromkeys(s["page"] for s in rows(self.own(board_id).get("screens")) if filled(s.get("page"))))

    def sprite_ids(self):
        return set(re.findall(r"""\sid=["']([^"']+)["']""", self.text("brand/icons/sprite.svg")))

    # what uses what

    def page_files(self, page):
        folder = "pages/%s" % page
        base = self.project.path(*folder.split("/"))
        found = []
        for top, dirs, names in os.walk(base):
            dirs.sort()
            found += [self.project.rel(os.path.join(top, n)) for n in sorted(names) if n.endswith((".html", ".js", ".json"))]
        return found

    def template_of(self, page):
        name = self.json("pages/%s/page.json" % page).get("template")
        return name if name in self.templates else None

    def used_in(self, rel):
        """Names of the components that one source file draws."""
        if rel not in self._uses:
            text = self.text(rel)
            if rel.endswith(".js"):
                text = code_only(text)
            else:
                text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
            found = re.findall(r"""(?:\bctx\s*\.\s*|(?<![\w$.]))c\(\s*["'`]([a-z][a-z0-9-]*)["'`]""", text)
            found += re.findall(r"""<uix-c\b[^>]*?\sname=\\?["']([a-z][a-z0-9-]*)""", text)
            self._uses[rel] = [n for n in dict.fromkeys(found) if n in self.components]
        return self._uses[rel]

    def with_parts(self, names):
        """These components and the ones they draw themselves."""
        found, wait = [], list(names)
        while wait:
            name = wait.pop(0)
            if name not in found:
                found.append(name)
                wait += self.used_in("components/%s/component.js" % name)
        return found

    def page_uses(self, page):
        names = [n for rel in self.page_files(page) for n in self.used_in(rel)]
        template = self.template_of(page)
        return self.with_parts(names + (self.used_in("templates/%s/template.js" % template) if template else []))

    def listed(self, board_id):
        return [n for n in words(self.own(board_id).get("components")) if n in self.components]

    def drawn(self, board):
        """Components that a board really draws. The system board draws every component on its list."""
        found = [n for page in self.pages(board["id"]) for n in self.page_uses(page)]
        if board.get("kind") == "system":
            found += self.with_parts(self.listed(board["id"]))
        return sorted(set(found))

    def boards_with(self, kind, name):
        """Boards that list or draw a component, or that use a template."""
        if kind == "templates":
            return [b for b in self.live if name in [self.template_of(p) for p in self.pages(b["id"])]]
        return [b for b in self.live if name in self.listed(b["id"]) or name in self.drawn(b)]

    def platform(self, interface):
        """Key of "native" for the tech of an interface, or None when the tech is not known."""
        tech = interface.get("tech")
        if not filled(tech) or tech == "unknown":
            tech = table(table(self.config.get("interfaces")).get(name_of(interface.get("id")))).get("tech")
            tech = tech.get("value") if isinstance(tech, dict) else tech
        text = " ".join(words(tech) if isinstance(tech, list) else [str(tech or "")]).lower()
        for key, names in PLATFORMS:
            if any(re.search(r"(?<![a-z])%s(?![a-z])" % re.escape(name), text) for name in names):
                return key
        return None


# ---------------------------------------------------------------- plan

def profile_tags(facts, interface):
    """facet -> list of tags or "unknown", from the understanding profile. Screens of the interface are joined."""
    profile = facts.json("understanding/%s.profile.json" % interface)
    values = {}
    for facet, value in table(profile.get("facets")).items():
        values[facet] = value.get("tags") if isinstance(value, dict) else value
    screens = rows(profile.get("screens"))
    for facet in SCREEN_FACETS:
        answers = [s.get(facet) for s in screens]
        answers = [a.get("tags") if isinstance(a, dict) else a for a in answers]
        known = [a for a in answers if isinstance(a, list)]
        values[facet] = sorted({t for a in known for t in words(a)}) if known else "unknown"
    return values


def judge(when, values):
    """(match, ask or no, reason): same facet OR, different facets AND, as in rules.py."""
    wanted = {}
    for tag in when:
        facet, _, name = tag.partition(":")
        wanted.setdefault(facet, []).append(name)
    failed = [f for f, tags in wanted.items() if isinstance(values.get(f), list) and not set(tags) & set(values[f])]
    unknown = [f for f in wanted if not isinstance(values.get(f), list)]
    if failed:
        return "no", "The profile has no %s." % " and no ".join(
            " or ".join("%s:%s" % (f, t) for t in wanted[f]) for f in failed)
    if unknown:
        return "ask", "\"%s\" is not known in the profile." % "\", \"".join(unknown)
    return "match", "The profile has %s." % ", ".join(when)


def plan(project, interface):
    """Proposed boards.json entries for one interface. Writes nothing."""
    facts, contracts = Facts(project), Contracts()
    known = [i.get("id") for i in facts.interfaces]
    if interface not in known:
        raise UsageError("Unknown interface \"%s\". Known: %s." % (interface, ", ".join(map(str, known)) or "none"))
    values, out = profile_tags(facts, interface), []
    by_id = {b["id"]: b for b in facts.boards}
    for row in contracts.boards:
        board_id = contracts.board_id(row, interface)
        if row["always"]:
            state, reason = "match", "Every %s has it." % ("project" if row["scope"] == "shared" else "interface")
        elif row["when"]:
            state, reason = judge(row["when"], values)
        else:
            state, reason = "ask", "Only when this product needs it. Decide from the understanding file."
        entry = {"id": board_id, "interface": board_id.split("/")[0], "kind": row["kind"],
                 "title": row["base"].replace("-", " ").capitalize(),
                 "needs": [contracts.board_id(contracts.by_base[n], interface) for n in row["needs"]],
                 "status": "todo", "version": 1}
        number = board_id[:len(board_id) - len(row["slug"]) + 3]
        taken = [name for name in by_id if name.startswith(number) and name != board_id]
        out.append({"base": row["base"], "state": state, "reason": reason, "in_tree": board_id in by_id,
                    "number_taken_by": taken[0] if taken else None, "entry": entry})
    return out


# ---------------------------------------------------------------- init

def skeleton(kind):
    if kind == "brand":
        return "brand.json", {"v": 1, "source": "", "story": {"text": "", "basis": "", "ref": ""}, "files": [], "sections": [],
                              "sizes": [], "clear": {"unit": "", "text": ""}, "wrong": [], "ready": [], "missing": []}
    if kind == "flows":
        return "flows.json", {"v": 1, "flows": [], "outside": []}
    return None, None


def init_cover(project, board_id, base):
    """Write cover.json, and the skeletons a kind needs. Returns the written paths."""
    facts, contracts = Facts(project), Contracts()
    row = contracts.by_base.get(base)
    if not row:
        raise UsageError("Unknown base \"%s\". Known: %s." % (base, ", ".join(contracts.by_base)))
    if not row["cover"]:
        raise UsageError("The engine draws the \"%s\" board, so it has no cover file." % base)
    if not re.fullmatch(r"[a-z][a-z0-9-]*/[a-z0-9][a-z0-9-]*", board_id):
        raise UsageError("%r is not a board id. Write <interface>/<NN-slug>." % board_id)
    folder = "boards/%s/" % board_id
    if not facts.exists(folder + "board.json"):
        raise UsageError("%sboard.json does not exist. Make the board first with scaffold.py board." % folder)
    kind = next((b.get("kind") for b in facts.boards if b["id"] == board_id), None)
    wanted = row.get("kind", "screens")
    if kind and kind != wanted and not (base == "components" and kind == "screens"):       # a gallery that was written by hand
        raise UsageError("Board \"%s\" has the kind \"%s\", but the base \"%s\" needs \"%s\"." % (board_id, kind, base, wanted))
    if facts.exists(folder + "cover.json"):
        raise Refused("%scover.json exists already. Edit it, it is never written again." % folder)
    written = []
    board = facts.own(board_id)
    profile = board.get("profile") if isinstance(board.get("profile"), dict) else {}
    if row.get("part") and not profile.get("part"):
        board["profile"] = dict(profile, part=list(row["part"]))
        uixlib.write_json(project.path(folder + "board.json"), board)
        written.append(folder + "board.json")
    name, empty = skeleton(wanted)
    if name and not facts.exists(folder + name):
        uixlib.write_json(project.path(folder + name), empty)
        written.append(folder + name)
    items = [{"id": item["id"], "status": "open", "where": "", "reason": ""} for item in row["cover"]]
    uixlib.write_json(project.path(folder + "cover.json"), {"v": 1, "base": base, "items": items})
    return written + [folder + "cover.json"]


# ---------------------------------------------------------------- starters

def starter_names(kind):
    base = os.path.join(STARTERS, kind)
    return [n for n in (sorted(os.listdir(base)) if os.path.isdir(base) else [])
            if n[0] not in "._" and os.path.isdir(os.path.join(base, n))]


def add_starter(project, kind, name):
    """Copy one starter. Returns {"wrote", and what the project still lacks: "strings", "icons", "components"}."""
    if name not in starter_names(kind):
        raise UsageError("There is no starter \"%s\". Known: %s." % (name, ", ".join(starter_names(kind)) or "none"))
    facts, rel = Facts(project), "%s/%s" % (kind, name)
    target = project.path(kind, name)
    if os.path.lexists(target):
        raise Refused("%s exists already. A starter never replaces your files." % rel)
    source = os.path.join(STARTERS, kind, name)
    texts = {}
    for one in FILES[kind]:
        try:
            with open(os.path.join(source, one), encoding="utf-8", newline="") as fh:
                texts[one] = fh.read()
        except FileNotFoundError:
            raise UsageError("The starter \"%s\" has no file %s." % (name, one)) from None
    script, style = texts[FILES[kind][0]], texts[FILES[kind][1]]
    mark = {"from": name, "sha": starter_hash(script, style)}
    code = code_only(script)
    keys = re.findall(r"""\bctx\s*\.\s*t\(\s*["']([^"']+)["']\s*[,)]""", code)
    os.makedirs(project.path(kind), exist_ok=True)
    stage = tempfile.mkdtemp(prefix=".starter-", dir=project.design)
    try:
        new = os.path.join(stage, name)
        os.mkdir(new)
        for one in FILES[kind][:2]:
            uixlib.write_text(os.path.join(new, one), texts[one])
        if kind == "components":
            meta = dict(uixlib.read_json(os.path.join(source, "meta.json")), starter=mark)
            keys += words(meta.get("strings"))
            uixlib.write_json(os.path.join(new, "meta.json"), meta)
        else:
            uixlib.write_json(os.path.join(new, "starter.json"), dict({"v": 1}, **mark))
        files = sorted(os.listdir(new))
        os.rename(new, target)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    needs = re.findall(r"""\bctx\s*\.\s*c\(\s*["']([a-z][a-z0-9-]*)["']""", code)
    needs += re.findall(r"""<uix-c\b[^>]*?\sname=\\?["']([a-z][a-z0-9-]*)""", code)
    lacking = {k: [lang for lang in facts.langs if k not in facts.strings[lang]] for k in sorted(set(keys))}
    return {"wrote": ["%s/%s" % (rel, f) for f in files], "strings": {k: v for k, v in lacking.items() if v},
            "icons": sorted(icons_in(code) - facts.sprite_ids()),
            "components": [n for n in sorted(set(needs)) if n not in facts.components and n != name]}


# ---------------------------------------------------------------- the parts that a product needs

def facts_base(facts, board_id):
    """The base that a board covers: from its cover file, or from its number and name."""
    row = Contracts().of_board(board_id) or (Contracts().by_base["components"] if re.search(r"/\d+-components\Z", board_id) else None)
    return table(facts.json("boards/%s/cover.json" % board_id)).get("base") or (row["base"] if row else None)


def library_items():
    """{id: (group, name)} of every component of uixmap.com."""
    data = uixlib.read_json(os.path.join(uixlib.data_dir(), "library.json"))
    return {item["id"]: (group, item) for group in data["groups"] for item in group["items"]}


def screens_of(facts):
    """"interface/screen" of every approved profile."""
    out = []
    for one in facts.interfaces:
        profile = facts.json("understanding/%s.profile.json" % one.get("id"))
        out += ["%s/%s" % (one["id"], s["id"]) for s in rows(profile.get("screens")) if filled(s.get("id"))]
    return out


def part_faults(facts):
    """[(line, message)] of parts.json."""
    found, seen, library, screens = [], set(), library_items(), screens_of(facts)
    parts, used = rows(facts.json(PARTS).get("parts")), set()
    for part in parts:
        name = name_of(part.get("id"))
        line = facts.line(PARTS, '"%s"' % name)
        tell = lambda text: found.append((line, "The part \"%s\" %s" % (name, text)))
        if not filled(part.get("id")) or name in seen:
            tell("has no id of its own.")
        seen.add(name)
        if part.get("from") not in FROM:
            tell("says \"from\": \"%s\". Use one of: %s." % (part.get("from"), ", ".join(FROM)))
        elif part["from"] == "library" and part.get("library") not in library:
            tell("names \"%s\", which is not in the library. `library.py list --find <word>` looks for one." % part.get("library"))
        elif part["from"] == "new" and not filled(part.get("why")):
            tell("is new and does not say what the library lacks (\"why\").")
        if not words(part.get("states")):
            tell("names no state.")
        wrong = [s for s in words(part.get("screens")) if screens and s not in screens]
        if wrong or not words(part.get("screens")):
            tell("names no screen." if not wrong else "names a screen that no profile has: %s." % ", ".join(wrong))
        used |= set(words(part.get("screens")))
    bare = [s for s in screens if s not in used]
    if bare:
        found.append((0, "No part is named for: %s." % ", ".join(bare)))
    return found


def parts_report(project):
    """The list in numbers, for the owner: how many of each group, what the library has and what is new."""
    facts = Facts(project)
    if not facts.exists(PARTS):
        raise UsageError("There is no %s yet. See references/parts.md." % PARTS)
    library, groups = library_items(), {}
    parts = rows(facts.json(PARTS).get("parts"))
    for part in parts:
        known = library.get(part.get("library"))
        groups.setdefault(known[0]["en"] if known else str(part.get("group") or "Other"), []).append(part)
    count = {kind: sum(p.get("from") == kind for p in parts) for kind in FROM}
    lines = ["%d parts: %d with a start in the library, %d of the project, %d new. The library has %d." % (
        len(parts), count["library"], count["project"], count["new"], len([1 for g, _ in library.values() if g["kind"] != "model"]))]
    lines += ["%s (%d): %s" % (name, len(some), ", ".join(str(p.get("id")) for p in some)) for name, some in groups.items()]
    lines += ["new: %s, on %s. %s" % (p.get("id"), ", ".join(words(p.get("screens"))), p.get("why") or "") for p in parts if p.get("from") == "new"]
    faults = part_faults(facts)
    return {"parts": len(parts), **count, "groups": {k: [p.get("id") for p in v] for k, v in groups.items()},
            "faults": ["%s:%d %s" % (PARTS, line, text) for line, text in faults]}, lines


# ---------------------------------------------------------------- check

class Check:
    """The findings B01 to B20."""

    def __init__(self, project, only=None):
        self.facts, self.contracts, self.only = Facts(project), Contracts(), only
        self.found = []
        self.status = {b["id"]: b.get("status") for b in self.facts.boards}
        if only and only not in self.status:
            raise UsageError("Board \"%s\" is not in boards.json." % only)
        self.looked = [b for b in self.facts.live if only in (None, b["id"])]

    def add(self, code, level, rel, line, message, board=""):
        self.found.append(Finding(code, level, rel, line, message, board))

    def level(self, boards):
        """A warning while every one of these boards is a draft."""
        return "error" if any(self.status.get(b) not in DRAFT for b in boards) else "warning"

    def run(self):
        for board in self.looked:
            self.cover(board)
            if board.get("kind") in ("brand", "screens"):
                self.subject(board)
            if board.get("kind") == "brand":
                self.brand(board["id"])
            if board.get("kind") == "flows":
                self.flows(board)
            if board.get("kind") == "system":
                self.look(board["id"])
            if board.get("kind") in WRITTEN:
                self.written(board)
            if board.get("kind") == "screens":
                self.first_on_the_gallery(board)
            if facts_base(self.facts, board["id"]) == "components":
                self.inventory(board)
        if not self.only:
            self.missing_boards()
        self.parts()
        self.variables()
        self.icons_and_fonts()
        return sorted(self.found, key=lambda f: (f.check, f.path, f.line, f.message))

    # B01 - B04

    def cover(self, board):
        facts, name = self.facts, board["id"]
        rel, level = "boards/%s/cover.json" % name, self.level([name])
        if not facts.exists(rel):
            row = self.contracts.of_board(name)
            if row and row["cover"] and self.status.get(name) != "todo":      # nobody has begun with it
                self.add("B01", level, rel, 0, "The board has no cover file. Run baseboards.py init --board %s --base %s."
                         % (name, row["base"]), name)
            return
        data = facts.cover(name)
        base = name_of(data.get("base"))
        row = self.contracts.by_base.get(base)
        if not row:
            self.add("B01", "error", rel, facts.line(rel, "base"), "The base \"%s\" is not known." % base, name)
        have = {name_of(item.get("id")): item for item in rows(data.get("items"))}
        for item in row["cover"] if row else []:
            if item["id"] not in have:
                self.add("B01", level, rel, 0, "\"%s\" is not in the file. %s" % (item["id"], item["text"]), name)
        wanted = {item["id"]: item["text"] for item in row["cover"]} if row else {}
        for key, item in have.items():
            line, status = facts.line(rel, "items", key), item.get("status")
            if status not in STATUS:
                self.add("B01", "error", rel, line, "\"%s\" has the status \"%s\". Use one of: %s."
                         % (key, status, ", ".join(STATUS)), name)
            elif status == "open":
                self.add("B01", level, rel, line, "\"%s\" is open. %s" % (key, wanted.get(key, "")), name)
            elif status == "covered" and not self.place(board, item.get("where")):
                self.add("B02", "error", rel, line, "\"%s\" is covered at \"%s\", but this place does not exist."
                         % (key, item.get("where") or ""), name)
            elif status == "not-applicable" and not filled(item.get("reason")):
                self.add("B03", "error", rel, line, "\"%s\" does not apply, but no reason is written." % key, name)

    def place(self, board, where):
        """True when a "where" of a cover item names something that exists."""
        facts, own, kind = self.facts, self.facts.own(board["id"]), board.get("kind")
        if not filled(where):
            return False
        head, _, tail = where.partition(":")
        if head == "rule" and tail:
            return tail in self.rule_ids(own)
        if head == "file" and tail:
            return facts.exists(tail)
        if head == "spec":
            return tail in SPEC_KEYS and bool(own.get(tail))
        if kind == "screens":
            return any(s.get("id") == head and tail in [t.get("id") for t in rows(s.get("states"))]
                       for s in rows(own.get("screens")))
        if kind == "system":
            return where in (words(own.get("sections")) or self.system_sections())
        if kind == "brand":
            data = facts.json("boards/%s/brand.json" % board["id"])
            return where in [s.get("id") for s in rows(data.get("sections"))] or (where in BRAND_BLOCKS and bool(data.get(where)))
        if kind == "flows":
            flows = facts.json("boards/%s/flows.json" % board["id"])
            return where in [f.get("id") for f in rows(flows.get("flows"))] or (where == "outside" and bool(flows.get("outside")))
        if kind == "texts":
            return head == "key" and any(tail in strings for strings in facts.strings.values())
        return False

    def rule_ids(self, own):
        folder = self.facts.project.path("rules", "project")
        names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        found = [r.get("id") for r in rows(own.get("rules"))]
        for name in names:
            if name.endswith(".json"):
                found += [r.get("id") for r in rows(self.facts.json("rules/project/" + name).get("rules"))]
        return found

    def system_sections(self):
        path = os.path.join(uixlib.assets_dir(), "templates", "system", "template.js")
        try:
            with open(path, encoding="utf-8") as fh:
                return sorted(set(re.findall(r"DS-\d\d", fh.read())))
        except FileNotFoundError:
            return []

    def missing_boards(self):
        facts = self.facts
        for row in self.contracts.boards:
            if not row["always"]:
                continue
            for interface in ["shared"] if row["scope"] == "shared" else [str(i.get("id")) for i in facts.interfaces]:
                board_id = self.contracts.board_id(row, interface)
                # One board of the whole product serves every interface. A screen on a wall has no header, no messages to
                # answer and no journeys.
                same = [b["id"] for b in facts.boards if b["id"].split("/")[0] in (interface, "shared")
                        and (facts.cover(b["id"]).get("base") == row["base"] or re.search(r"/\d+-%s$" % re.escape(row["base"]), b["id"]))]
                devices = next((words(i.get("devices")) for i in facts.interfaces if str(i.get("id")) == interface), [])
                if devices and set(devices) <= {"tv"} and row["base"] != "components":
                    continue
                if board_id not in self.status and not same:
                    self.add("B04", "warning", "boards.json", 0, "The base board \"%s\" is not in the tree. %s"
                             % (board_id, row["purpose"]))

    # B05 - B10

    def parts(self):
        facts = self.facts
        known = uixlib.read_json(os.path.join(uixlib.data_dir(), "component-words.json"))["names"]
        for name in facts.components:
            boards = [b["id"] for b in facts.boards_with("components", name)]
            if self.only and self.only not in boards:
                continue
            folder = "components/%s/" % name
            meta, script, style = (facts.json(folder + "meta.json"), code_only(facts.text(folder + "component.js")),
                                   facts.text(folder + "component.css"))
            selectors = [s for s, _, _, _ in uixlib.css_rules(style)]
            access = table(meta.get("a11y"))
            if access.get("role") in INTERACTIVE or CONTROL.search(script):
                gaps = [k for k in ("role", "name", "keys", "focus") if not access.get(k)]
                if gaps:
                    self.add("B05", "error", folder + "meta.json", facts.line(folder + "meta.json", "a11y"),
                             "Component \"%s\" can be used by a person, but \"a11y\" has no %s." % (name, ", ".join(gaps)))
                if not any(":focus-visible" in s for s in selectors):
                    self.add("B06", "error", folder + "component.css", 0,
                             "Component \"%s\" has no :focus-visible rule. Keyboard users cannot see where they are." % name)
            if not table(meta.get("titles")) and (name_of(table(meta.get("starter")).get("from")) or name) not in known:
                self.add("B19", "warning", folder + "meta.json", 0, "Component \"%s\" has no name for a person. Write \"titles\" "
                         "in each language of the project; the board shows it beside the id." % name)
            self.states(name, folder, words(meta.get("states")), selectors, script)
            self.mirrors(name, folder, table(meta.get("dir")).get("mirrors"), selectors)
            self.native(name, folder, table(meta.get("native")))
            self.starter("components", name, table(meta.get("starter")).get("sha"), boards)
        for name in facts.templates:
            boards = [b["id"] for b in facts.boards_with("templates", name)]
            if not self.only or self.only in boards:
                self.starter("templates", name, facts.json("templates/%s/starter.json" % name).get("sha"), boards)

    def states(self, name, folder, states, selectors, script):
        style = "\n".join(selectors)
        for state in states:
            word = r"(?<![\w-])(?:is-)?%s(?![\w-])" % re.escape(state)
            hook = r"\.(?:is-|[\w-]*--?)%s(?![\w-])" % re.escape(state)
            if state != "default" and not re.search(word, script) and not re.search(hook, style) \
                    and not (state in HOOKS and re.search(HOOKS[state], style)):
                rel = folder + "meta.json"
                self.add("B07", "warning", rel, self.facts.line(rel, "states", state),
                         "State \"%s\" of \"%s\" has no rule in the CSS and no word in the script." % (state, name))

    def mirrors(self, name, folder, entries, selectors):
        turned = [s for s in selectors if re.search(r"\[dir=[\"']?rtl|:dir\(rtl\)", s)]
        style = "\n".join(selectors)
        for entry in words(entries):
            part = entry.strip().lstrip(".")
            known = re.fullmatch(r"[\w-]+", part) and re.search(r"[.-]%s(?![\w-])" % re.escape(part), style)
            if not any(part in s for s in turned) if known else not turned:
                rel = folder + "meta.json"
                self.add("B08", "warning", rel, self.facts.line(rel, "mirrors", entry),
                         "\"%s\" of \"%s\" must turn around in right-to-left text, but the CSS has no [dir=\"rtl\"] rule for it."
                         % (entry, name))

    def native(self, name, folder, names):
        for interface in self.facts.interfaces:
            key = self.facts.platform(interface)
            used = any(name in self.facts.drawn(b) or name in self.facts.listed(b["id"]) for b in self.facts.live
                       if b.get("interface") == interface.get("id") and self.only in (None, b["id"]))
            if key and used and not filled(table(names.get(key)).get("name")):
                self.add("B09", "warning", folder + "meta.json", self.facts.line(folder + "meta.json", "native"),
                         "Component \"%s\" has no native name for \"%s\", the tech of \"%s\"." % (name, key, interface["id"]))

    def starter(self, kind, name, sha, boards):
        facts, (script, style) = self.facts, FILES[kind][:2]
        folder = "%s/%s/" % (kind, name)
        if not sha or sha != starter_hash(facts.text(folder + script), facts.text(folder + style)):
            return
        shown = [b for b in boards if self.status.get(b) not in DRAFT]
        self.add("B10", self.level(boards), folder + style, 0, "%s \"%s\" is still the shipped starter%s. Redesign it for this "
                 "product. The check only compares files: a person must look at the result." % (kind[:-1].capitalize(), name, ", and it is on %s" % ", ".join(shown) if shown else ""))

    # B11 - B14

    def flows(self, board):
        facts, name = self.facts, board["id"]
        rel = "boards/%s/flows.json" % name
        data, seen = facts.json(rel), set()
        for flow in rows(data.get("flows")):
            for step in rows(flow.get("steps")):
                seen.add((name_of(step.get("board")), name_of(step.get("screen"))))
                if not step.get("next") and step.get("end") is not True:
                    self.add("B11", "warning", rel, facts.line(rel, flow.get("id"), step.get("id")),
                             "Step \"%s\" of the journey \"%s\" leads nowhere. Add \"next\", or \"end\": true."
                             % (step.get("id"), flow.get("id")), name)
        seen |= {(name_of(r.get("board")), name_of(r.get("screen"))) for r in rows(data.get("outside"))}
        for other in facts.live:
            if other.get("kind") == "screens" and other.get("interface") == board.get("interface"):
                for screen in rows(facts.own(other["id"]).get("screens")):
                    if (other["id"], name_of(screen.get("id"))) not in seen:
                        self.add("B11", "warning", rel, 0, "Screen \"%s\" of %s is in no journey and not in \"outside\"."
                                 % (screen.get("id"), other["id"]), name)

    def look(self, name):
        if self.facts.config.get("demo") is True:
            return
        if not look.chosen(self.facts.project):
            self.add("B15", self.level([name]), look.JSON, 0, "The owner has not chosen a look, or it changed after the choice. "
                     "The design system is made from it: references/look.md.", name)

    def written(self, board):
        """B16: the full text is there, every screen and every named part has its point, and every point has a reason."""
        facts, name = self.facts, board["id"]
        first = table(facts.config.get("project")).get("barLang") or "en"
        file = lambda lang: "boards/%s/text.%s.md" % (name, lang)
        # A board that was approved before this file existed keeps its approval.
        level = "warning" if self.status.get(name) == "approved" else self.level([name])
        tell = lambda rel, message, line=0: self.add("B16", level, rel, line, message, name)
        if not facts.text(file(first)).strip():
            if self.status.get(name) == "todo":
                return
            tell(file(first), "The board has no full text. Write it in the form of references/full-text.md.")
            return
        read = {lang: uixlib.read_board_text(facts.text(file(lang)))[0] for lang in dict.fromkeys([first, "en", "ar"] + facts.langs)
                if facts.text(file(lang)).strip()}
        points = [p for part in read[first]["sections"] for p in part["items"] if "table" not in p]
        for point in points:
            lacking = [k for k, there in (("why", any(f[0] == "why" and f[1].strip() for f in point["facts"])), ("source", filled(point["source"]))) if not there]
            if lacking:
                tell(file(first), "Point %s \"%s\" has no %s." % (point["code"], point["title"], " and no ".join(lacking)),
                     facts.line(file(first), "### " + point["title"]))
        shows = [p["show"] for p in points if p.get("show")]
        for screen in rows(facts.own(name).get("screens")):
            if screen.get("id") not in [s.get("screen") for s in shows]:
                tell(file(first), "No point shows the screen \"%s\"." % screen.get("id"))
        parts = set()
        for page in facts.pages(name) if board.get("kind") == "screens" else []:
            # A name may hold spaces. One that a script puts together is not known here.
            parts |= {m[1].strip() for m in re.findall(r"""data-el=\\?(["'])([^"'\\<>{}$]+)\\?\1""", "\n".join(map(facts.text, facts.page_files(page))))}
        silent = sorted(parts - {s.get("part") for s in shows})
        if silent:
            tell(file(first), "No point shows: %s. Every part of the page has at least one point." % ", ".join(silent))
        shape = lambda text: [(part["code"], sum("table" not in p for p in part["items"])) for part in text["sections"]]
        for lang in read:
            if shape(read[lang]) != shape(read[first]):
                tell(file(lang), "The sections or the number of points are not those of text.%s.md: %s and %s." % (first, *(
                    " ".join("%s:%d" % one for one in shape(read[key])) or "none" for key in (lang, first))))

    def subject(self, board):
        """B20: a board that says it shows nothing is measured against no rule, and its head then counts zero rules."""
        name = board["id"]
        if self.status.get(name) == "todo" or self.facts.config.get("demo") is True:
            return
        if table(self.facts.own(name).get("profile")).get("part") == []:
            rel = "boards/%s/board.json" % name
            self.add("B20", "warning", rel, self.facts.line(rel, "part"), "The profile names no part, so no rule of the library speaks about this board. "
                     "Name what it shows%s, then decide its rules." % (' ("icon" for a logo)' if board.get("kind") == "brand" else ""), name)

    # B17 - B18

    def inventory(self, board):
        """B17: the list of parts is there and true, and every part of it is drawn on the components board."""
        facts, name = self.facts, board["id"]
        level = "warning" if self.status.get(name) == "approved" else self.level([name])
        if not facts.exists(PARTS):
            self.add("B17", level, PARTS, 0, "There is no list of the parts that this product needs. See references/parts.md.", name)
            return
        interface = name.split("/")[0]
        for line, message in part_faults(facts):
            self.add("B17", "error", PARTS, line, message, name)
        shown = set(self.gallery(interface))
        for part in rows(facts.json(PARTS).get("parts")):
            drawn = part.get("component") or part.get("id")
            if drawn not in shown and any(str(s).startswith(interface + "/") for s in words(part.get("screens"))):
                self.add("B17", level, PARTS, facts.line(PARTS, '"%s"' % part.get("id")),
                         "The part \"%s\" is not on the components board yet (component \"%s\")." % (part.get("id"), drawn), name)

    def gallery(self, interface):
        """Components that the components board of an interface lists or draws, or that a shared one does."""
        found = []
        for board in self.facts.live:
            if board["id"].split("/")[0] in (interface, "shared") and (facts_base(self.facts, board["id"]) == "components"):
                found += self.facts.listed(board["id"]) + self.facts.drawn(board)
        return found

    def first_on_the_gallery(self, board):
        """B18: a page uses only parts that the components board shows. A new part goes there first, and then onto the page."""
        facts, name = self.facts, board["id"]
        row = self.contracts.of_board(name)
        interface = name.split("/")[0]
        if row and row["base"] in ("components", "header", "menu", "feedback"):
            return
        if not any(facts_base(facts, b["id"]) == "components" and b["id"].split("/")[0] in (interface, "shared") for b in facts.live):
            return
        level = "warning" if self.status.get(name) == "approved" else self.level([name])
        lost = [n for n in facts.drawn(board) if n not in self.gallery(interface)]
        if lost:
            self.add("B18", level, "boards/%s/board.json" % name, 0, "This page uses %s, which the components board does not show. Draw %s there "
                     "first, with every state." % (", ".join(lost), "it" if len(lost) == 1 else "them"), name)

    def variables(self):
        facts = self.facts
        for key in dict.fromkeys(k for strings in facts.strings.values() for k in strings):
            have = {lang: set(re.findall(r"\{(\w+)\}", s[key])) for lang, s in facts.strings.items() if filled(s.get(key))}
            every = set().union(*have.values()) if have else set()
            for lang, names in have.items():
                if names != every:
                    rel = "data/strings.%s.json" % lang
                    self.add("B12", "error", rel, facts.line(rel, key), "Text \"%s\" has no {%s} in \"%s\", but another "
                             "language has." % (key, "}, {".join(sorted(every - names)), lang))

    def brand(self, name):
        facts, rel = self.facts, "boards/%s/brand.json" % name
        if not facts.exists(rel):
            self.add("B13", "error", rel, 0, "The file is missing. Run baseboards.py init --board %s --base logo." % name, name)
            return
        data = facts.json(rel)
        if table(data.get("story")).get("basis") not in BASIS:
            self.add("B13", "error", rel, facts.line(rel, "story"), "\"story\" has no \"basis\". Use one of: %s."
                     % ", ".join(BASIS), name)
        for row in rows(data.get("ready")):
            place, status = row.get("place"), row.get("status")
            gaps = [k for k in ("reason", "fix") if not filled(row.get(k))]
            if status not in READY:
                self.add("B13", "error", rel, facts.line(rel, "ready", place), "Place \"%s\" has the status \"%s\". Use one "
                         "of: %s." % (place, status, ", ".join(READY)), name)
            elif status != "ready" and gaps:
                self.add("B13", "error", rel, facts.line(rel, "ready", place), "Place \"%s\" is not ready, but it has no %s."
                         % (place, " and no ".join(gaps)), name)

    def icons_and_fonts(self):
        facts = self.facts
        ids = facts.sprite_ids()
        files = [rel for rel in uixlib.iter_source_files(facts.project, (".js", ".html", ".json"))
                 if rel.split("/")[0] in ("components", "templates", "pages") and not rel.endswith("/meta.json")]
        if self.only:
            near = ["components/%s/" % n for b in self.looked for n in self.facts.drawn(b) + self.facts.listed(b["id"])]
            near += ["pages/%s/" % p for b in self.looked for p in facts.pages(b["id"])]
            near += ["templates/%s/" % facts.template_of(p) for b in self.looked for p in facts.pages(b["id"])]
            files = [rel for rel in files if rel.startswith(tuple(near) or ("//",))]
        for rel in files:
            text = facts.text(rel)
            code = code_only(text) if rel.endswith(".js") else re.sub(r"<!--.*?-->", " ", text, flags=re.S)
            for icon in sorted(icons_in(code)):
                if icon not in ids:
                    line = text[:text.find(icon)].count("\n") + 1
                    self.add("B14", "error", rel, line, "The icon \"%s\" is not in brand/icons/sprite.svg." % icon)
        rel = "tokens/type.json"
        for font in rows(facts.json(rel).get("fonts")):
            if not filled(font.get("license")):
                self.add("B14", "error", rel, facts.line(rel, "fonts", font.get("family")),
                         "The font \"%s\" has no \"license\"." % font.get("family"))


# ---------------------------------------------------------------- report

def private_copies(project):
    """(C03 findings of check.py, reason when it could not run)."""
    script = os.path.join(_HERE, "check.py")
    try:
        done = subprocess.run([sys.executable, script, "--project", project.root, "--only", "C03", "--json"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        return json.loads(done.stdout.decode("utf-8"))["findings"], ""
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as err:
        return [], "check.py gave no answer (%s)" % type(err).__name__


def report(project):
    """The parts report: who uses which component, what is never shown, what is still a starter, what was copied."""
    facts, contracts = Facts(project), Contracts()
    copies, not_checked = private_copies(project)
    drawn = {b["id"]: facts.drawn(b) for b in facts.live}
    pages = {p: facts.page_uses(p) for b in facts.live for p in facts.pages(b["id"])}
    shows = [b["id"] for b in facts.live if facts.cover(b["id"]).get("base") == "components"
             or (contracts.of_board(b["id"]) or {}).get("base") == "components"]
    sources = [rel for b in shows for p in facts.pages(b) for rel in facts.page_files(p) + (
        ["templates/%s/template.js" % facts.template_of(p)] if facts.template_of(p) else [])]
    out = []
    for name in facts.components:
        meta = facts.json("components/%s/meta.json" % name)
        listed = [b["id"] for b in facts.live if name in facts.listed(b["id"])]
        used = [b for b, names in drawn.items() if name in names]
        shown = "\n".join(facts.text(rel) for rel in sources if name in facts.used_in(rel))

        def hidden(key, first):
            """Declared words that the sources of the Components board do not name. None when there is no such board."""
            if not shows:
                return None
            return [w for w in words(meta.get(key)) if not (w == first and shown)
                    and not re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(w), shown)]

        sha = table(meta.get("starter")).get("sha")
        folder = "components/%s/" % name
        out.append({
            "name": name, "listed": listed, "used": used, "pages": [p for p, names in pages.items() if name in names],
            "listed_not_used": [b for b in listed if b not in used], "used_not_listed": [b for b in used if b not in listed],
            "variants_not_shown": hidden("variants", None), "states_not_shown": hidden("states", "default"),
            "starter": bool(sha) and sha == starter_hash(*(facts.text(folder + f) for f in FILES["components"][:2])),
            "native_not_checked": [k for k, v in table(meta.get("native")).items() if not table(v).get("checked")],
            "copies": ["%s:%d" % (f["path"], f["line"]) for f in copies if "component \"%s\"" % name in f["message"]]})
    return {"v": 1, "components": out, "unused": [c["name"] for c in out if not c["used"]],
            "copies": [{"path": f["path"], "line": f["line"], "message": f["message"]} for f in copies],
            "copies_not_checked": not_checked, "components_boards": shows}


def report_lines(data):
    lines = []
    for one in data["components"]:
        lines.append("%s: used on %d boards, %d pages" % (one["name"], len(one["used"]), len(one["pages"])))
        for key, text in (("listed_not_used", "listed but not used"), ("used_not_listed", "used but not listed"),
                          ("variants_not_shown", "variants the Components board does not show"),
                          ("states_not_shown", "states the Components board does not show"),
                          ("native_not_checked", "native names not checked"), ("copies", "copied or restyled at")):
            if one[key]:
                lines.append("  %s: %s" % (text, ", ".join(one[key])))
        if one["starter"]:
            lines.append("  still the shipped starter")
    lines.append("unused: %s" % (", ".join(data["unused"]) or "none"))
    lines += ["private copy: %s:%d %s" % (c["path"], c["line"], c["message"]) for c in data["copies"]]
    if data["copies_not_checked"]:
        lines.append("private copies: not checked, %s" % data["copies_not_checked"])
    if not data["components_boards"]:
        lines.append("variants and states: not checked, there is no Components board")
    return lines


# ---------------------------------------------------------------- command line

def run(args):
    """(exit code, object for --json, lines for people)."""
    if args.command == "list":
        data = Contracts()
        lines = ["%-14s %-17s %-8s %-9s %s" % (r["base"], r["slug"], r["kind"], r["scope"], r["purpose"]) for r in data.boards]
        lines += ["%-14s page template" % r["base"] for r in data.templates]
        return 0, {"v": 1, "boards": data.boards, "templates": data.templates}, lines
    if args.command == "starter" and args.action == "list":
        names = {kind: starter_names(kind) for kind in FILES}
        return 0, dict({"v": 1}, **names), ["%s: %s" % (k, ", ".join(v) or "none") for k, v in names.items()]
    project = uixlib.find_project(args.project)
    if args.command == "plan":
        found = plan(project, args.interface)
        lines = []
        for row in found:
            there = "in the tree already. " if row["in_tree"] else ""
            lines.append("%-6s %-26s %s%s" % (row["state"], row["entry"]["id"], there, row["reason"]))
            if row["number_taken_by"]:
                lines.append("       The number is used by %s. Choose another free number." % row["number_taken_by"])
        lines.append("Entries for boards.json:")
        lines += [json.dumps(r["entry"], ensure_ascii=False) for r in found if r["state"] != "no" and not r["in_tree"]]
        return 0, {"v": 1, "interface": args.interface, "boards": found}, lines
    if args.command == "init":
        written = init_cover(project, args.board, args.base)
        row = Contracts().by_base[args.base]
        return 0, {"wrote": written, "questions": row["questions"], "never": row["never"], "starters": row["starters"],
                   "recipes": row.get("recipes", [])}, \
            ["wrote %s" % w for w in written] + ["ask: %s" % q["text"] for q in row["questions"]] \
            + ["never: %s" % n for n in row["never"]]
    if args.command == "starter":
        kind, name = ("components", args.component) if args.component else ("templates", args.template)
        done = add_starter(project, kind, name)
        lines = ["wrote %s" % w for w in done["wrote"]]
        lines += ["text to add: %s (%s)" % (key, ", ".join(langs)) for key, langs in done["strings"].items()]
        lines += ["icon to add to brand/icons/sprite.svg: %s" % icon for icon in done["icons"]]
        lines += ["component to add: %s" % n for n in done["components"]]
        return 0, done, lines + ["Redesign it for this product. A starter that did not change is reported as B10."]
    if args.command == "parts":
        data, lines = parts_report(project)
        return 1 if data["faults"] else 0, data, lines + data["faults"]
    if args.command == "report":
        data = report(project)
        return 0, data, report_lines(data)
    found = Check(project, args.board).run()
    if args.strict:
        found = [f._replace(level="error") for f in found]
    errors = sum(f.level == "error" for f in found)
    count = {"errors": errors, "warnings": len(found) - errors}
    lines = [uixlib.format_finding(f) for f in found]
    return 1 if errors else 0, dict(count, findings=[f._asdict() for f in found]), \
        lines + ["UIX-Map base boards: %(errors)d errors, %(warnings)d warnings" % count]


def make_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true", help="print one JSON object")
    parser = argparse.ArgumentParser(prog="baseboards.py",
                                     description="Base boards: what each one must cover, and what is still open.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", parents=[common], help="show the base boards and page templates")
    one = commands.add_parser("plan", parents=[common], help="propose the base boards of an interface; writes nothing")
    one.add_argument("--interface", required=True, metavar="ID")
    one = commands.add_parser("init", parents=[common], help="write the cover file of a board")
    one.add_argument("--board", required=True, metavar="ID")
    one.add_argument("--base", required=True, metavar="BASE", help="a name from the list command")
    actions = commands.add_parser("starter", help="show or copy starters").add_subparsers(dest="action", required=True)
    actions.add_parser("list", parents=[common], help="show the starters")
    one = actions.add_parser("add", parents=[common], help="copy one starter into the project")
    pick = one.add_mutually_exclusive_group(required=True)
    pick.add_argument("--component", metavar="NAME")
    pick.add_argument("--template", metavar="NAME")
    one = commands.add_parser("check", parents=[common], help="findings B01 to B20")
    one.add_argument("--board", metavar="ID", help="this board, its components and the shared texts only")
    one.add_argument("--strict", action="store_true", help="count warnings as errors")
    commands.add_parser("parts", parents=[common], help="the parts this product needs, in numbers, and the faults of parts.json")
    commands.add_parser("report", parents=[common], help="where each component is used")
    return parser


def main(argv=None):
    args = make_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        code, shown, lines = run(args)
    except Refused as err:
        print(err, file=sys.stderr)
        return 3
    except (UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError) as err:
        print("UIX-Map base boards: %s" % err, file=sys.stderr)
        return 2
    print(json.dumps(shown, ensure_ascii=False) if args.json else "\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
