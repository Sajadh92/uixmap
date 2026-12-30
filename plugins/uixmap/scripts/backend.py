#!/usr/bin/env python3
"""UIX-Map backend: what the backend serves, what is missing, and the list of issues the user said yes to.

Agents read the backend and write the *.lines.md files. This script compiles those lines, collects
the elements of the boards, checks them and renders the hand-over files. It never opens the network
and never runs gh; it only prints the commands of an approved list.
Python 3.9, standard library only.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import html
import json
import os
import re
import shlex

import consent
import uixlib
import understanding as base
from understanding import UserError

SERVED = ("yes", "partial", "changed", "done")          # these name an endpoint that exists
WITH_GAP = ("missing", "later")
NOT_TODAY = ("missing", "later", "partial", "changed")  # these need the "Ideal / API today" switch
MODES = ("existing-only", "ideal-gaps", "ideal-issues")
PRIORITIES = ("high", "medium", "low")
LIST_WORDS = ("search", "sort", "page")

API, SCREENS, GAPS = "api-map.lines.md", "screens.lines.md", "gaps.lines.md"
HEADS = {API: ("# uixmap-api v1", 7), SCREENS: ("# uixmap-screens v1", 8), GAPS: ("# uixmap-gaps v1", 8)}
KEY_RE = re.compile(r"^[a-z][a-z0-9-]*$")
ENDPOINT_RE = re.compile(r"^[A-Z]+ /?\S+$")
GAP_REF = re.compile(r"\bgap:\s*([a-z][a-z0-9-]*|\d+)")
REPO_RE = re.compile(r"^(?:[A-Za-z0-9.-]+/)?[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$")
URL_RE = re.compile(r"^https://[^\s\"'<>]+$")
DIGITS = {ord(char): str(at % 10) for at, char in enumerate("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹")}

WORDS = {
    "en": {"gaps": "What is missing in the backend", "none": "Nothing is missing.", "gap": "Gap", "needs": "What it needs",
           "priority": "Priority", "where": "Board and element", "issue": "Issue", "high": "High", "medium": "Medium",
           "low": "Low", "closed": "Closed", "evidence": "Evidence", "why": "Why", "fields": "Fields",
           "contract": "Backend contract", "proposed": "Proposed, not built. Every endpoint and field here is a proposal.",
           "endpoint": "Endpoint", "field": "Field", "type": "Type", "other": "Without a screen"},
    "ar": {"gaps": "النواقص في النظام الخلفي", "none": "لا توجد نواقص.", "gap": "النقص", "needs": "المطلوب",
           "priority": "الأولوية", "where": "اللوحة والعنصر", "issue": "الـ issue", "high": "عالية", "medium": "متوسطة",
           "low": "منخفضة", "closed": "النواقص المغلقة", "evidence": "الدليل", "why": "السبب", "fields": "الحقول",
           "contract": "عقد النظام الخلفي", "proposed": "مقترح ولم يُبنَ بعد. كل رابط وكل حقل هنا مجرد اقتراح.",
           "endpoint": "الرابط", "field": "الحقل", "type": "النوع", "other": "بدون شاشة"},
}


# ---------------------------------------------------------------- the lines files

def split_fields(text):
    """"a:string, b:Map<string, int>" -> [{"name", "type"}]; a comma inside brackets does not split."""
    if text in ("", "-"):
        return []
    parts, depth = [""], 0
    for char in text:
        depth += (char in "<([{") - (char in ">)]}")
        if char == "," and depth <= 0:
            parts.append("")
        else:
            parts[-1] += char
    found = []
    for part in parts:
        name, sep, kind = part.strip().partition(":")
        if not sep or not name.strip() or not kind.strip():
            raise ValueError("\"%s\" is not <field>:<type>" % part.strip())
        found.append({"name": name.strip(), "type": kind.strip()})
    return found


def _after(label, text):
    if not text.startswith(label + ":"):
        raise ValueError("the field \"%s\" must start with \"%s:\"" % (text, label))
    return text[len(label) + 1:].strip()


def _names(text):
    return [] if text == "-" else [part.strip() for part in text.split(",") if part.strip()]


def _endpoint(text, empty=False):
    if text == "-" and empty:
        return text
    if not ENDPOINT_RE.match(text):
        raise ValueError("\"%s\" is not an endpoint like GET /orders" % text)
    return text


def _api_row(cells):
    method, path = _endpoint(cells[0]).split(" ", 1)
    listed = _names(_after("list", cells[5]))
    if set(listed) - set(LIST_WORDS):
        raise ValueError("\"list:\" takes only %s or -" % ", ".join(LIST_WORDS))
    return {"method": method, "path": path, "what": cells[1], "in": split_fields(_after("in", cells[2])),
            "out": split_fields(_after("out", cells[3])), "roles": _names(_after("roles", cells[4])), "list": listed,
            "evidence": cells[6]}


def _screen_row(cells):
    return {"interface": cells[0], "screen": cells[1], "element": cells[2], "endpoint": _endpoint(cells[3], True),
            "field": cells[4], "status": cells[5], "evidence": cells[6], "note": cells[7]}


def _gap_row(cells):
    if not KEY_RE.match(cells[0]):
        raise ValueError("\"%s\" is not a gap key (small Latin letters, digits and -)" % cells[0])
    if cells[4] not in PRIORITIES:
        raise ValueError("the priority must be high, medium or low")
    where = []
    for item in _names(cells[5]):
        parts = item.split("/", 2)
        if len(parts) < 2 or not all(parts):
            raise ValueError("\"%s\" is not <interface>/<screen id>" % item)
        where.append(dict({"interface": parts[0], "screen": parts[1]}, **({"element": parts[2]} if len(parts) == 3 else {})))
    return {"key": cells[0], "what": cells[1], "endpoint": _endpoint(cells[2], True), "fields": split_fields(cells[3]),
            "priority": cells[4], "where": where, "why": cells[6], "evidence": cells[7]}


ROWS = {API: _api_row, SCREENS: _screen_row, GAPS: _gap_row}


def _finding(code, path, line, message, board="", level="error"):
    return uixlib.Finding(code, level, path, line, message, board)


def read_lines(design, name):
    """(rows with their "line", findings) of one lines file; (None, []) when it is not there."""
    path, rel = os.path.join(design, "backend", name), "backend/" + name
    if not os.path.isfile(path):
        return None, []
    head, count = HEADS[name]
    rows, found, seen, first = [], [], set(), True
    for number, raw in enumerate(base.read_text(path).splitlines(), 1):
        line = base.BIDI_RE.sub("", raw).strip()
        if first and line:
            first = False
            if line != head:
                found.append(_finding("K01", rel, number, "The first line must be \"%s\"." % head))
            continue
        if not line or line.startswith("#"):
            continue
        cells = [cell.strip() for cell in line[2:].split(" | ")] if line.startswith("- ") else []
        if len(cells) != count or not all(cells):
            found.append(_finding("K01", rel, number, "A line has %d fields divided by \" | \", with - for an empty one."
                                  % count))
            continue
        try:
            row = ROWS[name](cells)
        except ValueError as exc:
            found.append(_finding("K01", rel, number, "Bad line: %s." % exc))
            continue
        same = row.get("key") or (same_endpoint(row["method"] + " " + row["path"]) if name == API else None)
        if same and same in seen:
            found.append(_finding("K01", rel, number, "\"%s\" is there twice." % cells[0]))
            continue
        seen.add(same)
        rows.append(dict(row, line=number))
    if first:
        found.append(_finding("K01", rel, 1, "The file is empty."))
    return rows, found


def same_endpoint(text):
    """One form for "GET /Orders/{orderId}?x=1" and "GET /orders/:id"."""
    method, _, path = text.strip().partition(" ")
    path = path.strip().split("?")[0].rstrip("/").lower()
    return method.upper() + " /" + re.sub(r"\{[^}]*\}|:[a-z_]\w*|<[^>]*>", "{}", path).lstrip("/")


# ---------------------------------------------------------------- the project

# What this script needs from each file it loads. People and agents edit these files too.
# A key with "?" may be missing or null; [x] is a list of x; a tuple holds the allowed words; None is anything.
_ANSWER = {"value?": None}
SHAPES = {
    "board.config.json": {"answers?": {"project?": {"backend_access?": _ANSWER, "ideal?": _ANSWER}}, "project?": {"barLang?": str}},
    "boards.json": {"boards?": [{"id": re.compile(r"^[\w./-]+$"), "interface?": str, "status?": str}]},
    "board.json": {"elements?": [{"element?": str, "screen?": str, "backend?": str, "endpoint?": str, "field?": str}],
                   "screens?": [{"id?": str, "page?": str}], "axes?": [{"id": str, "values?": [{"id": str}]}]},
    "profile.json": {"screens?": [{"id?": str}]},
    "understanding/questions.json": {"lang?": str},
    "backend/gaps.json": {"next?": int, "gaps": [{
        "n": int, "key": str, "what": str, "endpoint": str, "fields": [{"name": str, "type": str}], "priority": PRIORITIES,
        "where": [{"interface": str, "screen": str, "element?": str}], "boards": [str], "why": str, "evidence": str,
        "status": ("open", "closed", "dropped"), "issue?": str, "closed?": {"evidence": str}}]},
    "backend/matrix.json": {"rows?": [{"board?": str}]},
    "backend/issues.json": {"list": int, "repo": str, "labels": [str], "issues": [{
        "id": str, "gap": int, "title": str, "body_file": re.compile(r"^backend/issue-bodies/\d+\.md$"), "labels": [str],
        "similar": [str]}]},
    "backend/issues.log.json": {"issues?": [{"id": str, "gap": int, "url": str}]},
}


def _misfit(value, shape, where=""):
    """The place of the first value that does not fit, such as "gaps[2].n", or None."""
    if shape is None:
        return None
    if isinstance(shape, dict):
        if not isinstance(value, dict):
            return where or "the file"
        for name, inner in shape.items():
            key = name.rstrip("?")
            if value.get(key) is not None or key == name:
                found = _misfit(value.get(key), inner, "%s.%s" % (where, key) if where else key)
                if found:
                    return found
        return None
    if isinstance(shape, list):
        if not isinstance(value, list):
            return where
        return next(filter(None, (_misfit(item, shape[0], "%s[%d]" % (where, at)) for at, item in enumerate(value))), None)
    if isinstance(shape, tuple):
        return None if isinstance(value, str) and value in shape else where
    if isinstance(shape, type):
        return None if isinstance(value, shape) and not isinstance(value, bool) else where
    return None if isinstance(value, str) and shape.match(value) else where


def load(design, rel, kind=None):
    """A JSON file of the design folder in the shape this script needs; {} when it is not there."""
    path = os.path.join(design, *rel.split("/"))
    if not os.path.isfile(path):
        return {}
    data = base.read_json(path)
    wrong = _misfit(data, SHAPES.get(kind or rel))
    if wrong:
        raise UserError("%s: \"%s\" is missing or has a wrong value" % (rel, wrong))
    return data


def profile_screens(design, interface):
    path = os.path.relpath(base.paths_of(design, interface)[1], design).replace(os.sep, "/")
    return [screen.get("id") for screen in load(design, path, "profile.json").get("screens") or []]


def _plain(row):
    return {key: value for key, value in row.items() if key != "line"}


class Backend:
    """Everything the commands read, once: answers, boards, lines files and what was compiled before."""

    def __init__(self, project):
        self.project, self.design = project, project.design
        self.answers = ((self._json("board.config.json").get("answers") or {}).get("project")) or {}
        self.interfaces = [row["id"] for row in base.load_interfaces(self.design)]
        self.boards = [b for b in self._json("boards.json").get("boards") or [] if b.get("status") != "retired"]
        self.own = {b["id"]: load(self.design, "boards/%s/board.json" % b["id"], "board.json") for b in self.boards}
        self.api, bad_api = read_lines(self.design, API)
        self.screen_rows, bad_screens = read_lines(self.design, SCREENS)
        self.gap_rows, bad_gaps = read_lines(self.design, GAPS)
        self.bad = bad_api + bad_screens + bad_gaps
        self.old = self._json("backend/gaps.json")
        self.log = self._json("backend/issues.log.json").get("issues") or []

    def _json(self, rel):
        return load(self.design, rel)

    def write(self, rel, content):
        path = os.path.join(self.design, "backend", *rel.split("/"))
        (uixlib.write_text if isinstance(content, str) else uixlib.write_json)(path, content)

    @property
    def lang(self):
        lang = self._json("understanding/questions.json").get("lang") or (self._json("board.config.json").get("project") or {}).get("barLang")
        return lang if lang in WORDS else "en"

    @property
    def source(self):
        """code, openapi or none."""
        if (self.answers.get("backend_access") or {}).get("value") == "none":
            return "none"
        files = {re.sub(r":\d+(-\d+)?$", "", part).lower() for row in self.api or [] for part in base.split_evidence(row["evidence"])}
        spec = [name for name in files if re.search(r"(openapi|swagger)[^/]*\.(json|ya?ml)$", name)]
        return "openapi" if files and len(spec) == len(files) else "code"

    @property
    def mode(self):
        value = (self.answers.get("ideal") or {}).get("value")
        if value not in MODES:
            raise UserError("the question D2 (ideal) needs one of its answers before the backend work: %s" % ", ".join(MODES))
        return value

    def screens_of(self, board):
        """The names a board screen can have in the lines files: its own id and the id of its page."""
        names = {}
        for screen in self.own[board["id"]].get("screens") or []:
            names[screen.get("id")] = {screen.get("id"), str(screen.get("page") or "").split("/")[-1]} - {None, ""}
        return names

    def elements(self, board):
        return self.own[board["id"]].get("elements") or []

    # gaps

    def number(self):
        """gaps.json from the lines: a number belongs to its key for ever."""
        gaps = {gap["key"]: dict(gap) for gap in self.old.get("gaps") or []}
        top = max([self.old.get("next") or 1] + [gap["n"] + 1 for gap in gaps.values()])
        if self.gap_rows is None:
            return {"v": 1, "next": top, "gaps": list(gaps.values())}
        for row in self.gap_rows:
            gap = gaps.get(row["key"])
            if gap is None:
                gap, top = {"n": top, "status": "open"}, top + 1
            status = "open" if gap["status"] == "dropped" else gap["status"]
            closed = {"closed": gap["closed"]} if gap.get("closed") else {}
            gaps[row["key"]] = dict({"n": gap["n"]}, **_plain(row), boards=gap.get("boards") or [], status=status,
                                    issue=gap.get("issue"), **closed)
        for key in set(gaps) - {row["key"] for row in self.gap_rows}:
            gaps[key]["status"] = "dropped"
        return {"v": 1, "next": top, "gaps": sorted(gaps.values(), key=lambda gap: gap["n"])}

    def find_gap(self, gaps, text, endpoint="-", interface=None, screens=(), element=None):
        """The one gap a row means, or None. Two that fit equally are not guessed between."""
        live = [gap for gap in gaps if gap["status"] != "dropped"]
        named = GAP_REF.search(text)
        if named:
            found = [gap for gap in live if named.group(1) in (gap["key"], str(gap["n"]))]
            return found[0] if found else None
        by_element = [gap for gap in live for place in gap["where"] if element and place.get("element") == element
                      and place["interface"] == interface and place["screen"] in screens]
        by_endpoint = [gap for gap in live if endpoint != "-" and gap["endpoint"] != "-"
                       and same_endpoint(gap["endpoint"]) == same_endpoint(endpoint)]
        for found in (by_element, by_endpoint):
            if len({gap["n"] for gap in found}) == 1:
                return found[0]
        return None

    def matrix(self, gaps):
        rows, screens, covered = [], [], set()
        for board in self.boards:
            names = self.screens_of(board)
            for row in self.elements(board):
                status, endpoint, field = row.get("backend"), row.get("endpoint") or "-", row.get("field") or "-"
                here = names.get(row.get("screen"), {row.get("screen")})
                gap = self.find_gap(gaps, "%s %s" % (field, endpoint), endpoint, board.get("interface"), here,
                                    row.get("element")) if status not in ("yes",) else None
                rows.append({"board": board["id"], "interface": board.get("interface"), "screen": row.get("screen"),
                             "element": row.get("element"), "endpoint": endpoint, "field": field, "status": status,
                             "gap": gap["n"] if gap else None, "level": "element"})
                covered |= {(board.get("interface"), name) for name in here}
        for row in self.screen_rows or []:
            if (row["interface"], row["screen"]) in covered:
                continue        # the board says it better now
            gap = self.find_gap(gaps, row["note"], row["endpoint"])
            screens.append(dict({key: row[key] for key in ("interface", "screen", "element", "endpoint", "field", "status")},
                                gap=gap["n"] if gap else None, level="screen", note=row["note"]))
        counts = dict.fromkeys(uixlib.BACKEND_WORDS, 0)
        for row in rows + screens:
            if row["status"] in counts:
                counts[row["status"]] += 1
        return {"v": 1, "source": self.source, "mode": self.mode, "rows": rows, "screens": screens, "counts": counts}


# ---------------------------------------------------------------- compile, collect and the hand-over files

def _cell(text):
    return base.clean(str(text)).replace("\\", "\\\\").replace("|", "\\|") or "-"


def _needs(gap):
    fields = ", ".join("%s: %s" % (f["name"], f["type"]) for f in gap["fields"])
    return " · ".join(part for part in ("" if gap["endpoint"] == "-" else "`%s`" % gap["endpoint"], fields) if part) or "-"


def _places(gap, matrix):
    rows = ["%s: %s" % (row["board"], row["element"]) for row in matrix["rows"] if row["gap"] == gap["n"]]
    return rows or ["%(interface)s/%(screen)s" % place for place in gap["where"]]


def gaps_text(gaps, matrix, lang):
    say = WORDS[lang]
    lines = ["# " + say["gaps"], ""]
    live, closed = ([gap for gap in gaps if gap["status"] == word] for word in ("open", "closed"))
    if live:
        lines += ["| # | %s |" % " | ".join(say[k] for k in ("gap", "needs", "priority", "where", "issue")), "|---|---|---|---|---|---|"]
        lines += ["| %d | %s | %s | %s | %s | %s |" % (
            gap["n"], _cell(gap["what"]), _cell(_needs(gap)), say[gap["priority"]],
            _cell("; ".join(_places(gap, matrix))), gap.get("issue") or "-") for gap in live]
    else:
        lines.append(say["none"])
    if closed:
        lines += ["", "## " + say["closed"], "", "| # | %s | %s | %s |" % (say["gap"], say["evidence"], say["issue"]), "|---|---|---|---|"]
        lines += ["| %d | %s | %s | %s |" % (gap["n"], _cell(gap["what"]), _cell((gap.get("closed") or {}).get("evidence", "-")),
                                             gap.get("issue") or "-") for gap in closed]
    return "\n".join(lines) + "\n"


def collect(back, gaps=None):
    """Write gaps.json, matrix.json and GAPS.md from the boards as they are now."""
    data = gaps or dict(back.old or {"v": 1, "next": 1, "gaps": []})
    matrix, urls = back.matrix(data["gaps"]), {row["gap"]: row["url"] for row in back.log}
    for gap in data["gaps"]:
        gap["boards"] = list(dict.fromkeys(row["board"] for row in matrix["rows"] if row["gap"] == gap["n"]))
        gap["issue"] = urls.get(gap["n"])
    back.write("gaps.json", data)
    back.write("matrix.json", matrix)
    back.write("GAPS.md", gaps_text(data["gaps"], matrix, back.lang))
    return matrix


@base.locked
def compile_lines(project):
    """(matrix, []) after writing, or (None, findings) when a line is broken: then nothing is written."""
    back = Backend(project)
    bad = list(back.bad)
    if back.api is None and back.source != "none":
        bad.append(_finding("K01", "backend/" + API, 0, "The file is missing. A project with no backend has the answer D1 = none."))
    if back.gap_rows is None and back.old.get("gaps"):
        bad.append(_finding("K01", "backend/" + GAPS, 0, "The file is missing, but there are numbered gaps."))
    if bad:
        return None, bad
    back.write("api-map.json", {"v": 1, "source": back.source, "endpoints": [_plain(row) for row in back.api or []]})
    return collect(back, back.number()), []


@base.locked
def close_gap(project, number, evidence):
    back = Backend(project)
    gap = next((g for g in back.old.get("gaps") or [] if g["n"] == number), None)
    if gap is None or gap["status"] != "open":
        raise UserError("there is no open gap %d" % number)
    problems = [] if base.FILE_LINE_RE.match(evidence.strip()) else ["it must be <file>:<line>, where the code now serves this"]
    problems = problems or base.Evidence(project).problems(evidence)
    if problems:
        raise UserError("the evidence is not valid: %s" % "; ".join(problems))
    gap.update(status="closed", closed={"evidence": evidence.strip(), "date": uixlib.today()})
    collect(back)
    return gap


@base.locked
def contract(project):
    """CONTRACT.md for a project with no backend: every gap is a proposed endpoint."""
    back = Backend(project)
    if back.source != "none":
        raise UserError("this project has a backend, so GAPS.md is the hand-over; a contract is for a project without one", 3)
    say, places = WORDS[back.lang], {}
    gaps = [gap for gap in back.old.get("gaps") or [] if gap["status"] == "open"]
    for gap in gaps:
        for place in gap["where"] or [None]:
            places.setdefault("%(interface)s/%(screen)s" % place if place else say["other"], []).append(gap)
    lines = ["# " + say["contract"], "", say["proposed"]]
    for place, rows in places.items():
        lines += ["", "## " + place]
        for gap in rows:
            lines += ["", "### %d. %s" % (gap["n"], base.clean(gap["what"])), "", "- %s: `%s`" % (say["endpoint"], gap["endpoint"]),
                      "- %s: %s" % (say["why"], base.clean(gap["why"]))]
            if gap["fields"]:
                lines += ["", "| %s | %s |" % (say["field"], say["type"]), "|---|---|"]
                lines += ["| %s | %s |" % (_cell(f["name"]), _cell(f["type"])) for f in gap["fields"]]
    back.write("CONTRACT.md", "\n".join(lines) + "\n")
    return len(gaps)


# ---------------------------------------------------------------- cover

def cover(project, rel):
    """(number of lines, [(first, last)] that no reader report lists under READ)."""
    path, problem = base.project_file(project, rel)
    if problem or not os.path.isfile(path):
        raise UserError(problem or "%s is not a file" % rel)
    total, wanted, ranges = base.Evidence(project)._count_lines(path), os.path.normpath(rel.replace("\\", "/")), []
    for _, report in base.reports(project.design):
        for _, text in base._rows(report, "READ"):
            name, _, span = text.partition(" | ")
            if os.path.normpath(name.strip()) == wanted:
                ranges += [(int(a), int(b)) for a, b in re.findall(r"(\d+)\s*-\s*(\d+)", span.split(" of ")[0])]
    missing, at = [], 1
    for first, last in sorted(ranges):
        if first > at:
            missing.append((at, min(first - 1, total)))
        at = max(at, last + 1)
    if at <= total:
        missing.append((at, total))
    return total, [(a, b) for a, b in missing if a <= b]


# ---------------------------------------------------------------- check

def check(project, board=None):
    """[Finding]; with a board id only what concerns that board."""
    back = Backend(project)
    if board and board not in back.own:
        raise UserError("there is no board \"%s\" in boards.json" % board)
    gaps, evidence = back.number(), base.Evidence(project)
    fresh, source = back.matrix(gaps["gaps"]), back.source
    served = {same_endpoint(row["method"] + " " + row["path"]) for row in back.api or []}
    found = list(back.bad)
    if back.api is None and source != "none":
        found.append(_finding("K01", "backend/" + API, 0, "The file is missing. A project with no backend has the answer D1 = none."))

    def row_problems(row, path, line, name):
        status, where = row["status"], "\"%s\" on %s" % (row["element"], name)
        if status not in uixlib.BACKEND_WORDS:
            yield "K02", "%s has the unknown status \"%s\"; use %s." % (where, status, ", ".join(uixlib.BACKEND_WORDS))
        elif source == "none" and status not in WITH_GAP:
            yield "K03", "%s is \"%s\", but this project has no backend; it is missing until it is built." % (where, status)
        elif status in SERVED and same_endpoint(row["endpoint"]) not in served:
            yield "K03", "%s is \"%s\", but its endpoint \"%s\" is not in the api map." % (where, status, row["endpoint"])
        elif status in WITH_GAP and row["gap"] is None:
            yield "K04", "%s is \"%s\" but names no gap; write gap:<key> with a key of %s." % (where, status, GAPS)

    states = {row["id"]: row.get("status") for row in back.boards}
    for row in fresh["rows"]:
        path = "boards/%s/board.json" % row["board"]
        found += [_finding(code, path, 0, text, row["board"]) for code, text in row_problems(row, path, 0, row["board"])]
        if fresh["mode"] == "existing-only" and row["status"] in WITH_GAP and states[row["board"]] in ("proposed", "approved"):
            found.append(_finding("K07", path, 0, "\"%s\" is not served today, and the answer D2 is to design only what exists. "
                                  "Remove it from the design or change the answer." % row["element"], row["board"]))
    lines = {(row["interface"], row["screen"], row["element"]): row for row in back.screen_rows or []}
    for row in fresh["screens"]:
        line = lines[(row["interface"], row["screen"], row["element"])]
        name = "%s/%s" % (row["interface"], row["screen"])
        found += [_finding(code, "backend/" + SCREENS, line["line"], text) for code, text in row_problems(row, SCREENS, line["line"], name)]
        if row["status"] in SERVED or line["evidence"] != "-":
            found += [_finding("K06", "backend/" + SCREENS, line["line"], "Evidence: %s." % text)
                      for text in evidence.problems(line["evidence"] if line["evidence"] != "-" else "")]

    known = {(b.get("interface"), name) for b in back.boards for names in back.screens_of(b).values() for name in names}
    for interface in back.interfaces:
        known |= {(interface, name) for name in profile_screens(back.design, interface)}
    used = {row["gap"] for row in fresh["rows"] + fresh["screens"]}
    numbers = {gap["key"]: gap["n"] for gap in gaps["gaps"]}
    for rel, rows in ((API, back.api), (GAPS, back.gap_rows)):
        for row in rows or []:
            found += [_finding("K06", "backend/" + rel, row["line"], "Evidence: %s." % text) for text in evidence.problems(row["evidence"])]
    for row in back.gap_rows or []:
        lost = ["%(interface)s/%(screen)s" % p for p in row["where"] if (p["interface"], p["screen"]) not in known]
        if lost:
            found.append(_finding("K05", "backend/" + GAPS, row["line"], "The gap \"%s\" names %s, which is no screen of a profile or a board."
                                  % (row["key"], ", ".join(lost))))
        elif not row["where"] and numbers[row["key"]] not in used:
            found.append(_finding("K05", "backend/" + GAPS, row["line"], "The gap \"%s\" has no board and no screen." % row["key"]))

    for item in back.boards:
        found += _axis(back, item, source)
    found += _outdated(back, fresh, gaps, states)
    return [f for f in found if not board or f.board == board]


def _axis(back, board, source):
    """The "Ideal / API today" switch is there exactly when something on the board is not served today."""
    if source == "none":
        return []
    own, path = back.own[board["id"]], "boards/%s/board.json" % board["id"]
    needs = [row.get("element") for row in back.elements(board) if row.get("backend") in NOT_TODAY]
    axis = next((a for a in own.get("axes") or [] if a["id"] == "api"), None)
    if axis is None and needs:
        return [_finding("K08", path, 0, "The backend does not fully serve \"%s\", so the board needs the axis \"api\" with the "
                         "values \"ideal\" and \"today\"." % "\", \"".join(map(str, needs)), board["id"])]
    if axis is None:
        return []
    if not needs:
        return [_finding("K08", path, 0, "The board has the axis \"api\", but the backend serves everything on it. Remove the axis.",
                         board["id"])]
    found = []
    if [value.get("id") for value in axis.get("values") or []] != ["ideal", "today"]:
        found.append(_finding("K08", path, 0, "The axis \"api\" must have the values \"ideal\" and \"today\", in this order.", board["id"]))
    text = _page_text(back, own)
    for name in needs:
        forms = "|".join({re.escape(str(name)), re.escape(html.escape(str(name)))})
        if not re.search(r"data-el\\?[\"']?\s*[=:]\s*\\?[\"'](?:%s)\\?[\"']" % forms, text):
            found.append(_finding("K08", path, 0, "\"%s\" has no data-el mark in the pages of this board." % name, board["id"], "warning"))
    return found


def _page_text(back, own):
    parts = []
    for page in {str(s.get("page")) for s in own.get("screens") or [] if s.get("page")}:
        folder = os.path.join(back.design, "pages", *page.split("/"))
        if ".." in page.split("/"):
            continue
        for top, _, names in os.walk(folder):
            parts += [base.read_text(os.path.join(top, name)) for name in sorted(names) if name.endswith((".html", ".js", ".json"))]
    return "\n".join(parts)


def _outdated(back, fresh, gaps, states):
    """The compiled files against their sources. An approved board that moved on is an error, any other a warning."""
    saved = back._json("backend/matrix.json")
    if not saved:
        return [_finding("K09", "backend/matrix.json", 0, "There is no matrix yet. Run backend.py compile.")]
    found = []
    for name, state in states.items():
        then, now = ([row for row in data.get("rows") or [] if row.get("board") == name] for data in (saved, fresh))
        if then != now:
            found.append(_finding("K09", "backend/matrix.json", 0, "The elements of %s changed after the matrix was collected. "
                                  "Run backend.py collect." % name, name, "error" if state == "approved" else "warning"))
    api = back._json("backend/api-map.json").get("endpoints")
    keys = ["key", "what", "endpoint", "fields", "priority", "where", "why", "evidence", "status"]
    pick = lambda data: [{key: gap.get(key) for key in keys} for gap in data.get("gaps") or []]
    if (api is not None and api != [_plain(row) for row in back.api or []]) or pick(back.old) != pick(gaps) \
            or saved.get("screens") != fresh["screens"]:
        found.append(_finding("K09", "backend/matrix.json", 0, "The lines files changed after the last compile. Run backend.py compile."))
    return found


# ---------------------------------------------------------------- the opportunity report

def opportunities(project):
    """([(line, message)], [notes]). The report is checked for its form, never judged."""
    path = os.path.join(project.design, "backend", "opportunities.md")
    known = set()
    for row in base.load_interfaces(project.design):
        for name in profile_screens(project.design, row["id"]):
            known |= {name, "%s/%s" % (row["id"], name)}
    found, notes, features, read, unread = [], [], 0, None, None
    for number, raw in enumerate(base.read_text(path).splitlines(), 1):
        line = base.BIDI_RE.sub("", raw).strip()
        if line.startswith("SECTIONS READ:"):
            read = re.match(r"^SECTIONS READ:\s*(\d+) of (\d+)$", line)
            if not read:
                found.append((number, "write it as SECTIONS READ: <n> of <m>"))
        elif line.startswith("NOT READ:"):
            unread = line[len("NOT READ:"):].strip()
        elif line.startswith("- "):
            features += 1
            cells = [cell.strip() for cell in line[2:].split(" | ")]
            if len(cells) != 6 or not all(cells):
                found.append((number, "a feature line has six fields divided by \" | \""))
                continue
            _, source, useful, screen, _, upgrade = cells
            if useful not in ("useful: yes", "useful: no") or not screen.startswith("screen:") or not upgrade.startswith("upgrade:"):
                found.append((number, "the fields are: feature, reference, useful:, screen:, why, upgrade:"))
                continue
            names, version = screen[len("screen:"):].strip(), upgrade[len("upgrade:"):].strip()
            if version != "no" and not re.match(r"^v?\d+(\.\d+)*\S*$", version):
                found.append((number, "\"upgrade:\" is a version or no"))
            if useful == "useful: yes":
                if source == "-":
                    found.append((number, "a useful feature names its place in the reference"))
                lost = [] if re.match(r"^new:\s*\S", names) else [n.strip() for n in names.split(",") if n.strip() not in known]
                if lost or not names:
                    found.append((number, "a useful feature names a screen of the profile, or new: <name>; not \"%s\"" % (", ".join(lost) or "-")))
    if not features:
        found.append((0, "there is no feature line"))
    if read is None and not any("SECTIONS READ" in text for _, text in found):
        found.append((0, "the line \"SECTIONS READ: <n> of <m>\" is missing"))
    if not unread:
        found.append((0, "the line \"NOT READ: <list or none>\" is missing"))
    if read and int(read.group(1)) < int(read.group(2)):
        notes.append("not read in full: %s of %s sections. Not read: %s" % (read.group(1), read.group(2), unread or "not said"))
    return found, notes


# ---------------------------------------------------------------- issues

def issues_hash(data):
    """The hash of hook.py: issues.json without "approved", as uixlib.write_json writes it."""
    rest = {key: value for key, value in data.items() if key != "approved"}
    return uixlib.sha256_bytes((json.dumps(rest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def read_issues(project):
    return Backend(project)._json("backend/issues.json") or {}


def _load_issues(back, need=True):
    data = back._json("backend/issues.json")
    if not data and need:
        raise UserError("there is no list yet; run backend.py issues draft")
    return data or {"v": 1, "list": 0, "repo": "", "labels": ["design"], "issues": []}


def _save_issues(back, data, old):
    """A list that changed in any way gets a new number, so a yes for the number the user saw stays exact."""
    bare = lambda row: {key: value for key, value in row.items() if key not in ("approved", "list")}
    if bare(data) != bare(old) or not old.get("list"):
        data["list"] = old.get("list", 0) + 1
        back.write("issues.json", data)
    return data


def _body(gap, places, lang):
    say = WORDS[lang]
    lines = [base.clean(gap["what"]), "", "- %s: `%s`" % (say["endpoint"], gap["endpoint"]),
             "- %s: %s" % (say["priority"], say[gap["priority"]]), "- %s: %s" % (say["why"], base.clean(gap["why"])),
             "- %s: %s" % (say["where"], "; ".join(places))]
    if gap["fields"]:
        lines += ["", "| %s | %s |" % (say["field"], say["type"]), "|---|---|"]
        lines += ["| %s | %s |" % (_cell(f["name"]), _cell(f["type"])) for f in gap["fields"]]
    return "\n".join(lines) + "\n"


@base.locked
def issues_draft(project):
    back = Backend(project)
    if not back._json("backend/gaps.json"):
        raise UserError("there is no gaps.json yet; run backend.py compile")
    old = _load_issues(back, need=False)
    data = json.loads(json.dumps(old))
    before, opened = {row["id"]: row for row in old["issues"]}, {row["gap"] for row in back.log}
    matrix, data["issues"] = back.matrix(back.old["gaps"]), []
    for gap in back.old["gaps"]:
        if gap["status"] != "open" or gap["n"] in opened:
            continue
        name, rel, text = "G%d" % gap["n"], "issue-bodies/%d.md" % gap["n"], _body(gap, _places(gap, matrix), back.lang)
        back.write(rel, text)
        steps = [re.match(r"^\d+(?:-\d+)?", board.split("/")[-1]) for board in gap["boards"]]
        data["issues"].append({"id": name, "gap": gap["n"], "title": base.clean(gap["what"]), "body_file": "backend/" + rel,
                               "body_sha256": uixlib.sha256_bytes(text.encode("utf-8")),
                               "labels": ["design: board %s" % step.group(0) for step in steps if step],
                               "similar": (before.get(name) or {}).get("similar", [])})
    return _save_issues(back, data, old)


@base.locked
def issues_repo(project, name, said):
    if not REPO_RE.match(name):
        raise UserError("the repository is written owner/name")
    if not said.strip():
        raise UserError("--said needs the user's own words")
    back = Backend(project)
    old = _load_issues(back)
    return _save_issues(back, dict(old, repo=name, repo_said=said), old)


def _issue(data, name):
    row = next((row for row in data["issues"] if row["id"] == name), None)
    if row is None:
        raise UserError("there is no draft \"%s\" in the list" % name)
    return row


def _url(text):
    if not URL_RE.match(text):
        raise UserError("--url must be a full https:// address")
    return text


@base.locked
def issues_similar(project, name, url):
    back = Backend(project)
    old = _load_issues(back)
    data = json.loads(json.dumps(old))
    row = _issue(data, name)
    row["similar"] = list(dict.fromkeys(row["similar"] + [_url(url)]))
    return _save_issues(back, data, old)


def _gone(back, data):
    """The drafts whose gap is not open any more, by the lines files as they are now. Opened issues do not count."""
    states, opened = {gap["n"]: gap["status"] for gap in back.number()["gaps"]}, {row["id"] for row in back.log}
    names = [row["id"] for row in data["issues"] if row["id"] not in opened and states.get(row["gap"]) != "open"]
    return "%s: not an open gap any more; run backend.py compile, then backend.py issues draft, and show the new list" \
        % ", ".join(names) if names else None


def _changed_bodies(back, data):
    found = []
    for row in data["issues"]:
        path = os.path.join(back.design, *row["body_file"].split("/"))
        if not os.path.isfile(path) or uixlib.sha256_file(path) != row.get("body_sha256"):
            found.append(row["id"])
    return found


@base.locked
def issues_approve(project, sentence):
    """Store the user's yes. It must hold the number of the list the user saw."""
    back = Backend(project)
    data = _load_issues(back)
    if not data["issues"]:
        raise UserError("the list has no issue")
    if not data.get("repo"):
        raise UserError("the list has no repository yet; ask the user, then run backend.py issues repo")
    changed = _changed_bodies(back, data)
    if changed:
        raise UserError("the text of %s changed after the draft; run backend.py issues draft and show the list again" % ", ".join(changed))
    if _gone(back, data):
        raise UserError(_gone(back, data))
    import owner
    found = owner.verdict(project, {"issues:%s" % data["list"]: issues_hash(data)})
    if found.state == owner.YES:
        data["approved"] = {"sha256": issues_hash(data), "said": found.proof(), "at": uixlib.now_iso(), "date": uixlib.today(), "list": data["list"]}
        back.write("issues.json", data)
        return data
    if found.state != owner.OFF:
        state, row = owner.spoke(project, sentence)
        if state != owner.YES:
            raise UserError("these are not the words of a reply of the user. Nothing was stored")
        sentence = row["text"]
    if not sentence:
        raise UserError("--words needs the user's own sentence: %s" % found.why)
    problem = consent.problem(sentence)
    if problem:
        raise UserError("this is not a yes: %s. Nothing was stored; ask the user again" % problem)
    if not re.search(r"(?<![\d.])%d(?!\d|\.\d)" % data["list"], sentence.translate(DIGITS)):
        raise UserError("the sentence does not hold the number of this list, %d. Show the list and ask the user to approve it "
                        "with its number" % data["list"])
    others = {int(n) for n in re.findall(r"\d+", sentence.translate(DIGITS))} - {data["list"], len(data["issues"])}
    if others:      # "approve list 3, not list 2"
        raise UserError("the sentence also holds the number %d. Ask for a sentence with only the number of this list, %d"
                        % (min(others), data["list"]))
    proof = {"words": sentence} if found.state == owner.OFF else {"said": owner.Verdict(owner.YES, "", row).proof()}
    data["approved"] = dict(proof, sha256=issues_hash(data), at=uixlib.now_iso(), date=uixlib.today(), list=data["list"])
    back.write("issues.json", data)
    return data


