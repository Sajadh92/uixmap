#!/usr/bin/env python3
"""Select design rules for a product and keep its project rules, exceptions and rule-to-board trace.

This script only selects and records. It never writes a rule text, a reason or an approval by itself.
Output: one JSON object on stdout. Errors: one JSON object on stderr.
Exit codes: 0 ok, 1 `check` found errors, 2 bad input, 3 refused by the safety gate, 4 library not found.
Python 3.9 standard library only. No network.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import time
import unicodedata

INTERFACE_ANSWERS = ("pull", "habit", "people", "net")      # understanding/<ID>.profile.json
CONFIG_ANSWERS = ("input", "screen", "host", "lang")        # board.config.json
SCREEN_FACETS = ("part", "job", "stakes", "shape", "volume")
ABOUT_FACETS = ("part", "job")
SCOPES = ("project", "interface", "kind", "board")
KINDS = ("index", "system", "brand", "texts", "flows", "backend", "screens")
SOURCE_TYPES = ("file", "page", "user")
STATUSES = ("applied", "skipped", "na", "ask")
DECIDED = ("applied", "skipped", "na")      # "na": the rule speaks of something that is not on the board
SMALL = ("index", "brand", "texts", "flows", "backend")     # kinds that show no controls of the product
OF_PAGES = ("BD12",)     # says "every board with screens" in its own text
SEEN = (("button", r"<button|role=.button|\bc\('button"), ("form", r"<form\b"), ("field", r"<(?:input|textarea|select)\b"),
        ("picker", r"<select\b|type=.(?:date|time|file|checkbox|radio)|role=.(?:listbox|combobox)"), ("table", r"<table\b|role=.grid"),
        ("overlay", r"<dialog\b|role=.(?:alert)?dialog|\bpopover\b"), ("menu", r"role=.menu"), ("nav", r"<nav\b|role=.(?:navigation|tablist)"),
        ("message", r"role=.(?:alert|status)\b"), ("list", r"<[uo]l\b|role=.list\b"), ("media", r"<(?:video|audio|iframe|picture)\b"))
PLACES = ("token", "component", "board")
# UIX-Map keeps these on every board it builds: the bar, the settings, the page and its self-check, the ids, the build.
# Nobody can break them from a board, so nobody is asked about them. An entry in the lock still wins.
KEPT = tuple("BD%d" % n for n in (1, 2, 3, 4, 5, 10, 11, 13, 15, 33, 37, 38, 39, 40, 41, 44))
MADE = "index"      # the engine makes this kind from the other boards: nobody decides rules on it
SHOWN = ("proposed", "approved")     # the user has seen the board: safety rules must be decided
OUTCOMES = ("rule", "once", "against-advice")
TOOL_NOTES = "uixmap-notes.json"
RULE_KEYS = ("id", "name", "text", "why", "example", "try", "source", "scope", "where", "about", "when",
             "tag_why", "suits", "overrides", "waiver", "status", "approved", "first_board", "created", "retired")
DECISION_KEYS = ("rule", "board", "status", "reason", "as", "component", "waiver", "pulled")
MAX_WHEN_FACETS = 3
MAX_SUITS = 9
PROFILE_EXTRA = ("v", "seed")       # keys of a profile that are not facets
LOCK_STALE = 120                    # seconds; an older lock was left by a dead process
LOCK_WAIT = 15                      # seconds to wait for another writer
READ_IF = {"hig": "apple", "m3": "android"}
WINDOWS_NAMES = ("CON", "PRN", "AUX", "NUL")

RULE_ID = re.compile(r"^P-([A-Z]{2,6})-([1-9][0-9]*)$")
TOPIC = re.compile(r"^[A-Z]{2,6}$")
INTERFACE_ID = re.compile(r"^[a-z][a-z0-9-]*$")
BOARD_ID = re.compile(r"^[a-z][a-z0-9-]*/[a-z0-9][a-z0-9-]*$")
PROJECT_TAG = re.compile(r"^x-[a-z0-9][a-z0-9-]*$")
DATE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


class Fail(Exception):
    """An error the user can fix. Printed as JSON, never as a traceback."""

    def __init__(self, code, message, hint="", items=None, status=2):
        Exception.__init__(self, message)
        self.code, self.message, self.hint = code, message, hint
        self.items, self.status = list(items or []), status


# ---------------------------------------------------------------- small helpers

def filled(value):
    return isinstance(value, str) and value.strip() != ""


def is_x(rule):
    return bool(rule and rule.get("x"))


def fingerprint(text):
    clean = unicodedata.normalize("NFC", text.strip())
    return hashlib.sha256(clean.encode("utf-8")).hexdigest()[:12]


def squeeze(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def today():
    return datetime.date.today().isoformat()


def is_date(value):
    if not isinstance(value, str) or not DATE.match(value):
        return False
    try:
        datetime.date(*[int(n) for n in value.split("-")])
        return True
    except ValueError:
        return False


def is_approved(entry):
    approved = entry.get("approved")
    said = approved.get("said") if isinstance(approved, dict) else None
    known = isinstance(said, dict) and filled(said.get("sha256")) and filled(said.get("at"))
    return isinstance(approved, dict) and (known or filled(approved.get("words"))) and filled(approved.get("date"))


def need_date(value):
    if not is_date(value):
        raise Fail("E_ARGS", "\"%s\" is not a valid date." % value, "Write the date as YYYY-MM-DD.")


def not_a_yes(words, need_yes, broken=None):
    """Why the words approve nothing, or "". broken: ids of the rules that an exception would break; then the words
    must accept that exception. consent.py is loaded here only, so a copy of this file alone still reads."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    sys.dont_write_bytecode = True
    try:
        import consent
    except ImportError:
        raise Fail("E_INSTALL", "scripts/consent.py is missing, so no approval can be stored.", "Install the UIX-Map plugin again.")
    return consent.problem(words, need_yes=need_yes) if broken is None else consent.exception_problem(words, broken)


def now_iso():
    return os.environ.get("UIXMAP_NOW") or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def reply_on_record(args, what, item, need_yes, broken=None):
    """The mark of the owner's reply that allows this, or None where no hook keeps the replies.

    item: (id on the list, what the thing is now). A plain yes to that list is enough; without the list the reply must say it.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        import owner
        import uixlib
    except ImportError:
        return None
    folder = Project.of(args).folder
    project = uixlib.Project(os.path.dirname(folder), folder)
    found = owner.verdict(project, {item[0]: item[1]})
    if found.state == owner.OFF:
        return None
    if found.state != owner.YES:
        state, row = owner.spoke(project, args.words)
        text = (row or {}).get("text") or ""
        why = "these are not the words of a reply of the owner" if state != owner.YES else not_a_yes(text, need_yes, broken)
        if not why and item[0].startswith("rule:") and not re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(item[0][5:]), text, re.I):
            why = "the reply does not name %s" % item[0][5:]
        if not why and args.words is None and broken is None and not need_yes:
            why = found.why         # a wish against advice: the reply must be quoted, or stand behind a list
        if why:
            raise Fail("E_APPROVAL_REQUIRED", "%s is not approved: %s." % (what, why),
                       "Nothing was stored. Pin it with owner.py show --ids \"%s\", ask the owner, and run this again after the reply." % item[0])
        found = owner.Verdict(owner.YES, "", row)
    return {"said": found.proof(), "at": now_iso(), "date": today()}


def approval(args, what, need_yes, broken=None, item=None):
    """The user's own words and date. The script never fills them, and never takes a no or a question for a yes."""
    known = reply_on_record(args, what, item, need_yes, broken) if item else None
    if known:
        return known
    if not filled(args.words) or not filled(args.date):
        raise Fail("E_APPROVAL_REQUIRED", "%s needs the user's own words and a date." % what,
                   "Ask the user, then pass --words \"<exact words>\" and --date YYYY-MM-DD.")
    need_date(args.date)
    problem = not_a_yes(args.words, need_yes, broken)
    if problem:
        raise Fail("E_APPROVAL_REQUIRED", "These words do not approve it: %s." % problem, "Nothing was stored. Ask the user again.")
    return {"words": args.words, "date": args.date}


def decode_json(raw, name):
    try:
        return json.loads(raw.decode("utf-8-sig"))
    except UnicodeDecodeError:
        raise Fail("E_JSON", "%s is not UTF-8 text." % name, "Save the file as UTF-8.")
    except json.JSONDecodeError as err:
        raise Fail("E_JSON", "%s is not valid JSON: line %d, column %d: %s."
                   % (name, err.lineno, err.colno, err.msg), "Fix the file and run again.")
    except (ValueError, RecursionError) as err:
        raise Fail("E_JSON", "%s is not valid JSON: %s." % (name, err), "Fix the file and run again.")


def read_json(path, name=None):
    try:
        with open(path, "rb") as fh:
            raw = fh.read()
    except OSError as err:
        raise Fail("E_FILE", "Cannot read %s: %s." % (name or path, err.strerror or err), "Check the path.")
    return decode_json(raw, name or path)


def read_input(path):
    if path == "-":
        return decode_json(sys.stdin.buffer.read(), "standard input")
    return read_json(path)


def is_link(path):
    """True for a symbolic link and for a Windows junction."""
    try:
        info = os.lstat(path)
    except (OSError, ValueError):
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == 0xA0000003     # a mount point


def is_inside(path, folder):
    path, folder = os.path.normcase(path), os.path.normcase(folder)
    return path.startswith(folder.rstrip(os.sep) + os.sep)


def check_write(path, design):
    """Refuse a target that is a link, lies behind a link, or is not inside the design folder.

    The design folder and its parents up to the project (the first real folder upward with .uixmap.json)
    count too. Links above the project are fine: /tmp is one on macOS. The same rule as in uixlib.py.
    """
    path, design = os.path.abspath(path), os.path.abspath(design)

    def refuse(where, why):
        raise Fail("E_UNSAFE_PATH", "%s %s. Nothing was written there." % (where, why),
                   "Replace it with a real file or folder inside the design folder.", [where])

    if not is_inside(path, design):
        refuse(path, "is outside the design folder")
    here, found = path, None
    while here != design:
        if is_link(here):
            refuse(here, "is a link")
        here = os.path.dirname(here)
    if not is_inside(os.path.realpath(path), os.path.realpath(design)):
        refuse(path, "leads out of the design folder")
    while True:
        if is_link(here):
            found = here
        if os.path.isfile(os.path.join(here, ".uixmap.json")) and here != found:
            if found:
                refuse(found, "is a link")
            return
        parent = os.path.dirname(here)
        if parent == here:
            return
        here = parent


def write_json(path, value, design):
    """Write to a temporary file in the same folder, then replace. A crash never leaves half a file."""
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    check_write(path, design)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp = "%s.tmp-%d-%s" % (path, os.getpid(), os.urandom(4).hex())
    try:
        with open(temp, "xb") as fh:        # x: never through a file or a link that is already there
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.exists(path):
            shutil.copymode(path, temp)
        retry_on_windows(lambda: os.replace(temp, path))
    finally:
        if os.path.exists(temp):
            os.remove(temp)


def retry_on_windows(action):
    """On Windows a scanner or a reader can hold a file for a moment."""
    for wait in (0.02, 0.05, 0.1, 0.2, None):
        try:
            return action()
        except PermissionError:
            if os.name != "nt" or wait is None:
                raise
            time.sleep(wait)


class WriteLock:
    """One writer at a time in design/rules: agents run in parallel, and every write is read, change, write.

    The lock is the file rules/.rules.lock with "<pid> <time> <random>". It is held for one command.
    """

    def __init__(self, design):
        self.design, self.path = design, os.path.join(design, "rules", ".rules.lock")
        self.mine = None

    def _create(self):
        raw = ("%d %.3f %s\n" % (os.getpid(), time.time(), os.urandom(4).hex())).encode("ascii")
        try:
            handle = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            return False
        except PermissionError:
            if os.name == "nt" and os.path.exists(self.path):
                return False        # Windows says this while the old lock is being deleted
            raise
        try:
            os.write(handle, raw)
        finally:
            os.close(handle)
        self.mine = raw
        return True

    def _read(self):
        """(content, pid, age in seconds), or None when the lock is gone."""
        try:
            with open(self.path, "rb") as fh:
                raw = fh.read()
            stamp = os.path.getmtime(self.path)
        except (FileNotFoundError, PermissionError):
            return None
        pid = "unknown"
        try:
            words = raw.split()
            pid, stamp = int(words[0]), float(words[1])
        except (ValueError, IndexError):
            pass                    # just created and still empty: the file time decides
        return raw, pid, abs(time.time() - stamp)

    def _remove(self):
        try:
            retry_on_windows(lambda: os.unlink(self.path))
        except FileNotFoundError:
            pass

    def __enter__(self):
        check_write(self.path, self.design)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        end, wait = time.monotonic() + LOCK_WAIT, 0.02
        while not self._create():
            held = self._read()
            if held and held[2] >= LOCK_STALE:
                again = self._read()    # look twice, so a new lock is not removed
                if again and again[0] == held[0]:
                    self._remove()
                continue
            if time.monotonic() >= end:
                raise Fail("E_LOCKED", "Another process (pid %s) is writing the rule files. Nothing was written."
                           % (held[1] if held else "unknown"),
                           "Run the command again. If no other process is running, delete %s." % self.path)
            time.sleep(wait)
            wait = min(wait * 1.5, 0.25)
        return self

    def __exit__(self, *_exc):
        held = self._read()
        if held and held[0] == self.mine:
            self._remove()
        return False


def objects(value):
    return value if isinstance(value, dict) else {}


# ---------------------------------------------------------------- library

