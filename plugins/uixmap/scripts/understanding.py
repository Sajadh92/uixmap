#!/usr/bin/env python3
"""UIX-Map understanding: evidence, reading reports, understanding files, approval status.

Agents read the project and write the reports; this script only checks what they wrote.
It never takes a meaning out of a project file, and it never writes approvals.json.

The helpers in the first part are also used by questions.py and boardconfig.py.
Python 3.9, standard library only.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import collections
import contextlib
import datetime
import fnmatch
import functools
import hashlib
import json
import os
import posixpath
import random
import re
import time

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TAGS_FILE = os.path.join(PLUGIN, "data", "tags.json")

ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
LANG_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8})*$")
QUESTION_ID = r"[A-Z][A-Za-z0-9-]{0,15}(?:@[a-z][a-z0-9-]*)?"
BIDI_RE = re.compile("[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")

INTERFACE_FACETS = ("pull", "habit", "people", "net")
SCREEN_FACETS = ("part", "job", "stakes", "shape", "volume")
SEED_FACETS = ("stakes", "volume", "shape")

REPORT_PARTS = ("map", "all", "pages", "forms", "backend", "identity", "messages", "docs", "import")
SECRET_PATTERNS = (".env*", "*.pem", "*.key", "id_rsa*", "*.p12", "*.pfx", "*.jks", "*.keystore",
                   "secrets.*", "credentials*", "*.sqlite", "*.db", "*.bak",
                   "*.dump", "*.sql.gz", "*.sql.zip", "dump*.sql", "*dump.sql")
# Folders that hold installed or generated files; only used to notice new files in "changed".
SKIP_DIRS = {".git", ".hg", ".svn", ".idea", ".vs", ".vscode", "node_modules", "bower_components",
             "vendor", "dist", "build", "out", "bin", "obj", "target", "coverage", "__pycache__",
             ".venv", "venv", ".next", ".nuxt", ".dart_tool", ".gradle", "Pods"}

SECTIONS = ("what", "who", "tasks", "device", "mistake", "data", "people", "screens", "boards",
            "ask", "unread")
BULLET_SECTIONS = SECTIONS[1:9]

Project = collections.namedtuple("Project", "root design")


# ---------------------------------------------------------------- shared helpers

class UserError(Exception):
    """A mistake the user or the agent can fix. Shown as one line, never as a traceback."""

    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def setup_io():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", newline="\n")
        except (AttributeError, ValueError):
            pass


def run_main(func, argv):
    """Run one command and turn known mistakes into a short message and an exit code."""
    setup_io()
    try:
        return func(argv)
    except UserError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return exc.code
    except _engine().BadJson as exc:         # also a link in the way of a file to write
        print("error: %s" % exc, file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: cannot use %s: %s" % (exc.filename or "a file", exc.strerror or exc), file=sys.stderr)
        return 2


def read_text(path):
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        raise UserError("file not found: %s" % path)
    except UnicodeDecodeError:
        raise UserError("%s is not UTF-8 text; save it as UTF-8" % path)


def read_json(path, kind=dict):
    try:
        data = json.loads(read_text(path))
    except ValueError as exc:
        raise UserError("%s is not valid JSON: %s" % (path, exc))
    if not isinstance(data, kind):
        raise UserError("%s must hold a JSON %s" % (path, "object" if kind is dict else "list"))
    return data


def write_text(path, text):
    """Write UTF-8 with LF in one step. The engine's writer refuses links that lead out of the project."""
    _engine().write_text(path, text)


def write_json(path, data):
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


LOCK_WAIT = 30.0        # seconds; every command here is done in far less
_LOCKS = {}             # lock path -> how deep this process already holds it


@contextlib.contextmanager
def write_lock(design):
    """One writer at a time for the answers and the understanding files: held from the read to the save.

    Agents run in parallel, and every write here is read, change, write. A command that calls another
    one inside the lock goes straight on. A lock left by a dead process is taken over (uixlib).
    """
    engine = _engine()
    project = engine.Project(os.path.dirname(os.path.abspath(design)), design)
    lock = engine.BuildLock(project)
    lock.path = os.path.join(project.design, "understanding", ".write.lock")
    if _LOCKS.get(lock.path):
        yield
        return
    end, wait = time.monotonic() + LOCK_WAIT, 0.01
    while True:
        try:
            lock.__enter__()
            break
        except (engine.LockHeld, PermissionError) as exc:
            # Windows answers "permission denied" while the old lock file is being deleted.
            if isinstance(exc, PermissionError) and os.name != "nt":
                raise
            if time.monotonic() >= end:
                raise UserError("another process is writing the answers; nothing was written. Run the command again. "
                                "If no other process is running, delete %s" % lock.path)
        time.sleep(wait * (0.5 + random.random()))
        wait = min(wait * 1.5, 0.2)
    _LOCKS[lock.path] = 1
    try:
        yield
    finally:
        del _LOCKS[lock.path]
        lock.__exit__(None, None, None)


def locked(func):
    """The function runs inside the write lock of its first argument, a project."""
    @functools.wraps(func)
    def inside(project, *args, **more):
        with write_lock(project.design):
            return func(project, *args, **more)
    return inside


def today():
    fixed = os.environ.get("UIXMAP_NOW", "")
    return fixed[:10] if fixed else datetime.date.today().isoformat()


def _read_marker(folder):
    marker = os.path.join(folder, ".uixmap.json")
    if not os.path.isfile(marker):
        return None
    root = read_json(marker).get("root")
    if not isinstance(root, str) or not root or os.path.isabs(root) or ".." in root.replace("\\", "/").split("/"):
        raise UserError("%s must name a folder inside the project in \"root\"" % marker)
    return os.path.abspath(os.path.join(folder, root))


