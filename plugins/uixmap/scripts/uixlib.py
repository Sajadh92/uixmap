"""Shared base of the UIX-Map engine: project lookup, files, hashes, CSS and JS scanning, approvals.

Python 3.9 standard library only. The other scripts import their common parts from here.
"""
import sys

sys.dont_write_bytecode = True

import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import stat
import time
import unicodedata
from typing import NamedTuple

ENGINE_VERSION = "0.2.0"
STATUS_WORDS = ("todo", "wip", "proposed", "approved", "stale", "retired")
BACKEND_WORDS = ("yes", "partial", "missing", "later", "changed", "done")
STRESS_WORDS = ("normal", "long", "big", "empty", "one", "many")
RTL_LANGS = {"ar", "ckb", "fa", "he", "ur", "ps", "sd", "ug", "yi", "dv"}

MARKER = ".uixmap.json"
LOCK_SECONDS = 120
_HERE = os.path.dirname(os.path.abspath(__file__))
_WRITTEN_TOP = ("dist", ".dirty")       # folders in which scripts also delete files
_SKIP_TOP = {"dist", "_engine", ".dirty", "vendor", "brand", "understanding", "backend", "look", "sketches", "migration", "reviews", "preview", "sources"}


class NoProject(Exception):
    """No .uixmap.json in the start folder or above it."""


class BadJson(Exception):
    """A JSON file that cannot be used. Has path, line and message."""

    def __init__(self, path, line, message):
        super().__init__("%s:%d %s" % (path, line, message))
        self.path = path
        self.line = line
        self.message = message


class UnsafePath(BadJson, ValueError):
    """A path to write that is a link, or that a link leads to another place.

    It is a BadJson so that every script stops with exit 2 and this message.
    """

    def __init__(self, path):
        super().__init__(path, 1, "This is a link. UIX-Map does not write through links. "
                                  "Replace it with a real file or folder.")


class LockHeld(Exception):
    """Another build holds dist/.build.lock. pid is 0 when it is not known."""

    def __init__(self, pid):
        super().__init__("another build is running (pid %s)" % (pid or "unknown"))
        self.pid = pid


# ---------------------------------------------------------------- project

class Project:
    """Immutable view of one project: root holds .uixmap.json, design is the design dir."""

    __slots__ = ("root", "design")

    def __init__(self, root, design):
        object.__setattr__(self, "root", os.path.abspath(root))
        object.__setattr__(self, "design", os.path.abspath(design))

    def __setattr__(self, name, value):
        raise AttributeError("Project cannot be changed")

    def __delattr__(self, name):
        raise AttributeError("Project cannot be changed")

    def __repr__(self):
        return "Project(root=%r, design=%r)" % (self.root, self.design)

    def path(self, *parts):
        """Absolute path inside the design dir. ValueError when the parts lead out of it."""
        full = os.path.normpath(os.path.join(self.design, *parts))
        if not _inside(full, self.design):
            raise ValueError("Path %r is outside the design folder" % "/".join(parts))
        if os.path.relpath(full, self.design).split(os.sep)[0] in _WRITTEN_TOP:
            folder = os.path.dirname(full)
            while folder != self.design and _inside(folder, self.design):
                if is_link(folder):
                    raise UnsafePath(folder)
                folder = os.path.dirname(folder)
        return full

    def rel(self, abspath):
        """Design-relative path with "/". A path outside the design dir starts with "../"."""
        full = os.path.abspath(abspath)
        base = self.design
        if not _inside(full, base):
            # The same folder can have two names, for example /tmp and /private/tmp on macOS.
            real, real_base = os.path.realpath(full), os.path.realpath(base)
            if _inside(real, real_base):
                full, base = real, real_base
        return os.path.relpath(full, base).replace(os.sep, "/")


def _inside(path, base):
    path, base = os.path.normcase(path), os.path.normcase(base)
    return path == base or path.startswith(base.rstrip(os.sep) + os.sep)


def is_link(path):
    """True for a symbolic link and for a Windows junction."""
    try:
        info = os.lstat(path)
    except (OSError, ValueError):
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == 0xA0000003     # a mount point


def check_write(path):
    """Raise UnsafePath when the path is a link, or lies behind a link inside its project.

    Links above the project folder are fine: /tmp is one on macOS. The first folder upward with
    .uixmap.json is the project, but not when it was reached through a link of another project.
    """
    here = os.path.abspath(path)
    if is_link(here):
        raise UnsafePath(here)
    found = None
    while True:
        parent = os.path.dirname(here)
        if parent == here:
            return
        here = parent
        if os.path.isfile(os.path.join(here, MARKER)):
            if found:
                raise UnsafePath(found)
            if not is_link(here):
                return
        if is_link(here):
            found = here