class Library:
    def __init__(self, folder):
        self.folder = self._find(folder)
        self.index = self._read("rules/index.json")
        self.tags = self._read("tags.json")
        self._files = {}
        try:
            self.version, self.hash = self.index["version"], self.index["hash"]
            self.rules = {r["id"]: r for r in self.index["rules"]}
            self.facets = [f["key"] for f in self.tags["facets"]]
            self.position = {key: n for n, key in enumerate(self.rules)}
            self.groups = {g["id"]: g for g in self.index["groups"]}
        except (KeyError, TypeError) as err:
            raise Fail("E_LIBRARY", "The rule library in %s has a wrong shape: %s." % (self.folder, err),
                       "Build the library again.", status=4)

    @staticmethod
    def _find(folder):
        here = os.path.dirname(os.path.abspath(__file__))
        if folder:
            places = [folder]
        else:
            places = [os.path.join(here, "..", "data"), os.path.join(here, "data")]
            if os.environ.get("CLAUDE_PLUGIN_ROOT"):
                places.append(os.path.join(os.environ["CLAUDE_PLUGIN_ROOT"], "data"))
        for place in places:
            if os.path.isfile(os.path.join(place, "rules", "index.json")):
                return os.path.normpath(place)
        raise Fail("E_LIBRARY", "The rule library was not found.",
                   "Pass --library with the folder that holds rules/index.json.",
                   [os.path.normpath(p) for p in places], status=4)

    def _read(self, name):
        try:
            return read_json(os.path.join(self.folder, *name.split("/")), name)
        except Fail as err:
            raise Fail("E_LIBRARY", "The rule library is broken. " + err.message, "Build the library again.",
                       [name], status=4)

    def file(self, name):
        if name not in self._files:
            self._files[name] = self._read(name)
        return self._files[name]

    def group_rules(self, group):
        name = "rules/" + self.groups[group]["file"]
        if name not in self._files:
            self._files[name] = {r["id"]: r for r in self._read(name)["rules"]}
        return self._files[name]

    def full_rule(self, rule_id):
        rule = self.group_rules(self.rules[rule_id]["g"]).get(rule_id)
        if rule is None:
            raise Fail("E_LIBRARY", "Rule %s is in the index but not in its group file." % rule_id,
                       "Build the library again.", [rule_id], status=4)
        return rule

    def text(self, rule_id):
        return self.full_rule(rule_id)["en"]

    def recipes(self):
        return self.file("recipes/index.json")["recipes"]

    def family(self, slug):
        return next(f for f in self.file("recipes/index.json")["families"] if f["slug"] == slug)

    def full_recipe(self, entry):
        for recipe in self.file("recipes/" + self.family(entry["f"])["file"])["recipes"]:
            if recipe["key"] == entry["key"]:
                return recipe
        raise Fail("E_LIBRARY", "Recipe %s is in the index but not in its family file." % entry["key"],
                   "Build the library again.", [entry["key"]], status=4)

    def official(self, rule_id):
        """The official links of a rule, joined with the page and the source they point to."""
        data, rows = self.file("sources.json"), []
        names = {s["key"]: s for s in data["sources"]}
        for link in self.full_rule(rule_id).get("official") or []:
            page = data["pages"].get(link["k"], {})
            prefix = link["k"].split(":", 1)[0]
            source = names.get(prefix, {})
            rows.append({"k": link["k"], "rel": link.get("rel"),
                         "note": link.get("note"), "note_ar": link.get("note_ar"),
                         "title": page.get("title"), "url": page.get("url"), "level": page.get("level"),
                         "source": {"key": prefix, "name": source.get("name"),
                                    "licence": source.get("licence"), "use": source.get("use")},
                         "read_if": READ_IF.get(prefix)})
        return rows


class Vocabulary:
    """Library tags plus the project's own `x-` tags."""

    def __init__(self, library, project=None):
        self.order = library.facets
        self.facets = {f["key"]: f for f in library.tags["facets"]}
        self.library_tags = {k: [t["key"] for t in f["tags"]] for k, f in self.facets.items()}
        self.options = {k: [{k: t.get(k) for k in ("key", "en", "ar", "means")} for t in f["tags"]]
                        for k, f in self.facets.items()}
        self.banned = library.tags.get("matching", {}).get("banned_as_tags", [])
        self.problems = []
        for tag in (project.project_tags() if project else []):
            problem = self._tag_problem(tag)
            if problem:
                self.problems.append(problem)
            else:
                self.options[tag["facet"]].append({k: tag.get(k) for k in ("key", "en", "ar", "means")})
        self.tags = {k: [o["key"] for o in rows] for k, rows in self.options.items()}

    def _tag_problem(self, tag):
        key, facet = tag.get("key"), tag.get("facet")
        if not isinstance(key, str):
            return "a project tag needs a facet and a key"
        if facet not in self.order:
            return "project tag \"%s\" names a facet that does not exist: %s" % (key, facet)
        if not PROJECT_TAG.match(key):
            return "project tag \"%s\" must start with x- and use small letters, digits and -" % key
        if key[2:] in self.banned:
            return "project tag \"%s\" is a product or industry word; name the condition instead" % key
        if key in [o["key"] for o in self.options[facet]]:
            return "project tag \"%s\" is listed twice in %s" % (key, facet)
        return None

    def require_valid(self):
        if self.problems:
            raise Fail("E_TAG", "tags.json: %s." % self.problems[0], "Fix design/tags.json.", self.problems)

    def check_facet(self, facet, where):
        if facet not in self.tags:
            raise Fail("E_TAG", "Unknown facet \"%s\" in %s." % (facet, where),
                       "Valid facets: %s." % ", ".join(self.order), [facet])

    def check_tags(self, facet, tags, where):
        bad = [t for t in tags if t not in self.tags[facet]]
        if bad:
            raise Fail("E_TAG", "Unknown tag in %s: %s." % (where, ", ".join("%s:%s" % (facet, t) for t in bad)),
                       "Valid tags of %s: %s." % (facet, ", ".join(self.tags[facet])),
                       ["%s:%s" % (facet, t) for t in bad])


# ---------------------------------------------------------------- project

class Project:
    """The generated project folder. Files are read once, when they are needed."""

    def __init__(self, folder):
        self.folder = folder
        self._cache = {}

    @classmethod
    def find(cls, folder, required=True):
        hint = "Run inside the project, or pass --design with the generated folder."
        if folder:
            if os.path.isdir(folder):
                return cls(os.path.abspath(folder))
            raise Fail("E_NO_PROJECT", "The folder %s does not exist." % folder, hint)
        here = os.getcwd()
        while True:
            marker = os.path.join(here, ".uixmap.json")
            if os.path.isfile(marker):
                break
            parent = os.path.dirname(here)
            if parent == here:
                if required:
                    raise Fail("E_NO_PROJECT", "No .uixmap.json in this folder or above it.", hint)
                return None
            here = parent
        try:
            root = objects(read_json(marker)).get("root")
            if not filled(root) or not os.path.isdir(os.path.join(here, root)):
                raise Fail("E_NO_PROJECT", "%s does not name an existing folder in \"root\"." % marker, hint)
        except Fail:
            if required:
                raise
            return None
        return cls(os.path.normpath(os.path.join(here, root)))

    @classmethod
    def of(cls, args):
        return cls.find(getattr(args, "design", None))

    def path(self, name):
        return os.path.join(self.folder, *name.split("/"))

    def read(self, name, default):
        """A project JSON object, or `default` when the file does not exist."""
        if name not in self._cache:
            if os.path.isfile(self.path(name)):
                data = read_json(self.path(name), name)
                if not isinstance(data, dict):
                    raise Fail("E_SCHEMA", "%s must hold one JSON object." % name, "Fix the file.", [name])
                self._cache[name] = data
            else:
                self._cache[name] = default
        return self._cache[name]

    def replace(self, name, data):
        self._cache[name] = data

    def save(self, *names):
        """Write one or more files. All paths are checked first, so a refusal changes no file."""
        for name in names:
            check_write(self.path(name), self.folder)
        for name in names:
            write_json(self.path(name), self._cache[name], self.folder)

    def rows(self, name, key):
        """The list `key` of a file, where every entry is an object."""
        rows = self.read(name, {"v": 1, key: []}).get(key)
        if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
            raise Fail("E_SCHEMA", "%s needs a list of objects in \"%s\"." % (name, key), "Fix the file.", [name])
        return rows

    def project_tags(self):
        return self.rows("tags.json", "tags")

    # boards and interfaces

    def boards(self):
        return {b["id"]: b for b in self.rows("boards.json", "boards") if isinstance(b.get("id"), str)}

    def board_file(self, board):
        if not BOARD_ID.match(board):
            return {}
        return self.read("boards/%s/board.json" % board, {})

    def board_exists(self, board):
        return isinstance(board, str) and (board in self.boards() or bool(self.board_file(board)))

    def need_board(self, board, code="E_UNKNOWN_ID"):
        if not self.board_exists(board):
            raise Fail(code, "Board \"%s\" does not exist." % board,
                       "Known boards: %s." % (", ".join(self.boards()) or "none"), [board])

    def board_interface(self, board):
        return self.boards().get(board, {}).get("interface") or board.split("/", 1)[0]

    def board_kind(self, board):
        return self.boards().get(board, {}).get("kind")

    def base_boards(self, board):
        """Every board this one needs, nearest first."""
        boards, found, queue = self.boards(), [], [board]
        while queue:
            for need in boards.get(queue.pop(0), {}).get("needs") or []:
                if need != board and need not in found:
                    found.append(need)
                    queue.append(need)
        return found

    def understood(self):
        """Interface ids that have an understanding profile."""
        folder = self.path("understanding")
        names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        return [n[:-len(".profile.json")] for n in names if n.endswith(".profile.json")]

    def interfaces(self):
        found = [i.get("id") for i in self.rows("interfaces.json", "interfaces")]
        found += [self.board_interface(b) for b in self.boards()] + self.understood()
        return sorted({i for i in found if isinstance(i, str) and INTERFACE_ID.match(i)})

    def need_interface(self, interface, code="E_UNKNOWN_ID"):
        if interface not in self.interfaces():
            raise Fail(code, "Interface \"%s\" does not exist." % interface,
                       "Known interfaces: %s." % (", ".join(self.interfaces()) or "none"), [interface])

    # project rules

    def topic_files(self):
        folder = self.path("rules/project")
        names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
        return ["rules/project/" + n for n in names if n.endswith(".json") and not n.startswith(".")]

    def topic_rules(self):
        """(file name, rule) for every project rule in the topic files."""
        return [(name, rule) for name in self.topic_files() for rule in self.rows(name, "rules")]

    def inline_rules(self, board):
        """Full rules written inside board.json. An entry with "ref" only points to a topic file."""
        rules = self.board_file(board).get("rules") or []
        if not isinstance(rules, list) or not all(isinstance(r, dict) for r in rules):
            raise Fail("E_SCHEMA", "boards/%s/board.json needs a list of objects in \"rules\"." % board,
                       "Fix the file.")
        return [dict(r, scope="board", where=board) for r in rules if not r.get("ref")]

    def all_inline(self):
        return [rule for board in self.boards() for rule in self.inline_rules(board)]

    def rule_map(self):
        rules = self.all_inline() + [r for _, r in self.topic_rules()]
        return {r["id"]: r for r in rules if isinstance(r.get("id"), str)}

    def used_numbers(self, topic):
        ids = [r.get("id") for _, r in self.topic_rules()] + [r.get("id") for r in self.all_inline()]
        hits = [RULE_ID.match(i) for i in ids + self.retired() if isinstance(i, str)]
        return [int(h.group(2)) for h in hits if h and h.group(1) == topic]

    def retired(self):
        ids = self.read("rules/retired.json", {"v": 1, "ids": []}).get("ids")
        if not isinstance(ids, list):
            raise Fail("E_SCHEMA", "rules/retired.json needs a list in \"ids\".", "Fix the file.")
        return ids

    # records

    def waivers(self):
        return self.rows("rules/waivers.json", "waivers")

    def notes(self):
        return self.rows("rules/notes.json", "notes")

    def tool_notes(self):
        """What the owner says about UIX-Map itself. Never part of the design, so it stands outside rules/."""
        return self.rows(TOOL_NOTES, "notes")

    def lock(self):
        data = self.read("rules/lock.json", {"v": 1, "rules": {}})
        rules = data.get("rules")
        good = isinstance(rules, dict) and all(
            isinstance(e, dict) and isinstance(e.get("boards"), dict)
            and all(isinstance(b, dict) for b in e["boards"].values()) for e in rules.values())
        if not good:
            raise Fail("E_SCHEMA", "rules/lock.json does not have the shape {\"rules\":{ID:{\"boards\":{}}}}.",
                       "Fix the file.")
        return data

    def board_entries(self, board):
        """rule id -> lock entry of this board."""
        return {rule: entry["boards"][board] for rule, entry in self.lock()["rules"].items()
                if board in entry["boards"]}

    def covers(self, item, board, interface=None):
        """Does the scope of a waiver or a project rule cover this board (or this interface run)?"""
        scope, where = item.get("scope"), item.get("where")
        if scope == "project":
            return True
        if where is None:
            return False
        if scope == "interface":
            return where in (interface, self.board_interface(board) if board else None)
        if scope == "kind":
            return bool(board) and where == self.board_kind(board)
        return scope == "board" and bool(board) and where == board

    def valid_waiver(self, waiver_id, rule_id, board=None, interface=None):
        """Active, of the kind break, names the rule, covers the place, and has the user's words and date."""
        for waiver in self.waivers():
            if filled(waiver_id) and waiver.get("id") == waiver_id:
                return (waiver.get("kind") == "break" and waiver.get("status") == "active"
                        and rule_id in (waiver.get("rules") or []) and is_approved(waiver)
                        and self.covers(waiver, board, interface))
        return False

    def override_allowed(self, rule, library_id):
        """The waiver of a project rule must cover every place where the rule holds."""
        scope, where = rule.get("scope"), rule.get("where")
        return self.valid_waiver(rule.get("waiver"), library_id, board=where if scope == "board" else None,
                                 interface=where if scope == "interface" else None)


def next_id(prefix, rows):
    hits = [re.match("^%s-([0-9]+)$" % prefix, str(r.get("id"))) for r in rows]
    return "%s-%d" % (prefix, max([int(h.group(1)) for h in hits if h] or [0]) + 1)


class Context:
    """What one command works with: library, project, vocabulary."""

    def __init__(self, library, project):
        self.library, self.project = library, project
        self.vocabulary = Vocabulary(library, project)

    @classmethod
    def of(cls, args, project="required"):
        library = Library(getattr(args, "library", None))
        if project == "none":
            return cls(library, None)
        return cls(library, Project.find(getattr(args, "design", None), project == "required"))

    def need_rules(self, ids):
        own = self.project.rule_map()
        bad = [i for i in ids if i not in self.library.rules and i not in own]
        if bad:
            raise Fail("E_UNKNOWN_ID", "Unknown rule id: %s." % ", ".join(bad),
                       "Use an id from `match`, or a project rule id.", bad)