def _parents(folder):
    folder = os.path.abspath(folder)
    while True:
        yield folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return
        folder = parent


def find_project(project=None, design=None):
    """The project from --design, or from the .uixmap.json marker in the folder or above it."""
    if design:
        design = os.path.abspath(design)
        if not os.path.isdir(design):
            raise UserError("the design folder does not exist: %s" % design)
        for folder in _parents(design):
            found = _read_marker(folder)
            if found and os.path.realpath(found) == os.path.realpath(design):
                return Project(folder, design)
        return Project(os.path.abspath(project) if project else os.path.dirname(design), design)
    start = project or os.getcwd()
    if not os.path.isdir(start):
        raise UserError("the project folder does not exist: %s" % start)
    for folder in _parents(start):
        found = _read_marker(folder)
        if found:
            return Project(folder, found)
    raise UserError("no .uixmap.json here or above %s; this is not a UIX-Map project yet "
                    "(start it with scaffold.py init)" % os.path.abspath(start))


def add_project_args(parser):
    parser.add_argument("--project", help="project folder (default: the current folder)")
    parser.add_argument("--design", help="design folder; used instead of the marker")


def clean(text):
    """Remove invisible direction marks and join runs of white space."""
    return re.sub(r"\s+", " ", BIDI_RE.sub("", text)).strip()


def load_interfaces(design):
    """The list in interfaces.json, or [] when the file does not exist yet."""
    path = os.path.join(design, "interfaces.json")
    if not os.path.isfile(path):
        return []
    rows = read_json(path).get("interfaces", [])
    if not isinstance(rows, list) or any(not isinstance(r, dict) or not isinstance(r.get("id"), str) for r in rows):
        raise UserError("%s: \"interfaces\" must be a list of objects with an \"id\"" % path)
    for row in rows:
        if not ID_RE.match(row["id"]) or row["id"] == "shared":
            raise UserError("%s: \"%s\" cannot be an interface id (small Latin letters, digits and -; "
                            "\"shared\" is reserved)" % (path, row["id"]))
    return rows


def need_interface(design, interface):
    if interface not in [row["id"] for row in load_interfaces(design)]:
        raise UserError("interface \"%s\" is not in interfaces.json" % interface)


def load_tags(design=None, path=None):
    """{facet: {"question": text, "tags": [tag objects]}} from the library plus the project's x- tags."""
    vocabulary = {}
    for facet in read_json(path or TAGS_FILE).get("facets", []):
        vocabulary[facet["key"]] = {"question": facet.get("question", ""), "tags": list(facet.get("tags", []))}
    own = os.path.join(design, "tags.json") if design else None
    if own and os.path.isfile(own):
        for tag in read_json(own).get("tags", []):
            if tag.get("facet") in vocabulary and str(tag.get("key", "")).startswith("x-"):
                vocabulary[tag["facet"]]["tags"].append(tag)
    return vocabulary


def bad_tags(vocabulary, facet, tags):
    """The tags that are not in this facet."""
    known = {tag["key"] for tag in vocabulary.get(facet, {}).get("tags", [])}
    return [str(tag) for tag in tags if not isinstance(tag, str) or tag not in known]


# ---------------------------------------------------------------- evidence

FILE_LINE_RE = re.compile(r"^(.+):(\d+)(?:-(\d+))?$")
FORM_RE = re.compile(r"^(user|answer|image|figma|web|config|claude):\s*(.*)$", re.S)
# "check" finds its own two messages by these words.
LEFT_OPEN = "the user left our proposal as it was"
NOT_BESIDE = "claude: stands only beside"


def is_secret(path):
    name = path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].lower()
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRET_PATTERNS)


def source_folders(project):
    """The folders outside the project that its owner allowed for reading: "sources" of .uixmap.json, such as ["../backend"]."""
    try:
        given = read_json(os.path.join(project.root, ".uixmap.json")).get("sources")
    except (OSError, UserError, AttributeError):
        return []
    return [posixpath.normpath(one.replace("\\", "/")) for one in given if isinstance(one, str) and one.strip()] if isinstance(given, list) else []


def project_file(project, rel):
    """(absolute path, None) of a path inside the project or inside one of its allowed folders, or (None, problem)."""
    rel = rel.replace("\\", "/").strip()
    if not rel or rel.startswith("/") or re.match(r"^[A-Za-z]:", rel):
        return None, "\"%s\" must be a path written from the project root" % rel
    if ".." in rel.split("/"):
        rel = posixpath.normpath(rel)
        if rel.startswith("..") and not any(rel == one or rel.startswith(one + "/") for one in source_folders(project)):
            return None, ("\"%s\" is outside the project. When the owner allows that folder for reading, add it once: "
                          "scaffold.py source <folder>" % rel)
    path = os.path.join(project.root, *rel.split("/"))
    if not os.path.exists(path):
        return None, "%s does not exist" % rel
    return path, None


def split_evidence(text):
    """Split on "; ", but keep a "; " that is inside a user's own words or a reason of Claude."""
    parts = []
    for piece in text.split("; "):
        known = FORM_RE.match(piece) or FILE_LINE_RE.match(piece.strip())
        if parts and parts[-1].startswith(("user:", "claude:")) and not known:
            parts[-1] += "; " + piece
        else:
            parts.append(piece.strip())
    return parts


def asked_at(interface, *facets):
    """The ids of the questions about these facets of this interface; no facet named: all of them."""
    return ["T-%s@%s" % (facet, interface) for facet in facets or INTERFACE_FACETS]