def approval_problem(back, data):
    """Why no issue may be opened now, or None."""
    approved = data.get("approved")
    if not isinstance(approved, dict) or not approved.get("sha256"):
        return "the user has not approved list %d" % data["list"]
    if approved["sha256"] != issues_hash(data):
        return "the list changed after the user approved list %s; show list %d and ask again" % (approved.get("list"), data["list"])
    changed = _changed_bodies(back, data)
    return "the text of %s changed after the approval" % ", ".join(changed) if changed else _gone(back, data)


def issues_commands(project):
    back = Backend(project)
    data = _load_issues(back)
    problem = approval_problem(back, data)
    if problem:
        raise UserError(problem, 3)
    opened, found = {row["id"] for row in back.log}, []
    folder = os.path.relpath(back.design, project.root).replace(os.sep, "/")
    for row in data["issues"]:
        if row["id"] not in opened:
            parts = ["gh", "issue", "create", "--repo", data["repo"], "--title", row["title"], "--body-file", folder + "/" + row["body_file"]]
            for label in data["labels"] + row["labels"]:
                parts += ["--label", label]
            found.append(" ".join(map(shlex.quote, parts)))
    return found


@base.locked
def issues_record(project, name, url):
    """Remember an opened issue. issues.json stays as it is, so the approval holds for the rest."""
    back = Backend(project)
    row = _issue(_load_issues(back), name)
    known = next((r for r in back.log if r["id"] == name), None)
    if known and known["url"] != _url(url):
        raise UserError("%s is already recorded as %s" % (name, known["url"]), 3)
    if not known:
        back.log.append({"id": name, "gap": row["gap"], "url": _url(url), "date": uixlib.today()})
        back.write("issues.log.json", {"v": 1, "issues": back.log})
        collect(back)


