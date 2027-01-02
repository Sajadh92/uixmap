#!/usr/bin/env python3
"""The Claude Code hooks of UIX-Map: hook.py pre | post | stop | session | prompt | cost, with the hook JSON on stdin.

Hooks warn, mark boards dirty and ask. They keep what the owner was shown and answered (owner.py), so that a plain yes is
enough and no window has to ask again. They never write boards.json, never use the network and never run
code from the project. They fail open: outside a UIX-Map project, and on any error, the answer is exit 0
with no output. Python 3.9 standard library only.
"""
import sys

sys.dont_write_bytecode = True

import contextlib
import io
import json
import os
import re
import shlex
import subprocess
import time

GENERATED = ("dist/", "_engine/", "tokens/tokens.css", "tokens/tokens.lock.json")
APPROVALS = ("approvals.json", "rules/waivers.json")
ISSUES = "backend/issues.json"
NOT_SOURCE = ("dist/", "_engine/", ".dirty/", "reviews/", "costs/")
HASH_SECONDS = 2.0                  # time limit of the look for changed files after a Bash call
MAX_LINES, MAX_CHARS = 40, 6000     # size of a message to the agent
MAX_NAMES, MAX_SESSION_LINES = 6, 6
MAX_DEPTH = 3                       # a shell command inside a shell command
ISSUE_COMMAND = re.compile(r"\bgh\s+issue\s+(?:create|new)\b")

# Reading a shell command, to see an approval in it (_approvals_in).
VERB_HINT = re.compile(r"approv|waiver|set-status|--words|\blook\b[^\n]*\bchoose", re.I)
COMMAND_HINT = re.compile(VERB_HINT.pattern + r"|\bgh\b|\bissues?\b", re.I)
# The script commands that store a yes of the user: their first words, and what the yes is about.
VERBS = {"build.py": {("approve",): "board"}, "backend.py": {("issues", "approve"): "issues"},
         "look.py": {("choose",): "look"},
         "rules.py": {("waiver", "add"): "waiver", ("rule", "set-status"): "rule"}}
ALL_VERBS = {verb: kind for verbs in VERBS.values() for verb, kind in verbs.items()}
HIDDEN_VERB = re.compile(r"\b(?:look\.py\b[^\n]*\bchoose|build\.py\b[^\n]*\bapprove|backend\.py\b[^\n]*\bissues\s+approve|rules\.py\b[^\n]*\b(?:waiver\s+add|"
                         r"set-status\b[^\n]*\bapproved))\b")
# Python or node code that calls an approval of our scripts, by name or as a list of words.
CODE_APPROVES = re.compile(r"\blook\.choose\b|\bapprove\s*\(|\b(?:issues_approve|cmd_waiver_add|cmd_rule_set_status)\b|import[^\n]*\bapprove\b|"
                           r"getattr\([^\n]*[\"']approve[\"']")
CODE_STARTS = re.compile(r"\b(?:system|popen|run\w*|call|check_\w+|exec\w*|spawn\w*|main|_main)\s*\(", re.I)     # another command
CODE_WORDS = re.compile(r"[\"'](?:approve|set-status)[\"']|[\"']waiver[\"']\s*,\s*[\"']add[\"']|" + HIDDEN_VERB.pattern)
CODE_NAMES_US = re.compile(r"\b(?:build|backend|rules|look(?=\.py|\.choose))\b")
CODE_OPENS = re.compile(r"gh[\"'\s,]+issue[\"'\s,]+(?:create|new)\b")
INERT = {"echo", "printf", "grep", "egrep", "fgrep", "rg", "ag", "git", "gh", "cat", "head", "tail", "less", "more", "ls", "sed", "gsed",
         "awk", "diff", "code", "vim", "nano", "open", "wc", "jq", "yq", "touch", "cp", "mv", "rm", "ln", "mkdir", "chmod"}
RUNNERS = {"ssh", "watch", "script", "parallel", "su", "docker", "podman", "tmux", "screen", "xargs"}  # they run a quoted command
PLAIN_WORDS = re.compile(r"""(?:'[^']*'|"[^"$`\\!]*"|[\w@%+=:,./-]|[ \t])+""")      # nothing for the shell to work out
PREFIXES = {"sudo", "env", "command", "exec", "nohup", "time", "timeout", "nice", "xargs", "builtin", "uv", "run", "then",
            "do", "else", "if", "elif", "while", "until", "{", "!"}
INTERPRETER = re.compile(r"(?:python[\d.]*|py|pypy[\d.]*|node|deno|bun|ruby|perl)(?:\.exe)?$|\$", re.I)
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
IN_PLACE = {"sed", "gsed", "perl", "ruby", "yq"}
TAKES_ALL = {"tee", "sponge", "mv", "rm", "unlink", "shred", "truncate", "patch"}       # each file argument is changed
TAKES_LAST = {"cp", "install", "ln", "rsync", "scp", "mv"}                              # the last one is the target
CODE_WRITES = re.compile(r"""\.write|write_|writeFile|appendFile|\bdump\(|unlink|\bremove\(|\brename|\breplace\(|copy|
                         \bopen\([^()\n]{0,300},\s*(?:mode\s*=\s*)?["'][rb]?[wax+]""", re.X)
SETS_APPROVED = re.compile(r"""\bstatus\\?["']?\s*\]?\s*(?::|\|?=(?!=))\s*\\?["']?approved\b""")
SETS_VARIABLE = re.compile(r"""\bstatus["']?\s*\]?\s*\|?=(?!=)\s*\$""")

CLEARS = re.compile(r"\bowner\.py[\"']?\s+(?:-\S+\s+(?:[^-\s]\S*\s+)?)*[\"']?clear\b")
LONGEST = 100000                    # letters of a command that is read word by word
NAMES_FOLDER = re.compile(r"""(?:--project[=\s]+|(?:^|[;&|(\n])\s*cd\s+)("[^"\n]*"|'[^'\n]*'|[^\s;&|()]+)""")

uixlib = None                       # imported in main(), after the fast exit


# ---------------------------------------------------------------- answers