class Evidence:
    """Checks evidence strings against one project. Line counts and answers are read once."""

    def __init__(self, project):
        self.project = project
        self._lines = {}
        self._answered = None

    def _count_lines(self, path):
        if path not in self._lines:
            count, last = 0, b""
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    count += chunk.count(b"\n")
                    last = chunk[-1:]
            self._lines[path] = count + (1 if last and last != b"\n" else 0)
        return self._lines[path]

    def _answers(self):
        """{question id: True when the user left our proposal as it was, or "auto" on an old page}. The newest board of a set decides."""
        if self._answered is None:
            newest = {}
            folder = os.path.join(self.project.design, "understanding", "answers")
            for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
                if name.endswith(".json"):
                    data = read_json(os.path.join(folder, name))
                    rev = data.get("rev") if isinstance(data.get("rev"), int) else 0
                    for key, entry in (data.get("answers") or {}).items():
                        if isinstance(entry, dict) and entry.get("status") not in ("unanswered", "not_asked", None):
                            place = (key, str(data.get("set")))
                            if rev >= newest.get(place, (0, None))[0]:
                                left = entry.get("options") == ["auto"] or key.startswith("T-") and entry.get("status") == "accepted"
                                newest[place] = (rev, left)
            self._answered = {}
            for (key, _), (_, left) in newest.items():
                self._answered[key] = left and self._answered.get(key, True)
        return self._answered

    def _one(self, item):
        form = FORM_RE.match(item)
        if form:
            kind, value = form.group(1), form.group(2).strip()
            if not value:
                return "\"%s:\" has nothing after it" % kind
            if kind == "answer" and value not in self._answers():
                return "answer %s is not in a saved answers file, or it was not answered" % value
            if kind == "web" and not value.startswith("https://"):
                return "a web page must start with https://"
            if kind == "config" and "#" not in value:
                return "config evidence must be written as config:<path>#<key>"
            if kind == "image":
                return project_file(self.project, value)[1]
            return None
        match = FILE_LINE_RE.match(item)
        if not match:
            return "\"%s\" is not evidence; write <path>:<line>, user:, answer:, image:, figma:, web: or config:" % item
        rel, first, last = match.group(1), int(match.group(2)), int(match.group(3) or match.group(2))
        if is_secret(rel):
            return "%s is a secret file and cannot be evidence" % rel
        path, problem = project_file(self.project, rel)
        if problem:
            return problem
        if not os.path.isfile(path):
            return "%s is a folder, not a file" % rel
        total = self._count_lines(path)
        if first < 1 or last < first or last > total:
            return "%s has %d lines, so line %s does not exist" % (rel, total, item[len(rel) + 1:])
        return None

    def problems(self, text, asked=()):
        """What is wrong with this evidence. asked: the ids of the T- questions that ask this very thing. Only beside
        one of them, left open by the user, may Claude give its own reason; a choice about something else shows nothing."""
        if not isinstance(text, str) or not text.strip():
            return ["no evidence"]
        items = split_evidence(text.strip())
        found = [self._one(item) for item in items]
        forms = [FORM_RE.match(item) for item in items]
        left = [form.group(2).strip() for form in forms if form and form.group(1) == "answer"
                and self._answers().get(form.group(2).strip())]
        if left and all(form and form.group(1) == "answer" for form in forms):
            found.append("answer %s: %s, so it does not show what the user thinks. Add the evidence from the files: "
                         "\"answer:%s; <path>:<line>\". The project holds none: \"answer:%s; claude: <reason>\", which means "
                         "chosen by Claude, not confirmed" % (left[0], LEFT_OPEN, left[0], left[0]))
        if not set(left) & set(asked) and any(form and form.group(1) == "claude" for form in forms):
            found.append("%s %s, and only when the user left the proposal there as it was"
                         % (NOT_BESIDE, " or ".join("answer:" + qid for qid in asked) or "a question T-<facet>@<interface>, not here"))
        return [problem for problem in found if problem]


# ---------------------------------------------------------------- reading reports

def reading_dir(design):
    return os.path.join(design, "understanding", "reading")


def parse_report(path):
    """{"title", "head": {key: value}, "sections": {name: [(line number, text)]}}; no judgement here."""
    report = {"title": "", "head": {}, "sections": {}}
    section = None
    for number, raw in enumerate(read_text(path).splitlines(), 1):
        line = BIDI_RE.sub("", raw).strip()
        if not line:
            continue
        if not report["title"]:
            report["title"] = line
        elif line.startswith("## "):
            section = report["sections"].setdefault(line[3:].strip().upper(), [])
        elif section is not None:
            section.append((number, line))
        elif ":" in line:
            key, value = line.split(":", 1)
            report["head"][key.strip()] = value.strip()
    return report


def _rows(report, name):
    """The "- " lines of one section without the dash. "- none" means an empty section."""
    rows = [(number, line[2:].strip()) for number, line in report["sections"].get(name, []) if line.startswith("- ")]
    return [(number, text) for number, text in rows if text.lower() != "none"]


def read_paths(report):
    return [text.split(" | ")[0].strip().replace("\\", "/") for _, text in _rows(report, "READ")]


def reports(design):
    """[(file name, parsed report)] of every reader report, without the coverage file."""
    folder = reading_dir(design)
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    return [(name, parse_report(os.path.join(folder, name))) for name in names
            if name.endswith(".md") and name != "coverage.md"]