def find_project(start=None):
    """The project of `start` (default: current folder): the first folder upward with .uixmap.json."""
    first = os.path.abspath(start or os.getcwd())
    folder = first
    while True:
        marker = os.path.join(folder, MARKER)
        if os.path.isfile(marker):
            break
        parent = os.path.dirname(folder)
        if parent == folder:
            raise NoProject("No %s in %s or above it" % (MARKER, first))
        folder = parent
    data = read_json(marker)
    root = data.get("root") if isinstance(data, dict) else None
    design = os.path.normpath(os.path.join(folder, root)) if isinstance(root, str) and root else folder
    if design == folder or not _inside(design, folder):
        raise BadJson(marker, 1, '"root" must name a folder inside the project')
    place = design
    while place != folder:
        if is_link(place):
            raise BadJson(marker, 1, '"root" must name a real folder inside the project, not a link')
        place = os.path.dirname(place)
    return Project(folder, design)


def assets_dir():
    """Engine assets: env UIXMAP_ASSETS (tests), the pinned copy, else the plugin templates."""
    env = os.environ.get("UIXMAP_ASSETS")
    if env:
        return os.path.abspath(env)
    pinned = os.path.join(_HERE, "assets")
    return pinned if os.path.isdir(pinned) else os.path.join(os.path.dirname(_HERE), "templates", "engine")


def data_dir():
    """Engine data: the pinned copy beside this file, else the plugin data folder."""
    pinned = os.path.join(_HERE, "data")
    return pinned if os.path.isdir(pinned) else os.path.join(os.path.dirname(_HERE), "data")


# ---------------------------------------------------------------- the chosen look

def _directions(data):
    given = data.get("directions") if isinstance(data, dict) else None
    return [d for d in given if isinstance(d, dict) and isinstance(d.get("id"), str) and d["id"].strip()] if isinstance(given, list) else []


def look_seal(data, wanted, mix, page):
    """The choice holds for what was shown: the direction, those a part is taken from, and the page that draws them."""
    names = {wanted} | {v for v in (mix if isinstance(mix, dict) else {}).values() if isinstance(v, str)}
    shown = [[d for d in _directions(data) if d["id"] in names], page]
    return sha256_bytes(json.dumps(shown, ensure_ascii=False, sort_keys=True).encode("utf-8"))[:16]


ART = "look/art.json"


def art_ideas(project):
    """The ideas that the look of this project must carry through (look/art.json), or [] when it is quiet or nobody wrote them."""
    try:
        data = read_json(project.path(*ART.split("/")))
    except (OSError, BadJson):
        return []
    ideas = data.get("ideas") if isinstance(data, dict) else None
    return [one for one in ideas if isinstance(one, dict)] if isinstance(ideas, list) else []


def look_chosen(data, page):
    """The direction of look/look.json that the owner chose, or None when there is none or it changed since."""
    choice = data.get("choice") if isinstance(data, dict) else None
    choice = choice if isinstance(choice, dict) else {}
    one = next((d for d in _directions(data) if d["id"] == choice.get("direction")), None)
    return one if one and choice.get("sha") == look_seal(data, one["id"], choice.get("mix"), page) else None


# ---------------------------------------------------------------- files and hashes

def _no_constant(name):
    raise ValueError("%s is not JSON" % name)


def _parse_json(raw, path):
    try:
        return json.loads(raw.decode("utf-8-sig"), parse_constant=_no_constant)
    except UnicodeDecodeError as err:
        raise BadJson(path, raw.count(b"\n", 0, err.start) + 1, "not UTF-8 text") from None
    except json.JSONDecodeError as err:
        raise BadJson(path, err.lineno, err.msg) from None
    except ValueError as err:
        raise BadJson(path, 1, str(err)) from None


def read_json(path):
    """Parsed JSON. BadJson when it cannot be parsed; a missing file is a normal OSError."""
    with open(path, "rb") as fh:
        return _parse_json(fh.read(), path)


def _replace(source, target):
    # On Windows a virus scanner or an open reader can hold the target for a moment.
    for wait in (0.02, 0.05, 0.1, 0.2, None):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if os.name != "nt" or wait is None:
                raise
            time.sleep(wait)