def _context(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


# The hook can ask the owner or refuse. It never lets a call through that Claude Code would ask about.

def _ask_first(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": reason}}


def _refuse(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}


def _names(ids):
    return ", ".join(ids[:MAX_NAMES]) + (" and %d more" % (len(ids) - MAX_NAMES) if len(ids) > MAX_NAMES else "")


# ---------------------------------------------------------------- the project

def _rows(value):
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else []


def _table(value):
    return value if isinstance(value, dict) else {}


def _json(project, rel, default=None):
    """The object in a project file; `default` when it is missing or broken."""
    try:
        data = uixlib.read_json(project.path(*rel.split("/")))
    except (OSError, ValueError, uixlib.BadJson):
        return {} if default is None else default
    return data if isinstance(data, dict) else {}


def _boards(project):
    """The boards that are not retired."""
    return [b for b in _rows(_json(project, "boards.json").get("boards"))
            if isinstance(b.get("id"), str) and b.get("status") != "retired"]


def _manifest(project):
    return _table(_json(project, "dist/.manifest.json").get("boards"))


def _design_path(project, data):
    """The file of a Write or Edit call as a design path with "/", or None when it is outside."""
    given = _table(data.get("tool_input"))
    path = given.get("file_path") or given.get("notebook_path")
    if not isinstance(path, str) or not path:
        return None
    full = os.path.realpath(os.path.join(data.get("cwd") or project.root, path)).replace("\\", "/")
    base = os.path.realpath(project.design).replace("\\", "/").rstrip("/") + "/"
    inside = os.path.normcase(full).startswith(os.path.normcase(base))
    return full[len(base):] if inside else None


def _unapproved(project, interface):
    """Interfaces whose understanding has no valid approval. A shared board needs every interface."""
    known = [i.get("id") for i in _rows(_json(project, "interfaces.json").get("interfaces"))]
    wanted = known if interface == "shared" else [interface]
    entries = _json(project, "approvals.json")
    return [i for i in wanted if isinstance(i, str) and not uixlib.approval(
        project, entries, "understanding/" + i, uixlib.understanding_hash(project, i))]


def boards_for_path(project, rel):
    """Ids of the boards that a change of this design file touches."""
    parts, boards = rel.split("/"), _boards(project)
    ids = [b["id"] for b in boards]
    if parts[0] == "boards" and len(parts) > 3:
        return ["/".join(parts[1:3])]
    if parts[0] == "pages" and len(parts) > 3:
        page = "/".join(parts[1:3])
        return [i for i in ids if any(s.get("page") == page for s in
                                      _rows(_json(project, "boards/%s/board.json" % i).get("screens")))]
    if parts[0] in ("components", "templates") and len(parts) > 2:
        folder, built = "/".join(parts[:2]) + "/", _manifest(project)
        return [i for i in ids if i not in built
                or any(key.startswith(folder) for key in _table(_table(built[i]).get("inputs")))]
    if rel == "boards.json":
        return [b["id"] for b in boards if b.get("kind") == "index"]
    return ids


def _marker(project, board):
    """The dirty marker of a board. uixlib.UnsafePath when it is a link or lies behind one."""
    path = project.path(".dirty", uixlib.board_stem(board))
    uixlib.check_write(path)
    return path


def _sessions(project, board):
    """Session ids in the dirty marker of a board."""
    try:
        with open(_marker(project, board), encoding="utf-8") as fh:
            return [line.split()[0] for line in fh if line.strip()]
    except (OSError, uixlib.UnsafePath):
        return []


def _no_link(path, flags):
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o666)


def mark_dirty(project, board_ids, session_id):
    """Write "<session> <time>" to the marker of each board, once for each session.

    Returns the design paths of links in the way. Nothing is written through a link.
    """
    session, links = re.sub(r"\s+", "_", str(session_id or "unknown")), []
    for board in dict.fromkeys(board_ids):
        if session in _sessions(project, board):
            continue
        try:
            path = _marker(project, board)
        except uixlib.UnsafePath as err:
            links.append(os.path.relpath(err.path, project.design).replace("\\", "/"))
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n", opener=_no_link) as fh:
            fh.write("%s %s\n" % (session, uixlib.now_iso()))
    return list(dict.fromkeys(links))


# ---------------------------------------------------------------- pre

def on_pre(data, project):
    if data.get("tool_name") == "AskUserQuestion":
        import owner
        if not data.get("agent_id"):
            owner.shown_now(project, data.get("session_id"))
        return None
    if _touches_log(project, data):
        return _refuse("This is the record of what the owner answered. Only the hooks of UIX-Map write it. owner.py said tells "
                       "whether the last reply approves the list, and owner.py clear deletes it when the owner asks for that.")
    if data.get("tool_name") == "Bash":
        command = _table(data.get("tool_input")).get("command")
        if not isinstance(command, str):
            return None
        answer = _before_command(project, command, data.get("cwd"), data.get("session_id"))
        if answer:
            return answer
        try:
            row = _source_in(project, command, data.get("cwd") or project.root) if len(command) <= LONGEST else None
        except Exception:               # a command that cannot be read is no reason to stop the work
            row = None
        return _source_note(row) if row else None
    rel = _design_path(project, data)
    if rel is None:
        given = _table(data.get("tool_input"))
        path = given.get("file_path") or given.get("notebook_path")
        row = _of_source(_sources(project), os.path.join(data.get("cwd") or project.root, path)) if isinstance(path, str) and path else None
        return _source_note(row) if row else None
    if rel.startswith(GENERATED[:2]) or rel in GENERATED[2:]:
        return _ask_first("This file is generated. Edit the source in %s/ and build again."
                       % os.path.basename(project.design))
    # A disk that ignores case opens approvals.json under the name Approvals.json too.
    known = next((name for name in APPROVALS + ("boards.json", ISSUES) if name == rel.lower()), None)
    if known:
        notes = _notes_of_write(project, known, _table(data.get("tool_input")))
        if known in APPROVALS:
            return _ask(["Approvals are written only after the user says yes. Use build.py approve with the user's own "
                         "sentence."] + notes)
        if notes:
            return _ask(notes)
    parts = rel.split("/")
    if parts[0] in ("boards", "pages") and len(parts) > 2:
        config = _json(project, "board.config.json")
        waiting = _unapproved(project, parts[1]) if config and config.get("demo") is not True else []
        if waiting:
            return _context("PreToolUse", "Note: the understanding of %s is not approved yet; build.py will refuse this "
                            "board." % ", ".join("\"%s\"" % i for i in waiting))
    return None


def _touches_log(project, data):
    """A Write, Edit or shell command that names the log of owner.py."""
    import owner
    given, log = _table(data.get("tool_input")), owner.log_path(project)
    path = given.get("file_path") or given.get("notebook_path")
    if isinstance(path, str) and path:
        full = os.path.realpath(os.path.join(data.get("cwd") or project.root, os.path.expanduser(path)))
        return os.path.normcase(os.path.dirname(full)) == os.path.normcase(os.path.realpath(os.path.dirname(log)))
    command = given.get("command")
    return isinstance(command, str) and bool(re.search(r"uixmap[/\\]+owner-|\bowner-[\w*?\[\]-]*\.jsonl|\.claude[/\\]+(?:uixmap)(?![\w-])|\bowner\s*\.\s*(?:add|add_reply|shown_now)\s*\(", command))


def _ask(notes):
    text = "\n".join(dict.fromkeys(notes))
    return _ask_first(text if len(text) <= MAX_CHARS else text[:MAX_CHARS] + "...")


def _before_command(project, command, cwd, session=None):
    if CLEARS.search(command):
        return _ask(["This deletes the record of what the owner answered in this project, from this computer. Allow it only if they asked for that."])
    if not COMMAND_HINT.search(command):
        return None
    if len(command) > LONGEST:              # reading it would take longer than a hook has, and then nobody would ask
        return _ask([_unsure_note(command[:2000])])
    try:
        denied = []
        notes, opens = _approvals_in(project, command, cwd or project.root, session, denied)
    except Exception:               # a hook that breaks says nothing, and here that would be a yes
        sure = not HIDDEN_VERB.search(command) and not ISSUE_COMMAND.search(command)
        return None if sure else _ask([_unsure_note(command)])
    if denied:
        return _refuse("\n".join(dict.fromkeys(denied)))
    answer = _before_issues(project, command, cwd or project.root) if opens else None
    if answer and answer["hookSpecificOutput"]["permissionDecision"] == "deny":
        return answer
    if not notes:
        return answer
    return _ask(([answer["hookSpecificOutput"]["permissionDecisionReason"]] if answer else []) + notes)


def _thing(project, id):
    """What an approval id stands for, in words."""
    head, _, tail = id.partition("/")
    if head == "understanding":
        rows, key, name, start = _json(project, "interfaces.json").get("interfaces"), tail, "name", "the understanding of "
    else:
        rows, key, name, start = _json(project, "boards.json").get("boards"), id, "title", "the board "
    title = next((r.get(name) for r in _rows(rows) if r.get("id") == key), None)
    return start + ('"%s" (%s)' % (title, key) if isinstance(title, str) else key)


def _said(words, names=(), need_yes=True, broken=None):
    if not isinstance(words, str) or not words.strip():
        return "There is no sentence of the user in it."
    if re.search(r"\$[A-Za-z_({]|`", words):
        more = " The shell fills in a part of it, so the full text is not shown here."
    else:
        import consent
        wrong = consent.problem(words, names, need_yes) if broken is None else consent.exception_problem(words, broken)
        more = " Careful: %s." % wrong if wrong else ""
    return 'The sentence given as the user\'s own: "%s".%s' % (words, more)


def _last_words(project, session):
    import owner
    rows, at = owner.last(project, session)
    return None if at is None else rows[at].get("text")


def _approve_note(project, id, words):
    return "This records the user's approval of %s. %s Allow it only if the user said this." % (
        _thing(project, id) if isinstance(id, str) and id else "something without an id",
        _said(words, uixlib.names_for(project, id) if isinstance(id, str) else ()))


def _waiver_note(row):
    """row: the options of `rules.py waiver add`, or an entry of rules/waivers.json."""
    words, rules = row.get("words") or _table(row.get("approved")).get("words"), row.get("rules") or []
    rules = rules.split(",") if isinstance(rules, str) else [r for r in rules if isinstance(r, str)]
    broken = None if row.get("kind") == "against-advice" or "check" in row else [r.strip() for r in rules if r.strip()]
    parts = ["%s: %s" % (label, row[key]) for key, label in (
        ("kind", "kind"), ("rules", "rules"), ("scope", "scope"), ("where", "where"), ("advice", "advice"),
        ("reason", "reason")) if row.get(key)]
    return "This records that the user accepts a broken rule or refuses advice (%s). %s Allow it only if the user said " \
           "this." % ("; ".join(parts) or "no details", _said(words, need_yes=False, broken=broken))


def _issues_note(project, words, data=None):
    data = _json(project, ISSUES) if data is None else data
    return "This records the user's yes for opening issue list %s: %d issues in the repository %s. %s Allow it only if the " \
           "user said this." % (data.get("list") or "without a number", len(_rows(data.get("issues"))),
                                data.get("repo") or "that is not set yet", _said(words))


def _look_note(id, mix, words):
    return "This records that the user chose the look \"%s\"%s for the product. %s Allow it only if the user said this." % (
        id or "without an id", " with %s" % ", ".join(m.replace("--mix=", "") for m in mix) if mix else "", _said(words, need_yes=False))


def _rule_note(id, words):
    return "This records that the user approves the project rule %s. %s Allow it only if the user said this." % (
        id or "without an id", _said(words, [id] if id else ()))


def _unsure_note(text):
    text = text.strip()
    return "This command may record an approval of the user, but it cannot be read surely: %s\nAllow it only if the user " \
           "said yes." % (text if len(text) <= 600 else text[:600] + "...")


def _status_note(project, ids):
    """ids: the boards that are set to approved; empty when the change does not name them."""
    if not ids:
        return "This sets the status of a board to approved. Allow it only if the user approved that board."
    newest = {r.get("id"): r.get("words") for r in _rows(_json(project, "approvals.json").get("approvals"))}
    notes = []
    for id in ids[:MAX_NAMES]:
        words = newest.get(id)
        notes.append("This sets the status of %s to approved. %s" % (_thing(project, id), (
            'The sentence on record: "%s".' % words) if words else "There is no approval of it on record."))
    if len(ids) > MAX_NAMES:
        notes.append("And %d more boards." % (len(ids) - MAX_NAMES))
    return "\n".join(notes) + "\nAllow it only if the user approved this."


def _newly_approved(project, text):
    """Ids that are approved in this text of boards.json but not in the file. None when it is no JSON."""
    try:
        rows = _rows(_table(json.loads(text)).get("boards"))
    except ValueError:
        return None
    before = {b["id"] for b in _boards(project) if b.get("status") == "approved"}
    return [str(b.get("id")) for b in rows if b.get("status") == "approved" and b.get("id") not in before]


def _notes_of_write(project, rel, given):
    """What a Write or Edit of approvals.json, rules/waivers.json or boards.json approves."""
    text = given.get("content")
    if not isinstance(text, str):
        old, new = given.get("old_string"), given.get("new_string")
        if not isinstance(old, str) or not isinstance(new, str):
            return []
        try:
            with open(project.path(*rel.split("/")), encoding="utf-8-sig") as fh:
                before = fh.read()
        except (OSError, ValueError):
            before = ""
        text = before.replace(old, new) if given.get("replace_all") is True else before.replace(old, new, 1)
        if rel == "boards.json" and _newly_approved(project, text) is None:
            return [_status_note(project, [])] if SETS_APPROVED.search(new) else []
    if rel == ISSUES:
        try:
            data = _table(json.loads(text))
        except ValueError:
            return []
        entry = data.get("approved")
        same = not entry or entry == _json(project, ISSUES).get("approved")
        return [] if same else [_issues_note(project, _table(entry).get("words"), data)]
    if rel == "boards.json":
        ids = _newly_approved(project, text)
        return [_status_note(project, ids)] if ids else []
    key = "approvals" if rel == "approvals.json" else "waivers"
    try:
        rows = _rows(_table(json.loads(text)).get(key))
    except ValueError:
        return []
    known = _rows(_json(project, rel).get(key))
    new = [row for row in rows if row not in known]
    return [_approve_note(project, row.get("id"), row.get("words")) if key == "approvals" else _waiver_note(row)
            for row in new[:MAX_NAMES]]


class _Command:
    """One simple command: its words, the files it writes with ">", and the text of its << blocks."""

    def __init__(self):
        self.words, self.out, self.body = [], [], ""


def _shell(text):
    """(commands, commands in quoted $(...), whether every quote was closed).

    A reader for the common forms, one pass over the text. It is no full shell.
    """
    commands, inner, now = [], [], _Command()
    word, kind, blocks, i, size = None, "", [], 0, len(text)    # kind: what the next word is

    def end_word():
        nonlocal word, kind
        if word is not None:
            done = "".join(word)
            if kind == "out":
                now.out.append(done)
            elif kind == "block":
                blocks.append((now, done))
            elif not kind:
                now.words.append(done)
            word, kind = None, ""

    def end_command():
        nonlocal now, kind
        end_word()
        kind = ""
        if now.words or now.out:
            commands.append(now)
        now = _Command()

    while i < size:
        c = text[i]
        i += 1
        if c == "\\":
            if text[i:i + 1] != "\n":
                word = [] if word is None else word
                word.append(text[i:i + 1])
            i += 1
        elif c == "'" and word and word[-1] == "$":        # $'it\'s'
            match = re.compile(r"(?:[^'\\]|\\.)*", re.S).match(text, i)
            word[-1] = re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), match.group(), flags=re.S)
            if match.end() >= size:
                end_command()
                return commands, inner, False
            i = match.end() + 1
        elif c == "'":
            end = text.find("'", i)
            word = [] if word is None else word
            word.append(text[i:] if end < 0 else text[i:end])
            if end < 0:
                end_command()
                return commands, inner, False
            i = end + 1
        elif c == '"':
            match = re.compile(r'(?:[^"\\]|\\.)*', re.S).match(text, i)
            quoted = match.group()
            word = [] if word is None else word
            word.append(re.sub(r'\\(["\\$`])|\\\n', lambda m: m.group(1) or "", quoted))
            inner += [part for part in re.split(r"\$\(|`", quoted)[1:] if COMMAND_HINT.search(part)]
            if match.end() >= size or text[match.end()] != '"':
                end_command()
                return commands, inner, False
            i = match.end() + 1
        elif c == "\n":
            end_command()
            for owner, name in blocks:
                end = re.compile(r"^\t*%s\r?$" % re.escape(name), re.M).search(text, i)
                owner.body += text[i:end.start()] if end else text[i:]
                i = min(end.end() + 1, size) if end else size
            blocks.clear()
        elif c in " \t\r":
            end_word()
        elif c == "#" and word is None:
            end = text.find("\n", i)
            i = size if end < 0 else end
        elif c == ">" or (c == "&" and text[i:i + 1] == ">"):
            if word and "".join(word).isdigit():
                word = None             # the number of a stream, as in 2>file
            end_word()
            while text[i:i + 1] and text[i] in ">|&":
                i += 1
            kind = "out"
        elif c == "<":
            if word and "".join(word).isdigit():
                word = None
            end_word()
            signs = len(re.compile(r"<{0,2}").match(text, i).group()) + 1
            i += signs - 1
            kind = {1: "in", 2: "block", 3: "in"}[signs]
            if signs == 2 and text[i:i + 1] == "-":
                i += 1
        elif c in ";|&()`":
            end_command()
        else:
            word = [] if word is None else word
            word.append(c)
    end_command()
    return commands, inner, True