def check_report(report, evidence):
    """[(line number, message)] for one reading report."""
    found = []
    if report["title"] != "# uixmap-reading v1":
        found.append((1, "the first line must be \"# uixmap-reading v1\""))
    for key in ("part", "reader", "interface", "root"):
        if not report["head"].get(key):
            found.append((1, "the line \"%s:\" is missing" % key))
    part = report["head"].get("part")
    if part and part not in REPORT_PARTS:
        found.append((1, "unknown part \"%s\"; use one of %s" % (part, ", ".join(REPORT_PARTS))))
    for name in ("READ", "SKIPPED", "FACTS", "UNKNOWN") + (("PLAN",) if part == "map" else ()):
        if name not in report["sections"]:
            found.append((1, "the section \"## %s\" is missing" % name))
        for number, line in report["sections"].get(name, []):
            if not line.startswith("- "):
                found.append((number, "every line under %s must start with \"- \"" % name))
    for number, text in _rows(report, "READ"):
        path = text.split(" | ")[0].strip()
        if is_secret(path):
            found.append((number, "%s is a secret file; it must not be read. List it under SKIPPED" % path))
        else:
            problem = project_file(evidence.project, path)[1]
            if problem:
                found.append((number, problem))
    for number, text in _rows(report, "SKIPPED"):
        if len([p for p in text.split(" | ") if p.strip()]) < 2:
            found.append((number, "a skipped file needs a reason: - <path> | <reason>"))
    for number, text in _rows(report, "UNKNOWN"):
        if not re.search(r"\|\s*looked:\s*\S", text):
            found.append((number, "an unknown needs \"| looked: <where you looked>\""))
    for number, text in _rows(report, "FACTS"):
        head = text.split(" | ", 2)
        tail = head[2].rsplit(" | ", 1) if len(head) == 3 else []
        if len(tail) != 2 or not all(p.strip() for p in head[:2] + tail):
            found.append((number, "a fact is: - <kind> | <key> | <statement> | <evidence>"))
            continue
        if not ID_RE.match(head[0].strip()):
            found.append((number, "\"%s\" is not a fact kind (small Latin letters, digits and -)" % head[0]))
        found.extend((number, problem) for problem in evidence.problems(tail[1]))
    for number, text in _rows(report, "PLAN"):
        if len(text.split(" | ")) != 4:
            found.append((number, "a plan line is: - <part> | <folders> | <files> | <readers>"))
    return found


def check_coverage(report):
    found = []
    if report["title"] != "# uixmap-coverage v1":
        found.append((1, "the first line must be \"# uixmap-coverage v1\""))
    if not re.match(r"^\d+ of \d+$", report["head"].get("COVERED", "")):
        found.append((1, "the line \"COVERED: <n> of <m>\" is missing"))
    for name in ("GAPS", "WRONG", "VERDICT"):
        if name not in report["sections"]:
            found.append((1, "the section \"## %s\" is missing" % name))
    if "VERDICT" in report["sections"] and coverage_verdict(report) is None:
        found.append((1, "the verdict must be \"complete\" or \"gaps\""))
    return found


def coverage_verdict(report):
    lines = [line for _, line in report["sections"].get("VERDICT", [])]
    return lines[0] if len(lines) == 1 and lines[0] in ("complete", "gaps") else None


def check_reading(project):
    """(number of reports, [message], coverage verdict or None)"""
    evidence = Evidence(project)
    rows = reports(project.design)
    messages = ["%s:%d: %s" % (name, number, text)
                for name, report in rows for number, text in check_report(report, evidence)]
    verdict = None
    path = os.path.join(reading_dir(project.design), "coverage.md")
    if os.path.isfile(path):
        coverage = parse_report(path)
        messages += ["coverage.md:%d: %s" % row for row in check_coverage(coverage)]
        verdict = coverage_verdict(coverage)
    if not rows:
        messages.append("there is no reading report in %s" % reading_dir(project.design))
    return len(rows), messages, verdict


# ---------------------------------------------------------------- snapshot and changed

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _list_files(project, roots):
    """Every file name under the roots of the reports. Names only; nothing is opened."""
    found = set()
    design = os.path.realpath(project.design)
    for root in roots:
        start = project_file(project, root)[0] if root not in ("", ".", "./") else project.root
        if not start or not os.path.isdir(start):
            continue
        for folder, dirs, files in os.walk(start):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS
                       and os.path.realpath(os.path.join(folder, d)) != design]
            for name in files:
                found.add(os.path.relpath(os.path.join(folder, name), project.root).replace(os.sep, "/"))
    return found


def _reading_state(project):
    rows = [report for _, report in reports(project.design)]
    if not rows:
        raise UserError("there is no reading report yet; run the readers first")
    paths = sorted({path for report in rows for path in read_paths(report) if not is_secret(path)})
    return paths, sorted({report["head"].get("root", ".") for report in rows})


@locked
def snapshot(project):
    paths, roots = _reading_state(project)
    files = {}
    for rel in paths:
        path = project_file(project, rel)[0]
        if path and os.path.isfile(path):
            files[rel] = sha256_file(path)
    data = {"v": 1, "date": today(), "files": files, "roots": roots, "listed": sorted(_list_files(project, roots))}
    write_json(os.path.join(reading_dir(project.design), "snapshot.json"), data)
    return data


def changed(project):
    """{"changed": [...], "new": [...], "deleted": [...]} since the last snapshot."""
    path = os.path.join(reading_dir(project.design), "snapshot.json")
    if not os.path.isfile(path):
        raise UserError("there is no snapshot yet; run understanding.py snapshot after the reading")
    old = read_json(path)
    result = {"changed": [], "new": [], "deleted": []}
    for rel, digest in old.get("files", {}).items():
        full = project_file(project, rel)[0]
        if not full:
            result["deleted"].append(rel)
        elif sha256_file(full) != digest:
            result["changed"].append(rel)
    known = set(old.get("listed", [])) | set(old.get("files", {}))
    result["new"] = sorted(_list_files(project, old.get("roots", [])) - known)
    return result