def write_text(path, text):
    """Write UTF-8 text in one step: a temp file in the same folder, then os.replace.

    UnsafePath when the target is a link or lies behind one inside the project.
    """
    raw = text.encode("utf-8")
    path = os.path.abspath(path)
    check_write(path)
    folder, name = os.path.split(path)
    os.makedirs(folder, exist_ok=True)
    temp = os.path.join(folder, ".%s.%d.%s.tmp" % (name[:80], os.getpid(), os.urandom(4).hex()))
    try:
        with open(temp, "xb") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        if os.path.exists(path):
            shutil.copymode(path, temp)
        _replace(temp, path)
    except BaseException:
        try:
            os.unlink(temp)
        except OSError:
            pass
        raise


def write_json(path, obj):
    """Write JSON: indent 2, real characters, keys in their own order, newline at the end."""
    write_text(path, json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def script_json(obj):
    """Compact JSON that is safe inside a <script> element: no raw <, >, &, U+2028 or U+2029."""
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    for char in "<>&\u2028\u2029":
        text = text.replace(char, "\\u%04x" % ord(char))
    return text


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def group_hash(mapping):
    """One hash for a map of rel path -> sha256, the same for any key order."""
    lines = ["%s\0%s\n" % (rel, mapping[rel]) for rel in sorted(mapping)]
    return sha256_bytes("".join(lines).encode("utf-8"))


class Reader:
    """Reads design files and records every read and lookup in `inputs`.

    A file read is recorded as rel -> sha256. A lookup is recorded as rel + "/?" ->
    "0" (not there), "1" (there), or a hash of the names when the folder was listed.
    """

    def __init__(self, project):
        self.project = project
        self.inputs = {}

    def _locate(self, rel):
        full = self.project.path(*rel.split("/"))
        return full, self.project.rel(full)

    def bytes(self, rel):
        full, key = self._locate(rel)
        try:
            with open(full, "rb") as fh:
                raw = fh.read()
        except FileNotFoundError:
            self.inputs[key + "/?"] = "0"
            raise
        self.inputs[key] = sha256_bytes(raw)
        return raw

    def text(self, rel):
        return self.bytes(rel).decode("utf-8-sig").replace("\r\n", "\n")

    def json(self, rel):
        return _parse_json(self.bytes(rel), rel)

    def exists(self, rel):
        full, key = self._locate(rel)
        found = os.path.exists(full)
        # A listing hash already says "there" and says more, so it is kept.
        if not found or len(self.inputs.get(key + "/?", "")) < 2:
            self.inputs[key + "/?"] = "1" if found else "0"
        return found

    def listdir(self, rel):
        """Sorted names in a folder without dot names; [] when the folder is not there."""
        full, key = self._locate(rel)
        if not os.path.isdir(full):
            self.exists(rel)
            return []
        names = sorted(n for n in os.listdir(full) if not n.startswith(".") and n != "__pycache__")
        self.inputs[key + "/?"] = sha256_bytes("".join(n + "\n" for n in names).encode("utf-8"))
        return names


def process_is_gone(pid):
    """True only when it is certain that no process on this computer has this id."""
    if pid <= 0:
        return False
    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except (OSError, OverflowError):
            pass
        return False
    # os.kill(pid, 0) would send Ctrl+C on Windows, so the system is asked for the process.
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)         # only the right to ask
        if not handle:
            return ctypes.get_last_error() == 87                # no process has this id
        try:
            code = wintypes.DWORD()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value != 259   # still active
        finally:
            kernel.CloseHandle(handle)
    except (ImportError, AttributeError, OSError, ctypes.ArgumentError):
        return False


def _host():
    """A short name of this computer: a process id says nothing about the processes of another one."""
    return sha256_bytes(platform.node().encode("utf-8", "replace"))[:12]