def _option(words, name):
    """The value of --name in a list of words. A shortened name counts, as in argparse."""
    for at, word in enumerate(words):
        start, equal, value = word.partition("=")
        if len(start) > 2 and name.startswith(start):
            return value if equal else words[at + 1] if at + 1 < len(words) else None
    return None


def _base(word):
    return re.split(r"[/\\]", word)[-1]


def _program(words):
    """The words from the real program on: without VAR=value, sudo, env and their options."""
    at, wrapped = 0, False
    while at < len(words):
        word = words[at]
        if _base(word) in PREFIXES:
            wrapped = True
        elif not (re.match(r"[A-Za-z_]\w*=", word) or (wrapped and re.match(r"-|\d+[smhd]?$", word))):
            break
        at += 1
    words = words[at:]
    if wrapped:         # "sudo -u name python3 ...": skip the value of an option
        for start, word in enumerate(words[:4]):
            if INTERPRETER.match(_base(word)) or _base(word) in SHELLS or _base(word) in VERBS or word == "gh":
                return words[start:]
    return words


class _Places:
    """Which words of a command name a file of this project. It follows `cd`."""

    def __init__(self, project, cwd):
        self.cwd, self.names = cwd, APPROVALS + ("boards.json", ISSUES)
        self.full = {self._plain(project.path(*rel.split("/"))): rel for rel in self.names}

    @staticmethod
    def _plain(path):
        return os.path.realpath(path).replace("\\", "/").lower()

    def move(self, folder):
        """After `cd folder`. None: the folder is not known, so a file name alone decides."""
        unknown = not folder or re.search(r"[$`*~]", folder) or self.cwd is None and not os.path.isabs(folder)
        self.cwd = None if unknown else os.path.join(self.cwd or "", folder)

    def name(self, word):
        """approvals.json, rules/waivers.json or boards.json when the word is that file, else None."""
        word = word.replace("\\", "/")
        rel = next((r for r in self.names if _base(r) == _base(word).lower()), None)
        if rel is None or (self.cwd is None and not os.path.isabs(word)) or re.search(r"[$`*~]", word):
            return rel
        try:
            return self.full.get(self._plain(os.path.join(self.cwd or "", word)))
        except (OSError, ValueError):
            return None

    def folder(self, word):
        try:
            return os.path.isdir(os.path.join(self.cwd or "", word))
        except ValueError:
            return False