# ---------------------------------------------------------------- profile

class Profile:
    """A map facet -> list of tags or "unknown", for every facet."""

    def __init__(self, vocabulary):
        self.vocabulary = vocabulary
        self.values, self.missing, self.warnings = {}, {}, []
        self.one_screen = False

    def put(self, facet, value, where):
        """Store one answer. None means that the answer is missing."""
        self.vocabulary.check_facet(facet, where)
        value = tags_of(value)
        if value is None:
            self.missing[facet] = where
            return
        if value != "unknown":
            if not isinstance(value, list) or not all(isinstance(t, str) for t in value):
                raise Fail("E_PROFILE", "%s in %s must be a list of tags or \"unknown\"." % (facet, where),
                           "Example: [\"%s\"]." % self.vocabulary.tags[facet][0], [facet])
            self.vocabulary.check_tags(facet, value, where)
            value = list(dict.fromkeys(value))
        self.values[facet] = value

    def finish(self, part_required=False):
        if part_required and "part" not in self.values:
            raise Fail("E_PROFILE", "\"part\" is missing in %s." % self.missing.get("part", "the profile"),
                       "Write the parts that are on this board or screen, or pass --set part=...", ["part"])
        for facet in self.vocabulary.order:
            if facet not in self.values:
                self.values[facet] = "unknown"
                self.warnings.append({"code": "W_FACET_MISSING", "facet": facet,
                                      "message": "No answer for \"%s\" in %s. It is read as unknown."
                                                 % (facet, self.missing.get(facet, "the profile"))})
        self.values = {f: self.values[f] for f in self.vocabulary.order}
        return self


def tags_of(value):
    """An answer is a list, "unknown", or {"tags": ..., "evidence": ...}."""
    return value.get("tags") if isinstance(value, dict) else value


def union(vocabulary, facet, values):
    """Union of the known lists. Unknown only when nothing is known. None when nothing is there."""
    known = [v for v in values if isinstance(v, list)]
    if not known:
        return "unknown" if "unknown" in values else None
    return [t for t in vocabulary.tags[facet] if any(t in v for v in known)]


def config_facet(config, interface, facet):
    """A facet in board.config.json: the interface, then the project; the old place under "answers" comes last.

    The value is plain, or an object with a "value" key.
    """
    for block in (config, objects(config.get("answers"))):
        for owner in (objects(block.get("interfaces")).get(interface), block.get("project")):
            value = objects(owner).get(facet)
            value = value.get("value") if isinstance(value, dict) else value
            if value is not None:
                return value
    return None


def interface_answers(context, interface, profile):
    """Facets that belong to the interface. A shared board with no own answers takes the union of all."""
    project = context.project
    ids = [interface]
    if interface == "shared" and "shared" not in project.understood():
        ids = [i for i in project.interfaces() if i != "shared"] or [interface]
    config = objects(project.read("board.config.json", {}))
    for facet in INTERFACE_ANSWERS + CONFIG_ANSWERS:
        found = []
        for one in ids:
            if facet in INTERFACE_ANSWERS:
                where = "understanding/%s.profile.json" % one
                value = objects(project.read(where, {}).get("facets")).get(facet)
            else:
                where = "board.config.json"
                value = config_facet(config, one, facet)
            profile.put(facet, value, where)
            found.append(tags_of(value))
        profile.values.pop(facet, None)
        profile.put(facet, found[0] if len(ids) == 1 else union(context.vocabulary, facet, found), where)


def screen_answers(context, interface, screen, profile):
    name = "understanding/%s.profile.json" % interface
    screens = context.project.read(name, {}).get("screens") or []
    if not isinstance(screens, list) or not all(isinstance(s, dict) for s in screens):
        raise Fail("E_SCHEMA", "%s needs a list of objects in \"screens\"." % name, "Fix the file.")
    if screen:
        hits = [s for s in screens if s.get("id") == screen]
        if not hits:
            raise Fail("E_UNKNOWN_ID", "Screen \"%s\" is not in %s." % (screen, name),
                       "Known screens: %s." % (", ".join(str(s.get("id")) for s in screens) or "none"), [screen])
        for facet in SCREEN_FACETS:
            profile.put(facet, hits[0].get(facet), "%s, screen %s" % (name, screen))
        return
    general = context.library.index.get("general_parts", [])
    for facet in SCREEN_FACETS:
        for one in screens:
            profile.put(facet, one.get(facet), "%s, screen %s" % (name, one.get("id")))
        value = union(context.vocabulary, facet, [tags_of(s.get(facet)) for s in screens])
        if facet == "part" and isinstance(value, list):
            value += [p for p in general if p not in value]
        profile.values.pop(facet, None)
        profile.put(facet, value, name)


def flat_profile(args, profile):
    data = read_input(args.profile)
    if isinstance(data, dict) and isinstance(data.get("products"), dict):
        products = data["products"]
        names = "Products: %s." % ", ".join(products)
        if not args.product:
            raise Fail("E_ARGS", "This file holds many products. Pass --product.", names)
        if args.product not in products:
            raise Fail("E_UNKNOWN_ID", "Product \"%s\" is not in the file." % args.product, names, [args.product])
        data = objects(products[args.product]).get("profile")
    elif args.product:
        raise Fail("E_ARGS", "--product needs a file with \"products\".", "Remove --product.")
    if not isinstance(data, dict):
        raise Fail("E_PROFILE", "The profile must be an object of facets.",
                   "Example: {\"part\":[\"list\"],\"net\":\"unknown\"}.")
    for facet, value in data.items():
        if facet not in PROFILE_EXTRA:
            profile.put(facet, value, "the profile file")


def build_profile(context, interface=None, board=None, screen=None, sets=(), args=None):
    vocabulary = context.vocabulary
    vocabulary.require_valid()
    profile = Profile(vocabulary)
    if args is not None and args.profile:
        flat_profile(args, profile)
    else:
        interface_answers(context, interface, profile)
        if board:
            where = "boards/%s/board.json" % board
            own = context.project.board_file(board).get("profile") or {}
            if not isinstance(own, dict):
                raise Fail("E_PROFILE", "\"profile\" in %s must be an object." % where, "Fix the file.")
            for facet in list(SCREEN_FACETS) + [f for f in own if f not in SCREEN_FACETS + PROFILE_EXTRA]:
                if facet in SCREEN_FACETS or own[facet] is not None:
                    profile.put(facet, own.get(facet), where)
        else:
            screen_answers(context, interface, screen, profile)
            profile.one_screen = bool(screen)
    for text in sets or []:
        facet, sign, value = text.partition("=")
        if not sign:
            raise Fail("E_ARGS", "--set needs facet=tag,tag but got \"%s\"." % text, "Example: --set volume=many.")
        tags = [t.strip() for t in value.split(",") if t.strip()]
        profile.put(facet.strip(), "unknown" if tags == ["unknown"] else tags, "--set")
    return profile.finish(part_required=bool(board or screen))


# ---------------------------------------------------------------- matching

class Place:
    """What a board is, for the match: its kind, and the parts that its source really holds."""

    def __init__(self, library, kind, seen=()):
        self.kind, self.general = kind, set(library.index.get("general_parts") or [])
        self.seen = set(seen) | ({"button"} if kind == "screens" else set())    # a page is there to be pressed

    def lacks(self, item, has):
        """The parts that a rule speaks of when none of them is here, or []. A rule for tables needs a table.

        The design system holds the shared parts of every page, so there one common tag is enough.
        """
        named = (item.get("about") or {}).get("part") or []
        if self.kind == "system" or has == "unknown" or not named:
            return []
        own = [p for p in named if p not in self.general]
        safety = item.get("level") == "core" or item.get("guard")
        if item.get("id") in OF_PAGES and self.kind in SMALL:
            return ["screens"]
        if own:
            return [] if set(own) & (set(has) | (self.seen if safety else set())) else own
        return named if safety and self.kind in SMALL and not set(named) & set(has) else []


def seen_parts(project, board):
    """Parts that the source of a board draws: its screens and the shared parts it names. A hint, never a proof."""
    data = project.board_file(board)
    rows = [r for r in data.get("screens") or [] if isinstance(r, dict)]
    folders = ["boards/" + board] + ["pages/%s" % r["page"] for r in rows if filled(r.get("page"))]
    folders += ["components/%s" % c for c in data.get("components") or [] if filled(c)]
    text = []
    for folder in folders:
        for here, dirs, files in os.walk(project.path(folder)):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for name in files:
                if name.endswith((".html", ".js")):
                    try:
                        with open(os.path.join(here, name), encoding="utf-8", errors="replace") as fh:
                            text.append(fh.read(400000))
                    except OSError:
                        pass
    text = "\n".join(text)
    return [part for part, mark in SEEN if re.search(mark, text, re.I)]


def evaluate(item, values, order, place=None):
    """One item against one profile. Returns state, via, failed, unknown, score. place: the board, when there is one."""
    suits = item.get("suits") or {}
    score = sum(1 for f, tags in suits.items() for t in tags if values[f] != "unknown" and t in values[f])
    result = {"state": "IN", "via": [], "failed": [], "unknown": [], "score": score}
    if item.get("level") == "core" or item.get("guard"):
        result["via"] = (["core"] if item.get("level") == "core" else []) + (["guard"] if item.get("guard") else [])
        about = item.get("about") or {}
        if place:
            lacks, job = place.lacks(item, values["part"]), about.get("job") or []
            if lacks:
                result["failed"].append({"facet": "part", "needs": lacks, "has": values["part"]})
            if job and values["job"] != "unknown" and not set(job) & set(values["job"]) and place.kind != "system":
                result["failed"].append({"facet": "job", "needs": job, "has": values["job"]})
            if result["failed"]:
                result["state"] = "OUT"
        return result
    named = {}
    for side in ("about", "when"):
        for facet, tags in (item.get(side) or {}).items():
            if tags:
                named[facet] = named.get(facet, []) + list(tags)
    for facet in [f for f in order if f in named]:
        has = values[facet]
        if has == "unknown":
            result["unknown"].append(facet)
            continue
        shared = [t for t in named[facet] if t in has]
        lacks = place.lacks(item, has) if place and facet == "part" else []
        if lacks:
            result["failed"].append({"facet": facet, "needs": lacks, "has": has})
        elif shared:
            result["via"] += ["%s:%s" % (facet, t) for t in shared]
        else:
            result["failed"].append({"facet": facet, "needs": named[facet], "has": has})
    if result["failed"]:
        result["state"] = "OUT"
    elif result["unknown"]:
        result["state"] = "ASK"
    return result


def tier(item):
    if item.get("level") == "core":
        return 0
    if item.get("guard"):
        return 1
    return 3 if item.get("level") == "optional" else 2


def split(items, values, order, place=None):
    """(in, ask, out), each a sorted list of (item, result). `items` are in library order."""
    groups = {"IN": [], "ASK": [], "OUT": []}
    for item in items:
        result = evaluate(item, values, order, place)
        groups[result["state"]].append((item, result))
    for state in ("IN", "ASK"):
        groups[state].sort(key=lambda pair: (tier(pair[0]), -pair[1]["score"]))
    groups["OUT"].sort(key=lambda pair: (len(pair[1]["failed"]),
                                         any(f["facet"] == "part" for f in pair[1]["failed"]), -pair[1]["score"]))
    return groups["IN"], groups["ASK"], groups["OUT"]


def questions(vocabulary, pairs, key):
    """One question per unknown facet. `pairs` = (name of the item, its unknown facets)."""
    rows = []
    for facet in vocabulary.order:
        names = list(dict.fromkeys(name for name, unknown in pairs if facet in unknown))
        if names:
            rows.append({"facet": facet, "question": vocabulary.facets[facet].get("question"), key: names,
                         "options": vocabulary.options[facet]})
    return rows


def select_project_rules(context, values, board, interface):
    """Project rules whose scope covers the board and whose tags match. Unknown facets are kept and shown."""
    project, rows, seen, warnings = context.project, [], set(), []
    for rule in [r for _, r in project.topic_rules()] + (project.inline_rules(board) if board else []):
        rule_id = rule.get("id")
        if rule.get("status", "proposed") not in ("proposed", "approved") \
                or not project.covers(rule, board, interface):
            continue
        problems = [m for code, m in tag_errors(context.vocabulary, rule, part_required=False) if code == "E_TAG"]
        if problems:
            raise Fail("E_TAG", "Project rule %s: %s." % (rule_id, problems[0]),
                       "Run `check` to see every problem.", [rule_id])
        result = evaluate({k: rule.get(k) for k in ("about", "when", "suits")}, values, context.vocabulary.order)
        if result["state"] == "OUT":
            continue
        if rule_id in seen:
            warnings.append({"code": "E_DUP_ID", "rule": rule_id,
                             "message": "Project rule %s is defined twice. The first one is used." % rule_id})
            continue
        seen.add(rule_id)
        rows.append((rule, result))
    return rows, warnings