# ---------------------------------------------------------------- approval status

def paths_of(design, interface):
    base = os.path.join(design, "understanding", interface)
    return base + ".md", base + ".profile.json"


def _engine():
    """uixlib of the engine: it owns the approval rule, so build.py and this script always agree."""
    try:
        import uixlib
    except ImportError:
        raise UserError("scripts/uixlib.py is missing; install the UIX-Map plugin again")
    return uixlib


def status(design):
    """{interface: "approved" | "unapproved" | "changed"}. Reads only."""
    engine = _engine()
    project = engine.Project(os.path.dirname(os.path.abspath(design)), design)
    path = os.path.join(design, "approvals.json")
    entries = read_json(path).get("approvals", []) if os.path.isfile(path) else []
    if not isinstance(entries, list):
        raise UserError("%s: \"approvals\" must be a list" % path)
    result = {}
    for row in load_interfaces(design):
        name = "understanding/" + row["id"]
        mine = [e for e in entries if isinstance(e, dict) and e.get("id") == name]
        now = engine.understanding_hash(project, row["id"])
        if engine.approval(project, entries, name, now):
            result[row["id"]] = "approved"
        elif now and mine and engine.approval(project, entries, name, mine[-1].get("sha256")):
            result[row["id"]] = "changed"  # a real approval, but of an earlier text
        else:
            result[row["id"]] = "unapproved"
    return result


# ---------------------------------------------------------------- understanding file and profile

MARKER_RE = re.compile(r"^<!--\s*s:([a-z]+)\s*-->$")
HEAD_RE = re.compile(r"^<!--\s*uixmap:understanding v1 interface=([a-z][a-z0-9-]*)\s*-->$")
BULLET_RE = re.compile(r"^\s*[-*]\s+")
UNKNOWN_RE = re.compile(r"\(unknown\)[\s.,;\u060c\u061b]*$")
CODE_TAIL_RE = re.compile(r"`([^`]+)`((?:\s*;\s*`[^`]+`)*)[\s.,\u060c]*$")


def parse_understanding(text):
    """(interface id or None, [(section, line number, [(line number, line)])])"""
    interface, sections, first = None, [], True
    for number, raw in enumerate(text.splitlines(), 1):
        line = BIDI_RE.sub("", raw).rstrip()
        if not line.strip():
            continue
        head = HEAD_RE.match(line.strip()) if first else None
        marker = MARKER_RE.match(line.strip())
        first = False
        if head:
            interface = head.group(1)
        elif marker:
            sections.append((marker.group(1), number, []))
        elif sections:
            sections[-1][2].append((number, line))
    return interface, sections


def _bullets(lines):
    """([(line number, bullet text)], [line numbers of text that is not in a bullet])"""
    bullets, loose = [], []
    for number, line in lines:
        if BULLET_RE.match(line):
            bullets.append([number, BULLET_RE.sub("", line).strip()])
        elif line.lstrip().startswith("#"):
            continue
        elif bullets and line[:1] in " \t":
            bullets[-1][1] += " " + line.strip()
        else:
            loose.append(number)
    return [tuple(b) for b in bullets], loose


def check_file(text, interface, evidence):
    """([(line, message)], [screen ids]) for one understanding file."""
    found, screens = [], []
    named, sections = parse_understanding(text)
    if named != interface:
        found.append((1, "the first line must be <!-- uixmap:understanding v1 interface=%s -->" % interface))
    order = [name for name, _, _ in sections]
    for name in SECTIONS:
        if order.count(name) != 1:
            found.append((1, "the section <!-- s:%s --> must be there exactly once" % name))
    if sorted(order) == sorted(SECTIONS) and order != list(SECTIONS):
        found.append((1, "the sections must be in this order: %s" % ", ".join(SECTIONS)))
    unknown, asked = 0, 0
    for name, start, lines in sections:
        if name not in SECTIONS:
            found.append((start, "unknown section s:%s" % name))
            continue
        if name == "what" and not [1 for _, line in lines if not line.lstrip().startswith("#")]:
            found.append((start, "the section s:what is empty"))
        bullets, loose = _bullets(lines)
        if name == "ask":
            for number, body in bullets:
                if re.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % QUESTION_ID, body):
                    asked += 1
                else:
                    found.append((number, "name the question id that will ask this, for example U7@%s" % interface))
        if name not in BULLET_SECTIONS:
            continue
        found.extend((number, "s:%s holds bullets only; start the line with \"- \"" % name) for number in loose)
        if not bullets:
            found.append((start, "the section s:%s is empty" % name))
        for number, body in bullets:
            if name == "screens":
                match = re.match(r"^[`*]*([a-z][a-z0-9-]*)(?![A-Za-z0-9-])", body)
                if match:
                    screens.append(match.group(1))
                elif not UNKNOWN_RE.search(body):
                    found.append((number, "a screen line starts with the screen id"))
            if UNKNOWN_RE.search(body):
                unknown += 1
                continue
            tail = CODE_TAIL_RE.search(body)
            if not tail:
                found.append((number, "the line must end with its evidence in backticks, or with (unknown)"))
                continue
            text_of = "; ".join([tail.group(1)] + re.findall(r"`([^`]+)`", tail.group(2)))
            found.extend((number, problem) for problem in evidence.problems(text_of, asked_at(interface)))
    if unknown > asked:
        found.append((1, "%d lines end with (unknown) but s:ask names %d questions; every unknown needs one"
                      % (unknown, asked)))
    return sorted(found), screens