def _replaces_with_approved(words):
    """True when a word is a sed or perl script s/old/new/ with approved in the new text."""
    for word in words:
        for match in list(re.finditer(r"s([^\w\s])", word))[:50]:
            parts = word[match.end():].split(match.group(1), 2)
            if len(parts) > 1 and "approved" in parts[1] and "approved" not in parts[0]:
                return True
    return False


def _written(command, words, places):
    """The project files of _Places that this command writes, moves or removes."""
    targets = _targets(command, words, places)
    if words and INTERPRETER.match(_base(words[0]).lower()):
        code = " ".join(words[1:]) + "\n" + command.body
        if CODE_WRITES.search(code):
            targets += re.findall(r"[^\s'\"`(),;=]*\b(?:approvals|waivers|boards|issues)\.json\b", code, re.I)
    return {name for name in map(places.name, targets) if name}


def _targets(command, words, places):
    """The words of a command that name what it writes, moves or removes."""
    program = _base(words[0]).lower() if words else ""
    args = [w for w in words[1:] if not w.startswith("-")]
    targets = list(command.out)
    if program in TAKES_ALL or (program in IN_PLACE and any(
            re.match(r"-[a-zA-Z]*i|--in-?place", w) for w in words[1:])):
        targets += args
    if program in TAKES_LAST and len(args) > 1:
        targets.append(args[-1])
        if args[-1].endswith("/") or places.folder(args[-1]):
            targets += [args[-1].rstrip("/") + "/" + _base(a) for a in args[:-1]]
    if program == "git" and args[:1] in (["checkout"], ["restore"]):
        targets += args[1:]
    if program == "dd":
        targets += [w[3:] for w in args if w.startswith("of=")]
    return targets


# ---------------------------------------------------------------- what a migration only reads

def _sources(project):
    """[(title, kind, real path)] of the work that migrate.py reads."""
    out, top = [], project.path("migration")
    for name in sorted(os.listdir(top)) if os.path.isdir(top) else []:
        data = _json(project, "migration/%s/source.json" % name)
        if isinstance(data.get("place"), str) and data["place"]:
            out.append((str(data.get("title") or name), data.get("kind"), os.path.realpath(os.path.join(project.root, data["place"]))))
    return out


def _of_source(sources, path):
    """The source that holds this file, or whose folder the path holds."""
    full = os.path.normcase(os.path.realpath(path))
    for row in sources:
        place = os.path.normcase(row[2])
        if full == place or full.startswith(place.rstrip(os.sep) + os.sep) or place.startswith(full.rstrip(os.sep) + os.sep):
            return row
    return None