class BuildLock:
    """`with BuildLock(project):` holds dist/.build.lock; raises LockHeld when another build has it.

    The file holds "<pid> <unix time> <computer>". A lock is taken over once when its process on
    this computer is gone, or when it is older than LOCK_SECONDS.
    """

    def __init__(self, project):
        self.path = project.path("dist", ".build.lock")
        self._mine = None

    def _read(self):
        """(content, pid, whether a dead build left it), or None when the lock is gone."""
        try:
            with open(self.path, "rb") as fh:
                raw = fh.read()
            stamp = os.path.getmtime(self.path)
        except FileNotFoundError:
            return None
        pid, host = 0, b""
        try:
            first, second, *rest = raw.split()
            pid, stamp = int(first), float(second)
            host = rest[0] if rest else b""
        except ValueError:
            pass    # just created and still empty, or damaged: the file time decides
        gone = host == _host().encode("ascii") and process_is_gone(pid)
        return raw, pid, gone or abs(time.time() - stamp) >= LOCK_SECONDS

    def _create(self):
        raw = ("%d %.3f %s\n" % (os.getpid(), time.time(), _host())).encode("ascii")
        try:
            handle = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o644)
        except FileExistsError:
            return False
        try:
            os.write(handle, raw)
        finally:
            os.close(handle)
        self._mine = raw
        return True

    def _remove(self, raw):
        """Remove the lock with this content. A newer lock that came in between is put back."""
        aside = "%s.%d.%s" % (self.path, os.getpid(), os.urandom(4).hex())
        try:
            os.rename(self.path, aside)
        except (FileNotFoundError, PermissionError):
            return
        try:
            with open(aside, "rb") as fh:
                newer = fh.read() != raw
            if newer and not os.path.exists(self.path):
                os.rename(aside, self.path)
                return
        except OSError:
            pass
        try:
            os.unlink(aside)
        except OSError:
            pass

    def __enter__(self):
        check_write(self.path)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        if self._create():
            return self
        held = self._read()
        if held and not held[2]:
            raise LockHeld(held[1])
        if held:
            self._remove(held[0])
        if self._create():
            return self
        held = self._read()
        raise LockHeld(held[1] if held else 0)

    def __exit__(self, *_exc):
        held = self._read()
        if held and held[0] == self._mine:
            try:
                os.unlink(self.path)
            except FileNotFoundError:
                pass
        self._mine = None
        return False


# ---------------------------------------------------------------- names and findings

def board_stem(board_id):
    return board_id.replace("/", "--")


def board_file(board):
    return "index.html" if board.get("kind") == "index" else board_stem(board["id"]) + ".html"


def lang_dir(lang_id, config):
    """"rtl" or "ltr": from config langs[].dir, else from the language code."""
    for lang in (config or {}).get("langs") or []:
        if lang.get("id") == lang_id and lang.get("dir") in ("ltr", "rtl"):
            return lang["dir"]
    return "rtl" if re.split("[-_]", lang_id.lower())[0] in RTL_LANGS else "ltr"


class Finding(NamedTuple):
    check: str
    level: str      # "error" or "warning"
    path: str
    line: int       # 0 when there is no line
    message: str
    board: str = ""     # "" = shared


# Boards that draw no part of the product. A fault in its tokens or parts is a fault of the boards that show them.
NO_PARTS, PARTS = ("brand", "texts", "flows"), ("tokens/", "components/", "templates/", "pages/")


def concerns(finding, board):
    """True when a finding counts for this board: its own ones, and the shared ones that it shows."""
    if finding.board:
        return finding.board == board["id"]
    return not (board.get("kind") in NO_PARTS and finding.path.startswith(PARTS))


UPGRADE = "upgrade.json"        # written by upgrade.py: what only the new version asks for


def upgrade_of(project):
    try:
        data = read_json(project.path(UPGRADE))
    except (FileNotFoundError, BadJson):
        return {}
    return data if isinstance(data, dict) else {}


def for_later(project, findings):
    """The same findings, where an error that came with a new version of UIX-Map, and not with the work, is a warning.

    Each one counts once: the same mistake made again is an error.
    """
    waiting = [(r.get("check"), r.get("path"), r.get("message")) for r in upgrade_of(project).get("later") or [] if isinstance(r, dict)]
    out = []
    for f in findings:
        key = (f.check, f.path, f.message)
        if f.level == "error" and key in waiting:
            waiting.remove(key)
            f = f._replace(level="warning")
        out.append(f)
    return out


def format_finding(f):
    where = "%s:%d" % (f.path, f.line) if f.line else f.path
    return "%s %s %s %s" % (f.check, f.level, where, f.message)


# ---------------------------------------------------------------- CSS and JS scanning

_SPACE = " \t\r\n\f"


def _blank(text):
    """Spaces in place of the text; line ends stay, so lines and columns do not move."""
    return "".join(c if c in "\r\n" else " " for c in text)


def _string_end(text, i):
    """Index after the string that starts at i. An open string ends before its line end."""
    quote, n = text[i], len(text)
    i += 1
    while i < n:
        c = text[i]
        if c == "\\":
            i += 3 if text[i + 1:i + 3] == "\r\n" else 2
        elif c == quote:
            return i + 1
        elif c == "\n":
            return i
        else:
            i += 1
    return n