# ---------------------------------------------------------------- command line

def _show(findings, as_json=False):
    errors = sum(f.level == "error" for f in findings)
    if as_json:
        print(json.dumps({"v": 1, "errors": errors, "findings": [f._asdict() for f in findings]}, ensure_ascii=False))
    else:
        for finding in findings:
            print(uixlib.format_finding(finding))
        print("%d errors, %d warnings" % (errors, len(findings) - errors))
    return 1 if errors else 0


def _counts(matrix):
    print("matrix: " + ", ".join("%s %d" % item for item in matrix["counts"].items()))


def _cmd_compile(args, project):
    matrix, bad = compile_lines(project)
    if bad:
        _show(bad)
        print("nothing was written")
        return 1
    _counts(matrix)
    return 0


def _cmd_collect(args, project):
    with base.write_lock(project.design):
        _counts(collect(Backend(project)))
    return 0


def _cmd_cover(args, project):
    total, missing = cover(project, args.file)
    if missing:
        print("not read: " + ", ".join("%d-%d" % pair for pair in missing) + " of %d" % total)
        return 1
    print("ok: all %d lines were read" % total)
    return 0


def _cmd_check(args, project):
    return _show(check(project, args.board), args.json)


def _cmd_contract(args, project):
    print("wrote backend/CONTRACT.md (%d proposals)" % contract(project))
    return 0