def _source_note(row):
    """The original is never changed. The code of a living product is, by its own work, so that is a note and no question."""
    if row[1] in ("boards", "pictures"):
        return _ask_first("This changes \"%s\", the original that a migration only reads. The new boards are made from it and compared with it. "
                       "Allow it only if you want the original itself changed." % row[0])
    return _context("PreToolUse", "Note: this belongs to \"%s\", which the migration only reads. Change it only when the owner asked for a change of the product itself, "
                    "never to make the new boards fit." % row[0])


def _source_in(project, command, cwd):
    """The first source that a shell command writes to, or None."""
    sources = _sources(project)
    if not sources:
        return None
    places = _Places(project, cwd)

    def look(text, depth):
        for one in _shell(text)[0]:
            words = _program(one.words)
            program = _base(words[0]).lower() if words else ""
            if program == "cd":
                places.move(next((w for w in words[1:] if not w.startswith("-")), None))
                continue
            flag = next((n for n, w in enumerate(words) if n and re.match(r"-\w*c$", w)), None) if program in SHELLS else None
            if flag and flag + 1 < len(words) and depth < MAX_DEPTH:
                hit = look(words[flag + 1], depth + 1)
                if hit:
                    return hit
            for word in _targets(one, words, places):
                if places.cwd is None and not os.path.isabs(word) or not word or re.match(r"s([^\w\s]).*\1", word):
                    continue
                hit = _of_source(sources, os.path.join(places.cwd or "", os.path.expanduser(word.split("*")[0]) or "."))
                if hit:
                    return hit
            code = " ".join(words[1:]) + "\n" + one.body
            if program and INTERPRETER.match(program) and CODE_WRITES.search(code):
                for row in sources:
                    if row[2] in code or os.path.relpath(row[2], os.path.realpath(project.root)).replace(os.sep, "/") in code:
                        return row
        return None
    return look(command, 0)


def _first_words(args):
    """The first two words that are no option. It stops at a short option, because its value is not known."""
    found, at = [], 0
    while at < len(args) and len(found) < 2:
        word = args[at]
        if re.match(r"--p[a-z]*$|--d[a-z]*$", word):        # --project DIR, --design DIR
            at += 1
        elif re.match(r"-[^-]", word):
            break
        elif not word.startswith("-"):
            found.append(word)
        at += 1
    return found


def _verb(args, verbs, anywhere=False):
    """What an approval command in these words is about, or None."""
    first = _first_words(args)
    for verb, kind in verbs.items():
        if tuple(first[:len(verb)]) == verb or anywhere and any(
                tuple(args[at:at + len(verb)]) == verb for at in range(len(args))):
            return kind
    return None


def _opens_issue(words):
    """True for gh issue create, gh issue new and a gh api call that writes an issue."""
    at = next((n for n, w in enumerate(words) if _base(w) == "gh"), 0 if words and words[0].startswith("$") else None)
    if at is None:
        return False
    rest, found, n = words[at + 1:], [], 0
    while n < len(rest):
        if rest[n] in ("-R", "--repo", "--hostname"):
            n += 1
        elif not rest[n].startswith("-"):
            found.append(rest[n])
        n += 1
    if found[:1] == ["api"] and _base(words[at]) == "gh":
        writes = any(re.match(r"-[fF]|--(?:raw-)?field|--input", w) for w in rest) or any("POST" in w for w in rest)
        return "createIssue" in " ".join(rest) or writes and "GET" not in rest and any(
            re.search(r"/issues/?$", w) for w in found)
    return found[:2] in (["issue", "create"], ["issue", "new"])


def _runs_code(command, words):
    """The code that an interpreter gets on its command line or from a << block, or ""."""
    if not words or not INTERPRETER.match(_base(words[0])):
        return ""
    inline = any(re.match(r"-\w*[cep]$", w) for w in words[1:])
    return " ".join(words[1:]) + "\n" + command.body if inline or command.body else ""


def _code_approves(code):
    return bool(CODE_NAMES_US.search(code) and (
        CODE_APPROVES.search(code) or CODE_STARTS.search(code) and CODE_WORDS.search(code)))


def _on_record(project, kind, args, words, session):
    """(settled, why denied): whether the reply that the log holds already decides this command.

    A clear yes to what was shown needs no window. A clear no stops the command. A reply that cannot be read surely goes to
    the window, once, and the log remembers that it was asked. Without a log everything goes to the window, as before 0.2.
    """
    import owner
    if owner.last(project, session)[1] is None:
        return False, None
    if words is not None and owner.spoke(project, words, session)[0] != owner.YES:
        return False, "These are not the words of a reply of the owner. Leave --words out: their reply is on record."
    if kind in ("look", "waiver", "rule"):
        return True, None               # the script reads the reply itself and refuses what is no yes
    if kind == "issues":
        data = _json(project, ISSUES)
        wanted = {"issues:%s" % data.get("list"): issues_hash(data)}
        found = owner.verdict(project, wanted, session)
        return (True, None) if found.state in (owner.YES, owner.UNLISTED) else _window(project, found, wanted, session)
    if "--shown" in args:
        found, items = owner.standing(project, session)
        return _window(project, found, [i["id"] for i in items], session)
    id = _option(args, "--id")
    if not id:
        return False, None
    import own
    if own.version(project) or own.half(project):
        return False, None              # what it is now, only the engine in the project can say, and a hook runs no code out of a project
    try:
        sha = owner.item_of(project, id)["sha"]
    except Exception:
        return True, None               # the script says what is wrong with it
    return _window(project, owner.verdict(project, {id: sha}, session), [id], session)


def _window(project, found, ids, session):
    import owner
    if found.state == owner.YES and not found.asked:
        return True, None
    if found.state in (owner.YES, owner.DOUBT):     # every time: nobody tells the hook that the owner closed the last window with a no
        owner.add(project, "asked", session, ids=list(ids))
        return False, None
    return False, "Nothing is approved: %s." % found.why