def _css_step(text, i):
    """Index after the CSS unit at i: a comment, string, url(), escape or one character."""
    c = text[i]
    if c == "/" and text.startswith("/*", i):
        end = text.find("*/", i + 2)
        return len(text) if end < 0 else end + 2
    if c in "\"'":
        return _string_end(text, i)
    if c == "\\":
        return min(i + 2, len(text))
    if c in "uU" and text[i:i + 4].lower() == "url(":
        if i and (text[i - 1].isalnum() or text[i - 1] in "-_"):
            return i + 1
        j = i + 4
        while j < len(text) and text[j] in _SPACE:
            j += 1
        if j < len(text) and text[j] in "\"'":
            return i + 1
        while j < len(text) and text[j] not in ")\n":
            j += 2 if text[j] == "\\" else 1
        return min(j + 1, len(text)) if text[j:j + 1] == ")" else min(j, len(text))
    return i + 1


def strip_css_comments(text):
    """CSS with every comment turned into spaces. Strings, lines and columns stay."""
    out, i = [], 0
    while i < len(text):
        end = _css_step(text, i)
        part = text[i:end]
        out.append(_blank(part) if part.startswith("/*") else part)
        i = end
    return "".join(out)


def _squash(text):
    """One space for each run of white space, outside strings."""
    out, i = [], 0
    while i < len(text):
        end = _css_step(text, i)
        part = text[i:end]
        if part in _SPACE:
            if out and out[-1] != " ":
                out.append(" ")
        else:
            out.append(part)
        i = end
    return "".join(out).strip(" ")


def _split_commas(text):
    parts, depth, start, i = [], 0, 0, 0
    while i < len(text):
        end = _css_step(text, i)
        c = text[i:end]
        if c in ("(", "["):
            depth += 1
        elif c in (")", "]"):
            depth -= 1
        elif c == "," and depth <= 0:
            parts.append(text[start:i].strip())
            start = end
        i = end
    parts.append(text[start:].strip())
    return parts


def _nest(parent, child):
    """Full selector of a nested rule: "&" is the parent, else the parent comes first."""
    out = []
    for up in _split_commas(parent):
        for one in _split_commas(child):
            text, i, seen = [], 0, False
            while i < len(one):
                end = _css_step(one, i)
                part = one[i:end]
                seen = seen or part == "&"
                text.append(up if part == "&" else part)
                i = end
            out.append("".join(text) if seen else up + " " + one)
    return ", ".join(out)


def css_rules(text):
    """Yield (selector, [(prop, value, line)], at_rule_stack, line) in source order.

    at_rule_stack is a list from the outside in, such as ["@media (min-width: 640px)"].
    A block such as @font-face or @page has its own name as the selector. Rules inside
    @keyframes have the step ("from", "50%") as the selector. Nested rules get their full
    selector. Property names are lower case, custom properties are kept as written.
    Statements without a block (@import, @charset) are not yielded.
    """
    text = strip_css_comments(text)
    rules = []      # [selector, declarations, stack, line, is group]
    blocks = []     # open blocks: (index in rules, parent selector or None, stack for children)
    start, line, i, n = 0, 1, 0, len(text)
    start_line = 1
    depth = 0       # open ( and [ in the current item
    braces = 0      # open { inside a custom property value

    def close_item(end):
        item = text[start:end]
        colon = item.find(":")
        if not blocks or colon < 1 or item.lstrip().startswith("@"):
            return
        prop = item[:colon].strip()
        if not prop.startswith("--"):
            prop = prop.lower()
        rules[blocks[-1][0]][1].append((prop, _squash(item[colon + 1:]), start_line))

    while i < n:
        c = text[i]
        if start == i and c in _SPACE:
            start = i + 1
            line += c == "\n"
            start_line = line
            i += 1
            continue
        end = _css_step(text, i)
        if end - i > 1:
            pass
        elif c in "([":
            depth += 1
        elif c in ")]":
            depth = max(0, depth - 1)
        elif c == "{" and blocks and text.startswith("--", start) and ":" in text[start:i]:
            braces += 1
        elif c == "}" and braces:
            braces -= 1
        elif c == "{" and not depth:
            head = _squash(text[start:i])
            parent, stack = (blocks[-1][1], blocks[-1][2]) if blocks else (None, [])
            if head.startswith("@"):
                rules.append([parent or head, [], stack + [head] if parent else stack, start_line, True])
                blocks.append((len(rules) - 1, parent, stack + [head]))
            else:
                full = _nest(parent, head) if parent else head
                rules.append([full, [], stack, start_line, False])
                blocks.append((len(rules) - 1, full, stack))
            start = end
        elif c == "}" or (c == ";" and not depth and not braces):
            close_item(i)
            if c == "}" and blocks:
                blocks.pop()
            start, depth = end, 0
        line += text.count("\n", i, end)
        if start == end:
            start_line = line
        i = end
    close_item(n)
    for selector, declarations, stack, at, group in rules:
        if declarations or not group:
            yield selector, declarations, list(stack), at


