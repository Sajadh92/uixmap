#!/usr/bin/env python3
"""The gates of a board: script results, review files, one result; and what the agent runs cost.

    gates.py scripts --board ID --set name=code [--set name=code ...]
    gates.py collect --board ID
    gates.py check   --board ID
    gates.py finding --board ID --by BY --n K --state fixed|waived --note TEXT [--exception ID]
    gates.py review save --board ID --by BY --build HASH --from FILE|-
    gates.py rounds  --board ID [--more N --said "WORDS"]    one more round, or show it now
    gates.py status
    gates.py cost add --board ID --agent NAME --tokens-in N --tokens-out N [--model NAME] [--source abofles]
    gates.py cost report [--board ID]
    gates.py cost hook                      reads the JSON of a SubagentStop hook; always exit 0, prints nothing
    gates.py budget set [--runs N] [--tokens N] [--per-board-runs N] [--price MODEL=IN,OUT] --said "WORDS"
    gates.py budget check [--board ID]

Every command takes --project DIR; all but `cost hook` take --json. Exit codes: 0 ok, 1 the board fails or
is incomplete, 2 bad input, 3 a limit is reached (rounds: stop correcting and show the board). This script records and counts. It never approves a board.
Python 3.9 standard library only. No network.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import importlib
import json
import os
import re
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uixlib

SCRIPT_GATES = ("build", "check", "baseboards", "tokens", "rules", "backend")
MAIN_REVIEWERS = ("uixmap-reviewer", "abofles-uiux")        # one of them must have reviewed this build
LOOK_REVIEWERS = ("uixmap-style-reviewer", "abofles-uiux")   # and one of them must have been asked about the look
LANGUAGE_REVIEWER = "uixmap-language-reviewer"               # needed as soon as the project has a voice card
ART_REVIEWER = "uixmap-art-reviewer"                         # needed when look/art.json names an idea
DRAWN = ("system", "brand", "screens")                       # the kinds of board that show the look of the product
REVIEWERS = MAIN_REVIEWERS + ("uixmap-style-reviewer", ART_REVIEWER, LANGUAGE_REVIEWER, "abofles-qa", "better-design", "uixmap-backend")
LEVELS = ("critical", "high", "medium", "low")
SERIOUS = LEVELS[:2]
NAME = re.compile(r"[a-z][a-z0-9-]*")
RULE_ID = re.compile(r"[A-Z][A-Z0-9-]*[0-9]+")
HEADER = re.compile(r"# uixmap-review v1 by=(\S+) build=([0-9a-f]+) date=\d{4}-\d\d-\d\d\s*")
ORIGINAL = "--- original ---"       # below it stands the helper's own text, which is not read

REPORT_HEAD = re.compile(r"(?:uixmap|UIX-Map) self-check\s+\S+\s+(\S+)\s+\S+\s+build\s+([0-9a-f]+)\s")      # "Copy result" of a board
REPORT_TOTAL = re.compile(r"^total: (\d+) issues, (\d+) of (\d+) frames answered\s*$", re.M)
REPORT_OPEN = re.compile(r"^not measured: (\d+)\s*$", re.M)
REPORT_BYTES, PICTURES = 4 * 1024 * 1024, (".png", ".jpg", ".jpeg", ".webp")

LEDGER, BUDGET = "costs/ledger.jsonl", "costs/budget.json"
TOKEN_KEYS = {"in": "input_tokens", "out": "output_tokens", "cache_read": "cache_read_input_tokens",
              "cache_write": "cache_creation_input_tokens"}
LIMITS = ("runs", "tokens", "per_board_runs")
READ_SECONDS, READ_BYTES = 2.0, 20 * 1024 * 1024            # how much of a transcript the hook reads
LOCK_WAIT, LEDGER_WAIT = 10.0, 3.0


class GateError(Exception):
    """Bad input: exit 2, nothing written."""


class Lock(uixlib.BuildLock):
    """`with Lock(project, "reviews"):` one writer at a time in that folder. Waits, then raises LockHeld."""

    def __init__(self, project, folder, wait=LOCK_WAIT):
        super().__init__(project)
        self.path, self.wait = project.path(folder, ".lock"), wait

    def __enter__(self):
        end = time.monotonic() + self.wait
        while True:
            try:
                return super().__enter__()
            except (uixlib.LockHeld, PermissionError):      # PermissionError: Windows, a lock being deleted
                if time.monotonic() >= end:
                    raise
            time.sleep(0.05)


# ---------------------------------------------------------------- the project

def _table(value):
    return value if isinstance(value, dict) else {}


def _rows(value):
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def _json(project, rel):
    """The object in a project file, {} when there is no such file. BadJson when it is broken."""
    try:
        return _table(uixlib.read_json(project.path(rel)))
    except FileNotFoundError:
        return {}


def _filled(value):
    return isinstance(value, str) and len(value.strip()) >= 3


def boards_of(project):
    return {b["id"]: b for b in _rows(_json(project, "boards.json").get("boards")) if isinstance(b.get("id"), str)}


def need_board(project, board):
    if board not in boards_of(project):
        raise GateError("Board \"%s\" is not in boards.json." % board)
    return board


def board_hash(project, board):
    """The hash of the last build of this board, or None when it was never built."""
    entry = _table(_json(project, "dist/.manifest.json").get("boards")).get(board)
    return _table(entry).get("hash")


# ---------------------------------------------------------------- review files

def parse_review(text, by, board):
    """The review in one .md file. ValueError with the line when it does not have the agreed form."""
    lines = text.split("\n")
    header = HEADER.fullmatch(lines[0])
    if not header:
        raise ValueError("line 1: expected \"# uixmap-review v1 by=<name> build=<hash> date=<YYYY-MM-DD>\"")
    if header.group(1) != by:
        raise ValueError("line 1: by=%s, but the file is named %s.md" % (header.group(1), by))
    found = {"by": by, "build": header.group(2), "status": "done", "seen_in_browser": False, "verdict": None,
             "findings": None}
    inside = False
    for number, line in enumerate(lines[1:], 2):
        line = line.strip()
        if line == ORIGINAL:
            break
        key, _, value = line.partition(":")
        value = value.strip()
        if key == "FINDINGS":
            inside, found["findings"] = True, []
        elif key == "VERDICT":
            inside = False
            if value not in ("pass", "fail"):
                raise ValueError("line %d: VERDICT is pass or fail" % number)
            found["verdict"] = value
        elif inside:
            if line and line != "- none":
                found["findings"].append(_finding(line, number))
        elif key == "STATUS":
            if value not in ("done", "partial"):
                raise ValueError("line %d: STATUS is done or partial" % number)
            found["status"] = value
        elif key == "BOARD" and value != board:
            raise ValueError("line %d: this review is about %s" % (number, value))
        elif key == "SEEN IN BROWSER":
            found["seen_in_browser"] = value == "yes"
    for name in ("findings", "verdict"):
        if found[name] is None:
            raise ValueError("there is no %s line" % name.upper())
    return found


def _finding(line, number):
    parts = [part.strip() for part in line[1:].split(" | ")]
    if not line.startswith("- ") or len(parts) < 5 or parts[0] not in LEVELS or not all(parts[1:]) \
            or not parts[-1].startswith("fix:"):
        raise ValueError("line %d: expected \"- <critical|high|medium|low> | <rule id or gate> | <what> | "
                         "<path>:<line> | fix: <one line>\"" % number)
    return {"level": parts[0], "gate": parts[1], "what": " | ".join(parts[2:-2]), "where": parts[-2],
            "fix": parts[-1][4:].strip(), "state": "open"}


ASKED = {"STATUS": "done or partial", "BOARD": "the id of the board", "SEEN IN BROWSER": "yes or no",
         "FINDINGS": "one line for each finding below it, or - none", "VERDICT": "pass or fail"}


def check_reply(text, by, board, build):
    """(the text to save, the review in it). GateError when a line is missing, double, wrong or in the wrong place.

    Nothing is filled in: only the first line, which the reviewer cannot know, is added when it is not there.
    """
    text = text.replace("\r\n", "\n").strip("\n") + "\n"
    if not text.strip():
        raise GateError("Not saved: the reply is empty.")
    added = not text.startswith("# uixmap-review")
    if added:
        text = "# uixmap-review v1 by=%s build=%s date=%s\n%s" % (by, build, uixlib.today(), text)
    lines = [line.strip() for line in text.split("\n")]
    lines = lines[:lines.index(ORIGINAL)] if ORIGINAL in lines else lines
    inside = False
    for number, line in enumerate(lines, 0 if added else 1):
        key = line.partition(":")[0]
        inside = key == "FINDINGS" if key in ("FINDINGS", "VERDICT") else inside
        if not inside and re.match(r"- (?:%s) \|" % "|".join(LEVELS), line):
            raise GateError("Not saved: line %d is a finding, but it does not stand below FINDINGS:." % number)
    for key, form in ASKED.items():
        count = sum(line.startswith(key + ":") for line in lines)
        if count != 1:
            raise GateError("Not saved: there are %d lines \"%s:\"; exactly one is needed (%s)." % (count, key, form)
                            if count else "Not saved: there is no line \"%s:\" (%s)." % (key, form))
    seen = next(line for line in lines if line.startswith("SEEN IN BROWSER:")).partition(":")[2].strip()
    if seen not in ("yes", "no"):
        raise GateError("Not saved: SEEN IN BROWSER is yes or no.")
    try:
        found = parse_review(text, by, board)
    except ValueError as err:           # its line numbers count the first line that was added here
        raise GateError("Not saved: %s." % re.sub(
            r"^line (\d+)", lambda m: "line %d" % (int(m.group(1)) - added), str(err))) from None
    if found["build"] != build:
        raise GateError("Not saved: the reply is about another build. The board has %s now, so send it to the reviewer again."
                        % build)
    return text, found


def read_reviews(project, board):
    """(reviews, unreadable) from reviews/<stem>/*.md."""
    folder = project.path("reviews", uixlib.board_stem(board))
    good, bad = [], []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        by, tail = os.path.splitext(name)
        if tail != ".md" or name.startswith("."):
            continue
        try:
            if not NAME.fullmatch(by):
                raise ValueError("the file name must be small letters, digits and -")
            with open(os.path.join(folder, name), encoding="utf-8-sig") as fh:
                good.append(parse_review(fh.read(), by, board))
        except ValueError as err:           # UnicodeDecodeError is one too
            bad.append({"by": by, "message": str(err)})
    return good, bad


# ---------------------------------------------------------------- what the main session saw in a browser

def browser_evidence(project, board, build):
    """The saved self-check and pictures of this build, in reviews/<stem>/seen/.

    Their names begin with the first 12 characters of the build hash: <build>.txt is the copied self-check, and
    <build>.<any name>.png (jpg, webp) is a picture. problem: why they prove nothing, or None.
    """
    found = {"report": None, "pictures": [], "issues": None, "not_measured": None, "problem": None}

    def wrong(text):
        return dict(found, problem=text)

    if not isinstance(build, str):
        return wrong("the board was never built")
    top, short = "reviews/%s/seen" % uixlib.board_stem(board), build[:12]
    folder, rel = project.path(top), "%s/%s.txt" % (top, short)
    names = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    path = os.path.join(folder, short + ".txt")
    if not os.path.isfile(path) or uixlib.is_link(path):
        return wrong("no report of this build: %s" % rel)
    with open(path, "rb") as fh:
        raw = fh.read(REPORT_BYTES)
    # A clipboard can come out as UTF-16 on Windows, and with another sign for the dots elsewhere.
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", "replace")
    head = REPORT_HEAD.match(text.strip())
    if not head:
        return wrong("%s is not a copied self-check" % rel)
    if head.group(1) != board:
        return wrong("%s is about another board: %s" % (rel, head.group(1)))
    if head.group(2) != build:
        return wrong("%s is about another build" % rel)
    total, open_points = REPORT_TOTAL.search(text), REPORT_OPEN.search(text)
    if not total or not open_points or int(total.group(3)) < 1 or total.group(2) != total.group(3):
        return wrong("%s is not complete: wait until every frame has answered, then copy again" % rel)
    found.update(report=rel, issues=int(total.group(1)), not_measured=int(open_points.group(1)))
    pictures = [n for n in names if n.startswith(short + ".") and n.lower().endswith(PICTURES)]
    if not pictures:
        return wrong("no picture of this build: %s/%s.<name>.png" % (top, short))
    for name in pictures:
        if not is_picture(os.path.join(folder, name)):
            return wrong("%s/%s is not a picture" % (top, name))
    return dict(found, pictures=pictures)


def is_picture(path):
    """A real PNG, JPEG or WebP file, not a link, and too big to be empty or cut off at its start."""
    if uixlib.is_link(path) or not os.path.isfile(path) or os.path.getsize(path) < 1024:
        return False
    with open(path, "rb") as fh:
        head = fh.read(12)
    return head.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")) or (head[:4] == b"RIFF" and head[8:] == b"WEBP")


def browser_line(found):
    if found["problem"]:
        return "browser: not seen, %s" % found["problem"]
    return "browser: %d picture(s) of this build, self-check %d issue(s), %d not measured" % (
        len(found["pictures"]), found["issues"], found["not_measured"])


# ---------------------------------------------------------------- rounds: look, correct, look again

ROUNDS, CLEAN_ROUNDS, MOST_ROUNDS = 2, 5, 20        # without an answer; "until nothing is wrong"; what an answer can ask for
DIGITS = {ord(sign): str(number) for signs in ("٠١٢٣٤٥٦٧٨٩", "۰۱۲۳۴۵۶۷۸۹") for number, sign in enumerate(signs)}


def rounds_wanted(project):
    """(how many rounds, whether the owner said to go on alone), from the answer E5 (project.review_rounds)."""
    entry = _table(_table(_table(_json(project, "board.config.json").get("answers")).get("project")).get("review_rounds"))
    text = ("%s %s" % (entry.get("value"), json.dumps(entry.get("detail") or "", ensure_ascii=False))).translate(DIGITS)
    number = re.search(r"\d+", text)
    if number:
        return max(1, min(int(number.group()), MOST_ROUNDS)), False
    return (CLEAN_ROUNDS, True) if "clean" in text else (ROUNDS, False)


def rounds_path(project, board):
    return project.path("reviews", uixlib.board_stem(board), "rounds.json")


def read_rounds(project, board):
    """{"rounds": [{"build", "date", "serious", "open"}], "more": N, "shown": bool}: the rounds since the owner last saw it."""
    data = _json(project, "reviews/%s/rounds.json" % uixlib.board_stem(board))
    more = data.get("more")
    return {"v": 1, "rounds": _rows(data.get("rounds")), "more": more if type(more) is int and more > 0 else 0, "shown": data.get("shown") is True}


def count_round(project, board, build):
    """A build that somebody reviewed is one round, however many reviewers looked at it. Called with the lock held."""
    data = read_rounds(project, board)
    if data["shown"] and not any(one.get("build") == build for one in data["rounds"]):
        data = {"v": 1, "rounds": [], "more": 0, "shown": False}        # the owner saw the last one: this is a new piece of work
    found = [f for review in read_reviews(project, board)[0] if review["build"] == build for f in review["findings"]]
    row = {"build": build, "date": uixlib.today(), "serious": sum(f["level"] in SERIOUS for f in found), "open": sum(f["level"] != "low" for f in found)}
    data["rounds"] = [one for one in data["rounds"] if one.get("build") != build] + [row]
    uixlib.write_json(rounds_path(project, board), data)


def board_was_shown(project, board):
    """owner.py show calls this: what comes after it is counted from one again."""
    if os.path.isfile(rounds_path(project, board)):
        with Lock(project, "reviews"):
            uixlib.write_json(rounds_path(project, board), dict(read_rounds(project, board), shown=True))


def rounds_state(project, board):
    """What to do now: {"next": "look" | "correct" | "show", "why", "used", "limit", "alone", "open"}."""
    data, (limit, alone) = read_rounds(project, board), rounds_wanted(project)
    rows, limit = data["rounds"], limit + data["more"]
    state = {"used": len(rows), "limit": limit, "alone": alone and not data["more"], "open": rows[-1].get("open", 0) if rows else None}
    if not rows or data["shown"] and rows[-1].get("build") != board_hash(project, board):
        return dict(state, used=0, next="look", why="nobody has looked at it yet")
    weight = [(one.get("serious", 0), one.get("open", 0)) for one in rows]
    if weight[-1] == (0, 0):
        return dict(state, next="show", why="nothing is open")
    if rows[-1].get("build") != board_hash(project, board):
        return dict(state, next="look", why="it was built again after the last round") if len(rows) < limit else \
            dict(state, next="show", why="the last round was used and corrected. Say that nobody looked at the corrections")
    if len(rows) >= limit:
        return dict(state, next="show", why="the last of %d round(s) is used" % limit)
    if len(rows) > 1 and weight[-1] >= weight[-2]:
        return dict(state, next="show", why="the last round made nothing better")
    return dict(state, next="correct", why="%d of %d round(s) used" % (len(rows), limit))


def open_lines(project, board):
    """What is still open on the build of now, the heavy ones first, each in one line."""
    build, rows = board_hash(project, board), []
    marks = _marks(_json(project, "reviews/%s.json" % uixlib.board_stem(board)).get("reviews"))
    reviews = [review for review in read_reviews(project, board)[0] if review["build"] == build]
    for key, finding in _marks(reviews).items():
        if finding["level"] != "low" and marks.get(key, finding).get("state") in (None, "open"):
            rows.append((LEVELS.index(finding["level"]), "%s: %s" % (finding["level"], finding["what"])))
    return [text for _, text in sorted(rows, key=lambda row: row[0])]


def not_looked_at(project, board):
    """Why nobody can say that somebody looked at this build, or None."""
    build = board_hash(project, board)
    problem = browser_evidence(project, board, build)["problem"]
    if problem:
        return problem
    reviews = [one for one in read_reviews(project, board)[0] if one["build"] == build and one["by"] in LOOK_REVIEWERS]
    return None if any(one["seen_in_browser"] for one in reviews) else "no reviewer looked at the pictures of this build"


def cmd_rounds(args, project):
    need_board(project, args.board)
    if args.more is not None:
        if not _filled(args.said):
            raise GateError("--said holds the owner's own words. Only the owner asks for more rounds.")
        if not 1 <= args.more <= MOST_ROUNDS:
            raise GateError("--more is a number from 1 to %d." % MOST_ROUNDS)
        with Lock(project, "reviews"):
            data, limit = read_rounds(project, args.board), rounds_wanted(project)[0]
            data.update(more=max(0, len(data["rounds"]) - limit) + args.more, shown=False, said=args.said)
            uixlib.write_json(rounds_path(project, args.board), data)
    state = rounds_state(project, args.board)
    lines = ["%s: %s" % (state["next"], state["why"]), "rounds: %d of %d" % (state["used"], state["limit"])]
    left = open_lines(project, args.board)
    if state["next"] == "show" and left:
        lines += ["tell the owner what is left:"] + ["- " + text for text in left]
        lines.append("then ask: leave it, or go on, and for how many rounds (gates.py rounds --more N --said \"...\")")
    return (3 if state["next"] == "show" else 0), dict(state, left=left), lines


# ---------------------------------------------------------------- exceptions

def exception_problem(project, board, finding, wanted):
    """Why this exception does not cover the finding on this board, or None when it does."""
    entry = next((w for w in _rows(_json(project, "rules/waivers.json").get("waivers")) if w.get("id") == wanted), None)
    if not wanted:
        return "no exception was given"
    if entry is None:
        return "exception %s is not in rules/waivers.json" % wanted
    approved = _table(entry.get("approved"))
    if entry.get("status") != "active" or not uixlib.consented(approved):
        return "exception %s is not active, or holds no approval of the user" % wanted
    places = {"interface": boards_of(project).get(board, {}).get("interface"), "board": board}
    here = places.get(entry.get("scope"))
    if entry.get("scope") != "project" and (not here or entry.get("where") != here):
        return "exception %s does not cover this board" % wanted
    if RULE_ID.fullmatch(finding["gate"]) and finding["gate"] not in (entry.get("rules") or []):
        return "exception %s does not name rule %s" % (wanted, finding["gate"])
    return None


# ---------------------------------------------------------------- one record for each board

def record_path(project, board):
    return project.path("reviews", uixlib.board_stem(board) + ".json")


def _marks(reviews):
    """(the finding's own words and its turn among equal ones) -> finding, to keep its state between runs."""
    out, seen = {}, {}
    for review in _rows(reviews):
        for finding in _rows(review.get("findings")):
            key = (review.get("by"), review.get("build")) + tuple(
                str(finding.get(k)) for k in ("level", "gate", "what", "where"))
            seen[key] = seen.get(key, 0) + 1
            out[key + (seen[key],)] = finding
    return out


def own_module(name):
    """A script beside this one. build.py puts UIXMAP_SCRIPTS first in the path; here only the own folder counts."""
    path = list(sys.path)
    module = importlib.import_module(name)
    sys.path[:] = path
    return module


def undecided_rules(project, board):
    """The matched rules without a decision, as `rules.py check` counts them."""
    rules = own_module("rules")
    try:
        return rules.undecided(rules.Context(rules.Library(None), rules.Project(project.design)), board)
    except rules.Fail as err:           # no library, or a broken file
        return {"count": 0, "x": [], "other": [], "waiting": 0, "facets": [], "problem": err.message,
                "exempt": False}


class Sources:
    """Whether the sources are still those of the last build. The same answer as "dirty" in `build.py status`."""

    def __init__(self, project):
        build = own_module("build")
        self.project, self.build = project, build
        self.entries, self.check = build.read_manifest(project)["boards"], build.Recheck(project)
        self.new_tokens = build.tokens_are_new(project)

    def changed(self, board):
        return self.new_tokens or os.path.exists(self.build.marker_path(self.project, board)) \
            or not self.check.same(_table(self.entries.get(board)).get("inputs"))


def collect(project, board, change=None, sources=None):
    """The record of a board, made again from its files. change(record): an edit before the result is worked out."""
    old, now = _json(project, "reviews/%s.json" % uixlib.board_stem(board)), board_hash(project, board)
    reviews, unreadable = read_reviews(project, board)
    # A result of a script belongs to the build it ran on, like a review.
    same = _table(old.get("scripts")) if old.get("scripts_build") == now else {}
    record = {"v": 1, "board": board, "build": now,
              "scripts": {name: same.get(name, "not checked") for name in SCRIPT_GATES}, "scripts_build": now,
              "reviews": [r for r in reviews if r["build"] == now],
              "outdated": [{"by": r["by"], "build": r["build"]} for r in reviews if r["build"] != now],
              "unreadable": unreadable, "undecided": undecided_rules(project, board),
              "browser": browser_evidence(project, board, now)}
    for review in record["reviews"]:       # a reviewer can only have looked at what was saved
        review["seen_in_browser"] = review["seen_in_browser"] and not record["browser"]["problem"]
    before = _marks(old.get("reviews"))
    for key, finding in _marks(record["reviews"]).items():
        finding.update({k: v for k, v in before.get(key, {}).items() if k in ("state", "note", "exception")})
    if change:
        change(record)
    for review in record["reviews"]:
        for finding in review["findings"]:
            # The exception may be closed since. A serious finding is waived only as long as it holds.
            if finding["state"] == "waived" and finding["level"] in SERIOUS \
                    and exception_problem(project, board, finding, finding.get("exception")):
                finding["state"] = "open"
    shown = boards_of(project).get(board, {}).get("status") in ("proposed", "approved")
    draws = boards_of(project).get(board, {}).get("kind") in DRAWN and bool(uixlib.art_ideas(project))
    return _judge(record, now is not None and (sources or Sources(project)).changed(board), shown, os.path.isfile(project.path("data/voice.json")), draws)


def _judge(record, changed, shown, speaks=False, draws=False):
    """Add not_checked, open, result and why."""
    scripts, reviews, by = record["scripts"], record["reviews"], {r["by"]: r for r in record["reviews"]}
    missing = ["script gate %s: not checked" % n for n in SCRIPT_GATES if scripts[n] == "not checked"]
    missing += ["%s: no review of this build" % name for name in REVIEWERS
                if name not in by and (speaks or name != LANGUAGE_REVIEWER) and (draws or name != ART_REVIEWER)]
    missing += ["%s: partial review" % r["by"] for r in reviews if r["status"] == "partial"]
    missing += ["%s: the review file cannot be used (%s)" % (r["by"], r["message"]) for r in record["unreadable"]]
    if not any(r["seen_in_browser"] for r in reviews):
        missing.append("not seen in a browser")
    count = dict.fromkeys(LEVELS, 0)
    for review in reviews:
        for finding in review["findings"]:
            count[finding["level"]] += finding["state"] == "open"

    fails = ["script gate %s failed" % n for n in SCRIPT_GATES if scripts[n] == "fail"]
    fails += ["%d open %s finding(s)" % (count[level], level) for level in SERIOUS if count[level]]
    for review in reviews:
        serious = [f["state"] for f in review["findings"] if f["level"] in SERIOUS]
        # The user can accept what a reviewer refused. A "fixed" one must be looked at again.
        if review["verdict"] == "fail" and not (serious and set(serious) == {"waived"}):
            fails.append("%s says VERDICT: fail" % review["by"])
    rules = record["undecided"]
    if shown and rules["problem"]:
        fails.append("the rules of this board cannot be matched: %s" % rules["problem"])
    elif shown and rules["x"]:
        fails.append("%d matched rule(s) with x have no decision: %s" % (len(rules["x"]), ", ".join(rules["x"])))
    gaps = []
    if record["build"] is None:
        gaps.append("the board was never built")
    elif changed:
        gaps.append("the sources changed after the last build")
    if not any(name in by and by[name]["status"] == "done" for name in MAIN_REVIEWERS):
        gaps.append("no complete review of this build by %s" % " or ".join(MAIN_REVIEWERS))
    # A look that could not be judged, because no picture could be taken, is said under "not checked" and stops nothing.
    if not any(name in by for name in LOOK_REVIEWERS):
        gaps.append("no review of the look of this build by %s" % " or ".join(LOOK_REVIEWERS))
    if draws and ART_REVIEWER not in by:
        gaps.append("no review of the ideas of the look by %s" % ART_REVIEWER)
    if speaks and LANGUAGE_REVIEWER not in by:
        gaps.append("no review of the language of this build by %s" % LANGUAGE_REVIEWER)
    gaps += ["the review of %s cannot be read" % r["by"] for r in record["unreadable"]]
    gaps += ["script gate %s was not run on this build" % n for n in SCRIPT_GATES if scripts[n] == "not checked"]
    record.update(not_checked=missing, open=count, result="fail" if fails else "incomplete" if gaps else "pass",
                  why=fails + gaps)
    return record


def update(project, board, change=None):
    """Collect and write reviews/<stem>.json, with the lock held from the first read to the write."""
    need_board(project, board)
    with Lock(project, "reviews"):
        record = collect(project, board, change)
        uixlib.write_json(record_path(project, board), record)
    return record


def rules_line(rules):
    if rules["exempt"]:
        return "undecided rules: not counted, the engine makes this board"
    if rules["problem"]:
        return "undecided rules: not known, %s" % rules["problem"]
    waiting = ", %d more wait for an answer in the profile" % rules["waiting"] if rules["waiting"] else ""
    return "undecided rules: %d (%d with x)%s" % (rules["count"], len(rules["x"]), waiting)


def record_lines(record):
    lines = ["%s: %s" % (record["board"], record["result"]), "build: %s" % (record["build"] or "none")]
    lines += ["why: " + text for text in record["why"]]
    lines.append("open: " + ", ".join("%s %d" % (level, record["open"][level]) for level in LEVELS))
    lines += [rules_line(record["undecided"]), browser_line(record["browser"])]
    for review in record["reviews"]:
        for number, f in enumerate(review["findings"], 1):
            lines.append("%s %d: %s | %s | %s | %s | %s" % (review["by"], number, f["state"], f["level"], f["gate"],
                                                           f["what"], f["where"]))
    lines += ["outdated: %s reviewed an older build" % r["by"] for r in record["outdated"]]
    return lines + ["not checked: " + text for text in record["not_checked"]]


def cmd_record(args, project):
    """collect and check: the same work, so an old record is never trusted."""
    record = update(project, args.board)
    return (0 if record["result"] == "pass" else 1), record, record_lines(record)


def cmd_scripts(args, project):
    given = {}
    for text in args.set:
        name, _, code = text.partition("=")
        if name not in SCRIPT_GATES or not re.fullmatch(r"[0-9]+", code):
            raise GateError("\"%s\" is not name=code. Names: %s. The code is the exit code of the command."
                            % (text, ", ".join(SCRIPT_GATES)))
        given[name] = "pass" if int(code) == 0 else "fail"
    record = update(project, args.board, lambda r: r["scripts"].update(given))
    return 0, record, ["%s: %s" % item for item in record["scripts"].items()]


def cmd_finding(args, project):
    if not _filled(args.note):
        raise GateError("--note needs a sentence: what was fixed and where, or why it stays.")

    def change(record):
        review = next((r for r in record["reviews"] if r["by"] == args.by), None)
        if review is None:
            raise GateError("%s has no review of the build this board has now." % args.by)
        if not 1 <= args.n <= len(review["findings"]):
            raise GateError("%s has %d findings; there is no number %d." % (args.by, len(review["findings"]), args.n))
        finding = review["findings"][args.n - 1]
        if args.exception or (args.state == "waived" and finding["level"] in SERIOUS):
            problem = exception_problem(project, args.board, finding, args.exception)
            if problem:
                raise GateError("Not waived: %s. A critical or high finding stays open until the user accepts it in "
                                "words: rules.py waiver add." % problem)
        finding.update(state=args.state, note=args.note)
        finding.pop("exception", None)
        if args.exception:
            finding["exception"] = args.exception

    record = update(project, args.board, change)
    return 0, record, record_lines(record)


def cmd_review_save(args, project):
    need_board(project, args.board)
    try:
        if args.from_ == "-":
            raw = sys.stdin.buffer.read()
        else:
            with open(args.from_, "rb") as fh:
                raw = fh.read()
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise GateError("Not saved: the reply is not UTF-8 text.") from None
    rel = "reviews/%s/%s.md" % (uixlib.board_stem(args.board), args.by)
    with Lock(project, "reviews"):
        build = board_hash(project, args.board)
        if not isinstance(build, str):
            raise GateError("Not saved: the board was never built, so there is nothing that was reviewed.")
        if len(args.build.strip()) < 12:
            raise GateError("--build is the hash that the reviewer was given: at least its first 12 characters.")
        if not build.startswith(args.build.strip()):
            raise GateError("Not saved: the reviewer looked at another build. The board has %s now, so send it again." % build)
        text, found = check_reply(text, args.by, args.board, build)
        path = project.path(rel)
        replaced = os.path.exists(path)
        uixlib.write_text(path, text)
        count_round(project, args.board, build)
    data = {"saved": rel, "build": build, "verdict": found["verdict"], "findings": len(found["findings"]), "replaced": replaced}
    return 0, data, ["saved: %s%s" % (rel, " (it replaced an older reply)" if replaced else ""), "build: " + build,
                     "verdict: %(verdict)s, findings: %(findings)d" % data]


def cmd_status(args, project):
    rows, lines, sources = [], [], Sources(project)
    for board, entry in boards_of(project).items():
        if entry.get("status") == "retired":
            continue
        record = collect(project, board, sources=sources)
        rows.append({k: record[k] for k in ("board", "build", "result", "why", "open", "undecided", "not_checked")})
        lines.append("%s: %s, open: %s, %s, not checked: %d" % (board, record["result"], ", ".join(
            "%s %d" % item for item in record["open"].items() if item[1]) or "none", rules_line(record["undecided"]), len(record["not_checked"])))
    return 0, {"boards": rows}, lines


# ---------------------------------------------------------------- cost: the ledger

def append_run(project, row):
    """One line at the end of the ledger. Lines are only added, never changed."""
    line = json.dumps(dict({"v": 1, "at": uixlib.now_iso()}, **row), ensure_ascii=False) + "\n"
    path = project.path(LEDGER)
    uixlib.check_write(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)

    def add():
        with open(path, "ab+") as fh:
            end = fh.seek(0, os.SEEK_END)
            if end:
                fh.seek(end - 1)
            broken = end and fh.read(1) != b"\n"        # a process died inside a line
            fh.write((("\n" if broken else "") + line).encode("utf-8"))

    try:
        with Lock(project, "costs", LEDGER_WAIT):
            add()
    except uixlib.LockHeld:
        add()       # a run that is not counted is worse than two lines written at the same moment


def read_ledger(project):
    """(rows, number of lines that cannot be read). A run that stopped twice counts once, with its last line."""
    rows, broken = {}, 0
    try:
        with open(project.path(LEDGER), encoding="utf-8", errors="replace") as fh:
            lines = [line for line in fh.read().split("\n") if line.strip()]
    except FileNotFoundError:
        lines = []
    for number, line in enumerate(lines):
        try:
            row = json.loads(line)
            tokens = row["tokens"]
            if not isinstance(row["agent"], str) or not (tokens is None or all(
                    type(tokens[key]) is int and tokens[key] >= 0 for key in TOKEN_KEYS)):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            broken += 1
            continue
        rows[(row.get("session"), row["run"]) if row.get("run") else number] = row
    return list(rows.values()), broken


def _text(content):
    if isinstance(content, str):
        return content
    return "\n".join(str(part.get("text") or "") for part in _rows(content))


def read_transcript(path):
    """(first user message, model, tokens or None) of an agent transcript.

    The format is not documented, so nothing is taken for granted: no numbers, or a file that was not read
    to its end, or a number that is no count, gives None and never a part of the sum. One answer is written on several lines, each with
    the same usage; the message id keeps it from being counted twice.
    """
    first, model, used, whole = None, None, {}, True
    size, end = 0, time.monotonic() + READ_SECONDS
    with open(path, "rb") as fh:
        for number, raw in enumerate(fh):
            size += len(raw)
            if size > READ_BYTES or time.monotonic() > end:
                whole = False
                break
            try:
                row = _table(json.loads(raw.decode("utf-8")))
            except ValueError:
                continue
            message = _table(row.get("message"))
            if row.get("type") == "user" and first is None:
                first = _text(message.get("content"))
            usage = _table(message.get("usage"))
            counts = {key: usage[source] for key, source in TOKEN_KEYS.items() if usage.get(source) is not None}
            if row.get("type") != "assistant" or not counts:
                continue
            name = message.get("model")
            model = name if isinstance(name, str) and not name.startswith("<") else model
            if not all(type(value) is int and value >= 0 for value in counts.values()):
                whole = False
                continue
            name = message.get("id")
            sums = used.setdefault(name if name and isinstance(name, str) else number, dict.fromkeys(TOKEN_KEYS, 0))
            for key, value in counts.items():
                sums[key] = max(sums[key], value)
    tokens = {key: sum(one[key] for one in used.values()) for key in TOKEN_KEYS} if whole and used else None
    return first or "", model, tokens


def cost_event(data, project):
    """Write one ledger line for the UIX-Map agent that just stopped. data: the JSON of a SubagentStop hook.

    Returns None. It may raise; the hook swallows that. An agent of another plugin is not counted, and a
    transcript that is named but not there writes nothing.
    """
    agent = str(data.get("agent_type") or "").rsplit(":", 1)[-1]
    if not agent.startswith("uixmap-") or not NAME.fullmatch(agent):
        return
    first, model, tokens = "", None, None
    path = data.get("agent_transcript_path")
    if path:
        try:
            first, model, tokens = read_transcript(os.path.expanduser(path))
        except OSError:
            return
    named = re.search(r"^[ \t]*BOARD:[ \t]*(\S+)", first, re.M)
    board = named.group(1) if named and named.group(1) in boards_of(project) else None
    append_run(project, {"session": data.get("session_id"), "run": data.get("agent_id"), "agent": agent, "board": board,
                         "model": model, "tokens": tokens, "source": "transcript" if tokens else "none"})


def cmd_cost_hook(args):
    """The same as a command. Like every hook of UIX-Map: silent, and exit 0 whatever happens."""
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        cost_event(data, uixlib.find_project(args.project or os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd")))
    except Exception:
        pass
    return 0


def cmd_cost_add(args, project):
    need_board(project, args.board)
    if not NAME.fullmatch(args.agent.rsplit(":", 1)[-1]):
        raise GateError("--agent is the name of an agent, such as uiux.")
    if args.agent.rsplit(":", 1)[-1].startswith("uixmap-"):
        raise GateError("The hook counts the UIX-Map agents. Adding %s here would count it twice." % args.agent)
    row = {"session": None, "run": None, "agent": args.agent, "board": args.board, "model": args.model,
           "tokens": {"in": args.tokens_in, "out": args.tokens_out, "cache_read": 0, "cache_write": 0},
           "source": args.source}
    append_run(project, row)
    return 0, row, ["added: %s, %s" % (args.board, args.agent)]


# ---------------------------------------------------------------- cost: report and limit

def price_of(row, prices):
    """Money for the input and output tokens of a run, or None. The longest price name inside the model name wins."""
    fits = [name for name in prices if name.lower() in str(row.get("model") or "").lower()]
    if not fits or row["tokens"] is None:
        return None
    price = prices[max(fits, key=len)]
    return (row["tokens"]["in"] * price["in"] + row["tokens"]["out"] * price["out"]) / 1e6


def add_up(rows, prices):
    measured = [row["tokens"] for row in rows if row["tokens"] is not None]
    money = [m for m in (price_of(row, prices) for row in rows) if m is not None]
    tokens = {key: sum(t[key] for t in measured) for key in TOKEN_KEYS}
    return {"runs": len(rows), "tokens": dict(tokens, total=sum(tokens.values())) if measured else None,
            "runs_not_measured": len(rows) - len(measured), "money": round(sum(money), 4) if money else None,
            "runs_without_price": len(rows) - len(money)}


def _grouped(rows, key, prices):
    names = dict.fromkeys(row.get(key) or "no board" for row in rows)
    return {name: add_up([r for r in rows if (r.get(key) or "no board") == name], prices) for name in names}


def cmd_cost_report(args, project):
    rows, broken = read_ledger(project)
    prices = read_budget(project).get("prices") or {}
    if args.board:
        rows = [row for row in rows if row.get("board") == need_board(project, args.board)]
    report = dict(add_up(rows, prices), boards=_grouped(rows, "board", prices), agents=_grouped(rows, "agent", prices))
    for name, part in report["boards"].items():
        part["agents"] = _grouped([r for r in rows if (r.get("board") or "no board") == name], "agent", prices)
    out = ["main session: not measured"]
    if report["runs_not_measured"]:
        out.append("%d of %d runs (%d%%): tokens not measured" % (
            report["runs_not_measured"], len(rows), round(100 * report["runs_not_measured"] / len(rows))))
    if broken:
        out.append("%d ledger line(s) cannot be read" % broken)
    if prices:
        out.append("money: cache tokens have no price here")
        if report["runs_without_price"]:
            out.append("money: %d of %d runs have no price or no tokens" % (report["runs_without_price"], len(rows)))
    else:
        out.append("money: no prices were given")
    report["leaves_out"] = out

    def line(name, part):
        tokens = part["tokens"]
        text = "%s: %d run(s), tokens %s" % (name, part["runs"], "not measured" if tokens is None else "%d (%s)" % (
            tokens["total"], ", ".join("%s %d" % (key.replace("_", " "), tokens[key]) for key in TOKEN_KEYS)))
        if tokens is not None and part["runs_not_measured"]:
            text += ", %d run(s) not measured" % part["runs_not_measured"]
        return text + (", money %s" % part["money"] if part["money"] is not None else "")

    lines = [line("total", report)]
    for name, part in report["boards"].items():
        lines += [line(name, part)] + ["  " + line(agent, one) for agent, one in part["agents"].items()]
    return 0, report, lines + ["not in these numbers: " + text for text in out]


def read_budget(project):
    """costs/budget.json, or {}. A broken file is an error: a limit must not disappear in silence."""
    wrong = "%s is not correct%s. Set it again with budget set."
    try:
        data = _json(project, BUDGET)
    except uixlib.UnsafePath:
        raise
    except uixlib.BadJson as err:
        raise GateError(wrong % (BUDGET, " (line %d: %s)" % (err.line, err.message))) from None
    prices = data.get("prices") or {}
    good = all(data.get(k) is None or (type(data[k]) is int and data[k] > 0) for k in LIMITS) \
        and isinstance(prices, dict) and all(
            isinstance(p, dict) and all(type(p.get(k)) in (int, float) and p[k] >= 0 for k in ("in", "out"))
            for p in prices.values())
    if not good:
        raise GateError(wrong % (BUDGET, ""))
    return data


def _limit(text):
    if text == "none":
        return "none"
    if not re.fullmatch(r"[0-9]+", text) or int(text) < 1:
        raise argparse.ArgumentTypeError("a whole number from 1, or none")
    return int(text)


def _count(text):
    if not re.fullmatch(r"[0-9]+", text):
        raise argparse.ArgumentTypeError("a whole number")
    return int(text)


def cmd_budget_set(args, project):
    if not _filled(args.said):
        raise GateError("--said holds the user's own words about this limit. Only the user sets or raises it.")
    limits = {name: getattr(args, name) for name in LIMITS if getattr(args, name) is not None}
    prices = {}
    for text in args.price or []:
        found = re.fullmatch(r"(\S+)=([0-9]+(?:\.[0-9]+)?),([0-9]+(?:\.[0-9]+)?)", text)
        if not found:
            raise GateError("\"%s\" is not model=in,out (two prices for 1 million tokens)." % text)
        prices[found.group(1)] = {"in": float(found.group(2)), "out": float(found.group(3))}
    if not limits and not prices:
        raise GateError("Give at least one of --runs, --tokens, --per-board-runs, --price.")
    with Lock(project, "costs"):
        note = None
        try:
            old = read_budget(project)
        except GateError:       # this command is the way out, so it does not need the old file
            old, note = {}, "The old %s could not be used. Its limits and prices were not kept." % BUDGET
        data = {"v": 1}
        for name in LIMITS:
            value = limits.get(name, old.get(name))
            data[name] = None if value == "none" else value
        data.update(prices=dict(old.get("prices") or {}, **prices), said=args.said, date=uixlib.today())
        uixlib.write_json(project.path(BUDGET), data)
    lines = ["%s: %s" % (name, data[name] or "no limit") for name in LIMITS]
    return (0, dict(data, note=note), [note] + lines) if note else (0, data, lines)


def cmd_budget_check(args, project):
    if args.board:
        need_board(project, args.board)
    budget, (rows, broken) = read_budget(project), read_ledger(project)
    total, mine = add_up(rows, {}), len([r for r in rows if r.get("board") == args.board])
    numbers = {"runs": total["runs"] + broken, "tokens": (total["tokens"] or {}).get("total", 0),
               "per_board_runs": mine if args.board else None}
    looked = [name for name in LIMITS if budget.get(name) and numbers[name] is not None]
    reached = [name for name in looked if numbers[name] >= budget[name]]
    lines = ["%s: %s of %s" % (name.replace("_", " "), numbers[name], budget[name]) for name in looked]
    if not any(budget.get(name) for name in LIMITS):
        lines.append("no limit is set")
    if budget.get("per_board_runs") and not args.board:
        lines.append("the limit for each board was not looked at: no --board")
    if budget.get("tokens") and total["runs_not_measured"]:
        lines.append("tokens of %d of %d runs are not measured, so the token limit cannot be trusted; %s"
                     % (total["runs_not_measured"], total["runs"], "the run limit counts" if budget.get("runs")
                        else "there is no run limit to use instead"))
    if broken:
        lines.append("%d ledger line(s) cannot be read; each one counts as a run" % broken)
    lines.append("main session: not measured")
    if reached:
        lines.insert(0, "LIMIT REACHED: %s. Stop and tell the user these numbers. Only the user raises a limit."
                     % ", ".join(name.replace("_", " ") for name in reached))
    return (3 if reached else 0), {"reached": reached, "numbers": numbers, "limits": {n: budget.get(n) for n in LIMITS},
                                   "notes": lines}, lines


# ---------------------------------------------------------------- command line

def parser():
    top = argparse.ArgumentParser(prog="gates.py", description="Gates, reviews and cost of the boards.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR")
    common.add_argument("--json", action="store_true")
    commands = top.add_subparsers(dest="command", required=True)

    def add(group, name, action, text, board=True):
        one = group.add_parser(name, help=text, parents=[common])
        if board is not None:
            one.add_argument("--board", required=board, metavar="ID")
        one.set_defaults(action=action)
        return one

    one = add(commands, "scripts", cmd_scripts, "record the exit codes of the gate commands")
    one.add_argument("--set", action="append", required=True, metavar="NAME=CODE")
    add(commands, "collect", cmd_record, "read the review files and write the result")
    add(commands, "check", cmd_record, "exit 0 only when the board passes")
    one = add(commands, "finding", cmd_finding, "close a finding")
    one.add_argument("--by", required=True)
    one.add_argument("--n", required=True, type=_count, help="number of the finding in that review, from 1")
    one.add_argument("--state", required=True, choices=("fixed", "waived"))
    one.add_argument("--note", required=True)
    one.add_argument("--exception", metavar="ID", help="an exception in rules/waivers.json with the user's words")
    reviews = commands.add_parser("review", help="the replies of the reviewers").add_subparsers(dest="part", required=True)
    one = add(reviews, "save", cmd_review_save, "check the form of a reply and save it for the build of now")
    one.add_argument("--by", required=True, choices=REVIEWERS)
    one.add_argument("--from", dest="from_", required=True, metavar="FILE|-", help="the reply, unchanged; - reads the input")
    one.add_argument("--build", required=True, metavar="HASH", help="the build the reviewer was given; another one is refused")
    one = add(commands, "rounds", cmd_rounds, "look again, correct, or show it: exit 3 says show")
    one.add_argument("--more", type=_count, metavar="N", help="so many more rounds, asked for by the owner")
    one.add_argument("--said", help="the owner's own words")
    add(commands, "status", cmd_status, "the result of every board", board=None)

    cost = commands.add_parser("cost", help="what the agent runs used").add_subparsers(dest="part", required=True)
    one = add(cost, "add", cmd_cost_add, "add a receipt of a helper")
    one.add_argument("--agent", required=True)
    one.add_argument("--source", choices=("abofles",), default="abofles")
    one.add_argument("--tokens-in", required=True, type=_count)
    one.add_argument("--tokens-out", required=True, type=_count)
    one.add_argument("--model")
    add(cost, "report", cmd_cost_report, "runs and tokens for each board and agent", board=False)
    cost.add_parser("hook", help="write the run of a SubagentStop hook").add_argument("--project", metavar="DIR")

    budget = commands.add_parser("budget", help="the limit the user set").add_subparsers(dest="part", required=True)
    one = add(budget, "set", cmd_budget_set, "write the limit the user asked for", board=None)
    for name in LIMITS:
        one.add_argument("--" + name.replace("_", "-"), type=_limit, metavar="N", help="a number, or none")
    one.add_argument("--price", action="append", metavar="MODEL=IN,OUT", help="prices for 1 million tokens")
    one.add_argument("--said", required=True, help="the user's own words")
    add(budget, "check", cmd_budget_check, "exit 3 when a limit is reached", board=False)
    return top


def main(argv=None):
    args = parser().parse_args(argv)
    if args.command == "cost" and args.part == "hook":
        return cmd_cost_hook(args)
    try:
        code, data, lines = args.action(args, uixlib.find_project(args.project))
    except uixlib.LockHeld as err:
        text = "Another process (pid %s) is writing these files. Nothing was written. Run it again." % (err.pid or "?")
    except (GateError, uixlib.NoProject, uixlib.BadJson, OSError) as err:
        text = str(err)
    else:
        text = json.dumps(data, ensure_ascii=False, indent=1) if args.json else "\n".join(lines)
        sys.stdout.buffer.write((text + "\n").encode("utf-8"))
        return code
    sys.stderr.buffer.write((text + "\n").encode("utf-8"))
    return 2


if __name__ == "__main__":
    sys.exit(main())