def _facet_problems(where, facet, value, vocabulary, evidence, plain_list=False, asked=()):
    if value == "unknown":
        return []
    tags = value if plain_list else value.get("tags") if isinstance(value, dict) else None
    if not isinstance(tags, list):
        shape = "a list of tags" if plain_list else "{\"tags\": [...], \"evidence\": \"...\"}"
        return ["%s.%s must be \"unknown\" or %s" % (where, facet, shape)]
    found = ["%s.%s: \"%s\" is not a tag of this facet" % (where, facet, tag)
             for tag in bad_tags(vocabulary, facet, tags)]
    if not plain_list:
        found += ["%s.%s: %s" % (where, facet, text) for text in evidence.problems(value.get("evidence"), asked)]
    return found


def check_profile(profile, interface, vocabulary, evidence):
    """([message], [screen ids], [unknown interface facets])"""
    found, ids = [], []
    if profile.get("v") != 1:
        found.append("\"v\" must be 1")
    if profile.get("interface") != interface:
        found.append("\"interface\" must be \"%s\"" % interface)
    if "approved" in profile:
        found.append("the profile holds no \"approved\" key; an approval lives in approvals.json")
    for key in profile:
        if key not in ("v", "interface", "facets", "seed", "screens", "approved") and not key.startswith("x-"):
            found.append("unknown key \"%s\"" % key)
    facets = profile.get("facets")
    if not isinstance(facets, dict) or set(facets) != set(INTERFACE_FACETS):
        found.append("\"facets\" must hold exactly %s" % ", ".join(INTERFACE_FACETS))
    facets = facets if isinstance(facets, dict) else {}
    for facet in INTERFACE_FACETS:
        if facet in facets:
            found += _facet_problems("facets", facet, facets[facet], vocabulary, evidence, asked=asked_at(interface, facet))
    seed = profile.get("seed", {})
    if not isinstance(seed, dict):
        found.append("\"seed\" must be an object")
        seed = {}
    for facet, value in seed.items():
        if facet not in SEED_FACETS:
            found.append("seed.%s is not allowed; seed holds %s" % (facet, ", ".join(SEED_FACETS)))
        else:
            found += _facet_problems("seed", facet, value, vocabulary, evidence)
    screens = profile.get("screens")
    if not isinstance(screens, list):
        found.append("\"screens\" must be a list")
        screens = []
    for screen in screens:
        name = screen.get("id") if isinstance(screen, dict) else None
        if not isinstance(name, str) or not ID_RE.match(name):
            found.append("a screen has no valid \"id\"")
            continue
        if name in ids:
            found.append("the screen \"%s\" is there twice" % name)
        ids.append(name)
        for facet in SCREEN_FACETS:
            found += _facet_problems("screens." + name, facet, screen.get(facet), vocabulary, evidence, True)
        found += ["screens.%s: %s" % (name, text) for text in evidence.problems(screen.get("evidence"))]
    return found, ids, [f for f in INTERFACE_FACETS if facets.get(f) == "unknown"]


def check(project, interface, vocabulary):
    """([message], [unknown interface facets]) for one interface."""
    evidence = Evidence(project)
    md_path, profile_path = paths_of(project.design, interface)
    messages, md_ids, profile_ids, open_facets = [], None, None, []
    if os.path.isfile(md_path):
        rows, md_ids = check_file(read_text(md_path), interface, evidence)
        messages += ["%s.md:%d: %s" % (interface, number, text) for number, text in rows]
    else:
        messages.append("%s.md is missing" % interface)
    if os.path.isfile(profile_path):
        rows, profile_ids, open_facets = check_profile(read_json(profile_path), interface, vocabulary, evidence)
        messages += ["%s.profile.json: %s" % (interface, text) for text in rows]
    else:
        messages.append("%s.profile.json is missing" % interface)
    if md_ids is not None and profile_ids is not None:
        for name in sorted(set(md_ids) - set(profile_ids)):
            messages.append("the screen \"%s\" is in %s.md but not in the profile" % (name, interface))
        for name in sorted(set(profile_ids) - set(md_ids)):
            messages.append("the screen \"%s\" is in the profile but not in %s.md" % (name, interface))
        for name in sorted({n for n in md_ids if md_ids.count(n) > 1}):
            messages.append("the screen \"%s\" is twice in %s.md" % (name, interface))
    return messages, open_facets


def chosen_by_claude(design, interface):
    """The interface facets whose evidence says that Claude chose and nobody confirmed it."""
    path = paths_of(design, interface)[1]
    facets = read_json(path).get("facets") if os.path.isfile(path) else None
    rows = facets.items() if isinstance(facets, dict) else []
    return [facet for facet, value in rows if isinstance(value, dict) and isinstance(value.get("evidence"), str)
            and any(item.startswith("claude:") for item in split_evidence(value["evidence"]))]


@locked
def set_facet(project, interface, facet, tags, evidence_text, reopen=False, vocabulary=None):
    """Write one interface facet into the profile. Returns True when this voided an approval."""
    need_interface(project.design, interface)
    if facet not in INTERFACE_FACETS:
        raise UserError("the facet must be one of %s" % ", ".join(INTERFACE_FACETS))
    approved = status(project.design)[interface] == "approved"
    if approved and not reopen:
        raise UserError("the understanding of \"%s\" is approved, so its profile is closed. Use --reopen only when "
                        "the user wants to change it; the approval is then void" % interface, 1)
    wrong = bad_tags(vocabulary or load_tags(project.design), facet, tags)
    if wrong:
        raise UserError("not a tag of %s: %s" % (facet, ", ".join(wrong)))
    problems = Evidence(project).problems(evidence_text, asked_at(interface, facet))
    if problems:
        raise UserError("the evidence is not valid: %s" % "; ".join(problems))
    path = paths_of(project.design, interface)[1]
    profile = read_json(path)
    if not isinstance(profile.get("facets"), dict):
        raise UserError("%s has no \"facets\"" % path)
    profile["facets"][facet] = {"tags": list(tags), "evidence": evidence_text}
    write_json(path, profile)
    return approved and status(project.design)[interface] != "approved"


