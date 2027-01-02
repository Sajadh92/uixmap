#!/usr/bin/env python3
"""UIX-Map questions: make, check, build and read back a questions board.

The parser reads ids and option keys, never labels, and it never guesses: whatever is not
clear becomes a named problem and is not applied.
Python 3.9, standard library only.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import base64
import contextlib
import copy
import functools
import html
import json
import os
import re

import understanding as base
from understanding import UserError

CATALOGUE = os.path.join(base.PLUGIN, "data", "questions.catalog.json")
BOARD_DIR = os.path.join(base.PLUGIN, "templates", "engine", "questions-board")
SHELL = os.path.join(base.PLUGIN, "templates", "engine", "shell")
LOOKS = os.path.join(base.PLUGIN, "data", "styles")
SETS = ("main", "understanding", "settings", "mid")
KINDS = ("one", "many", "text")
RTL_LANGS = {"ar", "ckb", "fa", "he", "ur", "ps", "sd", "ug", "yi", "dv"}

CODE_RE = re.compile(r"^[A-Z][A-Za-z0-9-]{0,15}$")
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# Used only when the board template is not there; else the keys of its English file are the rule.
UI_KEYS = ("home lead copy copied copy_failed reset undo change recommended unanswered text_label text_wins ready missing_title "
           "same_for_all storage_off detected imported use_this current effect_review effect_rebuild effect_none theme").split()

WORDS = {
    "en": {"import_same": "Imported from {name}, and it is also our own proposal: {a}. {why}",
           "import_other": "Imported from {name}: {a}. Our own proposal is: {b}. {why}",
           "import_only": "Imported from {name}: {a}. {why}", "only_if": "Only if", "proposed": "proposed", "fits": "fits your product", "why": "Why",
           "none": "\"None\" is chosen together with another answer.",
           "later": "The questions about each interface are not here yet ({n} for each one). They come on a second board, "
                    "once your interfaces are known.",
           "how": "Answer with one line for each question, for example: {id} = 2   or   {id} : your own words"},
    "ar": {"import_same": "مستورد من {name}، وهو نفس مقترحنا: {a}. {why}",
           "import_other": "مستورد من {name}: {a}. أما مقترحنا فهو: {b}. {why}",
           "import_only": "مستورد من {name}: {a}. {why}", "only_if": "فقط إذا", "proposed": "مقترح", "fits": "يناسب منتجك", "why": "السبب",
           "none": "تم اختيار \"لا شيء مما سبق\" مع إجابة أخرى.",
           "later": "الأسئلة الخاصة بكل واجهة ليست هنا بعد ({n} لكل واجهة). ستأتي في لوحة ثانية بعد أن نعرف واجهاتك.",
           "how": "أجب بسطر واحد لكل سؤال، مثلا: {id} = 2   أو   {id} : إجابتك بكلماتك"},
}


def words(lang):
    return WORDS.get(lang, WORDS["en"])


def in_lang(labels, lang):
    return labels.get(lang) or labels.get("en") or ""


def ids_of(question):
    """[(id, interface or "*")] of one question; the interfaces are the keys of "per"."""
    if question.get("per_interface"):
        return [("%s@%s" % (question["code"], name), name) for name in question.get("per", {})]
    return [(question["code"], "*")]


def index(data):
    """{id: (question, interface or "*")} in board order."""
    return {qid: (question, name) for question in data.get("questions", []) for qid, name in ids_of(question)}


# ---------------------------------------------------------------- conditions

def refs(cond):
    """Every question named by a condition."""
    if not isinstance(cond, dict):
        return []
    found = [cond["q"]] if "q" in cond else []
    for part in list(cond.get("all", [])) + list(cond.get("any", [])) + [cond.get("not")]:
        found += refs(part)
    return found


def ref_id(ref, interface, questions):
    """"C3" inside a per-interface question means the same interface."""
    if "@" in ref:
        return ref
    question = questions.get(ref)
    return "%s@%s" % (ref, interface) if question and question.get("per_interface") else ref


def eval_cond(cond, interface, state, questions):
    """True, False, or None when it depends on an answer that is held back.

    state: {id: {"keys": [...], "answered": bool}}; an id with the value None is held back.
    The key "@interface" in a condition stands for the id of the interface being asked about.
    """
    if not cond:
        return True
    if "all" in cond or "any" in cond:
        stop = "any" in cond
        parts = [eval_cond(c, interface, state, questions) for c in cond["any" if stop else "all"]]
        return stop if stop in parts else None if None in parts else not stop
    if "not" in cond:
        value = eval_cond(cond["not"], interface, state, questions)
        return None if value is None else not value
    entry = state.get(ref_id(cond["q"], interface, questions), {"keys": [], "answered": False})
    if entry is None:
        return None
    if "answered" in cond:
        return entry["answered"] == bool(cond["answered"])
    keys = set(entry["keys"])
    if "is" in cond:
        return keys == {cond["is"]}
    wanted = [interface if key == "@interface" else key for key in cond.get("has_any", cond.get("has_all", []))]
    return bool(keys & set(wanted)) if "has_any" in cond else keys >= set(wanted)


def visible_ids(data, state):
    """{id: True | False | None}. The answers of a hidden question do not count."""
    questions = {q["code"]: q for q in data["questions"]}
    rows, shown = index(data), {}
    for _ in range(len(questions) + 1):
        seen = {qid: value for qid, value in state.items() if shown.get(qid) is not False}
        now = {qid: eval_cond(question.get("show_if"), name, seen, questions) for qid, (question, name) in rows.items()}
        if now == shown:
            break
        shown = now
    return shown


# ---------------------------------------------------------------- new

def _question(entry, lang, vocabulary):
    """One catalogue question in one language, with no proposals yet."""
    options = entry["options"]
    title = in_lang(entry["title"], lang)
    if "facet" in entry:
        facet = vocabulary[entry["facet"]]
        title = title or facet["question"]
        options = [{"key": tag["key"], "tags": {entry["facet"]: [tag["key"]]},
                    "label": {"en": tag.get("en") or tag["key"], "ar": tag.get("ar") or tag["key"]}}
                   for tag in facet["tags"]] + options
    made = []
    for option in options:
        option = dict(option, label=in_lang(option["label"], lang))
        if "hint" in option:
            option["hint"] = in_lang(option["hint"], lang)
        made.append(copy.deepcopy(option))
    return {"code": entry["code"], "round": entry["round"], "kind": entry["kind"],
            "per_interface": entry["per_interface"], "ask": True, "config": entry["config"], "title": title,
            "external": entry["external"], "options": made,
            "text": {"allowed": True, "placeholder": in_lang(entry["placeholder"], lang)},
            **{k: entry[k] for k in ("max", "said_lang") if k in entry}, "show_if": copy.deepcopy(entry["show_if"]), "per": {}}


def _empty_per(recommended, why):
    """"general" says that nobody has thought of this product yet: the proposal is that of the catalogue."""
    return {"recommended": list(recommended), "why": why, "evidence": "", "preselect": False, "general": True,
            "detected": False, "tags_always": {}, "current": None, "imported": None, "effect": None}


def option_keys(question, external=None):
    return [o["key"] for o in question["options"] if external is None or bool(o.get("external")) == external]


def language_option(lang):
    rtl = lang.split("-")[0] in RTL_LANGS
    return {"key": lang, "label": lang, "label_native": lang, "dir": "rtl" if rtl else "ltr",
            "tags": {"lang": ["rtl"] if rtl else []}}


def _add_option(question, option):
    if option["key"] not in option_keys(question):
        # An old board has "auto" as its last option.
        last = len(question["options"]) - ("auto" in option_keys(question)[-1:])
        question["options"].insert(last, option)


def _defaults(question, entry, lang, interfaces, code_read):
    """The proposal used when nobody proposed anything better. code_read: the readers found a project to read."""
    code = question["code"]
    if code in ("C2", "U13"):
        _add_option(question, language_option(lang))
        return [lang]
    if code == "F3" and lang in option_keys(question):
        return [lang]
    if code == "U2" and interfaces:
        for row in interfaces:
            _add_option(question, {"key": row["id"], "label": row["name"]})
        return [row["id"] for row in interfaces]
    if code == "C5" and code_read:
        return ["existing"]
    if code == "D1" and not code_read:
        return ["none"]
    return entry["default"]["recommended"]


def _keep_safe(question, per):
    """The proposal is chosen already, so the owner changes only what they do not like. An outside action never is."""
    outside = option_keys(question, external=True)
    per["preselect"] = bool(per["recommended"]) and not question.get("external") and not set(per["recommended"]) & set(outside)


def _merge_proposal(question, per, proposal):
    for option in proposal.get("options", []):
        if isinstance(option, dict) and option.get("key"):
            known = next((o for o in question["options"] if o["key"] == option["key"]), None)
            if known and option.get("said"):        # the same three sentences, now from the texts of this product
                known["said"] = [str(line) for line in option["said"]][:3]
            _add_option(question, dict({"label": option["key"]}, **option))
    if proposal.get("recommended") == ["auto"]:
        return "proposals: %s says \"auto\". That is no proposal: name the best option for this product" % proposal["q"]
    for key in ("recommended", "why", "evidence", "detected", "tags_always", "detail", "text", "candidates"):
        if key in proposal:
            per[key] = copy.deepcopy(proposal[key])
    per["general"] = not str(proposal.get("why") or "").strip()
    return None


def labels_of(question, keys):
    by_key = {o["key"]: o.get("label", o["key"]) for o in question["options"]}
    return ", ".join(by_key.get(key, key) for key in keys)


def _merge_import(question, per, proposal, name, lang, proposed):
    """Put an imported answer beside our own proposal. Returns a warning, or None."""
    options, text = proposal.get("options") or [], proposal.get("text") or ""
    unknown = [key for key in options if key not in option_keys(question)]
    if unknown:
        return "import: %s has no option %s; the imported answer was left out" % (proposal["q"], ", ".join(unknown))
    detail = proposal.get("detail")
    if options:
        same = proposed and set(options) == set(per["recommended"])
    else:
        same = proposed and bool(detail) and detail == per.get("detail")
    shown = labels_of(question, options) if options else text
    ours = labels_of(question, per["recommended"])
    sentence = "import_same" if same else "import_other" if proposed else "import_only"
    per["why"] = words(lang)[sentence].format(name=name, a=shown, b=ours, why=per["why"])
    if options:
        per["recommended"] = list(options)
    per["imported"] = {"from": name, "options": list(options), "text": text}
    if detail:
        per["imported"]["detail"] = copy.deepcopy(detail)
    return None


def config_entry(config, question, interface):
    """The saved answer entry that this question writes to, or None."""
    path = question.get("config") or ""
    answers = config.get("answers") or {}
    if path.startswith("project."):
        return (answers.get("project") or {}).get(path[len("project."):])
    if path.startswith("interfaces.*."):
        return ((answers.get("interfaces") or {}).get(interface) or {}).get(path[len("interfaces.*."):])
    return None


def entry_text(entry):
    """The readable value of a "custom" answer."""
    detail = entry.get("detail") or {}
    flat = [str(value) for value in detail.values() if isinstance(value, (str, int, float))]
    return entry.get("said") or ", ".join(flat)


def _apply_current(question, per, entry):
    values = entry["value"] if isinstance(entry["value"], list) else [entry["value"]]
    if values == ["custom"]:
        per["current"], per["general"] = {"options": [], "text": entry_text(entry)}, False
        return
    per["current"] = {"options": list(values), "text": ""}
    if all(value in option_keys(question) for value in values):
        # Leaving the board as it is keeps the current answer.
        per["recommended"], per["general"] = list(values), False


ASKED_IN_CHAT = ("project.publish",)        # the owner needs it before the first page opens, so it is asked at stop 0
PAGE_DATA_RE = re.compile(r"<script[^>]*>\s*(\{.*?)</script>", re.S)


def _json_or_none(text):
    try:
        data = json.loads(text)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _seen_revs(design, set_name):
    """The numbers of this set that the user may have seen: a page was built from them, or answers came back."""
    revs, answers, dist = set(), os.path.join(design, "understanding", "answers"), os.path.join(design, "dist")
    found = []
    for name in os.listdir(answers) if os.path.isdir(answers) else []:
        match = re.match(r"^%s-r(\d+)\." % re.escape(set_name), name)
        if match:
            revs.add(int(match.group(1)))
        if name.endswith(".json"):
            found.append(_json_or_none(_loose_text(os.path.join(answers, name))))
    for name in os.listdir(dist) if os.path.isdir(dist) else []:
        if re.match(r"^questions.*\.html$", name):
            found += map(_json_or_none, PAGE_DATA_RE.findall(_loose_text(os.path.join(dist, name))))
    return revs | {data["rev"] for data in found if data and data.get("set") == set_name and isinstance(data.get("rev"), int)}


def _loose_text(path):
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _renumber(project, data, path):
    """Give a changed board a new number when the user may have seen the old one. Returns a sentence for the output, or ""."""
    seen = _seen_revs(project.design, data["set"]) if project else set()
    if data["rev"] not in seen:
        return ""
    old, data["rev"] = data["rev"], max([_next_rev(project.design, data["set"], path)] + [rev + 1 for rev in seen])
    return "\nrev %d was built or answered already, so this board is rev %d now; build it again" % (old, data["rev"])


def _next_rev(design, set_name, out):
    folder, revs = os.path.join(design, "understanding"), [0]
    paths = [out] + [os.path.join(folder, name) for name in (os.listdir(folder) if os.path.isdir(folder) else [])
                     if re.match(r"^questions.*\.json$", name)]
    for path in paths:
        if os.path.isfile(path):
            data = base.read_json(path)
            if data.get("set") == set_name and isinstance(data.get("rev"), int):
                revs.append(data["rev"])
    answers = os.path.join(folder, "answers")
    for name in os.listdir(answers) if os.path.isdir(answers) else []:
        match = re.match(r"^%s-r(\d+)\." % set_name, name)
        if match:
            revs.append(int(match.group(1)))
    return max(revs) + 1


def _pick(entries, only, rounds, open_facets):
    """[(catalogue entry, None or the interfaces to ask about)] for --only."""
    if not only:
        return [(entry, None) for entry in entries if "facet" not in entry]
    wanted, whole = {}, set()
    codes = {entry["code"] for entry in entries}
    for item in only:
        code, _, interface = item.partition("@")
        if code in codes:
            if interface:
                wanted.setdefault(code, []).append(interface)
            else:
                whole.add(code)
        elif not interface and code in rounds and any(e["round"] == code for e in entries):
            whole |= {e["code"] for e in entries if e["round"] == code}
        else:
            raise UserError("--only: \"%s\" is not a question or a round of this board" % item)
    picked = []
    for entry in entries:
        code = entry["code"]
        if code in whole:
            limit = open_facets(entry["facet"]) if "facet" in entry else None
            if limit != []:
                picked.append((entry, limit))
        elif code in wanted:
            if not entry["per_interface"]:
                raise UserError("--only: %s is one question for the whole project; write it without @" % code)
            picked.append((entry, wanted[code]))
    if not picked:
        raise UserError("--only leaves no question to ask")
    return picked


def _say_what_waits(data, waiting):
    """Tell the user, on the first step of the board, that the questions of each interface are still to come."""
    first = next((q["round"] for q in data["questions"] if q["per"]), None)
    if first is None:
        raise UserError("there is no interface yet, and these questions are asked for each interface: %s. Write interfaces.json "
                        "(id and name) from the user's own words first" % ", ".join(waiting))
    data["intro"] = words(data["lang"])["later"].format(n=len(waiting))
    for row in data["rounds"]:
        if row["id"] == first:
            row["note"] = ("%s %s" % (row["note"], data["intro"])).strip()


def _how_to_go_on(waiting, set_name, lang):
    # understanding.py draft needs U2 on the board it reads, so the second board asks it again, with the known interfaces chosen.
    second = "--set understanding --lang %s --only U2,V" % lang if set_name == "understanding" else \
        "--set mid --lang %s --only %s" % (lang, ",".join(waiting))
    return "there is no interface yet, so %d questions for each interface are missing (%s). They come on a second board: write " \
        "interfaces.json (id and name) from the user's own words, then run questions.py new %s\nnote: if the user has already " \
        "named the interfaces, write interfaces.json now and make this board again%s" % (
            len(waiting), ", ".join(waiting), second, ". Run understanding.py draft only after the second board: it keeps the "
            "files that are there" if set_name == "understanding" else "")


def _counted(data):
    """The number of questions the user really gets, and in words what is held back."""
    asked = {qid for q in data["questions"] if q.get("ask", True) for qid, _ in ids_of(q)}
    shown = visible_ids(data, _start_state(data))
    now = sum(1 for qid in asked if shown[qid])
    rest = [(len(asked) - now, "%d more appear after other answers"), (len(shown) - len(asked), "%d found in the project and not asked")]
    return ", ".join(["%d questions the user sees now" % now] + [text % count for count, text in rest if count])


def new(project, set_name, lang, proposals=None, imported=None, only=None, effects=None, out=None, board_dir=None):
    """Make the questions data. Returns (data, output path, [warnings])."""
    design, warnings = project.design, []
    if not base.LANG_RE.match(lang):
        raise UserError("--lang must be a language code such as ar or en")
    config = base.read_json(os.path.join(design, "board.config.json"))
    about = config.get("project") or {}
    if not base.ID_RE.match(str(about.get("id", ""))):
        raise UserError("board.config.json has no valid project.id")
    catalogue, vocabulary = base.read_json(CATALOGUE), base.load_tags(design)
    interfaces = [{"id": r["id"], "name": r.get("name") or r["id"]} for r in base.load_interfaces(design)]
    for row in (proposals or {}).get("interfaces", []):
        if not base.ID_RE.match(str(row.get("id", ""))) or row["id"] == "shared":
            raise UserError("the proposals name an interface with an id that is not valid: %s" % row.get("id"))
        if row["id"] not in [r["id"] for r in interfaces]:
            interfaces.append({"id": row["id"], "name": row.get("name") or row["id"]})
    names = [row["id"] for row in interfaces]

    if set_name == "mid" and not only:
        saved_answers = config.get("answers") or {}
        only = list(dict.fromkeys(saved_answers.get("unanswered", []) + [r["q"] for r in saved_answers.get("pending", [])]))
        if not only:
            raise UserError("no question is open; name the questions of this mid board with --only")
    sets = catalogue["sets"]
    entries = {"main": sets["main"], "settings": sets["main"], "understanding": sets["understanding"]}.get(
        set_name, sets["main"] + sets["understanding"])

    def open_facets(facet):
        rows = []
        for name in names:
            path = base.paths_of(design, name)[1]
            if os.path.isfile(path) and (base.read_json(path).get("facets") or {}).get(facet) == "unknown":
                rows.append(name)
        return rows

    picked = _pick(entries, only, [r["id"] for r in catalogue["rounds"]], open_facets)

    # A later board starts from the main board, so options and reasons made for this project stay.
    saved_path = os.path.join(design, "understanding", "questions.json")
    saved = {}
    if set_name in ("settings", "mid") and os.path.isfile(saved_path):
        main_board = base.read_json(saved_path)
        if main_board.get("lang") == lang:
            saved = {q["code"]: q for q in main_board.get("questions", [])}

    questions, found_flag = [], {}
    code_read = os.path.isdir(os.path.join(design, "understanding", "reading"))
    for entry, limit in picked:
        code = entry["code"]
        question = copy.deepcopy(saved.get(code)) or _question(entry, lang, vocabulary)
        kept_per, question["per"], question["ask"] = question["per"], {}, True
        default = _defaults(question, entry, lang, interfaces, code_read)
        unknown = [name for name in limit or [] if name not in names]
        if unknown:
            raise UserError("--only: interface %s is not in interfaces.json" % ", ".join(unknown))
        for name in (limit or names) if question["per_interface"] else ["*"]:
            per = copy.deepcopy(kept_per.get(name)) or _empty_per(default, in_lang(entry["why"], lang))
            per.update({"current": None, "effect": None})
            question["per"][name] = per
        found_flag[code] = [o["key"] for o in question["options"] if o.pop("if_found", False)]
        questions.append(question)
    data = {"v": 1, "project": about["id"], "set": set_name, "rev": 0, "config_rev": (config.get("answers") or {}).get("rev", 0),
            "lang": lang, "dir": "rtl" if lang.split("-")[0] in RTL_LANGS else "ltr",
            "title": "%s · %s" % (in_lang(catalogue["titles"][set_name], lang), about.get("name") or about["id"]),
            "ui": {}, "interfaces": interfaces, "rounds": [], "questions": questions, "conflicts": []}
    by_code = {q["code"]: q for q in questions}

    def targets(qid, source):
        code, _, interface = str(qid).partition("@")
        question = by_code.get(code)
        if question is None:
            if not only:
                warnings.append("%s: there is no question %s on this board" % (source, qid))
            return []
        rows = [(question, per) for name, per in question["per"].items() if interface in ("", name)]
        if not rows:
            warnings.append("%s: %s names an interface that is not on this board" % (source, qid))
        return rows

    proposed = set()
    for proposal in (proposals or {}).get("proposals", []):
        for question, per in targets(proposal.get("q"), "proposals"):
            wrong = _merge_proposal(question, per, proposal)
            if wrong:
                warnings.append(wrong)
            else:
                proposed.add(id(per))
    for proposal in (imported or {}).get("proposals", []):
        for question, per in targets(proposal.get("q"), "import"):
            warnings += filter(None, [_merge_import(question, per, proposal, imported.get("from", "import"), lang,
                                                           id(per) in proposed)])
    for question in questions:
        used = {key for per in question["per"].values() for key in per["recommended"]}
        question["options"] = [o for o in question["options"] if o["key"] not in found_flag[question["code"]] or o["key"] in used]
        for qid, name in ids_of(question):
            per = question["per"][name]
            if set_name in ("settings", "mid"):
                per["detected"] = False  # the user is asked on purpose here
            if set_name == "settings":
                entry = config_entry(config, question, name)
                if entry:
                    _apply_current(question, per, entry)
                per["effect"] = ((effects or {}).get("effects") or {}).get(qid)
            _keep_safe(question, per)
            entry = config_entry(config, question, name) if set_name == "main" and question["config"] in ASKED_IN_CHAT else None
            if entry and entry.get("source") == "user":
                _apply_current(question, per, entry)        # answered before this page: shown with what was found, not asked again
                per.update(detected=True, evidence="user: %s" % entry.get("said", ""))
            if any(one and one["text"] and not one["options"] for one in (per["current"], per["imported"])):
                per["preselect"] = False        # words that are there already are shown, and our proposal does not take their place
        question["ask"] = not (question["per"] and all(per["detected"] for per in question["per"].values()))
        # A condition on a question that is not on this board cannot be checked here.
        if any(ref.split("@")[0] not in by_code for ref in refs(question["show_if"])):
            question["show_if"] = None

    for rule in catalogue["conflicts"]:
        if all(ref in by_code for ref in refs(rule["if"])):
            data["conflicts"].append(dict(copy.deepcopy(rule), text=in_lang(rule["text"], lang)))
    for entry, _ in picked:
        if "facet" in entry and entry["kind"] == "many":
            others = [k for k in option_keys(by_code[entry["code"]]) if k not in ("none", "auto")]
            data["conflicts"].append({"id": "K-" + entry["code"], "level": "conflict", "text": words(lang)["none"],
                                      "if": {"all": [{"q": entry["code"], "has_any": ["none"]},
                                                     {"q": entry["code"], "has_any": others}]}})
    used_rounds = {q["round"] for q in questions}
    data["rounds"] = [{"id": r["id"], "title": in_lang(r["title"], lang), "note": in_lang(r["note"], lang)}
                      for r in catalogue["rounds"] if r["id"] in used_rounds]
    order = [r["id"] for r in data["rounds"]]
    questions.sort(key=lambda q: order.index(q["round"]))
    waiting = [q["code"] for q in questions if not q["per"]]
    if waiting:
        _say_what_waits(data, waiting)
        warnings.append(_how_to_go_on(waiting, set_name, lang))

    folder = board_dir or BOARD_DIR
    ui_path = os.path.join(folder, "ui.%s.json" % lang)
    if not os.path.isfile(ui_path):
        ui_path = os.path.join(folder, "ui.en.json")
    if os.path.isfile(ui_path):
        data["ui"] = base.read_json(ui_path)
    else:
        warnings.append("the board template has no ui.en.json, so \"ui\" is empty and build will refuse")
    if lang not in ("ar", "en"):
        warnings.append("the texts are in English; translate them to \"%s\" in the file before build" % lang)

    data["rev"] = _next_rev(design, set_name, out or saved_path)
    path = out or (saved_path if set_name == "main" else
                   os.path.join(design, "understanding", "questions-%s-%d.json" % (set_name, data["rev"])))
    return data, path, warnings


# ---------------------------------------------------------------- validate

def required_ui(board_dir=None):
    path = os.path.join(board_dir or BOARD_DIR, "ui.en.json")
    return list(base.read_json(path)) if os.path.isfile(path) else UI_KEYS


def _validate_question(question, interfaces, rounds, vocabulary, evidence):
    code = question.get("code")
    found = []
    if not isinstance(code, str) or not CODE_RE.match(code):
        return ["the question code \"%s\" is not valid" % code]

    def say(text):
        found.append("%s: %s" % (code, text))

    kind, options, per_all = question.get("kind"), question.get("options"), question.get("per")
    if kind not in KINDS:
        say("\"kind\" must be one, many or text")
    if question.get("round") not in rounds:
        say("the round \"%s\" does not exist" % question.get("round"))
    if not str(question.get("title") or "").strip():
        say("the title is empty")
    if not isinstance(options, list) or not all(isinstance(o, dict) for o in options) or not isinstance(per_all, dict):
        say("\"options\" must be a list of objects and \"per\" an object")
        return found
    keys = [o.get("key") for o in options]
    for option in options:
        key = option.get("key")
        if not isinstance(key, str) or not KEY_RE.match(key):
            say("the option key \"%s\" is not valid (small Latin letters, digits and -)" % key)
        if not str(option.get("label") or "").strip():
            say("the option \"%s\" has no label" % key)
        for facet, tags in (option.get("tags") or {}).items():
            for tag in bad_tag_list(vocabulary, facet, tags):
                say("the option \"%s\" has a tag that does not exist: %s:%s" % (key, facet, tag))
    if len(set(map(str, keys))) != len(keys):
        say("two options have the same key")
    if kind == "text" and [k for k in keys if k != "auto"]:
        say("a text question has no options")
    outside = {o.get("key") for o in options if o.get("external")}
    if question.get("per_interface"):
        if set(per_all) - set(interfaces) or (interfaces and not per_all):
            say("\"per\" must use interface ids of this board")
    elif set(per_all) != {"*"}:
        say("\"per\" must have the one key \"*\"")
    for name, per in per_all.items():
        where = "" if name == "*" else " (%s)" % name
        if not isinstance(per, dict):
            say("\"per\" is not an object" + where)
            continue
        for field in ("recommended", "auto", "candidates"):
            value = per.get(field, [])
            if not isinstance(value, list) or not value:
                # What only the owner can know has no general proposal.
                if field == "recommended" and (value or kind != "text" and code[0] not in "UT" and set(keys) - outside):
                    say("\"%s\" needs at least one option key%s" % (field, where))
                continue
            for key in value:
                if key not in keys:
                    say("\"%s\" names \"%s\", which is not an option%s" % (field, key, where))
            if len(value) > (question.get("max") or len(value) if kind == "many" and "auto" not in value else 1) and field != "candidates":
                say("\"%s\" can hold only one key here%s" % (field, where))
        if set(per.get("auto") or []) & outside:
            say("Auto must never choose something outside the project" + where)
        if per.get("preselect") and (question.get("external") or set(per.get("recommended") or []) & outside):
            say("something outside the project must not be preselected" + where)
        if not str(per.get("why") or "").strip():
            say("\"why\" is empty" + where)
        if per.get("detected"):
            for problem in evidence.problems(per.get("evidence")) if evidence else (
                    [] if per.get("evidence") else ["no evidence"]):
                say("detected, but %s%s" % (problem, where))
        elif question.get("ask") is False:
            say("\"ask\": false needs \"detected\": true and evidence" + where)
        for facet, tags in (per.get("tags_always") or {}).items():
            for tag in bad_tag_list(vocabulary, facet, tags):
                say("\"tags_always\" has a tag that does not exist: %s:%s%s" % (facet, tag, where))
    return found


def bad_tag_list(vocabulary, facet, tags):
    return base.bad_tags(vocabulary, facet, tags) if isinstance(tags, list) else [str(tags)]


def _bad_refs(cond, by_code, per_interface):
    found = []
    for ref in refs(cond):
        code, _, interface = str(ref).partition("@")
        if code not in by_code or (interface and interface not in by_code[code].get("per", {})):
            found.append("names the question \"%s\", which does not exist" % ref)
        elif not interface and by_code[code].get("per_interface") and not per_interface:
            found.append("must say which interface it means: %s@<interface>" % ref)
    return found


def validate(data, vocabulary, project=None, board_dir=None):
    """[message]; empty when the file can be shown."""
    found = []
    if data.get("v") != 1:
        return ["\"v\" must be 1; update the plugin if this file is newer"]
    if not base.ID_RE.match(str(data.get("project", ""))):
        found.append("\"project\" is not a valid id")
    if data.get("set") not in SETS:
        found.append("\"set\" must be one of %s" % ", ".join(SETS))
    if not isinstance(data.get("rev"), int) or data["rev"] < 1:
        found.append("\"rev\" must be a number from 1")
    if not base.LANG_RE.match(str(data.get("lang", ""))) or data.get("dir") not in ("rtl", "ltr"):
        found.append("\"lang\" must be a language code and \"dir\" rtl or ltr")
    if not str(data.get("title") or "").strip():
        found.append("the board has no title")
    missing = [key for key in required_ui(board_dir) if not (data.get("ui") or {}).get(key)]
    if missing:
        found.append("these \"ui\" texts are missing: %s" % ", ".join(missing))
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions or not all(isinstance(q, dict) for q in questions):
        return found + ["there are no questions"]
    interfaces = [row.get("id") for row in data.get("interfaces", [])]
    rounds = [row.get("id") for row in data.get("rounds", [])]
    evidence = base.Evidence(project) if project else None
    for question in questions:
        found += _validate_question(question, interfaces, rounds, vocabulary, evidence)
    codes = [q.get("code") for q in questions]
    found += ["the code %s is there twice" % c for c in sorted({str(c) for c in codes if codes.count(c) > 1})]
    by_code = {q.get("code"): q for q in questions}
    for question in questions:
        found += ["%s: \"show_if\" %s" % (question.get("code"), text)
                  for text in _bad_refs(question.get("show_if"), by_code, question.get("per_interface"))]
    for rule in data.get("conflicts", []):
        if rule.get("level") not in ("conflict", "warn") or not rule.get("text"):
            found.append("conflict %s: needs a text, and the level conflict or warn" % rule.get("id"))
        found += ["conflict %s: %s" % (rule.get("id"), text) for text in _bad_refs(rule.get("if"), by_code, True)]
    return found


# ---------------------------------------------------------------- build

PLACES = {"/*__UXQ_DATA__*/": "data", "/*__UXQ_TOKENS__*/": "css", "/*__UXQ_LOOK__*/": "look"}


def draw(style, shared):
    """One finished screen in a style, drawn from its file in data/styles: boxes, words, icons, and a headline in the letters of the style."""
    say = lambda text: html.escape(str(text), quote=True)
    wide, high = shared["size"]
    looks = ["i{position:absolute;box-sizing:border-box}"] + [".b%d{%s}" % row for row in enumerate(style["looks"])] + [".p%d{inset:0;%s}" % row for row in enumerate(style["page"])]
    boxes = ['<i class="p%d"/>' % number for number in range(len(style["page"]))]
    boxes += ['<i class="b%d" style="left:%gpx;top:%gpx;width:%gpx;height:%gpx"/>' % (look, x, y, w, h) for x, y, w, h, look in style["boxes"]]
    line = lambda x, y, width, text, colour, size, weight, family: (
        '<text x="%g" y="%g" textLength="%g" lengthAdjust="spacingAndGlyphs" fill="%s" font-size="%g" font-weight="%g" font-family="%s">%s</text>'
        % (x, y, width, say(colour), size, weight, say(family), say(text)))
    words = [line(x, y, width, text, *style["fonts"][font]) for x, y, width, text, font in style["words"]]
    icons = ['<g transform="translate(%g %g) scale(%g)" fill="none" stroke="%s" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round">%s</g>'
             % (x, y, size / 24, say(colour), stroke, shared["icons"][icon]) for x, y, size, colour, stroke, icon in style["icons"]]
    head, lines = style["head"], []
    for x, y, width, text in head["lines"]:
        if not head["letters"]:
            words.append(line(x, y, width, text, head["ink"], head["size"], *head["font"]))
            continue
        at, letters = 0, []
        for char in text:
            step, path = head["letters"][char]
            letters.append('<path transform="translate(%g 0)" d="%s"/>' % (round(at, 1), say(path)) if path else "")
            at += step
        lines.append('<g fill="%s" transform="translate(%g %g)%s scale(%.4f %.4f)">%s</g>'
                     % (say(head["ink"]), x, y, " skewX(-12)" if head["slant"] else "", width / at, head["size"] / 100, "".join(letters)))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %g %g" width="%g" height="%g"><style>%s</style><foreignObject width="%g" height="%g"><div xmlns="http://www.w3.org/1999/xhtml" style="position:relative;height:100%%">%s</div></foreignObject>%s</svg>'
            % (wide, high, wide, high, html.escape("".join(looks), quote=False), wide, high, "".join(boxes), "".join(words + icons + lines)))


def pictures(data):
    """{style: drawing} for the options that show one."""
    found = {}
    for name in sorted({str(o.get("picture")) for q in data["questions"] for o in q["options"] if KEY_RE.match(str(o.get("picture") or ""))}):
        path = os.path.join(LOOKS, name + ".json")
        if os.path.isfile(path):
            drawing = draw(base.read_json(path), base.read_json(os.path.join(LOOKS, "icons.json")))
            found[name] = "data:image/svg+xml;base64," + base64.b64encode(drawing.encode("utf-8")).decode("ascii")
    return found


def build_html(data, template, **more):
    """Fill the places of the template in one pass, so text in the data is never replaced. The page wears the look of UIX-Map."""
    for place in PLACES:
        if template.count(place) != 1:
            raise UserError("the template must hold %s exactly once" % place)
    text = json.dumps(dict(data, pictures=pictures(data), **more), ensure_ascii=False, separators=(",", ":"))
    for char in "<>&\u2028\u2029":
        text = text.replace(char, "\\u%04x" % ord(char))
    ours = lambda *names: "\n".join(base.read_text(os.path.join(SHELL, name)) for name in names)
    fill = {"data": text, "css": ours("font.css", "look.css", "shell.css"), "look": ours("look.js")}
    return re.sub("|".join(map(re.escape, PLACES)), lambda match: fill[PLACES[match.group(0)]], template)


# ---------------------------------------------------------------- chat text

def _start_state(data):
    """The answers as they are before the user touches the board."""
    state = {}
    for qid, (question, name) in index(data).items():
        per = question["per"][name]
        if per.get("preselect") or question.get("ask") is False:
            state[qid] = {"keys": resolve(per["recommended"], per), "answered": True}
    return state


def resolve(keys, per):
    """"auto" becomes what Auto means for this question."""
    return list(per.get("auto") or per["recommended"] or keys) if list(keys) == ["auto"] else list(keys)


def _cond_text(cond, interface):
    if "all" in cond or "any" in cond:
        joiner = " + " if "all" in cond else " / "
        return joiner.join(_cond_text(c, interface) for c in cond.get("all", cond.get("any")))
    if "not" in cond:
        return "not (%s)" % _cond_text(cond["not"], interface)
    if "answered" in cond:
        return "%s ?" % cond["q"]
    keys = [cond["is"]] if "is" in cond else cond.get("has_any", cond.get("has_all", []))
    return "%s = %s" % (cond["q"], ", ".join(interface if k == "@interface" else k for k in keys))


def chat_text(data):
    """The same questions as numbered text, for a surface that cannot open a file."""
    say, lines = words(data["lang"]), [data["title"], ""]
    lines += [data["intro"], ""] if data.get("intro") else []
    names = {row["id"]: row["name"] for row in data["interfaces"]}
    shown = visible_ids(data, _start_state(data))
    first = None
    for rnd in data["rounds"]:
        lines += ["%s · %s" % (rnd["id"], rnd["title"]), ""]
        for question in [q for q in data["questions"] if q["round"] == rnd["id"] and q.get("ask", True)]:
            for qid, name in ids_of(question):
                per = question["per"][name]
                first = first or qid
                lines.append("%s | %s%s" % (qid, question["title"], "" if name == "*" else " · " + names.get(name, name)))
                if not shown[qid]:
                    lines.append("   (%s %s)" % (say["only_if"], _cond_text(question["show_if"], name)))
                lines.append("   %s: %s" % (say["why"], per["why"]))
                for number, option in enumerate(question["options"], 1):
                    mark = " (%s)" % say["proposed"] if option["key"] in per["recommended"] else \
                        " (%s)" % say["fits"] if option["key"] in per.get("candidates", []) else ""
                    hint = ": " + option["hint"] if option.get("hint") else ""
                    hint += ": " + " / ".join(option["said"]) if option.get("said") else ""
                    lines.append("   %d. %s%s%s" % (number, option["label"], hint, mark))
                lines.append("")
    lines.append(say["how"].format(id=first))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- parse

LEVELS = {"no_header": "fatal", "stale_set": "fatal", "transit": "warn", "hidden_answered": "warn",
          "unanswered": "info", "needs_reading": "info"}
# The white space of JavaScript's \s, so the checksum is the same in the board and here.
SPACE_RE = re.compile("[\t\n\x0b\x0c\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+")
KEYS_RE = re.compile(r"^([=+!])\s*([a-z0-9-]+(?:\s*,\s*[a-z0-9-]+)*)\s*(?:\(.*\))?$", re.S)
EMPTY_RE = re.compile(r"^\?\s*(?:\(.*\))?$", re.S)
LOOSE_RE = re.compile(r"^([A-Za-z][A-Za-z0-9-]*(?:@[A-Za-z0-9-]+)?)\s*([=:])\s*(.*)$", re.S)
DIGITS = {ord(char): str(number % 10) for number, char in enumerate("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹")}


def normalize(line):
    return SPACE_RE.sub(" ", base.BIDI_RE.sub("", line)).strip(" ")


def checksum(lines):
    value = 0
    for byte in "\n".join(map(normalize, lines)).encode("utf-8"):
        value = (value * 31 + byte) & 0xFFFFFFFF
    return "%08x" % value


class _Reader:
    """Collects the answers and the problems of one pasted text."""

    def __init__(self, data):
        self.data, self.rows = data, index(data)
        self.problems, self.ignored = [], []
        self.given = {}      # id -> (mark, keys, text)
        self.held = {}       # id -> the answer as it was written; never applied

    def say(self, code, ids, detail, level=None):
        self.problems.append({"code": code, "level": level or LEVELS.get(code, "conflict"),
                              "ids": list(ids), "detail": detail})

    def hold(self, code, qid, raw, detail):
        self.say(code, [qid], detail)
        self.held.setdefault(qid, raw)

    def take(self, qid, mark, keys, text, raw):
        """Check one answer and keep it, or hold it back."""
        if qid not in self.rows:
            self.say("unknown_id", [qid], "there is no question %s on this board" % qid)
            return
        question, name = self.rows[qid]
        per, known = question["per"][name], option_keys(question)
        answer = (mark, tuple(keys), text)
        if qid in self.given and self.given[qid][:3] != answer:
            self.hold("duplicate", qid, raw, "%s is answered twice with different answers" % qid)
            return
        unknown = [key for key in keys if key not in known]
        if unknown:
            self.hold("unknown_option", qid, raw, "%s has no option %s" % (qid, ", ".join(unknown)))
        elif "auto" in keys and len(keys) > 1:
            self.hold("auto_mixed", qid, raw, "%s has Auto together with another option" % qid)
        elif len(set(keys)) > 1 and question["kind"] != "many":
            self.hold("too_many", qid, raw, "%s takes one option only" % qid)
        elif len(set(keys)) > (question.get("max") or len(keys)):
            self.hold("too_many", qid, raw, "%s takes %d options at most" % (qid, question["max"]))
        elif mark in "+!" and set(keys) != set(per["recommended"]):
            self.hold("bad_answer", qid, raw, "%s is marked as our proposal, but it is not what we proposed" % qid)
        elif mark == "+" and (question.get("external") or set(keys) & set(option_keys(question, external=True))):
            self.hold("bad_answer", qid, raw, "%s is outside the project, so only the user can choose it" % qid)
        elif mark == "!" and not per.get("detected"):
            self.hold("bad_answer", qid, raw, "%s is marked as found in the project, but it was not" % qid)
        elif mark == "~" and not (question.get("text") or {}).get("allowed", True):
            self.hold("bad_answer", qid, raw, "%s does not take free text" % qid)
        else:
            self.given[qid] = answer

    def bad(self, qid, raw, detail):
        if qid in self.rows:
            self.hold("bad_answer", qid, raw, detail)
        else:
            self.take(qid, "?", [], "", raw)

    def entry(self, qid):
        mark, keys, text = self.given[qid]
        question, name = self.rows[qid]
        if mark == "?":
            return {"status": "unanswered", "options": [], "text": ""}
        if mark == "~":
            return {"status": "text", "options": [], "text": text}
        status = {"+": "accepted", "!": "detected"}.get(mark) or ("auto" if list(keys) == ["auto"] else "chosen")
        return {"status": status, "options": resolve(list(dict.fromkeys(keys)), question["per"][name]), "text": ""}

    def state(self):
        state = {}
        for qid in self.rows:
            if qid in self.held:
                state[qid] = None
            elif qid in self.given:
                entry = self.entry(qid)
                state[qid] = {"keys": entry["options"], "answered": entry["status"] != "unanswered"}
        return state

    def finish(self):
        for qid in self.held:
            self.given.pop(qid, None)
        shown, answers = visible_ids(self.data, self.state()), {}
        for qid in self.rows:
            if shown[qid] is False:
                if qid in self.given and self.given[qid][0] != "?":
                    self.say("hidden_answered", [qid], "%s does not apply with the other answers, so it is left out" % qid)
                self.given.pop(qid, None)
                self.held.pop(qid, None)
                answers[qid] = {"status": "not_asked", "options": [], "text": ""}
            elif qid in self.given:
                answers[qid] = self.entry(qid)
            elif qid not in self.held and shown[qid]:
                self.say("missing_line", [qid], "there is no line for %s" % qid)
        # A problem of a question that turned out to be hidden is no longer a problem.
        self.problems = [p for p in self.problems if p["code"] in ("unknown_id", "hidden_answered") or not p["ids"]
                         or any(shown.get(i) is not False for i in p["ids"])]
        self._cross(answers)
        for qid, entry in answers.items():
            if entry["status"] == "unanswered":
                self.say("unanswered", [qid], "%s is not answered" % qid)
            elif entry["status"] == "text":
                self.say("needs_reading", [qid], "%s is answered in the user's own words" % qid)
        counts = dict.fromkeys(("chosen", "accepted", "detected", "text", "auto", "unanswered", "not_asked"), 0)
        for entry in answers.values():
            counts[entry["status"]] += 1
        return {"v": 1, "project": self.data["project"], "set": self.data["set"], "rev": self.data["rev"],
                "answers": answers, "held": self.held, "problems": self.problems, "counts": counts,
                "ignored": self.ignored}

    def _cross(self, answers):
        questions = {q["code"]: q for q in self.data["questions"]}
        state, blocked = self.state(), []
        for rule in self.data.get("conflicts", []):
            named = list(dict.fromkeys(refs(rule["if"])))
            per_interface = any("@" not in ref and questions[ref]["per_interface"] for ref in named)
            for name in [row["id"] for row in self.data["interfaces"]] if per_interface else ["*"]:
                if eval_cond(rule["if"], name, state, questions):
                    ids = [i for i in (ref_id(ref, name, questions) for ref in named) if (state.get(i) or {}).get("answered")]
                    self.say("cross", ids, rule["text"], rule["level"])
                    blocked += ids if rule["level"] == "conflict" else []
        for qid in dict.fromkeys(blocked):
            mark, keys, _ = self.given.pop(qid)
            self.held[qid] = mark + ",".join(keys)
            del answers[qid]


class Fatal(UserError):
    def __init__(self, code, detail):
        super().__init__("%s: %s" % (code, detail))
        self.name = code


def _fields(line):
    return dict(part.split("=", 1) for part in line.split(" ") if "=" in part)


def _segments(text):
    """[(header, [lines], footer or None)] of the pasted text; chat around it does not count."""
    segments, current = [], None
    for raw in re.split(r"\r\n|\r|\n", text):
        line = re.sub(r"^(?:> ?)+", "", normalize(raw))
        if line.startswith("#uixmap answers"):
            current = [_fields(line), [], None]
            segments.append(current)
        elif line.startswith("#uixmap end") and current:
            current[2], current = _fields(line), None
        elif current and line:
            current[1].append(line)
    return segments


def _join_wrapped(lines, titles):
    """Put a line that a chat broke in two back together. Used only when the checksum proves it."""
    joined = []
    for line in lines:
        if " | " in line or line in titles or not joined:
            joined.append(line)
        else:
            joined[-1] += " " + line
    return joined


def _read_strict(reader, text):
    data, segments = reader.data, _segments(text)
    if not segments:
        raise Fatal("no_header", "the text has no \"#uixmap answers\" line; ask the user to copy it again from the board")
    titles = {normalize("%s · %s" % (r["id"], r["title"])) for r in data["rounds"]}
    for head, lines, foot in segments:
        for key, want in (("v", 1), ("project", data["project"]), ("set", data["set"]), ("rev", data["rev"])):
            if head.get(key) != str(want):
                raise Fatal("stale_set", "the text is for %s=%s, but this board has %s=%s"
                            % (key, head.get(key, "?"), key, want))
        rows = [line for line in lines if " | " in line]
        if foot is None:
            reader.say("transit", [], "the last line \"#uixmap end\" is missing; a part of the text may be lost")
        elif foot.get("sum") != checksum(rows) or foot.get("lines") != str(len(rows)):
            whole = [line for line in _join_wrapped(lines, titles) if " | " in line]
            if foot.get("sum") == checksum(whole) and foot.get("lines") == str(len(whole)):
                rows, lines = whole, whole
            else:
                reader.say("transit", [], "the text changed on the way (%s lines expected, %d found)"
                           % (foot.get("lines", "?"), len(rows)))
        reader.ignored += [line for line in lines if " | " not in line and line not in titles]
        for line in rows:
            parts = [part.strip() for part in line.split("|", 2)]
            qid, answer = parts[0], parts[2] if len(parts) == 3 else ""
            match = KEYS_RE.match(answer)
            if match:
                reader.take(qid, match.group(1), re.split(r"\s*,\s*", match.group(2)), "", answer)
            elif answer.startswith("~") and answer[1:].strip():
                reader.take(qid, "~", [], answer[1:].strip(), answer)
            elif EMPTY_RE.match(answer):
                reader.take(qid, "?", [], "", answer)
            else:
                reader.bad(qid, answer, "the answer of %s cannot be read: %s" % (qid, answer or "it is empty"))


def _read_loose(reader, text):
    by_lower = {qid.lower(): qid for qid in reader.rows}
    for raw in re.split(r"\r\n|\r|\n", text):
        line = re.sub(r"^(?:> ?)+", "", normalize(raw))
        match = LOOSE_RE.match(line)
        if not match:
            # The id may be written with Arabic digits; the answer itself stays as it is.
            head = re.match(r"^([^=:]{1,60})([=:].*)$", line)
            match = LOOSE_RE.match(head.group(1).translate(DIGITS) + head.group(2)) if head else None
        if not match:
            reader.ignored += [line] if line else []
            continue
        qid, sign, answer = by_lower.get(match.group(1).lower(), match.group(1)), match.group(2), match.group(3).strip()
        if qid not in reader.rows:
            reader.take(qid, "?", [], "", answer)
        elif answer == "?":
            reader.take(qid, "?", [], "", answer)
        elif not answer:
            reader.bad(qid, answer, "the answer of %s is empty" % qid)
        elif sign == ":":
            reader.take(qid, "~", [], answer, answer)
        else:
            known, keys = option_keys(reader.rows[qid][0]), []
            for item in re.split(r"[\s,\u060c]+", answer.translate(DIGITS).strip(" ,\u060c.")):
                # A number that is itself an option key means that option.
                if item.isdecimal() and item not in known and 1 <= int(item) <= len(known):
                    item = known[int(item) - 1]
                keys.append(item.lower())
            if all(KEY_RE.match(key) for key in keys):
                reader.take(qid, "=", keys, "", answer)
            else:
                reader.bad(qid, answer, "the answer of %s is not a number; write \"%s : your words\" for free text" % (qid, qid))
    if not reader.given and not reader.held:
        raise Fatal("no_header", "no line of the text answers a question of this board")
    for qid, (question, name) in reader.rows.items():
        # Found in the project and not asked in the chat text, so no line is expected.
        if question.get("ask") is False and qid not in reader.given and qid not in reader.held:
            reader.take(qid, "!", question["per"][name]["recommended"], "", "")


def parse(data, text, loose=False):
    """The answers and the problems. Raises Fatal when the text cannot belong to this board."""
    reader = _Reader(data)
    (_read_loose if loose else _read_strict)(reader, text)
    return reader.finish()


# ---------------------------------------------------------------- command line

def _maybe_project(args, near):
    """The project of a questions file; None when the file is outside a project."""
    try:
        return base.find_project(args.project or os.path.dirname(os.path.abspath(near)), args.design)
    except UserError:
        if args.project or args.design:
            raise
        return None


def _checked(args):
    data = base.read_json(args.questions)
    project = _maybe_project(args, args.questions)
    vocabulary = base.load_tags(project.design if project else None, getattr(args, "tags", None))
    return data, project, validate(data, vocabulary, project)


def _report(problems):
    for text in problems:
        print(text)
    print("%d problem%s" % (len(problems), "" if len(problems) == 1 else "s"))
    return 1


def _cmd_new(args):
    project = base.find_project(args.project, args.design)
    read = lambda path: base.read_json(path) if path else None
    only = [item.strip() for item in args.only.split(",") if item.strip()] if args.only else None
    with base.write_lock(project.design):  # the number of the board is taken from the files that are there
        data, path, warnings = new(project, args.set, args.lang, read(args.proposals), read(args.imported), only,
                                   read(args.effects), args.out)
        base.write_json(path, data)
    for text in warnings:
        print("note: " + text)
    print("wrote %s (set %s, rev %d, %s)" % (path, data["set"], data["rev"], _counted(data)))
    return 0


def _one_writer(func):
    """Hold the write lock of the project from the read of the board to its save."""
    @functools.wraps(func)
    def inside(args):
        project = _maybe_project(args, args.questions)
        with base.write_lock(project.design) if project else contextlib.nullcontext():
            return func(args)
    return inside


def add_question(data, code, title, why, options, interfaces=(), kind="one", evidence="", recommend=None, round_id=None,
                 external=()):
    """Put one question of this product on the board, with the fields that every question has."""
    wrong = [key for key in external if key not in [k for k, _ in options]]
    if wrong:
        raise UserError("--external: \"%s\" is not an --option of this question" % wrong[0])
    like = next(iter(data.get("questions", [])), None)
    if like is None:
        raise UserError("the questions file has no question yet; run questions.py new first")
    inside = [key for key, _ in options if key not in external]
    if inside and recommend not in inside:
        raise UserError("--recommend: every question has a proposal. Name the best of: %s%s" % (
            ", ".join(inside), ". \"%s\" changes something outside the project, so your advice for it belongs in --why" % recommend
            if recommend in external else ""))
    per = lambda: dict(_empty_per([recommend] if inside else [], why), evidence=evidence, preselect=bool(inside), general=False)
    question = {"code": code, "round": round_id or like["round"], "kind": kind, "per_interface": bool(interfaces),
                "ask": True, "config": None, "title": title, "external": False,
                "options": [dict({"key": key, "label": label}, **({"external": True} if key in external else {})) for key, label in options],
                "text": {"allowed": True, "placeholder": (like.get("text") or {}).get("placeholder", "")},
                "show_if": None, "per": {name: per() for name in (interfaces or ("*",))}}
    same = [i for i, q in enumerate(data["questions"]) if q.get("round") == question["round"]]
    data["questions"].insert(same[-1] + 1 if same else len(data["questions"]), question)
    return question


def _save_edit(args, data, project, before, done):
    """Save a changed board when the change made nothing worse. What was wrong before is told, and does not stand in the way."""
    now = validate(data, base.load_tags(project.design if project else None), project)
    new = [text for text in now if text not in before]
    if new:
        _report(new)
        return False
    note = _renumber(project, data, args.questions)
    base.write_json(args.questions, data)
    print("%s (%s)%s" % (done, _counted(data), note) if not now else done + note)
    for text in now:
        print("still wrong, and it was before: " + text)
    return True


@_one_writer
def _cmd_add(args):
    data, project, before = _checked(args)
    options = []
    for text in args.option:
        key, sep, label = text.partition("=")
        if not sep or not label.strip():
            raise UserError("--option needs key=Label, for example --option code=\"A short code\"")
        options.append((key.strip(), label.strip()))
    kind = args.kind or ("one" if options else "text")
    if args.round_title and args.round and args.round not in [row.get("id") for row in data.get("rounds", [])]:
        data["rounds"].append({"id": args.round, "title": args.round_title, "note": args.round_note})
    question = add_question(data, args.code, args.title, args.why, options, args.interface, kind, args.evidence,
                            args.recommend, args.round, args.external)
    return 0 if _save_edit(args, data, project, before, "added %s to round %s" % (", ".join(i for i, _ in ids_of(question)), question["round"])) else 1


@_one_writer
def _cmd_drop(args):
    """Take out questions, or options that cannot work in this project."""
    data, project, before = _checked(args)
    by_code, moved = {q["code"]: q for q in data["questions"]}, []
    for name in args.what:
        code, _, key = name.partition("=")
        question = by_code.get(code)
        if question is None or (key and key not in option_keys(question)):
            raise UserError("there is no \"%s\" on this board" % name)
        if not key:
            data["questions"].remove(by_code.pop(code))
            continue
        question["options"] = [o for o in question["options"] if o["key"] != key]
        inside = option_keys(question, external=False)
        for per in question["per"].values():
            for field in ("recommended", "auto", "candidates"):
                if key in per.get(field, []):
                    per[field] = [k for k in per[field] if k != key]
            if not per["recommended"] and inside:
                per["recommended"], per["general"] = inside[:1], True
                moved.append("%s: the proposal was taken out, so it is \"%s\" now. Say why with questions.py new --proposals, or choose a better one"
                             % (code, inside[0]))
    gone = {name for name in args.what if "=" not in name}
    names_gone = lambda cond: gone & {str(ref).split("@")[0] for ref in refs(cond)}
    waiting = [q["code"] for q in data["questions"] if names_gone(q.get("show_if"))]
    if waiting:
        raise UserError("%s %s asked only after an answer to %s. Drop them in the same call: %s" % (
            ", ".join(waiting), "are" if len(waiting) > 1 else "is",
            ", ".join(sorted(set().union(*(names_gone(q.get("show_if")) for q in data["questions"])))),
            " ".join(list(args.what) + waiting)))
    lost = [rule for rule in data.get("conflicts", []) if names_gone(rule.get("if"))]
    if lost:
        data["conflicts"] = [rule for rule in data["conflicts"] if rule not in lost]
    if not _save_edit(args, data, project, before, "dropped %s" % ", ".join(args.what)):
        return 1
    for text in dict.fromkeys(moved):
        print("note: " + text)
    for rule in lost:
        print("removed the conflict %s with it: %s" % (rule.get("id"), rule.get("text")))
    return 0


def _cmd_validate(args):
    problems = _checked(args)[2]
    if problems:
        return _report(problems)
    print("ok")
    return 0


def _home(project, out, lang):
    """The way back to the list of all boards, when the page stands beside it, and the names that give its first box the width of every page."""
    beside = project and os.path.abspath(os.path.dirname(out)) == os.path.abspath(os.path.join(project.design, "dist"))
    if not beside:
        return {}
    try:
        with open(os.path.join(project.design, "boards.json"), encoding="utf-8") as fh:
            rows = [row for row in json.load(fh).get("boards") or [] if isinstance(row, dict)]
    except (OSError, ValueError, AttributeError):
        rows = []
    names = [str((row.get("titles") or {}).get(lang) or row.get("title") or row.get("id")) for row in rows]
    return {"home": "index.html", "wide": "\n".join(sorted(names, key=len, reverse=True)[:8])}


def _cmd_build(args):
    data, project, problems = _checked(args)
    if problems:
        return _report(problems)
    template = args.template or os.path.join(BOARD_DIR, "board.html")
    if not os.path.isfile(template):
        raise UserError("the board template is missing: %s" % template)
    base.write_text(args.out, build_html(data, base.read_text(template), **_home(project, args.out, data["lang"])))
    print("wrote %s (%s)" % (args.out, _counted(data)))
    general = [qid for q in data["questions"] if q.get("ask", True) and q.get("config") for qid, name in ids_of(q) if q["per"][name].get("general")]
    if general:
        print("note: %d questions have only the general proposal, with no reason from this product: %s" % (len(general), ", ".join(general)))
    empty = [qid for q in data["questions"] if q.get("ask", True) for qid, name in ids_of(q)
             if not q["per"][name]["recommended"] and not q["per"][name].get("text") and not q["per"][name]["current"]]
    if empty:
        print("note: %d questions have no proposal, so the owner starts from nothing: %s" % (len(empty), ", ".join(empty)))
    return 0


def _cmd_text(args):
    data, _, problems = _checked(args)
    # Chat text needs no board texts, so a missing template does not matter here.
    problems = [text for text in problems if not text.startswith("these \"ui\" texts")]
    if problems:
        return _report(problems)
    sys.stdout.write(chat_text(data))
    return 0


def _cmd_parse(args):
    data = base.read_json(args.questions)
    if not isinstance(data.get("questions"), list) or not data["questions"]:
        raise UserError("%s holds no questions" % args.questions)
    result = parse(data, base.read_text(args.paste), args.loose)
    base.write_json(args.out, result)
    for problem in result["problems"]:
        print("%s %s %s: %s" % (problem["level"], problem["code"], ",".join(problem["ids"]) or "-", problem["detail"]))
    print("answers: " + ", ".join("%s %d" % item for item in result["counts"].items()))
    print("wrote %s" % args.out)
    return 1 if any(problem["level"] == "conflict" for problem in result["problems"]) else 0


def _main(argv):
    parser = argparse.ArgumentParser(prog="questions.py", description="Make a questions board and read the answers.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, func, text, takes_file=True):
        sub = commands.add_parser(name, help=text, description=text)
        if takes_file:
            sub.add_argument("questions", help="the questions JSON file")
        base.add_project_args(sub)
        sub.set_defaults(func=func)
        return sub

    sub = add("new", _cmd_new, "make the questions file", takes_file=False)
    sub.add_argument("--set", required=True, choices=SETS)
    sub.add_argument("--lang", required=True, help="language code of the user")
    sub.add_argument("--proposals", help="proposals of the analyst")
    sub.add_argument("--import", dest="imported", help="import.json from boardconfig.py import")
    sub.add_argument("--only", help="question codes, ids or a round, with commas")
    sub.add_argument("--effects", help="output of boardconfig.py effect --all --preview")
    sub.add_argument("--out")
    sub = add("add", _cmd_add, "add one question that only this product needs")
    sub.add_argument("--code", required=True, help="a new code, for example X1")
    sub.add_argument("--title", required=True, help="the question, in the language of the board")
    sub.add_argument("--why", required=True, help="why this product needs the answer")
    sub.add_argument("--interface", action="append", default=[], help="interface id; repeat it, or leave it out for the project")
    sub.add_argument("--option", action="append", default=[], metavar="KEY=LABEL", help="repeat it; none makes a text question")
    sub.add_argument("--recommend", help="the option key that you recommend. Needed when the question has options")
    sub.add_argument("--external", action="append", default=[], metavar="KEY",
                     help="an option that changes something outside the project; repeat it. It is never recommended or chosen for the owner")
    sub.add_argument("--kind", choices=KINDS)
    sub.add_argument("--evidence", default="", help="path:line")
    sub.add_argument("--round", help="round id (default: the first round)")
    sub.add_argument("--round-title", help="with a new --round: the title of that step")
    sub.add_argument("--round-note", default="", help="with a new --round: one line under the title")
    sub = add("drop", _cmd_drop, "take out questions or options that do not fit this project")
    sub.add_argument("what", nargs="+", metavar="CODE or CODE=OPTION")
    sub = add("validate", _cmd_validate, "check a questions file")
    sub.add_argument("--tags", help="another tags.json")
    sub = add("build", _cmd_build, "build the board as one HTML file")
    sub.add_argument("--out", required=True)
    sub.add_argument("--template", help="another board template")
    add("text", _cmd_text, "print the same questions as numbered text")
    sub = add("parse", _cmd_parse, "read the pasted answers")
    sub.add_argument("--paste", required=True, help="the pasted text, saved unchanged")
    sub.add_argument("--out", required=True)
    sub.add_argument("--loose", action="store_true", help="read answers to the numbered chat text")
    args = parser.parse_args(argv)
    return args.func(args)


def main(argv=None):
    return base.run_main(_main, argv)


if __name__ == "__main__":
    sys.exit(main())