_REGEX_BEFORE = set("(,=:[!&|?{};+-*%~^<>")
_REGEX_WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else",
                "do", "instanceof", "yield", "await"}


def _regex_end(text, i):
    """Index of the closing "/" of the regular expression at i, or -1 when it is a division."""
    in_class, j = False, i + 1
    while j < len(text) and text[j] != "\n":
        c = text[j]
        if c == "\\":
            j += 1
        elif c == "[":
            in_class = True
        elif c == "]":
            in_class = False
        elif c == "/" and not in_class:
            return j
        j += 1
    return -1


def _regex_can_start(parts):
    """True when a "/" after these code parts starts a regular expression and is not a division."""
    last = len(parts)
    while last and parts[last - 1].isspace():
        last -= 1
    code = "".join(parts[max(0, last - 12):last])
    if not code:
        return True
    if code.endswith(("++", "--")):
        return False
    if code[-1] in _REGEX_BEFORE:
        return True
    word = re.search(r"(?<![\w$.])[a-z]+$", code)
    return bool(word) and word.group() in _REGEX_WORDS


def strip_js_strings_comments(text):
    """JS with comments and the inside of strings and regular expressions turned into spaces.

    Quotes stay, and so does the code inside ${...}. Lines and columns do not move.
    """
    out, i, n = [], 0, len(text)
    holes = []      # one brace count for each open ${ }
    in_template = False
    while i < n:
        c = text[i]
        if in_template:
            if c == "\\":
                out.append(_blank(text[i:i + 2]))
                i += 2
            elif c == "`":
                out.append(c)
                in_template = False
                i += 1
            elif text.startswith("${", i):
                out.append("${")
                holes.append(0)
                in_template = False
                i += 2
            else:
                out.append(_blank(c))
                i += 1
            continue
        end = i + 1
        part = c
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end < 0 else end
            part = _blank(text[i:end])
        elif text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end < 0 else end + 2
            part = _blank(text[i:end])
        elif c in "\"'":
            end = _string_end(text, i)
            closed = end - i > 1 and text[end - 1] == c
            part = c + _blank(text[i + 1:end - 1] if closed else text[i + 1:end]) + (c if closed else "")
        elif c == "`":
            in_template = True
        elif c == "/" and _regex_can_start(out):
            close = _regex_end(text, i)
            if close > 0:
                end = close + 1
                part = "/" + _blank(text[i + 1:close]) + "/"
        elif c == "{" and holes:
            holes[-1] += 1
        elif c == "}" and holes:
            if holes[-1]:
                holes[-1] -= 1
            else:
                holes.pop()
                in_template = True
        out.append(part)
        i = end
    return "".join(out)


def iter_source_files(project, exts):
    """Design-relative paths of the source files with one of these extensions, in a fixed order.

    exts: (".css", ".html"), one extension, or None for every file. Generated and outside folders
    at the top of the design dir, dot names and links to folders are left out.
    """
    if isinstance(exts, str):
        exts = (exts,)
    wanted = None if exts is None else tuple("." + e.lower().lstrip(".") for e in exts)
    for folder, dirs, files in os.walk(project.design):
        top = folder == project.design
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__"
                         and not (top and d in _SKIP_TOP))
        for name in sorted(files):
            if not name.startswith(".") and (wanted is None or name.lower().endswith(wanted)):
                yield project.rel(os.path.join(folder, name))


# ---------------------------------------------------------------- colour text