def match_rules(context, profile, board=None, interface=None, with_project=True, inherit=True):
    """The one place that decides what is in, asked, inherited, overridden and out."""
    library, project, values = context.library, context.project, profile.values
    place = Place(library, project.board_kind(board), seen_parts(project, board)) if board and project \
        else Place(library, "screens") if profile.one_screen else None
    found, ask, out = split(library.index["rules"], values, context.vocabulary.order, place)
    result = {"before": [i["id"] for i, _ in found + ask], "in": found, "ask": ask, "out": out,
              "inherited": [], "kept": [], "project": [], "overridden": [], "warnings": list(profile.warnings)}
    if place and place.kind == "screens" and values["part"] != "unknown":
        more = [p for p, _ in SEEN if p in place.seen and p not in values["part"] and p != "button"]
        if more:
            result["warnings"].append({"code": "W_PART_SEEN", "parts": more, "message": "The board draws %s, and \"part\" in "
                                       "its profile does not say so. Add what is really there, so that its rules are found." % ", ".join(more)})
    if interface is None:
        return result
    if with_project:
        result["project"], warnings = select_project_rules(context, values, board, interface)
        result["warnings"] += warnings
        present, moved = {i["id"] for i, _ in found}, {}
        for rule, state in result["project"]:
            for target in (rule.get("overrides") or []) if state["state"] == "IN" else []:
                if target not in present or target in moved:
                    continue
                if is_x(library.rules[target]) and \
                        not project.valid_waiver(rule.get("waiver"), target, board, interface):
                    result["warnings"].append({"code": "E_GUARD", "rule": target, "by": rule.get("id")})
                else:
                    moved[target] = rule.get("id")
        result["in"] = [pair for pair in result["in"] if pair[0]["id"] not in moved]
        result["overridden"] = [{"id": target, "by": by} for target, by in moved.items()]
    if board and place:
        result["kept"] = [i["id"] for i, _ in result["in"] if i["id"] in KEPT]
        result["in"] = [pair for pair in result["in"] if pair[0]["id"] not in KEPT]
    if board and inherit:
        lock, given = project.lock()["rules"], {}
        for base in project.base_boards(board):
            for rule_id, entry in lock.items():
                state = entry["boards"].get(base, {})
                if state.get("status") == "applied" and state.get("as") in ("token", "component"):
                    given.setdefault(rule_id, {"id": rule_id, "from": base, "as": state["as"]})
        result["inherited"] = [given[i["id"]] for i, _ in result["in"] if i["id"] in given]
        result["in"] = [pair for pair in result["in"] if pair[0]["id"] not in given]
    return result


def selection(args):
    """Context, profile and place for `match` and `conflicts`."""
    if args.profile:
        if args.interface or args.board or args.screen:
            raise Fail("E_ARGS", "--profile cannot be used with --interface, --board or --screen.",
                       "Use one way to name the profile.")
        context = Context.of(args, "optional")
        return context, build_profile(context, sets=args.set, args=args), None, None
    if not args.interface and not args.board:
        raise Fail("E_ARGS", "Name a profile: --profile FILE, or --interface ID with --board or --screen.",
                   "Example: match --interface merchant --board merchant/20-orders.")
    if args.product or (args.board and args.screen):
        raise Fail("E_ARGS", "--product goes with --profile, and --board does not go with --screen.",
                   "Remove one of them.")
    context = Context.of(args)
    project, interface = context.project, args.interface
    if args.board:
        project.need_board(args.board)
        owner = project.board_interface(args.board)
        if interface and owner not in (interface, "shared"):
            raise Fail("E_ARGS", "Board %s belongs to interface \"%s\", not \"%s\"."
                       % (args.board, owner, interface), "Fix --interface or --board.")
        interface = interface or owner
    project.need_interface(interface)
    return context, build_profile(context, interface, args.board, args.screen, args.set, args), args.board, interface


def failed_rows(rows, keys, limit):
    return [dict({k: item.get(k) for k in keys}, failed=result["failed"]) for item, result in rows[:limit]]


def cmd_match(args):
    if args.out_limit < 0:
        raise Fail("E_ARGS", "--out-limit must be 0 or more.", "Example: --out-limit 100.")
    context, profile, board, interface = selection(args)
    library, vocabulary = context.library, context.vocabulary
    result = {"library": {"version": library.version, "hash": library.hash}, "kind": args.kind,
              "profile": profile.values}
    if args.kind == "recipes":
        result.update(match_recipes(context, profile, args))
        return result
    found = match_rules(context, profile, board, interface, not args.no_project, not args.no_inherit)

    def with_text(item, row):
        if not args.no_text:
            row["en"] = library.text(item["id"])
        return row

    rows_in, rows_ask, rows_project = [], [], []
    for item, state in found["in"]:
        row = with_text(item, {"id": item["id"], "level": item["level"], "guard": bool(item.get("guard")),
                               "x": item.get("x")})
        rows_in.append(dict(row, via=state["via"], score=state["score"]))
    for item, state in found["ask"]:
        rows_ask.append(dict(with_text(item, {"id": item["id"], "level": item["level"]}), unknown=state["unknown"]))
    for rule, state in found["project"]:
        row = {k: rule.get(k) for k in ("id", "text", "status", "scope", "where")}
        row.update({"via": state["via"], "overrides": rule.get("overrides") or []})
        if state["unknown"]:
            row["unknown"] = state["unknown"]
        rows_project.append(row)
    pairs = [(r["id"], r["unknown"]) for r in rows_ask + rows_project if "unknown" in r]
    result["counts"] = {"always": sum(1 for r in library.index["rules"] if tier(r) < 2),
                        "in": len(rows_in), "ask": len(rows_ask), "before_inherit": len(found["before"]),
                        "inherited": len(found["inherited"]), "kept": len(found["kept"]), "out": len(found["out"]),
                        "project": len(rows_project), "overridden": len(found["overridden"])}
    result.update({"in": rows_in, "ask": rows_ask, "questions": questions(vocabulary, pairs, "rules"),
                   "inherited": found["inherited"], "kept": found["kept"], "project": rows_project, "overridden": found["overridden"],
                   "out": failed_rows(found["out"], ("id", "level"), args.out_limit),
                   "out_more": max(0, len(found["out"]) - args.out_limit), "warnings": found["warnings"]})
    return result


def match_recipes(context, profile, args):
    order, values, recipes = context.vocabulary.order, profile.values, context.library.recipes()
    out_rules = {r["id"] for r in context.library.index["rules"] if evaluate(r, values, order)["state"] == "OUT"}
    found, ask, out = split(recipes, values, order)

    def row(item, state, key):
        base = {"key": item["key"], "f": item["f"]}
        if not args.no_text:
            base["en"] = item["en"]
        base.update({key: state[key], "score": state["score"],
                     "rules_out": [r for r in item.get("rules") or [] if r in out_rules]})
        return base

    rows_in = [row(i, s, "via") for i, s in found]
    rows_ask = [row(i, s, "unknown") for i, s in ask]
    return {"counts": {"always": sum(1 for r in recipes if tier(r) < 2), "in": len(rows_in),
                       "ask": len(rows_ask), "out": len(out)},
            "in": rows_in, "ask": rows_ask,
            "questions": questions(context.vocabulary, [(r["key"], r["unknown"]) for r in rows_ask], "recipes"),
            "out": failed_rows(out, ("key", "f"), args.out_limit), "out_more": max(0, len(out) - args.out_limit),
            "warnings": profile.warnings}


def cmd_conflicts(args):
    context, profile, _, _ = selection(args)
    data = context.library.file("conflicts.json")
    rows, pairs = [], []
    for conflict in data["conflicts"]:
        entries = []
        for entry in conflict.get("when") or []:
            named = {}
            for tag in entry.get("tags") or []:
                facet, _, key = tag.partition(":")
                named.setdefault(facet, []).append(key)
            state = evaluate({"when": named}, profile.values, context.vocabulary.order)
            word = {"IN": "match", "ASK": "ask", "OUT": "no"}[state["state"]]
            if word == "ask":
                pairs.append((conflict["n"], state["unknown"]))
            if word != "no" or args.all:
                entries.append({"if": entry.get("if"), "choose": entry.get("choose"), "tags": entry.get("tags") or [],
                                "state": word, "unknown": state["unknown"] if word == "ask" else []})
        row = {"n": conflict["n"], "topic": conflict["topic"], "default": conflict["default"], "entries": entries}
        rows.append(row)
    return {"conflicts": rows, "questions": questions(context.vocabulary, pairs, "conflicts"),
            "reading": data.get("reading"), "warnings": profile.warnings}


# ---------------------------------------------------------------- show

def show_rule(library, rule_id):
    entry, rule = library.rules[rule_id], library.full_rule(rule_id)
    sources, official = library.file("sources.json"), library.official(rule_id)
    name = re.compile(r"(?<![A-Za-z0-9-])%s(?![0-9])" % re.escape(rule_id))
    return {"id": rule_id, "group": entry["g"], "group_en": library.groups[entry["g"]].get("en"),
            "group_ar": library.groups[entry["g"]].get("ar"), "en": rule["en"], "ar": rule["ar"],
            "why": rule.get("why"), "why_ar": rule.get("why_ar"), "level": rule.get("level"),
            "guard": bool(rule.get("guard")),
            "x": entry.get("x"), "example": rule.get("example"),
            "example_ar": rule.get("example_ar"), "from": rule.get("from"),
            "about": rule.get("about") or {}, "when": rule.get("when") or {}, "suits": rule.get("suits") or {},
            "tag_why": rule.get("tag_why") or {},
            "tag_why_ar": rule.get("tag_why_ar") or {}, "official": official,
            "source_label": "official" if official else "design-decision",
            "recipes": [r["key"] for r in library.recipes() if rule_id in (r.get("rules") or [])],
            "conflicts": [c["n"] for c in library.file("conflicts.json")["conflicts"]
                          if name.search(json.dumps(c, ensure_ascii=False))],
            "disagreements": [d for d in sources.get("disagreements") or [] if d.get("rule") == rule_id],
            "changed": [d for d in sources.get("changed_after_disagreement") or [] if d.get("rule") == rule_id]}


BRIEF_RULE = ("id", "level", "x", "en", "why", "example")
BRIEF_PROJECT = ("id", "status", "text", "why", "example", "try", "overrides", "scope", "where")
NOT_BRIEF = ("family", "family_en", "from", "merged_from", "about", "when", "suits", "tag_why", "guard")     # of a recipe


def in_english(value):
    """Without the Arabic half of each text."""
    if isinstance(value, dict):
        return {k: in_english(v) for k, v in value.items() if k != "ar" and not k.endswith("_ar")}
    return [in_english(v) for v in value] if isinstance(value, list) else value


def brief(result):
    """What a designer needs from each entry: the text, its reason, its example. The rest is in the full form."""
    def pick(rows, keys):
        return [{k: row[k] for k in keys if row.get(k)} for row in rows]
    return {"rules": pick(result["rules"], BRIEF_RULE), "project": pick(result["project"], BRIEF_PROJECT),
            "recipes": [{k: v for k, v in in_english(row).items() if v and k not in NOT_BRIEF} for row in result["recipes"]]}


def out_file(project, given):
    """The path of --out. Only a file beside the reviews of a board, so that no source is ever replaced."""
    path = os.path.abspath(given)
    parts = os.path.relpath(path, os.path.abspath(project.folder)).split(os.sep)
    if len(parts) != 3 or parts[0] != "reviews" or not parts[2].endswith(".json"):
        raise Fail("E_ARGS", "--out %s is not a file in the reviews folder of a board." % given,
                   "Example: --out <design>/reviews/merchant--20-orders/rules.json.", [given])
    return path


def cmd_show(args):
    wanted = list(args.ids)
    is_project = any(i.startswith("P-") for i in wanted)
    context = Context.of(args, "required" if is_project or args.board or args.out else "none")
    library = context.library
    path = out_file(context.project, args.out) if args.out else None
    if args.board:
        context.project.need_board(args.board)
        found = board_match(context, args.board)
        wanted += [rule.get("id") for rule, _ in found["project"]] + [item["id"] for item, _ in found["in"]]
        is_project = True
    if not args.ids and not args.board:
        raise Fail("E_ARGS", "Name the rules or recipes, or a board with --board.", "Example: show DT8 FM54.")
    wanted = list(dict.fromkeys(wanted))
    recipes = {r["key"]: r for r in library.recipes()}
    own = context.project.rule_map() if is_project else {}
    bad = [i for i in wanted if i not in library.rules and i not in recipes and i not in own]
    if bad:
        raise Fail("E_UNKNOWN_ID", "Unknown id: %s." % ", ".join(bad), "Use rule ids or recipe keys from `match`.", bad)
    result = {"rules": [], "recipes": [], "project": []}
    for one in wanted:
        if one in library.rules:
            result["rules"].append(show_rule(library, one))
        elif one in recipes:
            full, family = library.full_recipe(recipes[one]), library.family(recipes[one]["f"])
            row = dict({"key": one, "family": family["slug"], "family_en": family.get("en"),
                        "family_ar": family.get("ar")}, **{k: v for k, v in full.items() if k != "key"})
            result["recipes"].append(row)
        else:
            result["project"].append(own[one])
    if args.brief:
        result = brief(result)
    if path is None:
        return result
    write_json(path, result, context.project.folder)
    return dict({"out": path, "bytes": os.path.getsize(path)}, **{k: len(rows) for k, rows in result.items()})


# ---------------------------------------------------------------- decide