# ---------------------------------------------------------------- draft from answers

FACET_QUESTIONS = {"pull": "U3", "habit": "U4", "net": "U7", "people": "U11"}
SEED_QUESTIONS = {"stakes": "U8", "volume": "U9", "shape": "U10"}
SECTION_QUESTIONS = (("who", ("U3", "U4")), ("tasks", ("U5",)), ("device", ("U6", "U7")), ("mistake", ("U8",)),
                     ("data", ("U9", "U10")), ("people", ("U11", "U13")), ("screens", ("U12",)))


def find_questions(design, answers):
    """The questions file that an answers file belongs to."""
    folder = os.path.join(design, "understanding")
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if re.match(r"^questions.*\.json$", name):
            data = read_json(os.path.join(folder, name))
            if all(data.get(key) == answers.get(key) for key in ("project", "set", "rev")):
                return data
    raise UserError("no questions file in %s matches these answers (set %s, rev %s)"
                    % (folder, answers.get("set"), answers.get("rev")))


class _Quotes:
    """Finds the question, the answer and the readable words for one interface."""

    def __init__(self, questions, answers, interface):
        self.questions = {q.get("code"): q for q in questions.get("questions", [])}
        self.answers, self.interface = answers.get("answers", {}), interface

    def key(self, code):
        question = self.questions.get(code, {})
        return "%s@%s" % (code, self.interface) if question.get("per_interface") else code

    def entry(self, code):
        entry = self.answers.get(self.key(code)) or {}
        return entry if entry.get("status") not in (None, "unanswered", "not_asked") else None

    def options(self, code):
        entry = self.entry(code)
        if not entry or entry["status"] == "text":
            return None
        by_key = {o["key"]: o for o in self.questions.get(code, {}).get("options", [])}
        chosen = [by_key[key] for key in entry.get("options", []) if key in by_key and key != "auto"]
        return chosen or None

    def words(self, code):
        entry = self.entry(code)
        if entry and entry["status"] == "text":
            return clean(entry["text"]).replace("`", "'")
        chosen = self.options(code)
        return ", ".join(clean(o.get("label", o["key"])).replace("`", "'") for o in chosen) if chosen else None

    def tags(self, code, facet):
        chosen = self.options(code)
        if not chosen or any(facet not in (o.get("tags") or {}) for o in chosen):
            return "unknown"
        tags = []
        for option in chosen:
            tags += [t for t in option["tags"][facet] if t not in tags]
        return {"tags": tags, "evidence": "answer:" + self.key(code)}


def _skeleton(quotes, interface):
    lines = ["<!-- uixmap:understanding v1 interface=%s -->" % interface, "<!-- s:what -->",
             quotes.words("U1") or "(unknown)", ""]
    ask = [] if quotes.words("U1") else ["U1"]
    for section, codes in SECTION_QUESTIONS:
        lines.append("<!-- s:%s -->" % section)
        for code in codes:
            if code not in quotes.questions:
                continue
            title = clean(quotes.questions[code].get("title", code))
            words = quotes.words(code)
            if section == "screens":
                # The screen ids are the analyst's work; the owner's words stay beside them.
                lines.append("- %s: %s (unknown)" % (title, words or "-"))
                ask.append(code)
            elif words:
                lines.append("- %s: %s `answer:%s`" % (title, words, quotes.key(code)))
            else:
                lines.append("- %s (unknown)" % title)
                ask.append(code)
        lines.append("")
    lines += ["<!-- s:boards -->", "", "<!-- s:ask -->"]
    lines += ["- %s: %s" % (quotes.key(code), clean(quotes.questions.get(code, {}).get("title", code))) for code in ask]
    lines += ["", "<!-- s:unread -->", ""]
    return "\n".join(lines)


@locked
def draft(project, answers):
    """Write interfaces.json and a skeleton per interface. Returns (written, kept) file lists."""
    if answers.get("set") != "understanding":
        raise UserError("draft needs the answers of an understanding board, not of \"%s\"" % answers.get("set"))
    questions = find_questions(project.design, answers)
    known = load_interfaces(project.design)
    names = {row["id"]: row.get("name", row["id"]) for row in known}
    labels = {row["id"]: row.get("name", row["id"]) for row in questions.get("interfaces", [])}
    quotes = _Quotes(questions, answers, "")
    entry, chosen = quotes.entry("U2"), quotes.options("U2")
    if chosen:
        ids = [option["key"] for option in chosen]
        labels.update({option["key"]: labels.get(option["key"], option.get("label")) for option in chosen})
    elif entry and entry["status"] == "text" and known:
        ids = list(names)
    elif entry and entry["status"] == "text":
        raise UserError("U2 was answered in the user's own words. Write these interfaces into interfaces.json "
                        "(id, name). Then make the second board with questions.py new --set understanding --lang %s --only U2,V "
                        "and run draft with its answers, not with these: %s" % (questions.get("lang", "en"), clean(entry["text"])), 1)
    else:
        raise UserError("U2 (which interfaces exist) has no usable answer; ask it again", 1)
    for name in ids:
        if not ID_RE.match(name) or name == "shared":
            raise UserError("\"%s\" cannot be an interface id" % name)
    fresh = [name for name in ids if name not in names]
    written, kept = [], []
    if fresh:
        known = known + [{"id": name, "name": clean(labels.get(name) or name), "tech": "unknown", "devices": [],
                          "roles": [], "x-root": "", "x-evidence": "answer:U2"} for name in fresh]
        write_json(os.path.join(project.design, "interfaces.json"), {"v": 1, "interfaces": known})
        written.append("interfaces.json")
    for name in ids:
        mine = _Quotes(questions, answers, name)
        profile = {"v": 1, "interface": name,
                   "facets": {f: mine.tags(FACET_QUESTIONS[f], f) for f in INTERFACE_FACETS}}
        seed = {f: mine.tags(code, f) for f, code in SEED_QUESTIONS.items()}
        seed = {f: value for f, value in seed.items() if value != "unknown"}
        if seed:
            profile["seed"] = seed
        profile["screens"] = []
        md_path, profile_path = paths_of(project.design, name)
        # Work that is already there is never replaced; the owner may have approved it.
        if os.path.exists(md_path) or os.path.exists(profile_path):
            kept.append("understanding/%s" % name)
            continue
        write_text(md_path, _skeleton(mine, name))
        write_json(profile_path, profile)
        written += ["understanding/%s.md" % name, "understanding/%s.profile.json" % name]
    return written, kept