def _cmd_opportunities(args, project):
    found, notes = opportunities(project)
    for text in notes:
        print(text)
    for number, text in found:
        print("opportunities.md:%d: %s" % (number, text))
    print("%d problems" % len(found))
    return 1 if found else 0


def _cmd_gap(args, project):
    gap = close_gap(project, args.n, args.evidence)
    print("gap %d is closed. Now set its elements to done, add a log entry to the boards and raise their version: %s"
          % (gap["n"], ", ".join(gap["boards"]) or "no board"))
    return 0


def _cmd_issues(args, project):
    if args.action == "commands":
        for line in issues_commands(project):
            print(line)
        return 0
    if args.action == "record":
        issues_record(project, args.id, args.url)
        print("recorded %s" % args.id)
        return 0
    if args.action == "status":
        back = Backend(project)
        data = _load_issues(back)
        problem = approval_problem(back, data)
        print("list %d, %d issues, repository: %s" % (data["list"], len(data["issues"]), data["repo"] or "not set"))
        for row in data["issues"]:
            url = next((r["url"] for r in back.log if r["id"] == row["id"]), None)
            print("%s %s%s%s" % (row["id"], row["title"], " | similar: " + ", ".join(row["similar"]) if row["similar"] else "",
                                 " | opened: " + url if url else ""))
        print("not approved: " + problem if problem else "approved")
        return 0
    data = {"draft": lambda: issues_draft(project), "repo": lambda: issues_repo(project, args.name, args.said),
            "similar": lambda: issues_similar(project, args.id, args.url),
            "approve": lambda: issues_approve(project, args.words)}[args.action]()
    print("list %d, %d issues, repository: %s%s" % (data["list"], len(data["issues"]), data["repo"] or "not set",
                                                    ", approved" if args.action == "approve" else ""))
    return 0


