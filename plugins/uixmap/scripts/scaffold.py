"""Make a UIX-Map project, install the engine copy in it, and add boards, profiles, texts and icons to it.

A new project is made in a temp folder first and moved into place at the end. The other commands check
everything before the first write. So a failed command leaves nothing behind.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
import re
import shutil
import tempfile
import xml.etree.ElementTree
from xml.sax.saxutils import quoteattr

import colour
import tokens
import uixlib
from understanding import SCREEN_FACETS, UserError, bad_tags, load_tags, write_lock

ENGINE_SCRIPTS = ("uixlib", "colour", "tokens", "build", "check", "glyphs", "rules", "share", "spoken", "start", "texts", "understanding")
PICTURES = "styles/"      # pictures of the questions page, which only the plugin itself makes
KINDS = ("index", "system", "brand", "texts", "flows", "backend", "screens")
THEMES = {"light": "Light", "dark": "Dark", "dim": "Dim"}
LANGS = {"en": "English", "ar": "العربية", "ckb": "کوردی", "kmr": "Kurdî", "fa": "فارسی", "he": "עברית", "ur": "اردو",
         "tr": "Türkçe", "fr": "Français", "de": "Deutsch", "es": "Español", "it": "Italiano", "pt": "Português",
         "ru": "Русский", "hi": "हिन्दी", "zh": "中文", "ja": "日本語", "ko": "한국어"}
LEADING = {"ckb": 1.6, "rtl": 1.5, "ltr": 1.4}      # examples; the project sets its own
_HERE = os.path.dirname(os.path.abspath(__file__))
_ID = re.compile(r"[a-z][a-z0-9-]*")


class UsageError(Exception):
    """A wrong argument: exit 2."""


class Refused(Exception):
    """The target exists: exit 3."""


# ---------------------------------------------------------------- files

def _templates(name):
    return os.path.join(os.path.dirname(_HERE), "templates", name)


def _files(base):
    """Paths below base with "/", without dot names (except .gitattributes), links and caches."""
    for folder, dirs, names in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d != "__pycache__")
        for name in sorted(names):
            path = os.path.join(folder, name)
            if (not name.startswith(".") or name == ".gitattributes") and not os.path.islink(path):
                yield os.path.relpath(path, base).replace(os.sep, "/")


def _copy_tree(source, target, without=None):
    """Copy the bytes of every file of source into target, but not the folder `without`. Returns the relative paths."""
    done = []
    for rel in _files(source):
        if without and rel.startswith(without):
            continue
        path = os.path.join(target, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        shutil.copyfile(os.path.join(source, *rel.split("/")), path)
        done.append(rel)
    return done


def _given(name):
    """The JSON of --from or --profile: a file, or "-" for standard input."""
    if name == "-":
        return uixlib._parse_json(sys.stdin.buffer.read(), "standard input")
    try:
        return uixlib.read_json(name)
    except OSError as err:
        raise UsageError("%s cannot be read: %s." % (name, err.strerror)) from None


def _save(project, files):
    """Write {path: object or text}. When one write fails, the files before it get their old content back."""
    done = []
    try:
        for rel, content in files.items():
            path, old = project.path(rel), None
            if os.path.isfile(path):
                with open(path, "rb") as fh:
                    old = fh.read()
            folder, made = os.path.dirname(path), []
            while not os.path.isdir(folder):
                made.append(folder)
                folder = os.path.dirname(folder)
            done.append((path, old, made))
            (uixlib.write_text if isinstance(content, str) else uixlib.write_json)(path, content)
    except BaseException:
        for path, old, made in reversed(done):
            try:
                if old is not None:
                    with open(path, "wb") as fh:
                        fh.write(old)
                elif os.path.isfile(path):
                    os.unlink(path)
                for folder in made:
                    os.rmdir(folder)
            except OSError:
                pass            # the first error is the one to tell
        raise
    return list(files)


# ---------------------------------------------------------------- init

SPRITE = '<svg xmlns="http://www.w3.org/2000/svg"></svg>\n'
SPRITE_NOTE = """# Icons

`sprite.svg` holds every icon of the project. It is empty at the start. One icon is one symbol:

    <symbol id="arrow-back" viewBox="0 0 24 24" data-mirror="yes"><path d="..."/></symbol>

- `id`: the name that pages and components use in `ctx.icon("arrow-back")`.
- `data-mirror`: `yes` when the icon turns around from right to left (it points forward or back), `no` when it never does
  (a clock, a magnifier, a check mark). The design system shows both drawings, and "not decided" when the mark is missing.
  The turning itself is written in the CSS of the component.
- Draw without a colour. An icon takes the colour of the text beside it.

Fill in when the set is chosen:

