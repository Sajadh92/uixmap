#!/usr/bin/env python3
"""UIX-Map answers: keep board.config.json, and say what a changed answer does to the boards.

Everything except the answers themselves (facets, languages, themes, devices) is worked out
again from the answers on every write. This script never writes boards.json or approvals.json.
Python 3.9, standard library only.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import copy
import json
import os
import re

import questions as board
import understanding as base
import uixlib
from understanding import UserError

VERSION = 1
MIGRATIONS = []  # one function per step: MIGRATIONS[0] turns version 1 into version 2

CONFIG_FACETS = ("input", "screen", "host", "lang")
INTERFACE_CONFIG_FACETS = ("screen", "input", "host")
LIST_KEYS = ("themes", "languages", "screens", "styles")
# Never taken from another project: these are decisions, not taste.
NOT_IMPORTED = ("F1", "F2", "D2", "F4")

ACTIONS = ("tokens", "frames", "strings", "glyphs", "rematch", "backend", "build")
SHARED_TOKENS = "all interfaces share the tokens"
GLYPHS = "check fails until the fonts are checked"
STRINGS = "check fails until the new texts are filled in and the fonts are checked"
# key -> change -> (actions, rebuild, approved boards to review, what blocks the check, note)
# "review" follows what an approval of build.py is bound to: the tokens, the shared files and the config are
# in the content hash of every board, so a change there sends every approved board back to review.
EFFECTS = {
    "colour": {"any": ("tokens build", "all", "all", "", "same design, new colour")},
    "logo": {"any": ("build", "all", "brand", "", "")},
    "fonts": {"any": ("tokens glyphs build", "all", "all", GLYPHS, "")},
    "icons": {"any": ("build", "all", "all", "", "")},
    "voice": {"any": ("strings build", "all", "all", "", "the texts of this language are written again, and its voice card")},
    "themes": {"added": ("tokens frames build", "all", "all", "", "new frames for the new theme"),
               "removed": ("frames build", "all", "all", "", "")},
    "languages": {"added": ("strings glyphs build", "all", "all", STRINGS, "new frames for the new language"),
                  "removed": ("frames build", "all", "all", "", "")},
    "screens": {"added": ("frames rematch build", "interface", "interface", "", ""),
                "removed": ("frames rematch build", "interface", "interface", "", "")},
    "styles": {"added": ("", "none", "none", "", "a start for the drawing of the look"), "removed": ("", "none", "none", "", "")},
    "style": {"any": ("tokens build", "all", "all", "", SHARED_TOKENS)},
    "density": {"any": ("tokens build", "all", "all", "", SHARED_TOKENS)},
    "platform": {"any": ("frames rematch build", "interface", "interface", "", "")},
    "tech": {"any": ("frames rematch build", "interface", "interface", "", "")},
    "motion": {"any": ("tokens build", "all", "all", "", SHARED_TOKENS)},
    "views": {"any": ("build", "interface", "interface screens", "", "")},
    "backend_access": {"any": ("backend build", "all", "screens", "", "")},
    "ideal": {"any": ("backend build", "all", "screens", "", "")},
    "query": {"any": ("backend build", "all", "screens", "", "")},
    "design_system": {"any": ("tokens build", "all", "all", "", "")},
    "bar_language": {"any": ("build", "all", "none", "", "")},
    "rules_review": {"any": ("", "none", "none", "", "")},
    "review_rounds": {"any": ("", "none", "none", "", "")},
    "better_design": {"any": ("", "none", "none", "", "")},
    "abofles": {"any": ("", "none", "none", "", "")},
    "publish": {"any": ("", "none", "none", "", "")},
}


# ---------------------------------------------------------------- the file

def config_path(design):
    return os.path.join(design, "board.config.json")


def _versioned(path):
    """(config in the current format, True when it was migrated)"""
    config = base.read_json(path)
    version = config.get("v")
    if not isinstance(version, int) or version < 1:
        raise UserError("%s has no valid \"v\"" % path)
    if version > VERSION:
        raise UserError("%s was written by a newer UIX-Map (format %d); update the plugin" % (path, version))
    for step in MIGRATIONS[version - 1:]:
        config = step(config)
    return config, version != VERSION


def load(design):
    """board.config.json in the current format. A migrated file is saved, and the old one is kept beside it."""
    path = config_path(design)
    config, migrated = _versioned(path)
    if migrated:
        with base.write_lock(design):
            config, migrated = _versioned(path)     # another process may have done it by now
            if migrated:
                old = base.read_text(path)
                base.write_text("%s.v%d.bak" % (path, json.loads(old)["v"]), old)
                base.write_json(path, config)
    answers = config.setdefault("answers", {})
    answers.setdefault("rev", 0)
    answers.setdefault("project", {})
    answers.setdefault("interfaces", {})
    answers.setdefault("pending", [])
    answers.setdefault("unanswered", [])
    return config


def answer(config, interface, key):
    """The answer entry of a key: the interface's own, else the project's. An error names the question."""
    answers = config.get("answers") or {}
    own = ((answers.get("interfaces") or {}).get(interface) or {}).get(key) if interface else None
    entry = own or (answers.get("project") or {}).get(key)
    if not entry:
        code = _keys().get(key, {}).get("code", key)
        where = "@" + interface if interface and _keys().get(key, {}).get("per_interface") else ""
        raise UserError("the question %s%s (%s) is not answered yet" % (code, where, key), 1)
    return entry


_CATALOGUE = {}


def _keys():
    """{answer key: catalogue question}"""
    if not _CATALOGUE:
        for question in base.read_json(board.CATALOGUE)["sets"]["main"]:
            _CATALOGUE[question["config"].rsplit(".", 1)[-1]] = question
    return _CATALOGUE


def key_name(key, interface):
    return "interfaces.%s.%s" % (interface, key) if interface else "project." + key


def _bucket(config, interface):
    answers = config["answers"]
    return answers["interfaces"].setdefault(interface, {}) if interface else answers["project"]


# ---------------------------------------------------------------- options and values

class Options:
    """What each option gives (tags, devices, theme): the catalogue, then the boards of this project."""

    def __init__(self, design, extra=None):
        self.options = {key: {o["key"]: o for o in q["options"]} for key, q in _keys().items()}
        self.per = {}
        path = os.path.join(design, "understanding", "questions.json")
        for data in [base.read_json(path) if os.path.isfile(path) else {}, extra or {}]:
            for question in data.get("questions", []):
                key = (question.get("config") or "").rsplit(".", 1)[-1]
                if key in self.options:
                    self.options[key].update({o["key"]: o for o in question.get("options", [])})
                    for name, per in question.get("per", {}).items():
                        self.per[(key, name)] = per

    def get(self, key, value):
        found = self.options[key].get(value)
        if found is None and key == "languages" and base.LANG_RE.match(value):
            found = board.language_option(value)
        return found

    def carried(self, key, values, detail=None):
        """{"tags": ..., "devices": ...} of the chosen options; only what the options really say."""
        tags, devices, given = {}, [], False
        sources = [detail or {}] if values == ["custom"] else [self.get(key, v) or {} for v in values]
        for source in sources:
            for facet, items in (source.get("tags") or {}).items():
                row = tags.setdefault(facet, [])
                row += [tag for tag in items if tag not in row]
            if "devices" in source:
                given = True
                devices += [d for d in source["devices"] if d not in devices]
        return dict(({"tags": tags} if tags else {}), **({"devices": devices} if given else {}))


def _values(entry):
    if not entry:
        return []
    return list(entry["value"]) if isinstance(entry["value"], list) else [entry["value"]]


def _shape(key, values):
    """One question kind, one shape: a list for "many", a plain key for "one"; "custom" is always plain."""
    return list(values) if key in LIST_KEYS and values != ["custom"] else values[0]


def _check_detail(project, key, detail):
    if not isinstance(detail, dict) or not detail:
        raise UserError("the value \"custom\" needs --detail with a JSON object, for example {\"hex\": \"#0f766e\"}")
    if key == "colour" and not re.match(r"^#[0-9a-fA-F]{6}$", str(detail.get("hex", ""))):
        raise UserError("the colour needs \"hex\" in the form #0f766e")
    if key == "logo" and "path" in detail:
        problem = base.project_file(project, str(detail["path"]))[1]
        if problem:
            raise UserError("the logo file: %s" % problem)


# ---------------------------------------------------------------- everything that follows from the answers

def _facet(bucket, facet):
    """{"value": tags or "unknown", "from": [answer keys]} for one facet."""
    tags, sources, given = [], [], False
    for key, entry in bucket.items():
        if key in CONFIG_FACETS:
            continue
        for source in (entry.get("tags") or {}, entry.get("tags_always") or {}):
            if facet in source:
                # An addition alone does not answer the facet; an option does.
                given = given or source is entry.get("tags")
                tags += [tag for tag in source[facet] if tag not in tags]
                sources += [key] if key not in sources else []
    return {"value": tags if given else "unknown", "from": sources if given else []}


def _lang_facet(bucket):
    entry = bucket.get("languages")
    row = _facet({"languages": entry} if entry else {}, "lang")
    if row["value"] != "unknown" and len(_values(entry)) > 1 and "multilang" not in row["value"]:
        row["value"].append("multilang")
    if "bidi" in row["value"] and "rtl" not in row["value"]:
        row["value"].remove("bidi")  # mixed direction needs a right-to-left language
    return row


def _langs(entry, options, old):
    known, rows = {row.get("id"): row for row in old}, []
    for value in _values(entry):
        option = options.get("languages", value) or {}
        if value in known:
            rows.append(known[value])
        elif value not in ("auto", "custom"):
            rows.append({"id": value, "label": option.get("label_native") or value, "dir": option.get("dir", "ltr")})
    return rows or old


def _themes(entry, options, old):
    known, rows, chrome = {row.get("id"): row for row in old}, [], "same"
    for value in _values(entry):
        option = options.get("themes", value) or {}
        theme = option.get("theme") or {}
        chrome = theme.get("chrome", chrome)
        if "id" in theme:
            label = option.get("label") or theme["id"].capitalize()
            label = label if isinstance(label, str) else label.get("en", theme["id"])
            rows.append(known.get(theme["id"]) or {"id": theme["id"], "label": label, "kind": theme["kind"]})
    return (rows or old), chrome


def derive(config, design, options):
    """Write the engine keys and the facets again from the answers. "checks" and "demo" stay as they are."""
    answers = config["answers"]
    project = answers["project"]
    about = config.setdefault("project", {})
    if "languages" in project:
        config["langs"] = _langs(project["languages"], options, config.get("langs", []))
    if "themes" in project:
        config["themes"], config["chrome"] = _themes(project["themes"], options, config.get("themes", []))
        kinds = {theme.get("kind") for theme in config["themes"]}
        config["systemTheme"] = "light" in kinds and "dark" in kinds
    bar = project.get("bar_language")
    if bar:
        wanted = (bar.get("detail") or {}).get("lang") if bar["value"] == "custom" else bar["value"]
        if wanted and wanted != "auto":
            about["barLang"] = wanted
    # rules.py reads the facets under "answers"; this script puts them at the top. Both are
    # written here, from the same value, so they cannot differ.
    about["lang"] = _lang_facet(project)
    project["lang"] = copy.deepcopy(about["lang"])
    facets = config.setdefault("interfaces", {})
    for row in base.load_interfaces(design):
        bucket = _bucket(config, row["id"])
        found = {facet: _facet(bucket, facet) for facet in INTERFACE_CONFIG_FACETS}
        if "languages" in bucket:
            found["lang"] = _lang_facet(bucket)
        facets[row["id"]] = found
        for facet in CONFIG_FACETS:
            bucket.pop(facet, None)
        bucket.update(copy.deepcopy(found))


def _devices(config, interface, options):
    """The devices of one interface, or None while the screens are not answered."""
    bucket = config["answers"]["interfaces"].get(interface, {})
    devices = (bucket.get("screens") or {}).get("devices")
    if devices is None:
        return None
    chosen = (bucket.get("platform") or {}).get("devices")
    if chosen is not None:
        phones = {d for option in options.options["platform"].values() for d in option.get("devices", [])}
        devices = [d for d in devices if d not in phones or d in chosen]
    return devices


def write_devices(config, design, options):
    """Fill "devices" in interfaces.json. Returns [message] for device ids the project does not have."""
    path, viewports = os.path.join(design, "interfaces.json"), os.path.join(design, "data", "viewports.json")
    if not os.path.isfile(path):
        return []
    data, notes, dirty = base.read_json(path), [], False
    order = [row.get("id") for row in base.read_json(viewports).get("devices", [])] if os.path.isfile(viewports) else None
    for row in data.get("interfaces", []):
        devices = _devices(config, row["id"], options)
        if devices is None:
            continue
        if order is not None:
            missing = [d for d in devices if d not in order]
            if missing:
                notes.append("data/viewports.json has no device %s, which %s needs" % (", ".join(missing), row["id"]))
            devices = [d for d in order if d in devices]
        if row.get("devices") != devices:
            row["devices"], dirty = devices, True
    if dirty:
        base.write_json(path, data)
    return notes


# ---------------------------------------------------------------- effect

def _boards(design):
    path = os.path.join(design, "boards.json")
    return base.read_json(path).get("boards", []) if os.path.isfile(path) else []


def _review(boards, which, interface):
    """The approved boards that change, and those that need a board that changes."""
    if which == "none":
        return []
    words = which.split()
    kinds = [word for word in words if word not in ("all", "interface")]
    changed = {row["id"] for row in boards if ("interface" not in words or row.get("interface") in (interface, "shared"))
               and (not kinds or row.get("kind") in kinds)}
    bases = {row["id"] for row in boards if row.get("kind") != "system"} & changed     # as build.py _base_boards has it
    return [row["id"] for row in boards if row.get("status") == "approved"
            and (row["id"] in changed or bases & set(row.get("needs") or []))]


def _effects(key):
    """The row of EFFECTS. The way of speaking of each language is one row: voice_ar, voice_en."""
    return EFFECTS["voice" if key.startswith("voice_") else key]


def effect(key, interface, old, new, boards, facets_changed=False, detail_changed=False):
    """What a change does. "old" and "new" are lists of option keys."""
    changes = []
    if key in LIST_KEYS:
        changes = (["added"] if set(new) - set(old) else []) + (["removed"] if set(old) - set(new) else [])
    elif old != new or detail_changed:
        changes = ["any"]
    actions, rebuild, review, blocks, notes = set(), "none", set(), [], []
    for change in changes:
        does, scope, which, block, note = _effects(key)[change]
        actions |= set(does.split())
        if key == "languages" and interface:    # one interface that differs from the project
            scope, which = "interface", "interface"
        rebuild = max(rebuild, scope, key=("none", "interface", "all").index)
        review |= set(_review(boards, which, interface))
        blocks += [block] if block else []
        notes += [note] if note else []
    if key in LIST_KEYS and not changes and (old != new or detail_changed):
        actions, rebuild, notes = {"build"}, "interface" if interface else "all", ["only the order or a detail changed"]
        changes, review = ["any"], set(_review(boards, "interface" if interface else "all", interface))
    if changes and facets_changed:
        actions.add("rematch")
    if not changes:
        notes = ["nothing changes"]
    return {"key": key_name(key, interface), "scope": "interface:" + interface if interface else "project",
            "actions": [a for a in ACTIONS if a in actions], "rebuild": rebuild,
            "review": [row["id"] for row in boards if row["id"] in review], "blocks": blocks, "note": "; ".join(notes)}


def _facet_view(config):
    return (config.get("project", {}).get("lang"), config.get("interfaces"))


def _facet_values(view):
    lang, interfaces = view
    pick = lambda row: row.get("value") if isinstance(row, dict) else None
    return pick(lang), {name: {f: pick(v) for f, v in rows.items()} for name, rows in (interfaces or {}).items()}


# ---------------------------------------------------------------- change

class Change:
    """One write of the config: every changed key gets the same revision and its own history line."""

    def __init__(self, project, options):
        self.project, self.options = project, options
        self.config = load(project.design)
        self.before = copy.deepcopy(self.config)
        derive(self.config, project.design, options)
        self.boards = _boards(project.design)
        self.rev = self.config["answers"]["rev"] + 1
        self.history, self.notes = [], []

    def put(self, key, interface, values, source, qid, detail=None, evidence="", said="", waiver=None, always=None):
        """Store one answer. Returns its effect, or None when nothing changed."""
        bucket = _bucket(self.config, interface)
        old = bucket.get(key)
        if old and detail is None and values == _values(old):
            detail = old.get("detail")
        entry = {"value": _shape(key, values)}
        if detail:
            entry["detail"] = detail
        entry.update({"source": source, "q": qid})
        if evidence and source != "user":
            entry["evidence"] = evidence
        if said:
            entry["said"] = said
        if waiver:
            entry["waiver"] = waiver
        entry.update(self.options.carried(key, values, detail))
        always = always if always is not None else (old or {}).get("tags_always")
        if always:
            entry["tags_always"] = always
        if old:
            if source != "user" and all(old.get(k) == entry.get(k) for k in ("value", "detail")):
                # The same value again: who decided it first stays; only what the option gives can be newer.
                given = {k: entry[k] for k in ("tags", "devices", "tags_always") if k in entry}
                entry = dict(old, **given)
            if {k: v for k, v in entry.items() if k != "rev"} == {k: v for k, v in old.items() if k != "rev"}:
                return None
        view = _facet_view(copy.deepcopy(self.config))
        entry["rev"] = self.rev
        bucket[key] = entry
        derive(self.config, self.project.design, self.options)
        result = effect(key, interface, _values(old), values, self.boards,
                        _facet_values(view) != _facet_values(_facet_view(self.config)),
                        (old or {}).get("detail") != entry.get("detail"))
        self.history.append({"rev": self.rev, "date": base.today(), "key": key_name(key, interface),
                             "old": (old or {}).get("value"), "new": entry["value"], "source": source, "effect": result})
        return result

    def settle(self, qid, pending=None, unanswered=False):
        """Keep the two lists of open questions right."""
        answers = self.config["answers"]
        answers["pending"] = [row for row in answers["pending"] if row.get("q") != qid]
        answers["unanswered"] = [row for row in answers["unanswered"] if row != qid]
        if pending:
            answers["pending"].append({"q": qid, "text": pending})
        if unanswered:
            answers["unanswered"].append(qid)

    def save(self):
        """Write the config, the history and the devices. Returns True when the config changed."""
        design = self.project.design
        derive(self.config, design, self.options)
        dirty = self.config != self.before
        if dirty:
            answers = self.config["answers"]
            answers["rev"], answers["updated"] = self.rev, base.today()
            history = os.path.join(design, "understanding", "answers", "history.jsonl")
            for path in (history, os.path.join(design, "interfaces.json")):
                uixlib.check_write(path)        # refuse before the first write, not between two files
            base.write_json(config_path(design), self.config)
            if self.history:
                old = base.read_text(history) if os.path.isfile(history) else ""
                base.write_text(history, old + "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in self.history))
        self.notes += write_devices(self.config, design, self.options)
        return dirty


@base.locked
def apply(project, answers, data):
    """Put the parsed answers of a board into the config. Returns (Change, [problem])."""
    if any(answers.get(k) != data.get(k) for k in ("project", "set", "rev")):
        raise UserError("the answers and the questions file are not from the same board")
    change, problems = Change(project, Options(project.design, data)), []
    config = change.config
    if answers.get("project") != config.get("project", {}).get("id"):
        raise UserError("these answers belong to the project \"%s\"" % answers.get("project"))
    known = [row["id"] for row in base.load_interfaces(project.design)]
    given, held = answers.get("answers") or {}, answers.get("held") or {}
    for qid, (question, name) in board.index(data).items():
        interface = None if name == "*" else name
        path = question.get("config") or ""
        key = path.rsplit(".", 1)[-1]
        facet = question["code"][2:] if question["code"].startswith("T-") else None
        entry = given.get(qid)
        if entry and entry["status"] == "not_asked":
            if key in _keys():
                change.settle(qid)
            continue
        if facet in base.INTERFACE_FACETS:
            if not entry or entry["status"] in ("unanswered", "text") or entry["options"] == ["auto"]:
                problems.append("%s: %s" % (qid, "%s Choose %s from evidence in the project files, save it "
                                            "with understanding.py facet --evidence \"answer:%s; <path>:<line>\", and show the "
                                            "choice at the next stop. No file shows it: write claude: <reason> in place of the "
                                            "path, which means chosen by Claude, not confirmed" % (
                                                "read the user's own words first: \"%s\"." % entry["text"]
                                                if entry and entry["status"] == "text" else "the user left this to you.", facet, qid)))
                continue
            by_key = {o["key"]: o for o in question["options"]}
            tags = [t for k in entry["options"] for t in (by_key[k].get("tags") or {}).get(facet, [])]
            try:
                base.set_facet(project, interface, facet, tags, "answer:" + qid)
            except UserError as exc:
                problems.append("%s: %s" % (qid, exc))
            continue
        if key not in _keys():
            continue  # an understanding question or a board question: the session reads it from the answers file
        if interface and interface not in known:
            problems.append("%s: the interface \"%s\" is not in interfaces.json" % (qid, interface))
            continue
        old = ((config["answers"]["interfaces"].get(interface) or {}) if interface else config["answers"]["project"]).get(key)
        if entry is None or entry["status"] == "unanswered":
            # Not answering never removes what is there.
            change.settle(qid, unanswered=not old)
            if entry is None:
                problems.append("%s: %s" % (qid, "its answer has a conflict and was not applied" if qid in held
                                            else "no answer was found"))
            continue
        if entry["status"] == "text":
            change.settle(qid, pending=entry["text"], unanswered=not old)
            continue
        source = {"chosen": "user", "detected": "detected"}.get(entry["status"], "auto")
        outside = board.option_keys(question, external=True)
        if source != "user" and (question.get("external") and entry["status"] == "accepted" or set(entry["options"]) & set(outside)):
            problems.append("%s: something outside the project needs the user's own choice" % qid)
            change.settle(qid, unanswered=not old)
            continue
        if old and old["source"] == "user" and source != "user" and old.get("rev", 0) > data.get("config_rev", -1):
            change.notes.append("%s: kept the user's own answer; this board is older" % qid)
            continue
        per = question["per"][name]
        proposed = set(entry["options"]) == set(per["recommended"])
        detail = per.get("detail") if proposed else None
        if detail:
            try:
                _check_detail(project, key, detail)
            except UserError as exc:
                problems.append("%s: %s" % (qid, exc))
                continue
        change.put(key, interface, entry["options"], source, qid, detail,
                   per.get("evidence", "") if proposed else "", always=per.get("tags_always") or {})
        change.settle(qid)
        if entry["options"] == ["auto"] and any("tags" in o for o in question["options"]):
            change.notes.append("%s: Auto has no proposal yet, so its tags stay unknown" % qid)
    if data["set"] == "main":
        config["answers"]["questions"] = {"set": data["set"], "rev": data["rev"]}
    change.save()
    return change, problems


def _target(project, key, interface):
    """(answer key, interface or None, question id) from what was typed."""
    key = key[len("project."):] if key.startswith("project.") else key
    match = re.match(r"^interfaces\.([a-z][a-z0-9-]*)\.([a-z_]+)$", key)
    if match:
        interface, key = match.groups()
    question = _keys().get(key)
    if not question:
        raise UserError("there is no answer key \"%s\"; use one of: %s" % (key, ", ".join(_keys())))
    if interface:
        base.need_interface(project.design, interface)
        if not question["per_interface"] and key != "languages":
            raise UserError("\"%s\" is one answer for the whole project; leave --interface out" % key)
    elif question["per_interface"]:
        raise UserError("\"%s\" is answered for each interface; add --interface" % key)
    return key, interface, question["code"] + ("@" + interface if interface else "")


def change_one(project, key, interface, value, detail=None, said="", waiver=None):
    """The change of one key, ready to save. Returns (Change, effect)."""
    key, interface, qid = _target(project, key, interface)
    question, options = _keys()[key], Options(project.design)
    values = list(dict.fromkeys(v.strip() for v in value.split(",") if v.strip()))
    if not values:
        raise UserError("--value is empty")
    if len(values) > 1 and (key not in LIST_KEYS or {"auto", "custom"} & set(values)):
        raise UserError("\"%s\" takes one value here" % key)
    source = "user"
    if values == ["auto"]:
        per = options.per.get((key, interface or "*")) or question["default"]
        values, source = list(per.get("auto") or per["recommended"]), "auto"
    elif values == ["custom"]:
        _check_detail(project, key, detail)
    else:
        unknown = [v for v in values if options.get(key, v) is None]
        if unknown:
            raise UserError("\"%s\" has no option %s; use one of: %s, or custom with --detail"
                            % (key, ", ".join(unknown), ", ".join(options.options[key])))
        if detail:
            _check_detail(project, key, detail)
    change = Change(project, options)
    old = _bucket(change.config, interface).get(key)
    result = change.put(key, interface, values, source, qid, detail, said=said, waiver=waiver)
    change.settle(qid)
    return change, result or effect(key, interface, _values(old), _values(old), change.boards)


def preview(project):
    """The effect of changing each answered key, for a settings board."""
    config, boards, rows = load(project.design), _boards(project.design), {}
    names = [row["id"] for row in base.load_interfaces(project.design)]
    for key, question in _keys().items():
        for interface in names if question["per_interface"] else [None]:
            # For a list, adding is the larger change, so that is the one to warn about.
            does = effect(key, interface, [], ["?"], boards)
            entry = ((config["answers"]["interfaces"].get(interface) or {}) if interface else config["answers"]["project"]).get(key)
            if entry:
                rows[question["code"] + ("@" + interface if interface else "")] = {
                    "review": len(does["review"]), "rebuild": does["rebuild"], "blocks": does["blocks"]}
    return {"v": 1, "effects": rows}


# ---------------------------------------------------------------- import

@base.locked
def import_config(project, source):
    """Proposals from another project's config. Nothing is applied."""
    path = os.path.join(source, "board.config.json") if os.path.isdir(source) else source
    if os.path.realpath(path) == os.path.realpath(config_path(project.design)):
        raise UserError("this is the config of the same project")
    other = _versioned(path)[0]
    name = (other.get("project") or {}).get("name") or (other.get("project") or {}).get("id") or "another project"
    answers = other.get("answers") or {}
    known = [row["id"] for row in base.load_interfaces(project.design)]
    options, proposals, dropped = Options(project.design), [], []
    rows = [(None, key, entry) for key, entry in (answers.get("project") or {}).items()]
    for interface, bucket in (answers.get("interfaces") or {}).items():
        rows += [(interface, key, entry) for key, entry in bucket.items()]
    for interface, key, entry in rows:
        question, where = _keys().get(key), key_name(key, interface)
        if not question or not isinstance(entry, dict) or "value" not in entry:
            continue  # a facet or a key this version does not know
        values, detail = _values(entry), copy.deepcopy(entry.get("detail"))
        reason = None
        if question["code"] in NOT_IMPORTED:
            reason = "this is decided again in every project"
        elif interface and interface not in known:
            reason = "there is no interface \"%s\" here" % interface
        elif interface and not question["per_interface"]:
            reason = "this is one question for the whole project here"
        elif (detail and "path" in detail) or values == ["existing"] or values == ["project-system"]:
            reason = "it points to a file or code of the other project"
        elif values == ["auto"]:
            reason = "Auto is worked out again for this project"
        if reason:
            dropped.append({"key": where, "reason": reason})
            continue
        custom = values == ["custom"] or any(v not in options.options[key] for v in values)
        proposal = {"q": question["code"] + ("@" + interface if interface else ""), "options": [] if custom else values,
                    "text": ""}
        if custom:
            proposal["text"] = ", ".join(str(v) for v in (detail or {}).values() if isinstance(v, (str, int, float))) \
                if values == ["custom"] else ", ".join(values)
            if not proposal["text"]:
                dropped.append({"key": where, "reason": "it has no value that can be shown"})
                continue
            if detail:
                proposal["detail"] = detail
        proposal.update({"why": "It is the answer in %s." % name, "kind": "config", "preselect": False,
                         "evidence": "config:%s#%s" % (path.replace(os.sep, "/"), where)})
        proposals.append(proposal)
    data = {"v": 1, "from": name, "proposals": proposals, "dropped": dropped}
    base.write_json(os.path.join(project.design, "understanding", "import.json"), data)
    return data