def _main(argv):
    parser = argparse.ArgumentParser(prog="backend.py", description="What the backend serves, what is missing, and the issue list.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(parent, name, func, text):
        sub = parent.add_parser(name, help=text, description=text)
        base.add_project_args(sub)
        sub.set_defaults(func=func)
        return sub

    add(commands, "compile", _cmd_compile, "compile the lines files, then collect")
    add(commands, "collect", _cmd_collect, "collect the elements of the boards into the matrix")
    add(commands, "cover", _cmd_cover, "check that the readers read every line of a file").add_argument("--file", required=True)
    sub = add(commands, "check", _cmd_check, "check the matrix, the gaps and the boards")
    sub.add_argument("--board")
    sub.add_argument("--json", action="store_true")
    add(commands, "contract", _cmd_contract, "write the proposed contract of a project with no backend")
    add(commands, "opportunities", _cmd_opportunities, "check the form of the opportunity report")
    gap = commands.add_parser("gap", help="close a gap").add_subparsers(dest="action", required=True, metavar="action")
    sub = add(gap, "close", _cmd_gap, "close a gap the backend now serves")
    sub.add_argument("--n", type=int, required=True)
    sub.add_argument("--evidence", required=True, help="<file>:<line>")
    issues = commands.add_parser("issues", help="the issue list and the user's yes").add_subparsers(
        dest="action", required=True, metavar="action")
    add(issues, "draft", _cmd_issues, "one draft for each open gap")
    for name, text, options in (("repo", "set the repository", ("name", "said")), ("similar", "note a similar issue", ("id", "url")),
                                ("approve", "store the user's yes", ("words",)), ("record", "remember an opened issue", ("id", "url"))):
        sub = add(issues, name, _cmd_issues, text)
        for option in options:
            sub.add_argument("--" + option, required=option != "words")
    add(issues, "commands", _cmd_issues, "print the gh commands of an approved list")
    add(issues, "status", _cmd_issues, "show the list and its approval")
    args = parser.parse_args(argv)
    return args.func(args, base.find_project(args.project, args.design))


def main(argv=None):
    return base.run_main(_main, argv)


if __name__ == "__main__":
    sys.exit(main())