- Set and source:
- Licence, read at its source on:
- Grid:
- Line:
- Why this set fits the product:
"""


def _root_name(root):
    parts = root.replace("\\", "/").rstrip("/").split("/")
    if os.path.isabs(root) or any(not p or p.startswith(".") for p in parts):
        raise UsageError("--root must be a folder name inside the project, for example design. Got %r." % root)
    return "/".join(parts)


def _split(text, what):
    names = list(dict.fromkeys(n.strip() for n in text.split(",") if n.strip())) if isinstance(text, str) else list(text)
    for name in names:
        if not _ID.fullmatch(name):
            raise UsageError("%r is not a valid %s id. Use small letters, digits and \"-\"." % (name, what))
    if not names:
        raise UsageError("Give one or more %ss." % what)
    return names


def _slug(text):
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug if _ID.fullmatch(slug) else "project"


def _fill_config(config, folder_name, id, name, langs, themes, demo):
    """Put the chosen values into the config. A demo keeps its own values where nothing was chosen."""
    about = config["project"]
    if id or not demo:
        about["id"] = id or _slug(folder_name)
    if name or not demo:
        about["name"] = name or folder_name
    known = {row["id"]: row for row in config["langs"]}
    if langs or not demo:
        config["langs"] = [known.get(lang) or {"id": lang, "label": LANGS.get(lang, lang),
                                               "dir": uixlib.lang_dir(lang, None)} for lang in langs or ["en"]]
    if themes or not demo:
        config["themes"] = [{"id": t, "label": THEMES[t], "kind": t} for t in themes or ["light", "dark"]]
        config["systemTheme"] = {"light", "dark"} <= {row["kind"] for row in config["themes"]}


def _fill_langs(project, config, demo):
    """Fonts, strings and stress data for the chosen languages. Returns the languages with no stress data."""
    path = project.path("tokens/type.json")
    kinds = uixlib.read_json(path)
    base = kinds["family"]["en"]
    chosen = [row["id"] for row in config["langs"]]
    family = {lang: kinds["family"].get(lang, base) for lang in chosen}
    family["mono"] = kinds["family"]["mono"]
    kinds["family"] = family
    kinds["leading"] = {row["id"]: kinds["leading"].get(row["id"]) or
                        {"$value": LEADING.get(row["id"], LEADING[row["dir"]])} for row in config["langs"]}
    uixlib.write_json(path, kinds)

    english = uixlib.read_json(project.path("data/strings.en.json"))
    for name in os.listdir(project.path("data")):
        lang = re.fullmatch(r"strings\.(.+)\.json", name)
        if lang and lang.group(1) not in chosen:
            os.unlink(project.path("data", name))
    missing = []
    for lang in chosen:
        path = project.path("data", "strings.%s.json" % lang)
        if not os.path.exists(path):
            # Outside the demo the texts stay empty, so check 5 asks for the real ones.
            uixlib.write_json(path, english if demo else dict.fromkeys(english, ""))
        stress = os.path.join(uixlib.data_dir(), "stress", lang + ".json")
        if os.path.isfile(stress):
            os.makedirs(project.path("data", "fixtures"), exist_ok=True)
            shutil.copyfile(stress, project.path("data", "fixtures", "stress.%s.json" % lang))
        else:
            missing.append(lang)
    return missing


def init(folder, root="design", id=None, name=None, langs=None, themes=None, brand=None, demo=False, report=None):
    """Make a new project in `folder`. Returns the written paths, relative to `folder`.

    report: an optional dict that gets "notes" and "collisions" of the colours, "no_stress" and "brand".
    """
    folder, root = os.path.abspath(folder), _root_name(root)
    if not os.path.isdir(folder):
        raise UsageError("The folder %s does not exist." % folder)
    langs = _split(langs, "language") if langs else None
    themes = _split(themes, "theme") if themes else None
    for theme in themes or []:
        if theme not in THEMES:
            raise UsageError("Unknown theme \"%s\". Use: %s. Other themes are added later in board.config.json."
                             % (theme, ", ".join(THEMES)))
    if id and not _ID.fullmatch(id):
        raise UsageError("%r is not a valid project id. Use small letters, digits and \"-\"." % id)
    target = os.path.join(folder, *root.split("/"))
    marker = os.path.join(folder, uixlib.MARKER)
    if os.path.exists(marker) or os.path.isfile(os.path.join(target, "board.config.json")):
        raise Refused("Already a UIX-Map project.")
    if os.path.lexists(target):
        raise Refused("Folder \"%s\" exists and is not a UIX-Map project. Pick another name with --root." % root)

    stage = tempfile.mkdtemp(prefix=".uixmap-", dir=folder)
    try:
        design = os.path.join(stage, "design")
        project = uixlib.Project(folder, design)
        _copy_tree(_templates("project"), design)
        shutil.copyfile(os.path.join(uixlib.data_dir(), "viewports.json"), project.path("data", "viewports.json"))
        if demo:
            if not os.path.isfile(os.path.join(_templates("demo"), "board.config.json")):
                raise UsageError("This copy of the plugin has no demo.")
            _copy_tree(_templates("demo"), design)
        config = uixlib.read_json(project.path("board.config.json"))
        _fill_config(config, os.path.basename(folder), id, name, langs, themes, demo)
        uixlib.write_json(project.path("board.config.json"), config)
        no_stress = _fill_langs(project, config, demo)
        for name, text in (("sprite.svg", SPRITE), ("README.md", SPRITE_NOTE)):
            if not os.path.exists(project.path("brand", "icons", name)):
                uixlib.write_text(project.path("brand", "icons", name), text)
        for empty in ("understanding", "dist"):
            os.makedirs(project.path(empty), exist_ok=True)
        # The template holds example ramps. The semantic colours are picked again for the chosen themes.
        example = uixlib.read_json(project.path("tokens/primitives.json"))["$extensions"]["derive"]["source"]
        os.unlink(project.path("tokens/semantic.json"))
        made = tokens.derive(project, brand or example, force=True)
        install_engine(project)
        written = ["%s/%s" % (root, rel) for rel in _files(design)]
        os.makedirs(os.path.dirname(target), exist_ok=True)
        os.rename(design, target)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    uixlib.write_json(marker, {"v": 1, "root": root})
    if report is not None:
        report.update(notes=made["notes"], collisions=made["collisions"], failed=made["failed"], no_stress=no_stress,
                      brand=made["brand"], example=not brand)
    return [uixlib.MARKER] + written


def add_source(project, folder):
    """Allow a folder outside the project for reading, as evidence may come from another repository. (path, True when new)."""
    full = os.path.abspath(os.path.join(project.root, os.path.expanduser(folder)))
    if not os.path.isdir(full):
        raise UsageError("%s is not a folder." % folder)
    real, root = os.path.realpath(full), os.path.realpath(project.root)
    if real == root or real.startswith(root + os.sep):
        raise UsageError("%s is inside the project, so it can be read already." % folder)
    if root.startswith(real.rstrip(os.sep) + os.sep):
        raise UsageError("%s holds the project itself and everything beside it. Name the one folder that is needed." % folder)
    try:
        rel = os.path.relpath(full, project.root).replace(os.sep, "/")
    except ValueError:                  # another drive of Windows
        raise UsageError("%s is on another drive, so no path leads there from the project." % folder) from None
    path = os.path.join(project.root, uixlib.MARKER)
    marker = uixlib.read_json(path)
    have = marker.get("sources") if isinstance(marker.get("sources"), list) else []
    if rel in have:
        return rel, False
    uixlib.write_json(path, dict(marker, sources=have + [rel]))
    return rel, True


# ---------------------------------------------------------------- engine

def installed_version(project):
    """Engine version in the project, "" when _engine/ has no readable lock, None when there is no _engine/."""
    if not os.path.isdir(project.path("_engine")):
        return None
    try:
        lock = uixlib.read_json(project.path("_engine", "engine.lock.json"))
        return str(lock.get("engine") or "") if isinstance(lock, dict) else ""
    except (FileNotFoundError, uixlib.BadJson):
        return ""


def install_engine(project, upgrade=False):
    """Copy the engine into _engine/. Returns the written paths, relative to the design folder.

    The same version is written again, which repairs edited files. Another version is refused, because pages and approvals
    hang on it: only upgrade.py, which keeps a copy first, passes upgrade.
    """
    old = installed_version(project)
    if not upgrade:
        import own
        if own.version(project) or own.half(project):
            raise Refused("The project was built with %s, the plugin has engine %s. Nothing was replaced. An upgrade keeps a copy and the approvals: "
                          "upgrade.py try, then ask the owner" % (own.called(own.version(project) or own.UNKNOWN), uixlib.ENGINE_VERSION))
    stage = tempfile.mkdtemp(prefix=".engine-", dir=project.design)
    try:
        new = os.path.join(stage, "new")
        os.makedirs(new)
        for name in ENGINE_SCRIPTS:
            source = os.path.join(_HERE, name + ".py")
            if os.path.isfile(source):
                shutil.copyfile(source, os.path.join(new, name + ".py"))
        _copy_tree(uixlib.data_dir(), os.path.join(new, "data"), without=PICTURES)
        _copy_tree(uixlib.assets_dir(), os.path.join(new, "assets"))
        files = {rel: uixlib.sha256_file(os.path.join(new, *rel.split("/"))) for rel in _files(new)}
        uixlib.write_json(os.path.join(new, "engine.lock.json"),
                          {"v": 1, "engine": uixlib.ENGINE_VERSION, "hash": uixlib.group_hash(files), "files": files})
        place = project.path("_engine")
        if old is not None:
            os.rename(place, os.path.join(stage, "old"))
        try:
            os.rename(new, place)
        except OSError:
            if old is not None:
                os.rename(os.path.join(stage, "old"), place)
            raise
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return ["_engine/" + rel for rel in list(files) + ["engine.lock.json"]]


# ---------------------------------------------------------------- board

def _number(board_id):
    found = re.fullmatch(r"([a-z][a-z0-9-]*)/(\d\d(?:-\d\d)?)-([a-z][a-z0-9-]*)", board_id)
    return found.groups()[:2] if found else (None, None)


def _rows(project, rel, key):
    """(the file, its list under `key`). UsageError names the file and the key when the shape is wrong."""
    try:
        data = uixlib.read_json(project.path(rel))
    except FileNotFoundError:
        raise UsageError("%s is missing." % rel) from None
    if not isinstance(data, dict) or not isinstance(data.get(key), list):
        raise UsageError("%s: \"%s\" must be a list inside one JSON object." % (rel, key))
    for at, row in enumerate(data[key]):
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise UsageError("%s: \"%s[%d]\" must be an entry with an \"id\"." % (rel, key, at))
    return data, data[key]


def board_entry(project, id, title, kind="screens", needs=(), made=False, boards=None):
    """The boards.json entry of a new board, after checking that it may exist. made: its own folder may be there already.
    boards: the rows to check against (default: those of boards.json)."""
    interface, number = _number(id)
    if not number:
        raise UsageError("%r is not a board id. Write <interface>/<NN-slug>, for example app/10-orders." % id)
    if kind not in KINDS:
        raise UsageError("Unknown kind \"%s\". Use one of: %s." % (kind, ", ".join(KINDS)))
    if not title.strip():
        raise UsageError("The board needs a title.")
    known = [row["id"] for row in _rows(project, "interfaces.json", "interfaces")[1]]
    if interface != "shared" and interface not in known:
        raise UsageError("Unknown interface \"%s\". Known: %s." % (interface, ", ".join(["shared"] + known)))
    boards = _rows(project, "boards.json", "boards")[1] if boards is None else boards
    ids = [row.get("id") for row in boards]
    folder = project.path("boards", interface)
    folders = ["%s/%s" % (interface, name) for name in (sorted(os.listdir(folder)) if os.path.isdir(folder) else [])]
    ids += [name for name in folders if not (made and name == id)]
    for other in ids:
        if _number(str(other)) == (interface, number):
            raise Refused("Number %s is already used in \"%s\" by %s. A number is never used again."
                          % (number, interface, other))
    for need in needs:
        if need not in [row.get("id") for row in boards]:
            raise UsageError("\"%s\" in --needs is not in boards.json." % need)
    entry = {"id": id, "interface": interface, "kind": kind, "title": title.strip(), "needs": list(needs),
             "status": "todo", "version": 1}
    return dict(entry, twin=None) if kind == "screens" else entry


def read_profile(project, data):
    """{facet: "unknown" or [tags]}, after checking it against tags.json and the own tags of the project."""
    if not isinstance(data, dict):
        raise UsageError("A profile is one JSON object, for example {\"part\": [\"list\"], \"job\": \"unknown\"}.")
    if not data:
        raise UsageError("The profile names no facet. A board has: %s." % ", ".join(SCREEN_FACETS))
    vocabulary = load_tags(project.design)
    for facet, tags in data.items():
        if facet not in vocabulary:
            raise UsageError("Unknown facet \"%s\" in the profile. Use: %s." % (facet, ", ".join(vocabulary)))
        if tags != "unknown" and not isinstance(tags, list):
            raise UsageError("\"%s\" in the profile must be a list of tags, or \"unknown\"." % facet)
        bad = [] if tags == "unknown" else bad_tags(vocabulary, facet, tags)
        if bad:
            raise UsageError("Unknown tag in \"%s\": %s. Use: %s." % (facet, ", ".join(bad), ", ".join(t["key"] for t in vocabulary[facet]["tags"])))
    return {facet: tags if tags == "unknown" else list(dict.fromkeys(tags)) for facet, tags in data.items()}


def _board_rel(id):
    return "boards/%s/board.json" % id


def _has_board(project, id):
    return bool(_number(id)[1]) and os.path.isfile(project.path(_board_rel(id)))


def _with_profile(project, id, profile):
    """(board.json with these facets answered, whether that changed it). A facet that is not named keeps its answer."""
    board = uixlib.read_json(project.path(_board_rel(id)))
    old = board.get("profile") if isinstance(board, dict) else None
    if not isinstance(board, dict) or not isinstance(old or {}, dict):
        raise UsageError("%s: \"profile\" must be an object inside one JSON object." % _board_rel(id))
    new = dict(old or {}, **profile)
    return dict(board, profile=new), new != old


def _board_file(entry, profile=None):
    number = _number(entry["id"])[1]
    # A list says "exactly these", and [] says "none of them". Nobody has answered yet, so rules.py must ask.
    return {"v": 1, "id": entry["id"], "step": int(number) if number.isdigit() else number, "title": entry["title"],
            "profile": dict(dict.fromkeys(SCREEN_FACETS, "unknown"), **(profile or {})),
            "screens": [], "data": ["normal"], "axes": [], "components": [], "rules": [], "motion": [], "elements": [],
            "summary": [], "log": [], "seen": None}


def _said(project, row):
    """What the map says about a board before it is drawn: its purpose, and both in the other languages.

    An engine from before 0.2.0 knows the titles only, so there a purpose is neither asked for nor written."""
    import own
    old = not own.knows_purpose(project)
    if old:
        row = {"purpose": "-", "titles": row.get("titles")}
    if not isinstance(row.get("purpose"), str) or not row["purpose"].strip():
        raise UsageError("\"%s\" has no purpose. Write one line that tells the owner what this board is for: \"purpose\"." % row.get("id"))
    out = {"purpose": " ".join(row["purpose"].split())}
    for key in ("titles", "purposes"):
        more = row.get(key) or {}
        if not isinstance(more, dict) or not all(isinstance(text, str) and text.strip() for text in more.values()):
            raise UsageError("\"%s\" must be an object: {\"<language>\": \"<text>\"}." % key)
        out[key] = more
    return {key: value for key, value in out.items() if value and not (old and key == "purpose")}


def _unsaid(project, entries):
    """A note for every language of the project in which the map cannot name a new board."""
    import own
    if not own.knows_purpose(project):
        return ["note: the engine of this project is older and has no \"purpose\" for a board. None was written."] if entries else []
    langs = [row.get("id") for row in _rows(project, "board.config.json", "langs")[1]][1:]
    gaps = {lang: [e["id"] for e in entries if not all(e.get(key, {}).get(lang) for key in ("titles", "purposes"))] for lang in langs}
    return ["note: no title or purpose in \"%s\" for %s. Add \"titles\" and \"purposes\" in boards.json." % (lang, ", ".join(ids))
            for lang, ids in gaps.items() if ids]


def new_board(project, id, title, kind="screens", needs=(), profile=None):
    """Write boards/<id>/board.json for a new board. boards.json is not edited. Returns the written paths."""
    return _save(project, {_board_rel(id): _board_file(board_entry(project, id, title, kind, needs), profile)})


def _place(boards, entry):
    """Put a new entry into the rows of boards.json, by number inside its interface. The others keep their order."""
    if any(row.get("id") == entry["id"] for row in boards):
        raise Refused("%s is already in boards.json." % entry["id"])

    def order(row):
        number = _number(str(row.get("id")))[1]
        return [int(part) for part in number.split("-")] if number else []
    side = entry["id"].split("/")[0]
    same = [at for at, row in enumerate(boards) if str(row.get("id")).split("/")[0] == side]
    later = [at for at in same if order(boards[at]) > order(entry)]
    boards.insert(later[0] if later else same[-1] + 1 if same else 0 if side == "shared" else len(boards), entry)


def add_boards(project, rows):
    """Make every board of a list, or none: board.json of each one, and their entries in boards.json. Returns (paths, entries).

    A row has "id", "title" and "purpose", and may have "titles", "purposes", "kind", "needs" (boards that are there or
    stand earlier in the list) and "profile". The index is there from the start, so its row is passed over. A board.json that is there already is kept. The caller holds the write lock from the first look at
    boards.json, or a board of another process gets lost.
    """
    if not isinstance(rows, list) or not rows:
        raise UsageError("Give a JSON list of boards, for example [{\"id\": \"app/10-orders\", \"title\": \"Orders\", \"purpose\": \"Every order of today, and what to do next\"}].")
    data, boards = _rows(project, "boards.json", "boards")
    files, entries = {}, []
    for at, row in enumerate(rows, 1):
        try:
            if not isinstance(row, dict):
                raise UsageError("A board is an object with \"id\", \"title\" and \"purpose\".")
            extra = sorted(set(row) - {"id", "title", "titles", "purpose", "purposes", "kind", "needs", "profile"})
            if extra:
                raise UsageError("Unknown key \"%s\". A board has: id, title, titles, purpose, purposes, kind, needs, profile." % extra[0])
            for key in ("id", "title"):
                if not isinstance(row.get(key), str):
                    raise UsageError("\"%s\" must be a text." % key)
            id, kind, needs = row["id"], row.get("kind", "screens"), row.get("needs", [])
            if not isinstance(needs, list) or not all(isinstance(need, str) for need in needs):
                raise UsageError("\"needs\" must be a list of board ids.")
            if not isinstance(kind, str):
                raise UsageError("\"kind\" must be a text.")
            if kind == "index" and any(one.get("id") == id and one.get("kind") == kind for one in boards):
                continue
            ready = _has_board(project, id)
            entry = board_entry(project, id, row["title"], kind, needs, ready, boards)
            profile = read_profile(project, row["profile"]) if "profile" in row else None
            entry.update(_said(project, row))
            if not ready:
                files[_board_rel(id)] = _board_file(entry, profile)
            elif profile:
                board, changed = _with_profile(project, id, profile)
                files.update({_board_rel(id): board} if changed else {})
            _place(boards, entry)
        except (Refused, UsageError) as err:
            raise type(err)("Board %d of %d: %s Nothing was written." % (at, len(rows), err)) if len(rows) > 1 else err
        entries.append(entry)
    return _save(project, dict(files, **{"boards.json": data})), entries


def set_profile(project, id, data):
    """Change the profile of a board that exists, and nothing else in it. Returns (written paths, the whole profile)."""
    if not _has_board(project, id):
        raise UsageError("There is no board \"%s\" (boards/<id>/board.json)." % id)
    board, changed = _with_profile(project, id, read_profile(project, data))
    return _save(project, {_board_rel(id): board}) if changed else [], board["profile"]


# ---------------------------------------------------------------- texts

def add_texts(project, data, replace=False):
    """Merge {key: {language: text}} into data/strings.<language>.json. Returns {"added", "changed", "same", "wrote"}.

    An empty text in a file is a text that is still missing, so it is filled in without `replace`.
    """
    if not isinstance(data, dict):
        raise UsageError("Give one JSON object: {\"<key>\": {\"<language>\": \"<text>\"}}.")
    if not data:
        raise UsageError("There are no texts to add.")
    config = uixlib.read_json(project.path("board.config.json"))
    rows = config.get("langs") if isinstance(config, dict) else None
    langs = [row.get("id") for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []
    if not langs or not all(isinstance(lang, str) and re.fullmatch(r"[A-Za-z0-9-]+", lang) for lang in langs):
        raise UsageError("board.config.json: \"langs\" must be a list of entries with an \"id\".")
    if set(data) <= set(langs) and all(isinstance(texts, dict) for texts in data.values()):     # {language: {key: text}}
        turned = {}
        for lang, texts in data.items():
            for key, text in texts.items():
                turned.setdefault(key, {})[lang] = text
        data = turned
    files = {}
    for lang in langs:
        rel = "data/strings.%s.json" % lang
        try:
            files[lang] = uixlib.read_json(project.path(rel))
        except FileNotFoundError:
            files[lang] = {}
        if not isinstance(files[lang], dict):
            raise UsageError("%s must hold one JSON object." % rel)
    result, dirty = {"added": [], "changed": [], "same": []}, set()
    for key, texts in data.items():
        if not key or re.search(r"\s", key):
            raise UsageError("\"%s\" is not a text key. A key has no spaces, for example list.title." % key)
        if not isinstance(texts, dict):
            raise UsageError("\"%s\" must be an object with one text for each language: %s." % (key, ", ".join(langs)))
        missing = [lang for lang in langs if not isinstance(texts.get(lang), str) or not texts[lang].strip()]
        if missing:
            raise UsageError("\"%s\" has no text in: %s. Nothing was written." % (key, ", ".join(missing)))
        extra = [lang for lang in texts if lang not in langs]
        if extra:
            raise UsageError("\"%s\" has a text in \"%s\", which is not a language of this project (%s)." % (key, extra[0], ", ".join(langs)))
        new = [lang for lang in langs if files[lang].get(key) in (None, "")]
        other = [lang for lang in langs if lang not in new and files[lang][key] != texts[lang]]
        result["changed" if other else "added" if new else "same"].append(key)
        for lang in new + other:
            files[lang][key] = texts[lang]
            dirty.add(lang)
    if result["changed"] and not replace:
        raise Refused("There is another text already for: %s. Nothing was written. Use --replace to change it."
                      % ", ".join(result["changed"]))
    result["wrote"] = _save(project, {"data/strings.%s.json" % lang: files[lang] for lang in langs if lang in dirty})
    return result


# ---------------------------------------------------------------- icons

SPRITE_FILE, ICON_NOTE = "brand/icons/sprite.svg", "brand/icons/README.md"
ICON_LIMIT, ICON_DEPTH = 64 * 1024, 20
ICON_SOURCES = "## Where each icon comes from"
_SHAPES = {"path", "circle", "ellipse", "rect", "line", "polyline", "polygon"}
_LOOK = {"fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-miterlimit", "stroke-dasharray", "stroke-dashoffset",
         "stroke-opacity", "fill-opacity", "fill-rule", "clip-rule", "opacity", "vector-effect"}
_FORM = {"d", "points", "cx", "cy", "r", "rx", "ry", "x", "y", "x1", "y1", "x2", "y2", "width", "height", "transform", "pathLength"}
# These say nothing about the drawing, so they are left out without a word.
_SILENT = re.compile(r"id|class|role|focusable|version|(?:data|aria)-[\w-]+|\{http://www\.w3\.org/XML/1998/namespace\}\w+")


def _local(tag):
    return str(tag).replace("{http://www.w3.org/2000/svg}", "")


def _attributes(node, allowed):
    out = ""
    for name, value in node.attrib.items():
        if _SILENT.fullmatch(name):
            continue
        if name not in allowed:
            raise UsageError("The drawing has \"%s\" on <%s>, which an icon may not have." % (name, _local(node.tag)))
        if name in ("fill", "stroke"):
            value = {"none": "none", "currentcolor": "currentColor"}.get(value.strip().lower())
            if not value:
                raise UsageError("The drawing has its own colour (%s=\"%s\"). Use currentColor or none." % (name, node.get(name)))
        elif not re.fullmatch(r"[A-Za-z0-9\s.,()+-]*", value) or "url" in value.lower():
            raise UsageError("The value of \"%s\" in the drawing cannot be used." % name)
        out += " %s=%s" % (name, quoteattr(" ".join(value.split())))
    return out


def _draw(node, depth=1):
    """The shapes below a node as markup. Only plain shapes and groups: no script, no link, no text, no picture."""
    if depth > ICON_DEPTH:
        raise UsageError("The groups of the drawing are nested too deeply.")
    out = ""
    for child in node:
        name = _local(child.tag)
        if name in ("title", "desc", "metadata"):
            continue
        if name not in _SHAPES | {"g"}:
            raise UsageError("The drawing has <%s>. An icon has only: g, %s." % (name, ", ".join(sorted(_SHAPES))))
        attrs, inside = _attributes(child, _LOOK | _FORM), _draw(child, depth + 1)
        if name == "g":
            out += "<g%s>%s</g>" % (attrs, inside) if inside else ""
        else:
            out += "<%s%s/>" % (name, attrs)
    return out


def icon_symbol(id, mirror, svg):
    """One <symbol> made from an SVG drawing, after checking it."""
    if not isinstance(id, str) or not _ID.fullmatch(id):
        raise UsageError("%r is not an icon id. Use small letters, digits and \"-\"." % (id,))
    if mirror not in ("yes", "no"):
        raise UsageError("Say for \"%s\" if it turns around from right to left: yes (it points forward or back) or no." % id)
    if not isinstance(svg, str) or len(svg) > ICON_LIMIT or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", svg, re.I):
        raise UsageError("The drawing of \"%s\" must be SVG text up to %d KiB, without a DOCTYPE." % (id, ICON_LIMIT // 1024))
    try:
        root = xml.etree.ElementTree.fromstring(svg)
    except (xml.etree.ElementTree.ParseError, ValueError) as err:
        raise UsageError("The drawing of \"%s\" is not valid SVG (%s)." % (id, err)) from None
    if _local(root.tag) not in ("svg", "symbol"):
        raise UsageError("The drawing of \"%s\" does not start with <svg>." % id)
    box = (root.get("viewBox") or "").replace(",", " ").split()
    if len(box) != 4 or not all(re.fullmatch(r"-?\d+(?:\.\d+)?", part) for part in box) or min(map(float, box[2:])) <= 0:
        raise UsageError("The drawing of \"%s\" needs a viewBox of four numbers, for example \"0 0 24 24\"." % id)
    for name in ("viewBox", "width", "height", "x", "y", "preserveAspectRatio"):
        root.attrib.pop(name, None)
    look, inside = _attributes(root, _LOOK), _draw(root)
    if not inside:
        raise UsageError("The drawing of \"%s\" is empty." % id)
    return "<symbol id=\"%s\" viewBox=\"%s\" data-mirror=\"%s\">%s</symbol>" % (
        id, " ".join(box), mirror, "<g%s>%s</g>" % (look, inside) if look else inside)


def _symbols(text):
    """{id: (start, end, viewBox)} of the symbols in a sprite. UsageError when the sprite cannot be read."""
    try:
        root = xml.etree.ElementTree.fromstring(text)
    except (xml.etree.ElementTree.ParseError, ValueError) as err:
        raise UsageError("%s is not valid SVG (%s). Repair it first." % (SPRITE_FILE, err)) from None
    rows = [node for node in root.iter() if _local(node.tag) == "symbol"]
    plain = re.sub(r"<!--.*?-->", lambda m: " " * len(m.group()), text, flags=re.S)
    spans = [m.span() for m in re.finditer(r"<symbol\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*?(?:/>|>.*?</symbol\s*>)", plain, re.S)]
    ids = [node.get("id") for node in rows]
    if _local(root.tag) != "svg" or len(spans) != len(rows) or len(set(ids)) != len(ids):
        raise UsageError("%s must be one <svg> with <symbol> elements, each with its own id. Repair it first." % SPRITE_FILE)
    return {node.get("id"): span + (" ".join((node.get("viewBox") or "").split()),) for node, span in zip(rows, spans)}


def _text_of(project, rel, default):
    try:
        with open(project.path(rel), encoding="utf-8-sig", newline="") as fh:
            return fh.read()
    except FileNotFoundError:
        return default
    except UnicodeDecodeError:
        raise UsageError("%s is not UTF-8 text." % rel) from None


def add_icons(project, rows, replace=False):
    """Add every icon of a list to the sprite, or none, and write its source and licence into the README beside it.

    A row has "id", "mirror" (yes or no), "svg", "source" and "licence". Returns {"added", "changed", "same", "notes", "wrote"}.
    """
    keys = ("id", "mirror", "svg", "source", "licence")
    if not isinstance(rows, list) or not rows:
        raise UsageError("Give a JSON list of icons. An icon has: %s." % ", ".join(keys))
    sprite, note = _text_of(project, SPRITE_FILE, SPRITE), _text_of(project, ICON_NOTE, SPRITE_NOTE)
    before, seen, result = (sprite, note), set(), {"added": [], "changed": [], "same": [], "notes": []}
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(keys):
            raise UsageError("Each icon is an object with exactly: %s." % ", ".join(keys))
        symbol, id = icon_symbol(row["id"], row["mirror"], row["svg"]), row["id"]
        if id in seen:
            raise UsageError("The icon \"%s\" is there twice." % id)
        seen.add(id)
        for key in ("source", "licence"):
            if not isinstance(row[key], str) or not row[key].strip() or "\n" in row[key].strip():
                raise UsageError("The icon \"%s\" needs its %s in one line. For an own drawing say that." % (id, key))
        there = _symbols(sprite)
        line = "- `%s`: %s. Licence: %s" % (id, row["source"].strip().rstrip("."), row["licence"].strip())
        lines = note.split("\n")
        old = [at for at, text in enumerate(lines) if text.startswith("- `%s`: " % id)]
        box = re.search(r'viewBox="([^"]*)"', symbol).group(1)
        grids = sorted({row[2] for name, row in there.items() if name != id and row[2]})
        if grids and box not in grids:
            result["notes"].append("\"%s\" is on the grid \"%s\", and the icons that are there on \"%s\". Draw all icons on one grid."
                                   % (id, box, "\", \"".join(grids)))
        if id in there:
            start, end = there[id][:2]
            same = sprite[start:end] == symbol and (not old or lines[old[0]].rstrip("\r") == line)
            result["same" if same else "changed"].append(id)
            sprite = sprite[:start] + symbol + sprite[end:]
        else:
            result["added"].append(id)
            end = sprite.rfind("</svg")
            if end < 0:
                raise UsageError("%s has no </svg>. Repair it first." % SPRITE_FILE)
            sprite = sprite[:end] + symbol + "\n" + sprite[end:]
        if old:
            lines[old[0]] = line
            note = "\n".join(lines)
        else:
            if ICON_SOURCES not in lines:
                note = note.rstrip("\n") + "\n\n" + ICON_SOURCES + "\n\n"
            note = note.rstrip("\n") + ("\n\n" if note.rstrip("\n").endswith(ICON_SOURCES) else "\n") + line + "\n"
    if result["changed"] and not replace:
        raise Refused("There is another drawing, source or licence already for: %s. Nothing was written. Use --replace to change it."
                      % ", ".join(result["changed"]))
    _symbols(sprite)
    files = {rel: new for rel, new, old in zip((SPRITE_FILE, ICON_NOTE), (sprite, note), before) if new != old}
    result["wrote"] = _save(project, files)
    return result


# ---------------------------------------------------------------- command line

def _run(args):
    """(object for --json, lines for people)."""
    if args.command == "init":
        report = {}
        written = init(args.project, args.root, args.id, args.name, args.langs, args.themes, args.brand, args.demo, report)
        lines = ["wrote %s" % rel for rel in written]
        if report["example"]:
            lines.append("note: no --brand was given, so the colours are an example made from %s." % report["brand"])
        lines += ["note: " + note for note in report["notes"]] + report["failed"]
        lines += ["look alike: %s and %s (dE %s). Use an icon and text too." % (r["a"], r["b"], r["dE"])
                  for r in report["collisions"]]
        lines += ["note: there is no stress data for \"%s\". Write data/fixtures/stress.%s.json." % (lang, lang)
                  for lang in report["no_stress"]]
        follow = "python3 %s/_engine/build.py" % _root_name(args.root)
        return dict(report, wrote=written, next=follow), lines + ["Next: " + follow]
    project = uixlib.find_project(args.project)
    given = _input(args)                # before the lock: standard input can be slow
    with write_lock(project.design):    # the lock of every script that writes the sources, held from the read to the save
        return _change(project, args, given)


def _input(args):
    """The JSON that a command gets, or None."""
    if args.command == "icon" and not args.source_file:
        if not (args.id and args.mirror and args.svg and args.source and args.licence):
            raise UsageError("Give --from, or all of --id, --mirror, --svg, --source and --licence.")
        try:
            if args.svg == "-":
                raw = sys.stdin.buffer.read()
            else:
                with open(args.svg, "rb") as fh:
                    raw = fh.read(ICON_LIMIT + 1)
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise UsageError("The drawing is not UTF-8 text.") from None
        except OSError as err:
            raise UsageError("%s cannot be read: %s." % (args.svg, err.strerror)) from None
        return [{"id": args.id, "mirror": args.mirror, "svg": text, "source": args.source, "licence": args.licence}]
    if args.command == "icon" and (args.id or args.mirror or args.svg or args.source or args.licence):
        raise UsageError("--from holds everything about the icons. Leave out --id, --mirror, --svg, --source and --licence.")
    name = getattr(args, "source_file", None)
    return _given(name) if name else None


def _counted(result):
    """Lines for people: what was added, changed, and the same as before."""
    lines = ["%s: %d%s" % (word, len(result[word]), " (%s)" % ", ".join(result[word]) if result[word] and word != "same" else "")
             for word in ("added", "changed", "same")]
    return lines + ["note: " + note for note in result.get("notes", [])] + ["wrote " + rel for rel in result["wrote"]]


def _open_facets(profile):
    names = [facet for facet in SCREEN_FACETS if profile.get(facet, "unknown") == "unknown"]
    return ["unknown: %s" % ", ".join(names)] if names else []


def _pairs(given):
    """{"ar": "text"} of --title-in ar="text"."""
    out = {}
    for one in given or []:
        lang, mark, text = one.partition("=")
        if not mark or not lang.strip():
            raise UsageError("Write the language before the text, for example ar=\"...\".")
        out[lang.strip()] = text.strip()
    return out


def _change(project, args, given):
    if args.command == "engine":
        written = install_engine(project)
        return {"wrote": written, "engine": uixlib.ENGINE_VERSION}, \
            ["engine %s: %d files in _engine/" % (uixlib.ENGINE_VERSION, len(written))]
    if args.command == "source":
        rel, new = add_source(project, args.folder)
        return {"source": rel, "added": new}, ["%s %s. Evidence from it is written as %s/<file>:<line>" % (rel, "can be read now" if new else "was allowed already", rel)]
    if args.command == "texts":
        result = add_texts(project, given, args.replace)
        return result, _counted(result)
    if args.command == "icon":
        result = add_icons(project, given, args.replace)
        return result, _counted(result)
    if args.command == "boards":
        written, entries = add_boards(project, given)
        return {"wrote": written, "entries": entries}, ["wrote " + rel for rel in written] + _unsaid(project, entries)
    if args.command == "profile":
        written, profile = set_profile(project, args.board, given)
        return {"wrote": written, "profile": profile}, (["wrote " + rel for rel in written] or ["nothing to change"]) + _open_facets(profile)
    needs = [n.strip() for n in args.needs.split(",") if n.strip()]
    row = dict({"id": args.id, "title": args.title, "kind": args.kind, "needs": needs, "purpose": args.purpose,
                "titles": _pairs(args.title_in), "purposes": _pairs(args.purpose_in)}, **({"profile": given} if args.source_file else {}))
    if args.add:
        written, entries = add_boards(project, [row])
        return {"wrote": written, "entry": (entries or [None])[0]}, (["wrote " + rel for rel in written] if entries else ["the index is there already"]) \
            + _unsaid(project, entries) + (_open_facets(given) if args.source_file else [])
    profile = read_profile(project, given) if args.source_file else None
    entry = board_entry(project, args.id, args.title, args.kind, needs)
    entry.update(_said(project, row))
    written = new_board(project, args.id, args.title, args.kind, needs, profile)
    return {"wrote": written, "entry": entry}, ["wrote " + written[0]] + (_open_facets(profile) if profile else []) \
        + ["Add this to boards.json:", json.dumps(entry, ensure_ascii=False)]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="scaffold.py", description="Start a UIX-Map project, its engine and its boards.")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("init", help="make a new project")
    make.add_argument("--root", default="design", help="name of the design folder (default: design)")
    make.add_argument("--id", help="project id (default: from the folder name)")
    make.add_argument("--name", help="project name (default: the folder name)")
    make.add_argument("--langs", help="language ids, for example en,ar (the first is the default language)")
    make.add_argument("--themes", help="light, dark, dim (the first is the default theme)")
    make.add_argument("--brand", help="brand colour as #rrggbb")
    make.add_argument("--demo", action="store_true", help="add the sample boards")
    engine = commands.add_parser("engine", help="install or repair the engine copy in _engine/")
    engine.add_argument("--upgrade", action="store_true", help="not any more: upgrade.py brings a project to another version")
    board = commands.add_parser("board", help="start a new board")
    board.add_argument("--id", required=True, help="<interface>/<NN-slug>")
    board.add_argument("--title", required=True)
    board.add_argument("--purpose", help="one line for the owner: what this board is for")
    board.add_argument("--title-in", action="append", metavar="LANG=TEXT", help="the title in another language of the project; can be repeated")
    board.add_argument("--purpose-in", action="append", metavar="LANG=TEXT", help="the purpose in another language; can be repeated")
    board.add_argument("--kind", default="screens", help=", ".join(KINDS))
    board.add_argument("--needs", default="", help="board ids, separated by commas")
    board.add_argument("--add", action="store_true", help="write the entry into boards.json too (without it, the entry is only printed)")
    board.add_argument("--profile", dest="source_file", metavar="FILE|-", help="the profile as JSON: {facet: [tags] or \"unknown\"}")
    boards = commands.add_parser("boards", help="start many boards in one call, all or none, with their entries in boards.json")
    boards.add_argument("--from", dest="source_file", metavar="FILE|-", required=True,
                        help="a JSON list; each board has id, title, purpose, and if needed titles, purposes, kind, needs, profile")
    profile = commands.add_parser("profile", help="change the profile of a board that exists")
    profile.add_argument("--board", required=True, metavar="ID")
    profile.add_argument("--from", dest="source_file", metavar="FILE|-", required=True,
                         help="JSON: {facet: [tags] or \"unknown\"}; a facet that is not named keeps its answer")
    texts = commands.add_parser("texts", help="add texts in every language of the project")
    texts.add_argument("--from", dest="source_file", metavar="FILE|-", required=True, help="JSON: {key: {language: text}}, or {language: {key: text}}")
    source = commands.add_parser("source", help="allow a folder outside the project for reading, for example the backend in another repository")
    source.add_argument("folder", help="its path, from the project root or absolute")
    icon = commands.add_parser("icon", help="add icons to brand/icons/sprite.svg, with their source and licence")
    icon.add_argument("--from", dest="source_file", metavar="FILE|-",
                      help="many icons: a JSON list; each icon has id, mirror, svg (the drawing itself), source, licence")
    icon.add_argument("--id", help="name of the icon")
    icon.add_argument("--mirror", choices=("yes", "no"), help="yes: it turns around from right to left")
    icon.add_argument("--svg", metavar="FILE|-", help="the drawing, one SVG file")
    icon.add_argument("--source", help="where the drawing comes from, for example the set and its version")
    icon.add_argument("--licence", help="the licence, as you read it at the source")
    for sub in (texts, icon):
        sub.add_argument("--replace", action="store_true", help="change what is there already")
    for sub in (make, engine, board, boards, profile, texts, source, icon):
        sub.add_argument("--project", default=".", help="folder of the project (default: this folder)")
        sub.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        shown, lines = _run(args)
    except (Refused, tokens.Refused) as err:
        code, message = 3, str(err)
    except UserError as err:
        code, message = err.code, str(err)
    except colour.ColourError as err:
        code, message = 1, str(err)
    except (UsageError, uixlib.NoProject, uixlib.BadJson, tokens.TokenError, ValueError) as err:
        code, message = 2, str(err)
    else:
        print(json.dumps(shown, ensure_ascii=False) if args.json else "\n".join(lines))
        return 0
    print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