def _approvals_in(project, text, cwd, session=None, denied=None):
    """(what a shell command approves, one note for each thing; whether it opens an issue).

    A guard against an approval that nobody was asked about, for the usual ways to write one. It is not a
    sandbox: a script file that does the same is not seen.
    """
    places, notes, written, sets, opens = _Places(project, cwd), [], set(), False, False
    hint, bodies, runs_python = bool(VERB_HINT.search(text)), [], False

    def unsure(part):
        notes.append(_unsure_note(part))

    def tell(kind, args):
        if "--help" in args or "-h" in args:
            return                      # argparse shows the help, or stops with an error; nothing is stored
        words = _option(args, "--words")
        settled, why = _on_record(project, kind, args, words, session)
        if why and denied is not None and not (words and re.search(r"[$`]", words)):
            denied.append(why)
        if settled:
            return
        if words is None:
            words = _last_words(project, session)
        if kind == "board" and "--shown" in args:
            import owner
            names = ", ".join(_thing(project, i["id"]) for i in owner.standing(project, session)[1])
            notes.append("This records the user's approval of the list: %s. Their reply: \"%s\". Allow it only if that reply was a yes." % (names, words))
        elif kind == "board":
            notes.append(_approve_note(project, _option(args, "--id"), words))
        elif kind == "look":
            notes.append(_look_note(_option(args, "--direction"), [w for w in args if re.fullmatch(r"(?:--mix=)?[a-z]+=[\w-]+", w)], words))
        elif kind == "issues":
            notes.append(_issues_note(project, words))
        elif kind == "waiver":
            notes.append(_waiver_note({key: _option(args, "--" + key) for key in (
                "kind", "rules", "scope", "where", "advice", "reason", "words")}))
        elif kind == "rule" and _option(args, "--status") != "retired":
            notes.append(_rule_note(_option(args, "--id"), words))

    def scripts_in(words, program):
        """Our scripts in one command, with a plain name, behind a variable or behind another program."""
        at = next((n for n, w in enumerate(words) if n and not w.startswith("-")), 0) if INTERPRETER.match(program) else 0
        script = _base(words[at])
        if at and words[at - 1] == "-m":
            script += ".py"
        if script in VERBS:
            args = words[at + 1:]
            kind, first = _verb(args, VERBS[script], anywhere=True), _first_words(args)
            if kind:
                tell(kind, args)
            elif any("$" in w for w in first[:1 if script in ("build.py", "look.py") else 2]):
                unsure(" ".join(words))
            return
        start, hidden = 0, False
        while start < len(words) and ("$" in words[start] or re.match(r"-[^-]*$", words[start]) or INTERPRETER.match(_base(words[start]))):
            hidden = hidden or "$" in words[start] or words[start] == "-"
            start += 1
        if hidden:
            kind = _verb(words[start:], ALL_VERBS)
            if kind:
                tell(kind, words[start:])
        elif program not in INERT and not INTERPRETER.match(program):
            for n, word in enumerate(words):
                kind = _verb(words[n + 1:], VERBS[_base(word)]) if _base(word) in VERBS else None
                if kind:
                    tell(kind, words[n + 1:])
                    break

    def look(text, depth):
        nonlocal sets, opens, runs_python
        if depth > MAX_DEPTH:
            if HIDDEN_VERB.search(text):
                unsure(text)
            opens = opens or bool(ISSUE_COMMAND.search(text))
            return
        commands, inner, complete = _shell(text)
        for number, command in enumerate(commands):
            words = _program(command.words)
            program = _base(words[0]) if words else ""
            if program == "cd":
                places.move(next((w for w in words[1:] if not w.startswith("-")), None))
                continue
            whole = " ".join(command.words) + "\n" + command.body
            if program in SHELLS or program == "eval":
                flag = next((n for n, w in enumerate(words) if n and re.match(r"-\w*c$", w)), None)
                piped = commands[number - 1].words if number and len(words) == 1 and not command.body else []
                look(" ".join(words[1:]) if program == "eval" else words[flag + 1] if flag and flag + 1 < len(words) else
                     command.body or (" ".join(piped[1:]) if piped and piped[0] in ("echo", "printf") else ""), depth + 1)
            elif program in RUNNERS:
                for word in words[1:]:
                    if " " in word and COMMAND_HINT.search(word):
                        look(word, depth + 1)
            if program:
                code = _runs_code(command, words)
                runs_python = runs_python or bool(INTERPRETER.match(program))
                if hint:
                    scripts_in(words, program)
                    if _code_approves(code):
                        unsure(code)
                opens = opens or bool(CODE_OPENS.search(code)) or program not in INERT - {"gh"} and _opens_issue(words)
            if command.body and command.out:
                bodies.append(command.body)
            written.update(_written(command, words, places))
            if command.body and command.out and "boards.json" in map(places.name, command.out):
                new = _newly_approved(project, command.body)
                sets = sets or (bool(new) if new is not None else bool(SETS_APPROVED.search(whole)))
            else:
                sets = sets or bool(SETS_APPROVED.search(whole)) or _replaces_with_approved(words) or bool(
                    SETS_VARIABLE.search(whole) and re.search(r"\bapproved\b", whole))
        for part in inner:
            look(part, depth + 1)
        if not complete:
            rest = "\n".join(" ".join(c.words) for c in commands if _base((_program(c.words) or [""])[0]) not in INERT - {"gh"})
            if HIDDEN_VERB.search(rest):
                unsure(rest)
            opens = opens or bool(ISSUE_COMMAND.search(rest))

    look(text, 0)
    for body in bodies if runs_python else []:              # a script that is written and run in one command
        if _code_approves(body):
            unsure(body)
    for rel in APPROVALS:
        if rel in written:
            notes.append("This command changes %s directly. Approvals are written only after the user says yes. Use "
                         "build.py approve or rules.py waiver add with the user's own sentence." % rel)
    if ISSUES in written and re.search(r"\bapproved\b", text):
        notes.append("This command changes the approval in %s directly. Use backend.py issues approve with the user's own "
                     "sentence." % ISSUES)
    if "boards.json" in written and sets:
        named = [b["id"] for b in _boards(project) if re.search(r"(?<![\w/-])%s(?![\w-])" % re.escape(b["id"]), text)]
        notes.append(_status_note(project, named))
    return notes, opens