# ---------------------------------------------------------------- command line

def _print_effect(result):
    print(json.dumps(result, ensure_ascii=False))


def _cmd_apply(args, project):
    answers = base.read_json(args.answers)
    data = base.read_json(args.questions) if args.questions else base.find_questions(project.design, answers)
    change, problems = apply(project, answers, data)
    for line in change.history:
        print("%s = %s (%s)" % (line["key"], json.dumps(line["new"], ensure_ascii=False), line["source"]))
        if line["old"] is not None:
            _print_effect(line["effect"])
    for text in change.notes:
        print("note: " + text)
    open_rows = change.config["answers"]
    for row in open_rows["pending"]:
        print("to read: %s: %s" % (row["q"], row["text"]))
    if open_rows["unanswered"]:
        print("not answered: " + ", ".join(open_rows["unanswered"]))
    for text in problems:
        print("problem: " + text)
    print("answers rev %d, %d changed" % (open_rows["rev"], len(change.history)))
    return 1 if problems else 0


def _detail(text):
    if not text:
        return None
    try:
        detail = json.loads(text)
    except ValueError as exc:
        raise UserError("--detail is not valid JSON: %s" % exc)
    if not isinstance(detail, dict):
        raise UserError("--detail must be a JSON object")
    return detail


def _cmd_set(args, project):
    if not args.said.strip():
        raise UserError("--said needs the user's own words")
    if bool(args.waiver) != bool(args.advice):
        raise UserError("--waiver and --advice go together")
    if args.waiver and not re.match(r"^W-\d+$", args.waiver):
        raise UserError("--waiver must be the id that rules.py waiver add gave, for example W-3")
    waiver = {"exception": args.waiver, "advice": args.advice} if args.waiver else None
    with base.write_lock(project.design):
        change, result = change_one(project, args.key, args.interface, args.value, _detail(args.detail), args.said, waiver)
        if not args.dry_run:
            change.save()
    _print_effect(result)
    if args.dry_run:
        print("nothing was written")
        return 0
    for text in change.notes:
        print("note: " + text)
    print("answers rev %d" % change.config["answers"]["rev"])
    return 0