def rgba_from_hex(s):
    """(r, g, b, a) from "#rrggbb" or "#rrggbbaa". ValueError for anything else."""
    if not isinstance(s, str) or not re.fullmatch(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", s):
        raise ValueError("%r is not #rrggbb or #rrggbbaa" % (s,))
    r, g, b, a = bytes.fromhex((s[1:] + "ff")[:8])
    return r, g, b, a


def hex_from_rgba(t):
    """"#rrggbb" when alpha is 255, else "#rrggbbaa"."""
    values = tuple(t)
    if len(values) not in (3, 4) or any(not isinstance(v, int) or not 0 <= v <= 255 for v in values):
        raise ValueError("%r is not (r, g, b, a) with whole numbers from 0 to 255" % (t,))
    if len(values) == 4 and values[3] == 255:
        values = values[:3]
    return "#" + bytes(values).hex()


# ---------------------------------------------------------------- approvals

def _plain(text):
    """Text for comparing names: Unicode form, case and white space do not count."""
    folded = unicodedata.normalize("NFKC", unicodedata.normalize("NFKC", text).casefold())
    return " ".join(folded.split())


def _latin(char):
    return char.isalnum() and ord(char) < 0x250


def _names(sentence, name):
    """True when the sentence holds the name.

    A Latin name must stand alone: "app" is not in "approved" and not in "app-two". Other scripts
    may join a prefix to the name, as Arabic does, so there any place counts.
    """
    at = sentence.find(name)
    while at >= 0:
        before, after = sentence[:at][-2:], sentence[at + len(name):][:2]
        joined = _latin(name[0]) and before and (
            _latin(before[-1]) or (len(before) == 2 and before[1] in "-_" and _latin(before[0])))
        joined = joined or (_latin(name[-1]) and after and (
            _latin(after[0]) or (len(after) == 2 and after[0] in "-_" and _latin(after[1]))))
        if not joined:
            return True
        at = sentence.find(name, at + 1)
    return False


def _find_entry(project, rel, key, wanted):
    try:
        data = read_json(project.path(rel))
    except FileNotFoundError:
        return {}
    rows = data.get(key) if isinstance(data, dict) else None
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and row.get("id") == wanted:
            return row
    return {}


def names_for(project, id):
    """Every string an approval sentence may use to name this id.

    "understanding/<interface>": the interface id and its display names. A board: its full id,
    its NN-slug and its title in every language.
    """
    head, _, tail = id.partition("/")
    if head == "understanding":
        entry = _find_entry(project, "interfaces.json", "interfaces", tail)
        more = entry.get("names")
        names = [tail, entry.get("name")] + (list(more.values()) if isinstance(more, dict) else [])
    else:
        entry = _find_entry(project, "boards.json", "boards", id)
        more = entry.get("titles")
        names = [id, tail, entry.get("title")] + (list(more.values()) if isinstance(more, dict) else [])
    names = [n for n in names if isinstance(n, str) and len(_plain(n)) >= 2]
    return list(dict.fromkeys(names))


def consented(approved):
    """True when a record holds what a yes leaves behind: the owner's words (before 0.2), or the mark of their reply."""
    if not isinstance(approved, dict):
        return False
    words, said = approved.get("words"), approved.get("said")
    known = isinstance(said, dict) and re.fullmatch(r"[0-9a-f]{64}", str(said.get("sha256") or "")) and said.get("at")
    return bool(approved.get("date") and (known or isinstance(words, str) and words.strip()))


def changed_group(entry, sha, groups):
    """The first group of files that is not what was approved, or None. The tool around the design does not count.

    An entry from before 0.2 has the whole engine in "engine", with the bar and the pages of UIX-Map itself, so there that
    group cannot tell whether the design changed. A new version of UIX-Map is no reason to ask for every approval again.
    """
    if entry.get("sha256") == sha:
        return None
    then, now = entry.get("groups"), groups
    if not isinstance(then, dict) or not isinstance(now, dict):
        return "own"
    names = ("engine", "tokens", "shared", "own") if entry.get("v") == 2 else ("tokens", "shared", "own")
    return next((name for name in names if then.get(name) != now.get(name)), None)


def approval(project, approvals, id, current_sha, groups=None):
    """The valid approval of this id, or None.

    approvals: the content of approvals.json, or its list. Only the newest (last) entry of the id
    counts. It is valid when it is for the current content, and holds a yes that was about this id.
    """
    rows = approvals.get("approvals") if isinstance(approvals, dict) else approvals
    mine = [r for r in rows or [] if isinstance(r, dict) and r.get("id") == id]
    if not mine or not current_sha or changed_group(mine[-1], current_sha, groups):
        return None
    words = mine[-1].get("words")
    if isinstance(mine[-1].get("said"), dict):
        return mine[-1] if consented(mine[-1]) else None
    if not isinstance(words, str):
        return None
    sentence = _plain(words)
    return mine[-1] if any(_names(sentence, _plain(n)) for n in names_for(project, id)) else None


def understanding_hash(project, interface):
    """sha256 over the .md bytes, then the .profile.json bytes. None when one of them is missing."""
    digest = hashlib.sha256()
    for tail in (".md", ".profile.json"):
        try:
            with open(project.path("understanding", interface + tail), "rb") as fh:
                digest.update(fh.read())
        except FileNotFoundError:
            return None
    return digest.hexdigest()


# ---------------------------------------------------------------- time

# ---------------------------------------------------------------- the written text of a board

TEXT_FACTS = ("why", "figures", "never", "everyone", "server", "try")


def show_target(text):
    """"submit on list/empty, role=owner" -> {"part", "screen", "state", "device", "ax"}: what "See it on the screen" opens."""
    first, _, rest = text.partition(",")
    part, _, place = first.partition(" on ")
    screen, _, state = place.strip().partition("/")
    show = {"part": part.strip(), "screen": screen.strip(), "state": state.strip()}
    for pair in rest.split(","):
        key, _, value = (one.strip() for one in pair.partition("="))
        if key == "device":
            show["device"] = value
        elif key and value:
            show.setdefault("ax", {})[key] = value
    return {key: value for key, value in show.items() if value}


def read_board_text(text):
    """(the parts of a text.<lang>.md, [(line, fault)]).

    {"intro", "sections": [{"id", "title", "line", "items"}]}. An item is a point {"code", "title", "text", "facts", "source",
    "show"} or a table {"table": [[heads], [cells], ...]}. The words before the first ## are the line of the page head.
    """
    out, faults, section, point, table = {"intro": "", "sections": []}, [], None, None, None
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|"):
            table = None
        if not line or line.startswith("<!--"):
            if point and not line:
                point["_open"] = False
            continue
        if line.startswith("### "):
            if not section:
                faults.append((number, "a point stands before the first section (## CODE | Title | line)"))
                continue
            point = {"code": "%s%d" % (section["code"], section["count"] + 1), "title": line[4:].strip(), "text": [], "facts": [],
                     "source": "", "_open": False}
            section["count"] += 1
            section["items"].append(point)
        elif line.startswith("## "):
            words = [one.strip() for one in line[3:].split("|")]
            if len(words) < 2 or not re.fullmatch(r"[A-Z][A-Z0-9]{0,5}", words[0]) or not words[1]:
                faults.append((number, "a section is written ## CODE | Title | one line, with a code of 1 to 6 capital letters"))
                words = ["X", words[-1]]
            if words[0] in [one["code"] for one in out["sections"]]:
                faults.append((number, "the code %s is there twice" % words[0]))
            section = {"code": words[0], "id": words[0].lower(), "title": words[1], "line": words[2] if len(words) > 2 else "", "items": [], "count": 0}
            out["sections"].append(section)
            point = None
        elif line.startswith("|"):
            if not section:
                faults.append((number, "a table stands before the first section"))
                continue
            cells = [one.strip().replace("\\|", "|") for one in re.split(r"(?<!\\)\|", line.strip("|"))]
            if all(re.fullmatch(r":?-+:?", one) for one in cells):
                continue
            if table is None:
                table, point = [], None
                section["items"].append({"table": table})
            elif len(cells) != len(table[0]):
                faults.append((number, "this row has %d cells and the table has %d" % (len(cells), len(table[0]))))
                cells = (cells + [""] * len(table[0]))[:len(table[0])]
            table.append(cells)
        elif not section:
            out["intro"] = (out["intro"] + " " + line).strip()
        elif not point:
            faults.append((number, "this line belongs to no point. Start a point with ###"))
        else:
            fact = re.match(r"- ([a-z]+):\s*(.*)", line)
            if fact and fact[1] in TEXT_FACTS:
                point["facts"].append([fact[1], fact[2]])
            elif fact and fact[1] == "source":
                point["source"] = fact[2]
            elif fact and fact[1] == "show":
                point["show"] = show_target(fact[2])
            elif fact:
                faults.append((number, '"%s:" is not one of: %s, source, show' % (fact[1], ", ".join(TEXT_FACTS))))
            elif raw[:1] in " \t" and point["facts"] and not point["_open"]:
                point["facts"][-1][1] += " " + line
            elif point["_open"]:
                point["text"][-1] += " " + line
            else:
                point["text"].append(line)
                point["_open"] = True
    for part in out["sections"]:
        part["count"] = len(part["items"])
        for item in part["items"]:
            item.pop("_open", None)
        del part["count"]
    return out, faults


def now_iso():
    """UTC time as "2026-01-01T00:00:00Z". Env UIXMAP_NOW comes first, so tests are stable."""
    fixed = os.environ.get("UIXMAP_NOW")
    return fixed or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today():
    return now_iso()[:10]