def issues_hash(data):
    """sha256 of issues.json without its `approved` object, written the way uixlib.write_json writes it."""
    rest = {key: value for key, value in data.items() if key != "approved"}
    return uixlib.sha256_bytes((json.dumps(rest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def _printed_command(project, command, cwd):
    """True when the whole command is one line that `backend.py issues commands` prints for the list now."""
    if not PLAIN_WORDS.fullmatch(command.strip()) or os.path.realpath(cwd) != os.path.realpath(project.root):
        return False
    import backend
    words = shlex.split(command)
    return any(shlex.split(line) == words for line in backend.issues_commands(project))


def _before_issues(project, command, cwd):
    """Only the printed commands of an approved list pass. Every other way to open an issue is asked about."""
    import check
    errors = sum(f.level == "error" for f in check.run(project))
    if errors:
        return _refuse("check.py reports %d errors. Fix them before opening issues." % errors)
    data = _json(project, ISSUES)
    if not data:
        return _ask_first("Open issues? There is no list in backend/issues.json.")
    digest = issues_hash(data)
    if _table(data.get("approved")).get("sha256") != digest:
        return _ask_first("Open issues? List: %d items, sha256 %s." % (len(_rows(data.get("issues"))), digest[:12]))
    try:
        if _printed_command(project, command, cwd):
            return None
        why = "It is not one of the commands that backend.py issues commands prints, alone and unchanged"
    except Exception as err:        # UserError: the approval does not hold any more
        why = str(err)
    return _ask_first("Open an issue outside the approved list? The user approved list %s for the repository %s. %s." % (
        data.get("list"), data.get("repo"), why))


# ---------------------------------------------------------------- post

def _answers(data):
    """The answers of a card of questions, one text for each question."""
    for place in (data.get("tool_response"), data.get("tool_input")):
        found = _table(place).get("answers")
        if isinstance(found, dict) and found:
            return [", ".join(map(str, a)) if isinstance(a, list) else str(a) for a in found.values()]
    return []


def on_prompt(data, project):
    """The owner wrote something. A list that was pinned and never shown is dropped: this reply is not about it."""
    import owner
    owner.take_pin(project, data.get("session_id"))
    text = owner.own_words(data)
    if text and not data.get("agent_id"):
        owner.add_reply(project, data.get("session_id"), text)


def on_post(data, project):
    if data.get("tool_name") == "AskUserQuestion":
        import owner
        answers = _answers(data)
        if answers and not data.get("agent_id"):
            asks = " ".join(str(q.get("question") or "") for q in _rows(_table(data.get("tool_input")).get("questions")))[:300]
            owner.add_reply(project, data.get("session_id"), "\n".join(answers), by="card", asks=asks, **({"many": True} if len(answers) > 1 else {}))
        return None
    session, links = data.get("session_id"), []
    if data.get("tool_name") == "Bash":
        # A board that is already marked stays with the session that marked it: another session's open
        # errors must not stop this one.
        clean = [b["id"] for b in _boards(project) if not _sessions(project, b["id"])]
        links = mark_dirty(project, _changed(project, clean) if clean else [], session)
    else:
        rel = _design_path(project, data)
        if rel is not None and not rel.startswith(NOT_SOURCE):
            links = mark_dirty(project, boards_for_path(project, rel), session)
    if not links:
        return None
    return _context("PostToolUse", "UIX-Map does not write through links, so these changes are not marked: %s. Replace "
                    "the link with a real file or folder." % _names(links))


def _changed(project, ids):
    """Boards whose sources differ from the last build. All of them when the time is up."""
    built, reader, end = _manifest(project), uixlib.Reader(project), time.monotonic() + HASH_SECONDS
    if not any(i in built for i in ids):
        return []                   # nothing was built, so there is nothing to compare with

    def differs(key, old):
        """One entry of a board's `inputs`: a file hash, or a lookup that ends with "/?"."""
        lookup = key.endswith("/?")
        rel = key[:-2] if lookup else key
        if rel.split("/")[0] in ("_engine", "..", "", "dist") or rel in GENERATED or os.path.isabs(rel):
            return False
        if key not in reader.inputs:
            try:
                if not lookup:
                    reader.bytes(rel)
                elif len(str(old)) > 1:
                    reader.listdir(rel)
                else:
                    reader.exists(rel)
            except FileNotFoundError:
                # A name that is no design file (an engine asset) says nothing about the sources.
                return rel.split("/")[0] in ("boards", "pages", "components", "templates", "shell", "data", "tokens",
                                             "rules") or "/" not in rel
            except (OSError, ValueError):
                return False
        return reader.inputs.get(key, old) != old

    tokens = _table(_json(project, "tokens/tokens.lock.json").get("inputs"))
    if any(differs(key, old) for key, old in tokens.items()):
        return ids
    found = []
    for board in ids:
        for key, old in _table(_table(built.get(board)).get("inputs")).items():
            if time.monotonic() > end:
                return ids
            if differs(key, old):
                found.append(board)
                break
    return found


# ---------------------------------------------------------------- stop

def _state_file(project):
    """Where the last message of this project is kept, outside the project."""
    import owner
    folder = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.dirname(owner.log_path(project))
    name = os.path.normcase(os.path.realpath(project.design))
    return os.path.join(folder, "stop-%s.txt" % uixlib.sha256_bytes(name.encode("utf-8", "surrogatepass"))[:16])


def _times_told(project, text, keep=False):
    """How often this same message was given before. It counts this time too.

    keep: remember the other messages as well, so that two that take turns are told once each.
    """
    path, digest, told = _state_file(project), uixlib.sha256_bytes(text.encode("utf-8", "replace")), {}
    try:
        with open(path, encoding="utf-8") as fh:
            told = {old: int(count) for old, count in (line.split() for line in fh)}
    except (OSError, ValueError):
        pass
    before = told.pop(digest, 0)
    rows = (list(told.items())[-20:] if keep else []) + [(digest, before + 1)]
    with contextlib.suppress(OSError, uixlib.UnsafePath):      # a memory that fails must not hide the message
        uixlib.write_text(path, "".join("%s %d\n" % row for row in rows))
    return before


def _failed(project, text):
    """The answer when no build was made: told once for each failure, until a build works again."""
    if _times_told(project, text, keep=True):
        return None
    return {"decision": "block", "reason": _cut(["The build did not run to its end: " + text]) +
            "\nThe boards are not up to date. Fix this, or tell the user."}


def _crash(err):
    """The error and the place it came from."""
    place, at = "", err.__traceback__
    while at is not None:
        place = " (%s:%d)" % (os.path.basename(at.tb_frame.f_code.co_filename), at.tb_lineno)
        at = at.tb_next
    return "%s: %s%s" % (type(err).__name__, err, place)


def _bad_json(project, err):
    path = os.path.relpath(err.path, project.root) if os.path.isabs(err.path) else err.path
    return "%s:%d %s" % (path.replace("\\", "/"), err.line, err.message)


def _forget(project):
    with contextlib.suppress(OSError):
        os.unlink(_state_file(project))


def _cut(lines):
    text = "\n".join(lines[:MAX_LINES])
    if len(lines) > MAX_LINES:
        text += "\n... and %d more." % (len(lines) - MAX_LINES)
    return text if len(text) <= MAX_CHARS else text[:MAX_CHARS] + "..."


def on_stop(data, project):
    if data.get("hook_event_name") != "SubagentStop":
        import owner
        owner.shown_now(project, data.get("session_id"))
    if data.get("stop_hook_active"):
        return None
    event = data.get("hook_event_name") if data.get("hook_event_name") in ("Stop", "SubagentStop") else "Stop"
    session = re.sub(r"\s+", "_", str(data.get("session_id") or "unknown"))
    try:
        uixlib.read_json(project.path("boards.json"))
    except uixlib.BadJson as err:   # without the list no board counts as changed, so this would look clean
        return _failed(project, _bad_json(project, err))
    except OSError:
        pass
    mine = [b["id"] for b in _boards(project) if session in _sessions(project, b["id"])]
    if not mine:
        return None

    def tell_once(text):
        return None if _times_told(project, text) else _context(event, text)

    import own
    pinned = own.version(project)
    if pinned or own.half(project):
        asked = own.first(project)
        # The hook runs no code out of a project. Claude does it with a command the owner can see.
        return tell_once(asked or "%s changed. This project stays on UIX-Map %s by the owner's choice: run build.py build, which hands "
                         "over to the engine in the project, before you say that the boards are ready." % (_names(mine), pinned))
    try:
        import build
        result = build.run_build(project, boards=mine)
    except uixlib.LockHeld:
        return None                 # another build is running; the marks stay for the next time
    except uixlib.BadJson as err:
        lines = ["%s:%d %s" % (project.rel(err.path) if os.path.isabs(err.path) else err.path, err.line, err.message)]
    except (Exception, SystemExit) as err:
        return _failed(project, _crash(err))
    else:
        if result.code == 4:
            return tell_once("Not built, because the understanding is not approved yet: %s."
                             % _names([r if isinstance(r, str) else str(_table(r).get("id") or r)
                                       for r in result.refused]))
        if result.code == 3:
            return None             # the same as LockHeld
        lines = sorted(uixlib.format_finding(f) for f in result.findings if f.level == "error")
        if result.code not in (0, 1):
            return _failed(project, "\n".join([result.message or "exit code %d" % result.code] + lines))
        if not lines:
            _forget(project)
            return None
    before = _times_told(project, "\n".join(lines))
    if before == 0:
        return {"decision": "block",
                "reason": _cut(lines) + "\nFix these, or tell the user what is still open."}
    return _context(event, "Still open:\n" + _cut(lines)) if before == 1 else None


# ---------------------------------------------------------------- session

def _effective(project, board, built, approvals):
    """(status, stale) of a board from the last build and the approvals now. It reads no source file."""
    word, stale = board.get("status"), built.get("stale")
    if word != "approved" or not built or built.get("effective") == "approved":
        return word, None
    reason = stale.get("reason") if isinstance(stale, dict) else stale
    entry = uixlib.approval(project, approvals, board["id"], built.get("hash"), built.get("groups"))
    if entry and reason != "rule":
        then = _table(entry.get("needs"))
        if all(then.get(name) == sha for name, sha in _table(built.get("needs")).items()):
            return word, None       # approved after the last build
    return ("stale", reason) if built.get("effective") == "stale" else ("proposed", None)


def _board_lines(project):
    """From the markers, the build record and the two lists only: a session start has no time for the sources."""
    waiting, review, dirty = [], [], []
    built, approvals = _manifest(project), _json(project, "approvals.json")
    try:
        marks = set(os.listdir(project.path(".dirty")))
    except OSError:
        marks = set()
    for board in _boards(project):
        name = board["id"]
        entry = _table(built.get(name))
        word, reason = _effective(project, board, entry, approvals)
        if word == "proposed":
            waiting.append(name)
        if word == "stale":
            review.append("%s (%s changed)" % (name, reason) if isinstance(reason, str) else name)
        if not entry or uixlib.board_stem(name) in marks:
            dirty.append(name)
    lines = []
    if waiting:
        lines.append("UIX-Map: %d %s for approval: %s." % (len(waiting), "board waits" if len(waiting) == 1 else
                                                          "boards wait", _names(waiting)))
    if review:
        lines.append("UIX-Map: %d %s review: %s." % (len(review), "board needs" if len(review) == 1 else "boards need",
                                                    _names(review)))
    if dirty:
        lines.append("UIX-Map: %d %s unbuilt changes: %s." % (len(dirty), "board has" if len(dirty) == 1 else
                                                             "boards have", _names(dirty)))
    return lines


def _understanding_lines(project):
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "understanding.py")
    if not os.path.isfile(script) or _json(project, "board.config.json").get("demo") is True:
        return []
    done = subprocess.run([sys.executable, "-E", "-s", "-B", script, "status", "--json"], cwd=project.root, timeout=5,
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    data = json.loads(done.stdout.decode("utf-8"))
    rows = data.get("interfaces", data) if isinstance(data, dict) else {}
    waiting = [name for name, word in rows.items() if word in ("unapproved", "changed")]
    return ["UIX-Map: the understanding of %s waits for approval." % _names(waiting)] if waiting else []


def _version_lines(project):
    import own
    asked, choice = own.first(project), own.stays(project)
    return [asked] if asked else ["UIX-Map: this project stays on version %s by the owner's choice. The scripts of the plugin hand over to the engine in the "
                                  "project. Do not offer the upgrade again unless the owner asks. Guide: references/upgrade.md" % choice["on"]] if choice else []


def _open_upgrade(project):
    """An upgrade whose step 2 or 3 is not done: a new session would take the project for finished."""
    data = uixlib.upgrade_of(project)
    return ["UIX-Map: the upgrade of this project is not finished. upgrade.py list says what is left. Guide: references/upgrade.md"] if data and data.get("open") else []


def on_session(data, project):
    lines = []
    for part in (_version_lines, _open_upgrade, _board_lines, _understanding_lines):
        with contextlib.suppress(Exception):    # one part that fails must not hide the other
            lines += part(project)
    return "\n".join(lines[:MAX_SESSION_LINES]) or None


# ---------------------------------------------------------------- cost

def on_cost(data, project):
    """One line in costs/ledger.jsonl for the UIX-Map agent that stopped. It never blocks and says nothing."""
    import gates
    gates.cost_event(data, project)


# ---------------------------------------------------------------- main

EVENTS = {"pre": on_pre, "post": on_post, "stop": on_stop, "session": on_session, "prompt": on_prompt, "cost": on_cost}


def _above(folder):
    """The project that holds this folder, or None."""
    here = os.path.abspath(folder)
    for _ in range(40):
        if os.path.isfile(os.path.join(here, ".uixmap.json")):
            return here
        here, last = os.path.dirname(here), here
        if here == last:
            return None
    return None


def _folder(data):
    """The project that this event is about, or None: the one that the command or the file names, the one Claude was opened in, or the
    only one right below. A guard that looked at the first of these alone said nothing when Claude was opened one folder above."""
    top, cwd, given = os.environ.get("CLAUDE_PROJECT_DIR") or "", str(data.get("cwd") or ""), data.get("tool_input")
    given = given if isinstance(given, dict) else {}
    command, path = given.get("command"), given.get("file_path") or given.get("notebook_path")
    named = [word.strip("\"'") for word in NAMES_FOLDER.findall(command[:LONGEST])] if isinstance(command, str) else []
    named += [os.path.dirname(path)] if isinstance(path, str) and path else []
    for one in named[:20]:
        found = _above(os.path.join(cwd or top, os.path.expanduser(one)))
        if found:
            return found
    for one in (top, cwd):
        found = _above(one) if one else None
        if found:
            return found
    top = top or cwd
    if not top or os.path.realpath(top) in (os.path.realpath(os.path.expanduser("~")), os.path.realpath(os.sep)):
        return None                     # a whole home folder is not looked through
    below = []
    with contextlib.suppress(OSError):
        for n, one in enumerate(os.scandir(top)):
            if n > 300 or len(below) > 1:
                break
            if not one.name.startswith(".") and one.is_dir(follow_symlinks=False) and os.path.isfile(os.path.join(one.path, ".uixmap.json")):
                below.append(one.path)
    return below[0] if len(below) == 1 else None


def main(argv=None):
    """Always 0. The answer goes to stdout in one piece, and only when everything went well."""
    global uixlib
    # Code comes from the folder of this file only, never from a path in the environment.
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path[:1]:
        sys.path.insert(0, here)        # python -I leaves it out
    for name in ("UIXMAP_SCRIPTS", "UIXMAP_ASSETS", "PYTHONPATH"):
        os.environ.pop(name, None)
    try:
        argv = sys.argv[1:] if argv is None else argv
        event = EVENTS[argv[0]]
        data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not isinstance(data, dict):
            return 0
        folder = _folder(data)
        if not folder:
            return 0
        import uixlib as library
        uixlib = library
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            try:
                project = uixlib.find_project(folder)
            except uixlib.BadJson as err:       # every script stops here, so the end of the work says it
                whole = uixlib.Project(os.path.abspath(folder), os.path.abspath(folder))
                answer = _failed(whole, _bad_json(whole, err)) if event is on_stop and not data.get(
                    "stop_hook_active") else None
            else:
                answer = event(data, project)
        if answer:
            text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
            sys.stdout.buffer.write((text + "\n").encode("utf-8", "replace"))
            sys.stdout.buffer.flush()
    except BaseException:           # a hook that breaks must never stop the user's work
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