def check_decision(context, decision):
    """Every rule of `decide` for one decision. Returns the lock entry or raises Fail."""
    project, library = context.project, context.library
    unknown = [k for k in decision if k not in DECISION_KEYS]
    if unknown:
        raise Fail("E_SCHEMA", "Unknown key in a decision: %s." % ", ".join(unknown),
                   "Valid keys: %s." % ", ".join(DECISION_KEYS), unknown)
    for key in ("rule", "board", "status"):
        if not filled(decision.get(key)):
            raise Fail("E_ARGS", "A decision needs \"%s\"." % key,
                       "Example: --board merchant/20-orders --rule DT8 --status applied.")
    rule_id, board, status = decision["rule"], decision["board"], decision["status"]
    reason, waiver, pulled = decision.get("reason"), decision.get("waiver"), decision.get("pulled") or False
    place = decision.get("as") or "board"
    project.need_board(board)
    context.need_rules([rule_id])
    if rule_id not in library.rules and project.rule_map()[rule_id].get("status") == "retired":
        raise Fail("E_RETIRED", "Rule %s is retired." % rule_id, "Use a live rule.", [rule_id])
    if status not in STATUSES:
        raise Fail("E_ARGS", "Unknown status \"%s\"." % status, "Use one of: %s." % ", ".join(STATUSES))
    if place not in PLACES:
        raise Fail("E_ARGS", "Unknown value for \"as\": \"%s\"." % place, "Use one of: %s." % ", ".join(PLACES))
    if not isinstance(pulled, bool):
        raise Fail("E_SCHEMA", "\"pulled\" must be true or false.", "Fix the file.")
    if (place == "component") != filled(decision.get("component")):
        raise Fail("E_ARGS", "\"as component\" and a component name go together.",
                   "Example: --as component --component data-table.", [rule_id])
    x = library.rules.get(rule_id, {}).get("x")
    if status == "skipped" and x and not project.valid_waiver(waiver, rule_id, board):
        missing = "exception %s is not an active, approved break of this rule for this board" % waiver \
            if waiver else "no exception was given"
        raise Fail("E_GUARD", "Rule %s (%s) cannot be skipped on %s: %s." % (rule_id, x, board, missing),
                   "Ask the user. Then run `waiver add --kind break --rules %s` with the user's words, "
                   "and pass --waiver W-n." % rule_id, [rule_id], status=3)
    if status == "na":
        item = library.rules.get(rule_id, {})
        named = (item.get("about") or {}).get("part") or []
        own = [p for p in named if p not in library.index.get("general_parts", [])]
        here = [p for p in own if p in seen_parts(project, board)]
        if (item.get("level") == "core" or item.get("guard")) and (own and len(here) == len(own) or set(named) <= {"colour"}):
            raise Fail("E_GUARD", "Rule %s (%s) speaks of %s, and that is on %s. It cannot be marked as not applicable."
                       % (rule_id, x, ", ".join(here or named), board), "Apply it, or ask the user for an exception.", [rule_id], status=3)
    if (status != "applied" or pulled) and not filled(reason):
        raise Fail("E_REASON", "Rule %s needs a reason." % rule_id, "Pass --reason \"<why>\".", [rule_id])
    if pulled and status != "applied":
        raise Fail("E_ARGS", "A pulled rule must be applied.", "Use --status applied with --pulled.", [rule_id])
    if waiver and waiver not in [w.get("id") for w in project.waivers()]:
        raise Fail("E_UNKNOWN_ID", "Exception %s does not exist." % waiver, "See `waiver list`.", [waiver])
    return {"status": status, "reason": reason, "as": place, "component": decision.get("component"),
            "waiver": waiver, "pulled": pulled}


def cmd_decide(args):
    context = Context.of(args)
    single = {"rule": args.rule, "status": args.status, "reason": args.reason, "as": args.as_,
              "component": args.component, "waiver": args.waiver, "pulled": args.pulled}
    if args.from_:
        if any(single.values()):
            raise Fail("E_ARGS", "--from cannot be used with the options of one rule.", "Put them in the file.")
        decisions = args.given
        if not isinstance(decisions, list) or not all(isinstance(d, dict) for d in decisions):
            raise Fail("E_SCHEMA", "--from needs a JSON list of objects.",
                       "Example: [{\"rule\":\"DT8\",\"status\":\"applied\"}].")
        decisions = [dict({"board": args.board}, **d) for d in decisions]
    else:
        decisions = [dict(single, board=args.board)]
    entries, problems, seen = [], [], set()
    for decision in decisions:
        try:
            entries.append((decision, check_decision(context, decision)))
            place = (decision["rule"], decision["board"])
            if place in seen:
                raise Fail("E_ARGS", "Rule %s is decided twice for %s." % place, "Keep one.", [place[0]])
            seen.add(place)
        except Fail as err:
            problems.append(err)
    if problems:
        if len(problems) > 1:
            problems[0].items = [{"code": p.code, "message": p.message} for p in problems]
        raise problems[0]
    lock, own, written = context.project.lock(), context.project.rule_map(), []
    for decision, entry in entries:
        rule_id = decision["rule"]
        if rule_id in context.library.rules:
            h, version = context.library.rules[rule_id]["h"], context.library.version
        else:
            h, version = fingerprint(str(own[rule_id].get("text") or "")), "project"
        record = lock["rules"].setdefault(rule_id, {"h": h, "library": version, "boards": {}})
        for state in record["boards"].values():     # an older file has the fingerprint on the rule only
            state.setdefault("h", record.get("h"))
            state.setdefault("library", record.get("library"))
        record.update({"h": h, "library": version})
        record["boards"][decision["board"]] = dict(entry, h=h, library=version)
        written.append({"rule": rule_id, "board": decision["board"], "status": entry["status"], "h": h})
    if written:
        context.project.save("rules/lock.json")
    return {"written": written}


# ---------------------------------------------------------------- project rules

def tag_errors(vocabulary, rule, part_required=True):
    """(code, message) for every tag problem of a project rule. Same limits as the library build."""
    errors = []
    for side in ("about", "when", "suits"):
        block = rule.get(side)
        if block is None:
            continue
        if not isinstance(block, dict):
            errors.append(("E_TAG", "\"%s\" must be an object of facets" % side))
            continue
        for facet, tags in block.items():
            if facet not in vocabulary.tags:
                errors.append(("E_TAG", "\"%s\" has an unknown facet \"%s\"; valid facets: %s"
                               % (side, facet, ", ".join(vocabulary.order))))
                continue
            wrong_side = {"about": facet not in ABOUT_FACETS, "when": facet in ABOUT_FACETS,
                          "suits": facet == "part"}[side]
            if wrong_side:
                errors.append(("E_TAG", "facet \"%s\" cannot be in \"%s\"" % (facet, side)))
            if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
                errors.append(("E_TAG", "%s.%s must be a list of tags" % (side, facet)))
                continue
            bad = [t for t in tags if t not in vocabulary.tags[facet]]
            if bad:
                errors.append(("E_TAG", "unknown tag %s; valid tags of %s: %s"
                               % (", ".join("%s:%s" % (facet, t) for t in bad), facet,
                                  ", ".join(vocabulary.tags[facet]))))
            if side == "when":
                errors += when_errors(vocabulary, facet, tags, rule.get("tag_why"))
        if side == "when" and len(block) > MAX_WHEN_FACETS:
            errors.append(("E_WHEN_LIMIT", "\"when\" has more than %d facets" % MAX_WHEN_FACETS))
        if side == "suits" and sum(len(t) for t in block.values() if isinstance(t, list)) > MAX_SUITS:
            errors.append(("E_WHEN_LIMIT", "\"suits\" has more than %d tags" % MAX_SUITS))
    if part_required and not objects(rule.get("about")).get("part"):
        errors.append(("E_TAG", "\"about.part\" is needed: which part of the interface is the rule about"))
    return errors


def when_errors(vocabulary, facet, tags, why):
    errors, limit = [], vocabulary.facets[facet].get("max")
    if not tags:
        errors.append(("E_TAG", "when.%s is empty; remove it or name a tag" % facet))
    elif set(vocabulary.library_tags[facet]) <= set(tags):
        errors.append(("E_WHEN_LIMIT", "when.%s lists every value; remove the facet" % facet))
    elif limit and len(set(tags)) > limit:
        errors.append(("E_WHEN_LIMIT", "when.%s has more than %d tags" % (facet, limit)))
    if not filled(objects(why).get(facet)):
        errors.append(("E_TAG_WHY", "when.%s has no reason in \"tag_why\"" % facet))
    return errors


def incomplete(rule):
    """No rule without a text, a reason and a source."""
    source = objects(rule.get("source"))
    missing = [k for k in ("text", "why") if not filled(rule.get(k))]
    if not filled(source.get("ref")):
        missing.append("source.ref")
    if source.get("type") not in SOURCE_TYPES:
        missing.append("source.type (%s)" % ", ".join(SOURCE_TYPES))
    return missing


def check_scope(project, scope, where, allowed):
    if scope not in allowed:
        raise Fail("E_SCOPE", "Scope must be one of: %s." % ", ".join(allowed), "Fix the scope.")
    if scope == "project":
        if where:
            raise Fail("E_SCOPE", "Scope \"project\" has no place.", "Remove \"where\" or use another scope.")
        return
    if not filled(where):
        raise Fail("E_SCOPE", "Scope \"%s\" needs a place." % scope, "Name the %s in \"where\"." % scope)
    if scope == "interface":
        project.need_interface(where, "E_SCOPE")
    elif scope == "board":
        project.need_board(where, "E_SCOPE")
    elif where not in KINDS:
        raise Fail("E_SCOPE", "Unknown board kind \"%s\"." % where, "Kinds: %s." % ", ".join(KINDS))


def check_overrides(context, rule):
    rules, overrides, waiver = context.library.rules, rule.get("overrides") or [], rule.get("waiver")
    if not isinstance(overrides, list) or not all(isinstance(i, str) for i in overrides):
        raise Fail("E_SCHEMA", "\"overrides\" must be a list of library rule ids.", "Example: [\"DT8\"].")
    bad = [i for i in overrides if i not in rules]
    if bad:
        raise Fail("E_UNKNOWN_ID", "Not a library rule: %s." % ", ".join(bad),
                   "\"overrides\" takes library rule ids only.", bad)
    blocked = [i for i in overrides if is_x(rules[i]) and not context.project.override_allowed(rule, i)]
    if blocked:
        raise Fail("E_GUARD", "This rule overrides %s without a valid exception."
                   % ", ".join("%s (%s)" % (i, rules[i]["x"]) for i in blocked),
                   "Ask the user, run `waiver add --kind break` for the same place, and name it in \"waiver\".",
                   blocked, status=3)
    if waiver and waiver not in [w.get("id") for w in context.project.waivers()]:
        raise Fail("E_UNKNOWN_ID", "Exception %s does not exist." % waiver, "See `waiver list`.", [waiver])


def need_topic(topic):
    if not isinstance(topic, str) or not TOPIC.match(topic) or topic in WINDOWS_NAMES:
        raise Fail("E_ARGS", "A topic is 2 to 6 capital letters, but got \"%s\"." % topic,
                   "Example: INV. The names %s are not allowed." % ", ".join(WINDOWS_NAMES))


def last_number(project, topic):
    return max(project.used_numbers(topic) or [0])


def topic_file(project, topic):
    """The file of a topic, or the name a new one gets."""
    for name in project.topic_files():
        if project.read(name, {}).get("topic") == topic:
            return name
    return "rules/project/%s.json" % topic.lower()


def cmd_rule_next_id(args):
    need_topic(args.topic)
    return {"id": "P-%s-%d" % (args.topic, last_number(Project.of(args), args.topic) + 1)}


def rule_topic(project, given, topic):
    """The topic code: from the id, from --topic, or from "topic" in the object. Checks a given id."""
    rule_id = given.get("id")
    if rule_id is not None:
        hit = RULE_ID.match(rule_id) if isinstance(rule_id, str) else None
        if not hit:
            raise Fail("E_SCHEMA", "\"%s\" is not a project rule id." % rule_id, "Example: P-INV-12.")
        if topic and topic != hit.group(1):
            raise Fail("E_ARGS", "Id %s is not in topic %s." % (rule_id, topic), "Fix the id or the topic.")
        topic, last = hit.group(1), last_number(project, hit.group(1))
        if int(hit.group(2)) <= last:
            raise Fail("E_DUP_ID", "Id %s cannot be used: numbers up to %d are taken." % (rule_id, last),
                       "Leave \"id\" out to get the next one.", [rule_id])
    if not topic:
        raise Fail("E_ARGS", "The rule has no topic.",
                   "Pass --topic INV, or write \"topic\":\"INV\" or an \"id\" in the rule.")
    need_topic(topic)
    return topic


def cmd_rule_add(args):
    context = Context.of(args)
    project = context.project
    context.vocabulary.require_valid()
    given = args.given
    if not isinstance(given, dict):
        raise Fail("E_SCHEMA", "The file must hold one rule object.", "Add one rule at a time.")
    topic, title = args.topic or given.get("topic"), given.get("title")
    given = {k: v for k, v in given.items() if k not in ("topic", "title")}
    reserved = [k for k in ("guard", "level") if k in given]
    if reserved:
        raise Fail("E_RESERVED", "A project rule cannot set: %s." % ", ".join(reserved),
                   "Only library rules have a level or a guard mark.", reserved)
    if given.get("approved") or given.get("retired") or given.get("status") not in (None, "proposed"):
        raise Fail("E_APPROVAL_REQUIRED", "A new rule starts as proposed, with no approval.",
                   "After the user approves, run `rule set-status --status approved --words ... --date ...`.")
    unknown = [k for k in given if k not in RULE_KEYS and not k.startswith("x-")]
    if unknown:
        raise Fail("E_SCHEMA", "Unknown key in the rule: %s." % ", ".join(unknown),
                   "Valid keys: %s." % ", ".join(RULE_KEYS), unknown)
    missing = incomplete(given)
    if missing:
        raise Fail("E_RULE_INCOMPLETE", "The rule has no %s." % ", ".join(missing),
                   "No reason and no source means no rule.", missing)
    topic = rule_topic(project, given, topic)
    check_scope(project, given.get("scope"), given.get("where"), SCOPES)
    problems = tag_errors(context.vocabulary, given)
    if problems:
        raise Fail(problems[0][0], "The rule cannot be saved: %s." % problems[0][1], "Fix the tags.",
                   [m for _, m in problems])
    text = squeeze(given["text"])
    for other in project.rule_map().values():
        if other.get("status") != "retired" and isinstance(other.get("text"), str) \
                and squeeze(other["text"]) == text:
            raise Fail("E_DUPLICATE", "Rule %s already has this text." % other["id"],
                       "Use that rule, or change its scope.", [other["id"]])
    check_overrides(context, given)
    first_board = given.get("first_board") or (given["where"] if given["scope"] == "board" else None)
    if first_board:
        project.need_board(first_board)

    rule = {"id": given.get("id") or "P-%s-%d" % (topic, last_number(project, topic) + 1)}
    for key in ("name", "text", "why", "example", "try", "source", "scope", "where"):
        if given.get(key) is not None:
            rule[key] = given[key]
    rule.update({"about": given["about"], "when": given.get("when") or {}, "tag_why": given.get("tag_why") or {},
                 "suits": given.get("suits") or {}, "overrides": given.get("overrides") or [],
                 "waiver": given.get("waiver"), "status": "proposed", "approved": None, "first_board": first_board,
                 "created": today(), "retired": None})
    rule.update({k: v for k, v in given.items() if k.startswith("x-")})
    name = topic_file(project, topic)
    project.read(name, {"v": 1, "topic": topic, "title": title or topic, "rules": []})
    project.rows(name, "rules").append(rule)
    project.save(name)
    return rule


def _open(folder):
    return Project(os.path.abspath(folder))


def project_rule(folder, wanted):
    """One project rule from its topic file, or None."""
    return next((r for _, r in _open(folder).topic_rules() if r.get("id") == wanted), None)