def _cmd_effect(args, project):
    if args.all:
        print(json.dumps(preview(project), ensure_ascii=False, indent=2))
        return 0
    if not args.key or not args.value:
        raise UserError("effect needs --key and --value, or --all --preview")
    _print_effect(change_one(project, args.key, args.interface, args.value, _detail(args.detail))[1])
    return 0


def _cmd_import(args, project):
    data = import_config(project, args.source)
    for row in data["proposals"]:
        print("%s = %s" % (row["q"], ", ".join(row["options"]) or row["text"]))
    for row in data["dropped"]:
        print("left out %s: %s" % (row["key"], row["reason"]))
    print("wrote understanding/import.json (%d proposals from %s)" % (len(data["proposals"]), data["from"]))
    return 0


def _cmd_show(args, project):
    config = load(project.design)
    answers = config["answers"]
    if args.interface:
        base.need_interface(project.design, args.interface)
    buckets = [] if args.interface else [(None, answers["project"])]
    buckets += [(name, rows) for name, rows in answers["interfaces"].items() if args.interface in (None, name)]
    for interface, rows in buckets:
        for key, entry in rows.items():
            value = json.dumps(entry["value"], ensure_ascii=False)
            if key in CONFIG_FACETS:
                print("%s = %s (from %s)" % (key_name(key, interface), value, ", ".join(entry["from"]) or "no answer yet"))
                continue
            detail = " " + json.dumps(entry["detail"], ensure_ascii=False) if entry.get("detail") else ""
            waiver = ", exception %s" % entry["waiver"]["exception"] if entry.get("waiver") else ""
            print("%s = %s%s (%s, %s, rev %s%s)" % (key_name(key, interface), value, detail, entry["q"], entry["source"],
                                                   entry["rev"], waiver))
    for row in answers["pending"]:
        print("to read: %s: %s" % (row["q"], row["text"]))
    if answers["unanswered"]:
        print("not answered: " + ", ".join(answers["unanswered"]))
    print("answers rev %d" % answers["rev"])
    return 0