# ---------------------------------------------------------------- command line

def _print_problems(messages):
    for message in messages:
        print(message)
    print("%d problem%s" % (len(messages), "" if len(messages) == 1 else "s"))


def _cmd_check_reading(args, project):
    count, messages, verdict = check_reading(project)
    if messages:
        _print_problems(messages)
        return 1
    print("ok: %d reading reports, coverage: %s" % (count, verdict or "not checked yet"))
    return 0


def _cmd_snapshot(args, project):
    print("saved: %d files" % len(snapshot(project)["files"]))
    return 0


def _cmd_changed(args, project):
    result = changed(project)
    for kind in ("changed", "new", "deleted"):
        for path in result[kind]:
            print("%s %s" % (kind, path))
    if not any(result.values()):
        print("nothing changed")
    return 0


def _cmd_draft(args, project):
    written, kept = draft(project, read_json(args.answers))
    for name in written:
        print("wrote %s" % name)
    for name in kept:
        print("kept %s (it already exists)" % name)
    return 0


def _cmd_check(args, project):
    vocabulary = load_tags(project.design, args.tags)
    ids = [row["id"] for row in load_interfaces(project.design)]
    if args.interface:
        need_interface(project.design, args.interface)
        ids = [args.interface]
    if not ids:
        raise UserError("interfaces.json has no interface yet")
    messages, notes = [], []
    for name in ids:
        found, open_facets = check(project, name, vocabulary)
        # An approved file cannot be edited without voiding the approval, so an old one is told, not refused.
        approved = status(project.design).get(name) == "approved"
        old = [text for text in found if approved and (LEFT_OPEN in text or NOT_BESIDE in text)]
        messages += [text for text in found if text not in old]
        notes += ["note: " + text for text in old]
        notes += ["note: %s of %s is a choice of Claude, not confirmed; say so when you show the file" % (f, name)
                  for f in chosen_by_claude(project.design, name)]
        notes += ["note: %s is unknown for %s; ask T-%s@%s before the approval" % (f, name, f, name)
                  for f in open_facets]
    for note in notes:
        print(note)
    if messages:
        _print_problems(messages)
        return 1
    print("ok: %s" % ", ".join(ids))
    return 0


def _cmd_facet(args, project):
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    if tags == ["none"]:
        tags = []
    elif not tags:
        raise UserError("--tags needs tag keys, or none")
    void = set_facet(project, args.interface, args.facet, tags, args.evidence, args.reopen)
    print("%s.%s = %s" % (args.interface, args.facet, ", ".join(tags) or "none"))
    if void:
        print("the approval of %s is void now; show the file again and wait for a new approval" % args.interface)
    return 0


def _cmd_status(args, project):
    result = status(project.design)
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        for name, state in result.items():
            print("%s: %s" % (name, state))
        if not result:
            print("no interfaces yet")
    return 0


def _main(argv):
    parser = argparse.ArgumentParser(prog="understanding.py", description="Check what the readers and the analyst wrote.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, func, text):
        sub = commands.add_parser(name, help=text, description=text)
        add_project_args(sub)
        sub.set_defaults(func=func)
        return sub

    add("check-reading", _cmd_check_reading, "check every reading report")
    add("snapshot", _cmd_snapshot, "save the hash of every file that was read")
    add("changed", _cmd_changed, "list files that changed since the snapshot")
    sub = add("draft", _cmd_draft, "start the understanding files from pasted answers (project with no code)")
    sub.add_argument("--answers", required=True, help="parsed answers of the understanding board")
    sub = add("check", _cmd_check, "check the understanding file and the profile")
    sub.add_argument("--interface")
    sub.add_argument("--tags", help="another tags.json")
    sub = add("facet", _cmd_facet, "write one interface facet into the profile, before the approval")
    sub.add_argument("--interface", required=True)
    sub.add_argument("--facet", required=True)
    sub.add_argument("--tags", required=True, help="tag keys with commas, or none")
    sub.add_argument("--evidence", required=True)
    sub.add_argument("--reopen", action="store_true", help="change an approved profile; the approval is then void")
    sub = add("status", _cmd_status, "show which understanding files are approved")
    sub.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    return args.func(args, find_project(args.project, args.design))


def main(argv=None):
    return run_main(_main, argv)


if __name__ == "__main__":
    sys.exit(main())