def rule_sha(rule):
    """What the owner reads of a rule. Its status and dates do not count."""
    import hashlib
    shown = {k: rule.get(k) for k in ("id", "name", "text", "why", "scope", "where", "overrides")}
    return hashlib.sha256(json.dumps(shown, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def proposed_rules(folder, board):
    """New rules that came up on this board and that nobody approved yet. They are shown and approved with it."""
    return [r for _, r in _open(folder).topic_rules() if r.get("status", "proposed") == "proposed"
            and board == (r.get("where") if r.get("scope") == "board" else r.get("first_board"))]


def approved_rules(folder):
    return [r for _, r in _open(folder).topic_rules() if r.get("status") == "approved" and isinstance(r.get("approved"), dict)]


def _set_rule(folder, wanted, **values):
    project = _open(folder)
    name, rule = next((n, r) for n, r in project.topic_rules() if r.get("id") == wanted)
    rule.update(values)
    project.save(name)


def approve_rule(folder, wanted, said, at):
    with WriteLock(os.path.abspath(folder)):
        _set_rule(folder, wanted, status="approved", approved={"said": said, "at": at, "date": at[:10]})


def reopen_rule(folder, wanted):
    with WriteLock(os.path.abspath(folder)):
        _set_rule(folder, wanted, status="proposed", approved=None)


def cmd_rule_set_status(args):
    context = Context.of(args)
    project = context.project
    hits = [(n, r) for n, r in project.topic_rules() if r.get("id") == args.id]
    if not hits:
        inline = args.id in project.rule_map()
        raise Fail("E_UNKNOWN_ID", "Project rule %s %s." % (
            args.id, "is written inside board.json, not in a topic file" if inline else "does not exist"),
            "Add it with `rule add` first.", [args.id])
    name, rule = hits[0]
    if rule.get("status") == "retired":
        raise Fail("E_RETIRED", "Rule %s is already retired." % args.id, "Add a new rule instead.", [args.id])
    if args.status == "approved":
        approved = approval(args, "Approving a rule", need_yes=True, item=("rule:" + args.id, rule_sha(rule)))
        check_overrides(context, rule)
        rule.update({"status": "approved", "approved": approved})
        project.save(name)
        return rule
    if not filled(args.reason):
        raise Fail("E_REASON", "Retiring a rule needs a reason.", "Pass --reason \"<why>\".", [args.id])
    ids = project.retired()
    if args.id not in ids:
        ids.append(args.id)
    rule.update({"status": "retired", "retired": {"reason": args.reason, "date": today()}})
    project.save("rules/retired.json", name)
    return rule


# ---------------------------------------------------------------- notes and exceptions

def find_entry(rows, wanted, what, command):
    for row in rows:
        if row.get("id") == wanted:
            return row
    raise Fail("E_UNKNOWN_ID", "%s %s does not exist." % (what, wanted), "See `%s`." % command, [wanted])


def cmd_note_add(args):
    project = Project.of(args)
    if not filled(args.words):
        raise Fail("E_ARGS", "A note needs the user's exact words.", "Pass --words \"<exact words>\".")
    if not filled(args.date):  # a note is written on the day it is said; an approval still needs its own date
        args.date = datetime.date.today().isoformat()
    need_date(args.date)
    if args.board:
        project.need_board(args.board)
    if args.interface:
        project.need_interface(args.interface)
    if args.about == "uixmap":
        notes = project.tool_notes()
        note = {"id": next_id("U", notes), "words": args.words, "date": args.date, "at": now_iso(), "board": args.board}
        notes.append(note)
        project.save(TOOL_NOTES)
        return dict(note, tell="Your note about UIX-Map is saved as %s in %s, %d in all." % (note["id"], TOOL_NOTES, len(notes)))
    notes = project.notes()
    note = {"id": next_id("N", notes), "words": args.words, "date": args.date, "board": args.board,
            "interface": args.interface or (project.board_interface(args.board) if args.board else None),
            "outcome": None, "ref": None, "explain": None, "resolved": None}
    notes.append(note)
    project.save("rules/notes.json")
    return note


def cmd_note_resolve(args):
    project = Project.of(args)
    note = find_entry(project.notes(), args.id, "Note", "note list")
    if note.get("outcome"):
        raise Fail("E_CLOSED", "Note %s is already resolved as \"%s\"." % (args.id, note["outcome"]),
                   "Add a new note if the user said something new.", [args.id])
    if args.outcome == "once":
        if args.ref:
            raise Fail("E_ARGS", "Outcome \"once\" has no --ref.", "Say what was changed in --explain.")
        if not filled(args.explain):
            raise Fail("E_REASON", "Outcome \"once\" needs --explain.", "Say what was changed and where.")
    else:
        if args.outcome == "rule":
            kind, example, known = "project rule", "P-INV-12", list(project.rule_map())
        else:
            kind, example, known = "exception", "W-2", [w.get("id") for w in project.waivers()]
        if not args.ref:
            raise Fail("E_MISSING_REF", "Outcome \"%s\" needs --ref with the id of the %s." % (args.outcome, kind),
                       "Example: --ref %s." % example)
        if args.ref not in known:
            raise Fail("E_UNKNOWN_ID", "There is no %s %s." % (kind, args.ref), "Add it first.", [args.ref])
    note.update({"outcome": args.outcome, "ref": args.ref, "explain": args.explain, "resolved": today()})
    project.save("rules/notes.json")
    return note


def cmd_note_list(args):
    project = Project.of(args)
    notes = project.tool_notes() if args.about == "uixmap" else project.notes()
    return {"notes": [n for n in notes if not (args.open and n.get("outcome"))]}


def cmd_waiver_add(args):
    context = Context.of(args)
    project = context.project
    if args.check:
        return check_waiver_add(args, project)
    if not args.kind:
        raise Fail("E_ARGS", "An exception needs --kind, or --check and --target.", "Example: --kind break --rules CL4.")
    for name in ("reason", "advice"):
        if not filled(getattr(args, name)):
            raise Fail("E_REASON", "An exception needs --%s." % name,
                       "--reason is why the user wants it. --advice is what was advised instead.")
    rules = list(dict.fromkeys(r.strip() for r in (args.rules or "").split(",") if r.strip()))
    if args.kind == "break" and not rules:
        raise Fail("E_ARGS", "Kind \"break\" must name at least one rule.", "Example: --rules CL4.")
    context.need_rules(rules)
    approved = approval(args, "An exception", need_yes=False, broken=rules if args.kind == "break" else None,
                        item=(exception_id(rules, args.where), "exception"))
    check_scope(project, args.scope, args.where, ("project", "interface", "board"))
    if args.note:
        find_entry(project.notes(), args.note, "Note", "note list")
    waivers = project.waivers()
    entry = {"id": next_id("W", waivers), "kind": args.kind, "rules": rules, "scope": args.scope}
    if args.where:
        entry["where"] = args.where
    entry.update({"reason": args.reason, "advice": args.advice, "approved": approved, "note": args.note,
                  "status": "active", "created": today(), "closed": None})
    waivers.append(entry)
    project.save("rules/waivers.json")
    return entry


def exception_id(rules, where):
    """The name of an exception on the list the owner sees: exception:BD8,CL4@merchant/20-orders."""
    return "exception:%s@%s" % (",".join(sorted(rules)) or "advice", where or "project")


def check_waiver_add(args, project):
    """An exception to one finding of check.py: its check and its target, as the message names them."""
    if args.kind or args.rules:
        raise Fail("E_ARGS", "--check goes with --target and --reason, not with --kind or --rules.", "Record two exceptions.")
    if not re.match("^C[0-9]{2}$", args.check) or not filled(args.target) or not filled(args.reason):
        raise Fail("E_ARGS", "An exception to a check needs --check C05, --target and --reason.",
                   "The target is what the finding names, for example a colour pair.")
    approved = approval(args, "An exception", need_yes=False, broken=[args.check],
                        item=("exception:%s:%s@project" % (args.check, args.target), "exception"))
    waivers = project.waivers()
    if any(w.get("check") == args.check and w.get("target") == args.target for w in waivers):
        raise Fail("E_DUPLICATE", "There is an exception for this check and target already.", "Nothing to do.")
    entry = {"id": next_id("W", waivers), "check": args.check, "target": args.target, "reason": args.reason, "approved": approved}
    waivers.append(entry)
    project.save("rules/waivers.json")
    return entry


def cmd_waiver_close(args):
    project = Project.of(args)
    entry = find_entry(project.waivers(), args.id, "Exception", "waiver list")
    if "check" in entry:
        raise Fail("E_RESERVED", "%s belongs to the board check, not to rules." % args.id,
                   "This script never changes it.", [args.id])
    if entry.get("status") == "closed":
        raise Fail("E_CLOSED", "%s is already closed." % args.id, "Nothing to do.", [args.id])
    if not filled(args.reason):
        raise Fail("E_REASON", "Closing an exception needs a reason.", "Pass --reason \"<why>\".", [args.id])
    entry.update({"status": "closed", "closed": {"reason": args.reason, "date": today()}})
    project.save("rules/waivers.json")
    return entry


def cmd_waiver_list(args):
    project = Project.of(args)
    if args.board:
        project.need_board(args.board)
        return {"waivers": exceptions(project, args.board)}
    return {"waivers": project.waivers()}


def exceptions(project, board):
    """Everything on this board that goes against a rule or the advice. No option hides a row."""
    rows = []
    for entry in project.waivers():
        if "check" in entry:
            row = {"id": entry.get("id"), "kind": "check"}
            row.update({k: entry.get(k) for k in ("check", "target", "reason", "approved")})
            rows.append(row)
        elif entry.get("status") != "closed" and project.covers(entry, board):
            rows.append({k: entry.get(k) for k in
                         ("id", "kind", "rules", "reason", "advice", "approved", "scope", "where")})
    for rule_id, entry in project.board_entries(board).items():
        if entry.get("pulled"):
            rows.append({"id": None, "kind": "pull-in", "rules": [rule_id], "reason": entry.get("reason")})
    return rows


# ---------------------------------------------------------------- spec and trace

def board_match(context, board):
    interface = context.project.board_interface(board)
    return match_rules(context, build_profile(context, interface, board), board, interface)


def coverage(context, board, found):
    """How many of the matched library rules have a decision on this board."""
    entries = {r: e for r, e in context.project.board_entries(board).items() if r in context.library.rules}
    matched = set(found["before"] if found else []) | {r for r, e in entries.items() if e.get("pulled")}
    count = {s: sum(1 for e in entries.values() if e.get("status") == s) for s in STATUSES}
    inherited, overridden = [{r["id"] for r in found[k]} - set(entries) if found else set()
                             for k in ("inherited", "overridden")]
    kept = set(found["kept"]) - set(entries) if found else set()
    decided = {r for r, e in entries.items() if e.get("status") in DECIDED}
    handled = matched & (decided | inherited | kept | overridden)
    return {"board": board, "matched": len(matched), "applied": count["applied"], "skipped": count["skipped"],
            "na": count["na"], "ask": count["ask"], "inherited": len(inherited), "kept": len(kept), "overridden": len(overridden),
            "undecided": len(matched - set(entries) - inherited - kept - overridden),
            "undecided_x": open_rules(context, board, found)[0] if found else [],
            "percent": 100 * len(handled) // len(matched) if matched else 0}


def open_rules(context, board, found):
    """(open rules with x, other open rules), the most important first. Inherited and overridden ones are out of "in"."""
    if context.project.board_kind(board) == MADE:
        return [], []
    entries = context.project.board_entries(board)
    # "ask" is a question that waits, not a decision.
    rows = [item for item, _ in found["in"] if entries.get(item["id"], {}).get("status") not in DECIDED]
    return [i["id"] for i in rows if is_x(i)], [i["id"] for i in rows if not is_x(i)]


def undecided(context, board):
    """What nobody decided on a board. `check` and gates.py both use it, so they say the same.

    waiting: rules that match or not after an answer to `facets`. problem: why the rules cannot be matched, or None.
    exempt: the board is made by the engine, so nothing is counted.
    """
    result = {"count": 0, "x": [], "other": [], "waiting": 0, "facets": [], "problem": None, "exempt": False}
    if context.project.board_kind(board) == MADE:
        return dict(result, exempt=True)
    try:
        found = board_match(context, board)
        result["x"], result["other"] = open_rules(context, board, found)
    except Fail as err:
        return dict(result, problem=err.message)
    except (AttributeError, KeyError, TypeError, ValueError) as err:
        return dict(result, problem="A file has a wrong shape: %s: %s." % (type(err).__name__, err))
    names = {facet for _, state in found["ask"] for facet in state["unknown"]}
    return dict(result, count=len(result["x"] + result["other"]), waiting=len(found["ask"]),
                facets=[f for f in context.vocabulary.order if f in names])


def cmd_spec(args):
    context = Context.of(args)
    project, library, board = context.project, context.library, args.board
    project.need_board(board)
    try:
        found = board_match(context, board)
        listed, warnings = found["project"], found["warnings"]
    except Fail as err:
        if err.code != "E_PROFILE":
            raise
        # A board without a profile can still show its rules and exceptions.
        found, warnings = None, [{"code": err.code, "message": err.message}]
        listed = [(r, {}) for r in [r for _, r in project.topic_rules()] + project.inline_rules(board)
                  if project.covers(r, board) and r.get("status") != "retired"]
    entries, owner = project.board_entries(board), []
    for rule, state in listed:
        row = {k: rule.get(k) for k in ("id", "text", "why", "status", "source", "scope", "where")}
        row.update({k: rule[k] for k in ("name", "example", "try") if rule.get(k)})
        if state.get("unknown"):
            row["unknown"] = state["unknown"]
        if rule.get("id") in entries:
            row["decision"] = {k: entries[rule["id"]].get(k) for k in ("status", "reason", "as")}
        if board == (rule.get("where") if rule.get("scope") == "board" else rule.get("first_board")):
            row["new"] = True           # it came up on this board: the head of the page counts it
        owner.append(row)
    shown, own, method = {r["id"] for r in owner}, project.rule_map(), []
    for rule_id in sorted((r for r in entries if r not in shown),
                          key=lambda r: library.position.get(r, len(library.position))):
        known = rule_id in library.rules
        links = [{"name": o["source"]["name"], "title": o["title"], "url": o["url"]}
                 for o in library.official(rule_id)] if known else []
        row = {"id": rule_id}
        if known:
            row.update({k: library.full_rule(rule_id)[k] for k in ("en", "ar")})
        else:
            row["text"] = own.get(rule_id, {}).get("text")
        row.update({k: entries[rule_id].get(k) for k in ("status", "reason", "as")})
        row.update({"inherited": False, "source_label": "official" if links else "design-decision",
                    "official": links})
        method.append(row)
    for row in (found["inherited"] + [{"id": r, "from": "UIX-Map", "as": "kept"} for r in found["kept"]] if found else []):
        if row["id"] not in entries:
            method.append(dict(row, status="applied", inherited=True, **{k: library.full_rule(row["id"])[k] for k in ("en", "ar")}))
    covered = coverage(context, board, found)
    del covered["board"]
    return {"board": board, "owner_rules": owner, "method_rules": method,
            "exceptions": exceptions(project, board), "coverage": covered, "warnings": warnings}


def cmd_totals(args):
    """What the rules gave this project, for the index: of the library, of the project itself, and of each board."""
    context = Context.of(args)
    project, library = context.project, context.library
    live = [b for b, row in project.boards().items() if row.get("status") != "retired" and row.get("kind") != MADE]
    sets, boards, where = {s: set() for s in DECIDED}, [], {}
    for board in live:
        try:
            found, problem = board_match(context, board), None
        except Fail as err:
            found, problem = None, err.message
        for rule_id, entry in project.board_entries(board).items():
            if entry.get("status") in sets:
                sets[entry["status"]].add(rule_id)
                if entry["status"] == "applied":
                    where.setdefault(rule_id, []).append(board)
        for rule_id in [row["id"] for row in found["inherited"]] + found["kept"] if found else []:
            sets["applied"].add(rule_id)
            where.setdefault(rule_id, []).append(board)
        row = coverage(context, board, found)
        row["undecided_x"] = len(row["undecided_x"])
        row["project"] = len(found["project"]) if found else 0
        boards.append(dict(row, problem=problem) if problem else row)
    own = [dict({k: r.get(k) for k in ("id", "name", "text", "why", "status", "scope", "where", "first_board", "about", "when", "suits", "overrides")},
                source=objects(r.get("source")).get("type")) for r in project.rule_map().values() if r.get("status") != "retired"]
    used = {r for r in sets["applied"] if r in library.rules}
    texts = []
    for rule_id in sorted(used, key=library.position.get):
        rule = library.full_rule(rule_id)
        texts.append({"id": rule_id, "en": rule["en"], "ar": rule.get("ar") or rule["en"], "boards": sorted(set(where.get(rule_id, [])))})
    return {"library": len(library.rules), "used": len(used), "used_ids": [r["id"] for r in texts], "used_rules": texts,
            "skipped": len([r for r in sets["skipped"] - used if r in library.rules]),
            "na": len([r for r in sets["na"] - used - sets["skipped"] if r in library.rules]),
            "project": len(own), "project_rules": own, "total": len(library.rules) + len(own),
            "in_use": len(used) + len([r for r in own if r.get("status") != "proposed"]), "boards": boards}


def component_rules(project):
    """component name -> rule ids in its meta.json."""
    folder, found = project.path("components"), {}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if os.path.isfile(os.path.join(folder, name, "meta.json")):
            rules = project.read("components/%s/meta.json" % name, {}).get("rules")
            found[name] = [r for r in rules if isinstance(r, str)] if isinstance(rules, list) else []
    return found


def unused_rules(project):
    lock = project.lock()["rules"]
    return [r["id"] for _, r in project.topic_rules()
            if r.get("status") != "retired" and filled(r.get("id")) and not lock.get(r["id"], {}).get("boards")]


def component_warnings(listed, used, only):
    warnings = []
    for name in sorted(set(listed) | set(used)):
        for rule_id in sorted(used.get(name, set()) ^ set(listed.get(name, []))):
            if only and rule_id != only:
                continue
            text = "A board decision says that component %s applies %s, but its meta.json does not list it." \
                if rule_id in used.get(name, set()) else \
                "Component %s lists %s in meta.json, but no board decision names the component for it."
            warnings.append({"code": "W_COMPONENT", "rule": rule_id, "component": name,
                             "message": text % (name, rule_id)})
    return warnings


def cmd_trace(args):
    context = Context.of(args)
    project = context.project
    if args.rule:
        context.need_rules([args.rule])
    if args.board:
        project.need_board(args.board)
    if args.interface:
        project.need_interface(args.interface)
    lock, listed, used, rows, covered = project.lock()["rules"], component_rules(project), {}, [], []

    def wanted(board):
        return (not args.board or board == args.board) \
            and (not args.interface or project.board_interface(board) == args.interface)

    def boards_of(rule_id):
        return lock.get(rule_id, {}).get("boards", {})

    for rule_id in lock:
        for state in boards_of(rule_id).values():
            if state.get("component"):
                used.setdefault(state["component"], set()).add(rule_id)
    names = [args.rule] if args.rule else list(lock) + [r for ids in listed.values() for r in ids]
    for rule_id in dict.fromkeys(names):
        boards = [{"board": b, "status": s.get("status"), "as": s.get("as")}
                  for b, s in boards_of(rule_id).items() if wanted(b)]
        parts = [n for n in sorted(set(listed) | set(used))
                 if rule_id in listed.get(n, []) or rule_id in used.get(n, set())]
        if boards or args.rule or not (args.board or args.interface):
            rows.append({"id": rule_id, "boards": boards, "components": parts})
    warnings = component_warnings(listed, used, args.rule)
    for board, entry in project.boards().items():
        if entry.get("status") == "retired" or not wanted(board) or (args.rule and board not in boards_of(args.rule)):
            continue
        try:
            covered.append(coverage(context, board, board_match(context, board)))
        except Fail as err:
            if err.code != "E_PROFILE":
                raise
            warnings.append({"code": err.code, "board": board,
                             "message": "No coverage for %s. %s" % (board, err.message)})
    return {"rules": rows, "coverage": covered, "unused_project_rules": unused_rules(project), "warnings": warnings}


# ---------------------------------------------------------------- check

class Report:
    def __init__(self):
        self.errors, self.warnings, self.stale = [], [], []

    def error(self, code, where, message):
        self.errors.append({"code": code, "where": where, "message": message})

    def warn(self, code, where, message):
        self.warnings.append({"code": code, "where": where, "message": message})


def check_library(library, report):
    lines = []
    for rule_id, entry in library.rules.items():
        lines.append("%s\t%s\n" % (rule_id, entry.get("h")))
        where = "rules/index.json: %s" % rule_id
        try:
            rule = library.group_rules(entry["g"]).get(rule_id)
        except (Fail, KeyError, TypeError) as err:
            report.error("E_LIBRARY_BROKEN", where, "The group file cannot be read. %s"
                         % (err.message if isinstance(err, Fail) else "It has a wrong shape."))
            continue
        if rule is None or not isinstance(rule.get("ar"), str):
            report.error("E_LIBRARY_BROKEN", where, "The rule is missing from its group file.")
        elif fingerprint(rule["ar"]) != entry.get("h"):
            report.error("E_LIBRARY_BROKEN", where, "The rule text does not match its fingerprint.")
    if hashlib.sha256("".join(lines).encode("utf-8")).hexdigest() != library.hash:
        report.error("E_LIBRARY_BROKEN", "rules/index.json", "The library hash does not match its rules.")


def open_files(project, report):
    """Read every project file once. A broken one is reported and then taken as empty."""
    def attempt(name, action, empty):
        try:
            action()
        except Fail as err:
            report.error("E_SCHEMA", name, err.message)
            project.replace(name, empty)

    for name, key in [("boards.json", "boards"), ("interfaces.json", "interfaces"), ("tags.json", "tags"),
                      ("approvals.json", "approvals"), ("rules/waivers.json", "waivers"),
                      ("rules/notes.json", "notes")] + [(n, "rules") for n in project.topic_files()]:
        attempt(name, lambda: project.rows(name, key), {"v": 1, key: []})
    attempt("rules/lock.json", project.lock, {"v": 1, "rules": {}})
    attempt("rules/retired.json", project.retired, {"v": 1, "ids": []})
    for board in project.boards():
        attempt("boards/%s/board.json" % board, lambda: project.inline_rules(board), {"rules": []})


def check_tags(context, report):
    for problem in context.vocabulary.problems:
        report.error("E_TAG", "tags.json", problem + ".")
    for tag in context.project.project_tags():
        absent = [k for k in ("ar", "means", "test", "nearest", "why_not_enough", "first_rule")
                  if not filled(tag.get(k))]
        if absent:
            report.warn("W_TAG", "tags.json: %s" % tag.get("key"), "The tag has no %s." % ", ".join(absent))


def check_project_rule(context, rule, where, inline, report):
    project, rules = context.project, context.library.rules
    if not RULE_ID.match(str(rule.get("id"))):
        report.error("E_SCHEMA", where, "\"%s\" is not a project rule id like P-INV-12." % rule.get("id"))
    missing = incomplete(rule)
    if missing:
        report.error("E_RULE_INCOMPLETE", where, "The rule has no %s." % ", ".join(missing))
    for key in ("guard", "level"):
        if key in rule:
            report.error("E_SCHEMA", where, "A project rule cannot set \"%s\"." % key)
    status = rule.get("status", "proposed")
    if status not in ("proposed", "approved", "retired"):
        report.error("E_SCHEMA", where, "Unknown status \"%s\"." % status)
    if status == "approved" and not is_approved(rule):
        report.error("E_APPROVAL_REQUIRED", where, "The rule is approved without the user's words and date.")
    if status == "retired":
        return
    for code, message in tag_errors(context.vocabulary, rule, part_required=False):
        report.error(code, where, message + ".")
    if not inline:
        report_scope(project, rule, SCOPES, where, report)
    overrides = rule.get("overrides") or []
    if not isinstance(overrides, list) or not all(isinstance(i, str) for i in overrides):
        report.error("E_SCHEMA", where, "\"overrides\" must be a list of library rule ids.")
        overrides = []
    for target in overrides:
        if target not in rules:
            report.error("E_MISSING_REF", where, "It overrides %s, which does not exist." % target)
        elif is_x(rules[target]) and not project.override_allowed(rule, target):
            report.error("E_GUARD", where, "It overrides %s (%s) without a valid exception."
                         % (target, rules[target]["x"]))
    source = objects(rule.get("source"))
    if source.get("type") == "user" and re.match("^N-[0-9]+$", str(source.get("ref"))) \
            and source["ref"] not in [n.get("id") for n in project.notes()]:
        report.warn("W_SOURCE", where, "Its source is note %s, which does not exist." % source["ref"])


def report_scope(project, item, allowed, where, report):
    try:
        check_scope(project, item.get("scope"), item.get("where"), allowed)
    except Fail as err:         # `items` holds the id that does not exist
        report.error("E_MISSING_REF" if err.items else "E_SCHEMA", where, err.message)


def check_project_rules(context, report):
    """Checks every project rule. Returns the ids that exist."""
    project, seen, topics, rules = context.project, {}, {}, []
    for name in project.topic_files():
        rows, topic = project.rows(name, "rules"), project.read(name, {}).get("topic")
        hits = [RULE_ID.match(str(r.get("id"))) for r in rows]
        found = {h.group(1) for h in hits if h}
        if topic is not None:
            if not isinstance(topic, str) or not TOPIC.match(topic):
                report.error("E_SCHEMA", name, "\"topic\" must be 2 to 6 capital letters.")
            else:
                if os.path.basename(name) != topic.lower() + ".json":
                    report.error("E_SCHEMA", name, "The file of topic %s must be named %s.json."
                                 % (topic, topic.lower()))
                for other in sorted(found - {topic}):
                    report.error("E_SCHEMA", name, "It holds rules of topic %s." % other)
                found = {topic}
        for one in sorted(found):
            if one in topics:
                report.error("E_DUP_ID", name, "Topic %s is also in %s." % (one, topics[one]))
            topics.setdefault(one, name)
        rules += [(rule, name, False) for rule in rows]
    for board in project.boards():
        rules += [(rule, "boards/%s/board.json" % board, True) for rule in project.inline_rules(board)]
    for rule, name, inline in rules:
        rule_id = str(rule.get("id"))
        where = "%s: %s" % (name, rule_id)
        if rule_id in seen:
            report.error("E_DUP_ID", where, "The id is also used in %s." % seen[rule_id])
        seen.setdefault(rule_id, name)
        check_project_rule(context, rule, where, inline, report)
    return set(seen)


def check_waivers(context, known, report):
    project, seen = context.project, set()
    notes = [n.get("id") for n in project.notes()]
    for entry in project.waivers():
        entry_id = str(entry.get("id"))
        where = "rules/waivers.json: %s" % entry_id
        if not re.match("^W-[0-9]+$", entry_id) or entry_id in seen:
            report.error("E_SCHEMA", where, "Every exception needs its own id like W-2.")
        seen.add(entry_id)
        if "check" in entry:
            continue
        if entry.get("kind") not in ("break", "against-advice") or entry.get("status") not in ("active", "closed"):
            report.error("E_SCHEMA", where, "Wrong \"kind\" or \"status\".")
        if not is_approved(entry):
            report.error("E_APPROVAL_REQUIRED", where, "The exception has no approval of the user, or no date.")
        rules = entry.get("rules")
        if not isinstance(rules, list) or (entry.get("kind") == "break" and not rules):
            report.error("E_SCHEMA", where, "\"rules\" must be a list, and a break names at least one rule.")
            rules = []
        for rule_id in rules:
            if str(rule_id) not in known:
                report.error("E_MISSING_REF", where, "Rule %s does not exist." % rule_id)
        report_scope(project, entry, ("project", "interface", "board"), where, report)
        if entry.get("note") and entry["note"] not in notes:
            report.error("E_MISSING_REF", where, "Note %s does not exist." % entry["note"])


def check_notes(context, own, report):
    project, seen = context.project, set()
    waivers = [w.get("id") for w in project.waivers()]
    for note in project.notes():
        note_id, outcome, ref = str(note.get("id")), note.get("outcome"), note.get("ref")
        where = "rules/notes.json: %s" % note_id
        if not re.match("^N-[0-9]+$", note_id) or note_id in seen or not filled(note.get("words")):
            report.error("E_SCHEMA", where, "Every note needs its own id like N-3 and the user's words.")
        seen.add(note_id)
        if outcome is None:
            report.warn("W_NOTE_OPEN", where, "The note is still open.")
        elif outcome not in OUTCOMES:
            report.error("E_SCHEMA", where, "Unknown outcome \"%s\"." % outcome)
        elif outcome != "once" and ref not in (list(own) if outcome == "rule" else waivers):
            report.error("E_MISSING_REF", where, "%s does not exist." % ref)
        if note.get("board") and not project.board_exists(note["board"]):
            report.error("E_MISSING_REF", where, "Board %s does not exist." % note["board"])


def check_lock(context, known, report):
    project, library, own = context.project, context.library, context.project.rule_map()
    waivers = [w.get("id") for w in project.waivers()]
    for rule_id, entry in project.lock()["rules"].items():
        where = "rules/lock.json: %s" % rule_id
        if rule_id not in known:
            report.error("E_MISSING_REF", where, "The rule does not exist.")
            continue
        rule = library.rules.get(rule_id)
        new = rule["h"] if rule else fingerprint(str(own[rule_id].get("text") or ""))
        # Each board keeps the fingerprint of the text it was decided on.
        old = {}
        for board, state in entry["boards"].items():
            seen = (state.get("h", entry.get("h")), state.get("library", entry.get("library")))
            if seen[0] != new:
                old.setdefault(seen, []).append(board)
        for (old_h, old_library), boards in old.items():
            report.stale.append({"id": rule_id, "old_h": old_h, "new_h": new, "old_library": old_library,
                                 "new_library": library.version if rule else "project", "boards": boards})
        for board, state in entry["boards"].items():
            place, status, waiver = "%s @ %s" % (where, board), state.get("status"), state.get("waiver")
            if not project.board_exists(board):
                report.error("E_MISSING_REF", place, "The board does not exist.")
                continue
            if status not in STATUSES or state.get("as", "board") not in PLACES:
                report.error("E_SCHEMA", place, "Wrong \"status\" or \"as\".")
            if (status in ("skipped", "na", "ask") or state.get("pulled")) and not filled(state.get("reason")):
                report.error("E_SCHEMA", place, "The decision has no reason.")
            if waiver and waiver not in waivers:
                report.error("E_MISSING_REF", place, "Exception %s does not exist." % waiver)
            if status == "skipped" and is_x(rule) and not project.valid_waiver(waiver, rule_id, board):
                report.error("E_GUARD", place, "The rule (%s) is skipped without a valid exception." % rule["x"])


def check_unfinished(project, report):
    approved = {}
    for entry in project.rows("approvals.json", "approvals"):
        if is_date(entry.get("date")):
            board = str(entry.get("id"))
            approved[board] = max(entry["date"], approved.get(board, ""))
    for name, rule in project.topic_rules():
        board = str(rule.get("where") if rule.get("scope") == "board" else rule.get("first_board"))
        if rule.get("status", "proposed") == "proposed" and is_date(rule.get("created")) \
                and rule["created"] < approved.get(board, ""):
            report.warn("W_PROPOSED", "%s: %s" % (name, rule.get("id")),
                        "The rule is still proposed, but board %s was approved after it was added." % board)
    for rule_id in unused_rules(project):
        report.warn("W_UNUSED", "rules/project: %s" % rule_id, "No board has a decision for this rule.")


def check_undecided(context, report):
    """A shown board needs a decision for every matched rule with x. The rest, and a board in work, is one warning."""
    library = context.library
    for board, entry in context.project.boards().items():
        shown = entry.get("status") in SHOWN
        if not shown and entry.get("status") != "wip":
            continue
        rows, where = undecided(context, board), "rules/lock.json @ %s" % board
        if rows["problem"]:
            (report.error if shown else report.warn)("E_PROFILE", where, "The rules of this board cannot be matched. %s"
                                                     % rows["problem"])
            continue
        for rule_id in rows["x"] if shown else []:
            report.error("E_UNDECIDED", "rules/lock.json: %s @ %s" % (rule_id, board),
                         "Rule %s (%s) matches this board and has no decision. Apply it, or ask the user for an exception."
                         % (rule_id, library.rules[rule_id]["x"]))
        rest, said = rows["other"] if shown else rows["x"] + rows["other"], []
        if rest:
            safety = "" if shown or not rows["x"] else " (%d of them have \"x\" and stop the board before it is shown)" \
                % len(rows["x"])
            said.append("%d matched rules have no decision%s. First: %s." % (len(rest), safety, ", ".join(rest[:5])))
        if rows["waiting"]:
            said.append("%d more wait for an answer in the profile: %s." % (rows["waiting"], ", ".join(rows["facets"])))
        if said:
            report.warn("W_UNDECIDED", where, " ".join(said))


def cmd_check(args):
    report, library = Report(), Library(getattr(args, "library", None))
    project = None if args.library_only else Project.of(args)
    check_library(library, report)
    if project:
        open_files(project, report)
        context = Context(library, project)
        check_tags(context, report)
        own = check_project_rules(context, report)
        known = own | set(library.rules)
        check_waivers(context, known, report)
        check_notes(context, own, report)
        check_lock(context, known, report)
        check_unfinished(project, report)
        check_undecided(context, report)
    result = {"ok": not report.errors, "errors": report.errors, "warnings": report.warnings, "stale": report.stale}
    return result, (1 if report.errors else 0)


# ---------------------------------------------------------------- command line

class Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        kwargs["allow_abbrev"] = False
        argparse.ArgumentParser.__init__(self, *args, **kwargs)

    def error(self, message):
        raise Fail("E_ARGS", "%s: %s." % (self.prog, message.rstrip(".")), "Run the command with --help.")


def profile_options(parser):
    for name, metavar in (("--profile", "FILE"), ("--product", "KEY"), ("--interface", "ID"),
                          ("--board", "BOARD_ID"), ("--screen", "SCREEN_ID")):
        parser.add_argument(name, metavar=metavar)
    parser.add_argument("--set", action="append", metavar="FACET=TAG,TAG", default=[])


def build_parser():
    # These three are accepted before and after the command name.
    common = Parser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("--library", metavar="DIR", help="folder that holds rules/index.json")
    common.add_argument("--design", metavar="DIR", help="generated project folder")
    common.add_argument("--pretty", action="store_true", help="indent the JSON output")
    main_parser = Parser(prog="rules.py", description="Select design rules and record decisions about them.",
                         parents=[common])
    commands = main_parser.add_subparsers(dest="command", metavar="COMMAND", required=True)

    def add(parent, name, run, text, writes=False):
        parser = parent.add_parser(name, help=text, description=text, parents=[common])
        parser.set_defaults(run=run, writes=writes)
        return parser

    def group(name, text):
        parser = commands.add_parser(name, help=text, description=text, parents=[common])
        return parser.add_subparsers(dest="action", metavar="ACTION", required=True)

    one = add(commands, "match", cmd_match, "List the rules or recipes that fit a profile.")
    profile_options(one)
    one.add_argument("--kind", choices=("rules", "recipes"), default="rules")
    one.add_argument("--no-project", action="store_true")
    one.add_argument("--no-inherit", action="store_true")
    one.add_argument("--no-text", action="store_true")
    one.add_argument("--out-limit", type=int, default=30, metavar="N")

    one = add(commands, "show", cmd_show, "Show rules, recipes or project rules in full.")
    one.add_argument("ids", nargs="*", metavar="ID_OR_KEY")
    one.add_argument("--board", metavar="BOARD_ID", help="also every rule under \"in\" and \"project\" of `match`")
    one.add_argument("--brief", action="store_true", help="English text, reason, example and level only")
    one.add_argument("--out", metavar="FILE", help="write to <design>/reviews/<board stem>/<name>.json and print the counts")

    one = add(commands, "conflicts", cmd_conflicts, "List the known conflicts and the entries that fit a profile.")
    profile_options(one)
    one.add_argument("--all", action="store_true")

    one = add(commands, "decide", cmd_decide, "Record a decision about a rule on a board.", writes=True)
    one.add_argument("--board", metavar="BOARD_ID")
    one.add_argument("--rule", metavar="ID")
    one.add_argument("--status", choices=STATUSES)
    one.add_argument("--reason")
    one.add_argument("--as", dest="as_", choices=PLACES)
    one.add_argument("--component", metavar="NAME")
    one.add_argument("--waiver", metavar="W-n")
    one.add_argument("--pulled", action="store_true")
    one.add_argument("--from", dest="from_", metavar="FILE")

    rule = group("rule", "Project rules.")
    one = add(rule, "next-id", cmd_rule_next_id, "Show the next free id of a topic.")
    one.add_argument("--topic", required=True)
    one = add(rule, "add", cmd_rule_add, "Add one project rule as proposed.", writes=True)
    one.add_argument("--file", required=True, metavar="FILE|-")
    one.add_argument("--topic", help="topic code, when the rule has no \"id\" and no \"topic\"")
    one = add(rule, "set-status", cmd_rule_set_status, "Approve or retire a project rule.", writes=True)
    one.add_argument("--id", required=True)
    one.add_argument("--status", required=True, choices=("approved", "retired"))
    for name in ("--words", "--date", "--reason"):
        one.add_argument(name)

    note = group("note", "The user's notes.")
    one = add(note, "add", cmd_note_add, "Save the user's exact words.", writes=True)
    one.add_argument("--words")
    one.add_argument("--date")
    one.add_argument("--board", metavar="BOARD_ID")
    one.add_argument("--interface", metavar="ID")
    one.add_argument("--about", choices=("design", "uixmap"), default="design", help="UIX-Map: a note about this plugin, kept in its own file")
    one = add(note, "resolve", cmd_note_resolve, "Say what came out of a note.", writes=True)
    one.add_argument("--id", required=True)
    one.add_argument("--outcome", required=True, choices=OUTCOMES)
    one.add_argument("--explain")
    one.add_argument("--ref")
    one = add(note, "list", cmd_note_list, "List the notes.")
    one.add_argument("--about", choices=("design", "uixmap"), default="design")
    one.add_argument("--open", action="store_true")

    waiver = group("waiver", "The exceptions log.")
    one = add(waiver, "add", cmd_waiver_add, "Record an exception that the user approved.", writes=True)
    one.add_argument("--kind", choices=("break", "against-advice"))
    one.add_argument("--check", metavar="C05", help="instead of --kind: a check of check.py")
    one.add_argument("--target", help="what the finding of that check names")
    one.add_argument("--rules", metavar="ID,ID")
    for name in ("--scope", "--where", "--reason", "--advice", "--words", "--date", "--note"):
        one.add_argument(name)
    one = add(waiver, "close", cmd_waiver_close, "Close an exception. It stays in the log.", writes=True)
    one.add_argument("--id", required=True)
    one.add_argument("--reason")
    one = add(waiver, "list", cmd_waiver_list, "List the exceptions.")
    one.add_argument("--board", metavar="BOARD_ID")

    one = add(commands, "spec", cmd_spec, "Data for the spec inside one board.")
    one.add_argument("--board", required=True, metavar="BOARD_ID")

    add(commands, "totals", cmd_totals, "How many rules the project uses: of the library, its own, and on each board.")

    one = add(commands, "trace", cmd_trace, "Show which boards and components use a rule.")
    one.add_argument("--rule", metavar="ID")
    one.add_argument("--board", metavar="BOARD_ID")
    one.add_argument("--interface", metavar="ID")

    one = add(commands, "check", cmd_check, "Check the library and the project's rule files.")
    one.add_argument("--library-only", action="store_true")
    return main_parser


def execute(args):
    """Run the command. A command that writes holds the lock from its first read to its last write."""
    if not args.writes:
        return args.run(args)
    source = getattr(args, "file", None) or getattr(args, "from_", None)
    args.given = read_input(source) if source else None     # before the lock: standard input can be slow
    with WriteLock(Project.of(args).folder):
        return args.run(args)


def emit(stream, value, pretty=False):
    text = json.dumps(value, ensure_ascii=False, indent=1 if pretty else None)
    stream.buffer.write((text + "\n").encode("utf-8", "backslashreplace"))
    stream.buffer.flush()


def _older(args, argv):
    """A project of another version keeps the library and the form of its own engine. What the owner approves is written here."""
    try:
        import own
        import uixlib
    except ImportError:
        return None
    if getattr(args, "library", None) or "waiver" in argv or "set-status" in argv:
        return None
    try:
        project = uixlib.find_project(getattr(args, "design", None))
    except (uixlib.NoProject, uixlib.BadJson):
        return None
    return own.hand_over(project, "rules", argv, changes=False)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    status = 2
    try:
        for text in argv:
            text.encode("utf-8")
        args = build_parser().parse_args(argv)
        code = _older(args, argv)
        if code is not None:
            return code
        result, status = execute(args), 0
        if isinstance(result, tuple):
            result, status = result
        emit(sys.stdout, result, getattr(args, "pretty", False))
        return status
    except Fail as err:
        status = err.status
        error = {"code": err.code, "message": err.message, "hint": err.hint, "items": err.items}
    except UnicodeEncodeError:
        status = 2
        error = {"code": "E_TEXT", "message": "A text is not valid UTF-8.",
                 "hint": "Use UTF-8 in the terminal and in the files.", "items": []}
    except BrokenPipeError:
        os._exit(status)        # the reader closed the pipe; there is nobody to tell
    except OSError as err:
        status = 2
        error = {"code": "E_FILE", "message": "A file cannot be read or written: %s." % err,
                 "hint": "Check the path and the permissions.", "items": []}
    except (AttributeError, KeyError, TypeError, ValueError) as err:
        status = 2
        error = {"code": "E_SCHEMA", "message": "A file has a wrong shape: %s: %s." % (type(err).__name__, err),
                 "hint": "Run `check` to find the file.", "items": []}
    emit(sys.stderr, {"error": error})
    return status


if __name__ == "__main__":
    sys.exit(main())