def _main(argv):
    parser = argparse.ArgumentParser(prog="boardconfig.py", description="Keep the answers, and forecast what a change does.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, func, text):
        sub = commands.add_parser(name, help=text, description=text)
        base.add_project_args(sub)
        sub.set_defaults(func=func)
        return sub

    sub = add("apply", _cmd_apply, "put parsed answers into board.config.json")
    sub.add_argument("--answers", required=True)
    sub.add_argument("--questions", help="the questions file (default: found by set and rev)")
    for name, func, text in (("set", _cmd_set, "change one answer"), ("effect", _cmd_effect, "show what a change would do")):
        sub = add(name, func, text)
        sub.add_argument("--key", required=name == "set")
        sub.add_argument("--interface")
        sub.add_argument("--value", required=name == "set", help="option key, keys with commas, auto, or custom")
        sub.add_argument("--detail", help="JSON object for a custom value")
        if name == "set":
            sub.add_argument("--said", required=True, help="the user's own words")
            sub.add_argument("--waiver", help="id of the exception the user insisted on")
            sub.add_argument("--advice", help="what was advised instead")
            sub.add_argument("--dry-run", action="store_true", help="only show the effect")
        else:
            sub.add_argument("--all", action="store_true", help="every answered key, for a settings board")
            sub.add_argument("--preview", action="store_true", help="goes with --all")
    sub = add("import", _cmd_import, "make proposals from another project's config")
    sub.add_argument("--from", dest="source", required=True, help="the other board.config.json")
    sub = add("show", _cmd_show, "show the saved answers")
    sub.add_argument("--interface")
    args = parser.parse_args(argv)
    return args.func(args, base.find_project(args.project, args.design))


def main(argv=None):
    return base.run_main(_main, argv)


if __name__ == "__main__":
    sys.exit(main())
