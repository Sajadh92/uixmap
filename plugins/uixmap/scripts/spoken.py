#!/usr/bin/env python3
"""The boards speak one language at a time: spoken.py missing | add.

A board has words that UIX-Map wrote, which exist in every language, and words that were written for the project: names, rules,
reasons, gaps, steps, notes. Those are written in the language of the owner. data/words.json holds each of them in the other
languages of the boards, by the text itself:

    {"v": 1, "words": {"<the text as it stands in the project>": {"en": "..."}}}

The build puts the right one on the board, and says an error (C20) for a text that has no words in a language the boards offer.
Standard library only.
"""
import argparse
import json
import re
import sys

sys.dont_write_bytecode = True

import uixlib

FILE = "data/words.json"
ARABIC = re.compile("[\u0621-\u064a\u0671-\u06d3]{2}")
# What is not said by the board: the texts of the product in all languages, its sample data, names of the code, other tables of words.
# look.js has the same list (SILENT).
SILENT = {"langs", "values", "strings", "data", "pages", "bar", "bars", "frameDoc", "uri", "svg", "logos", "logo", "fonts", "report", "warnings", "native", "wrong", "right", "word", "file",
          "path", "url", "id", "key", "endpoint", "token", "props", "html", "media", "frame"}
CODES = {"en", "ar", "ku", "ckb", "fa", "tr", "ur", "he", "fr", "de", "es"}
NAMES = {"title", "label", "name", "interfaceName", "line", "purpose"}      # "titles" beside "title" already holds the others


def table(project):
    """{text: {language: words}} as it is on disk."""
    try:
        words = uixlib.read_json(project.path(FILE)).get("words")
    except (OSError, AttributeError, uixlib.BadJson):
        return {}
    return words if isinstance(words, dict) else {}


def offered(config, words):
    """The languages of the boards: the one of the owner, and English and Arabic when the product or the owner speaks them too.
    Another language comes with its first words. Before that it would show half of every board in the language of the owner."""
    first = wanted(config)[0]
    return [first] + [lang for lang in wanted(config)[1:] if any(isinstance(row, dict) and row.get(lang) for row in words.values())]


def wanted(config):
    """The languages that the boards could speak: first the one of the owner."""
    about = config.get("project") or {}
    first = about.get("barLang") or "en"
    more = {str(one.get("id")).split("-")[0] for one in config.get("langs") or [] if isinstance(one, dict)} | set(about.get("barLangs") or [])
    return list(dict.fromkeys([first] + [lang for lang in ("en", "ar") if lang in more]))


def strange(text, lang, first):
    """Whether this text would stand on a board of this language as something foreign. The digits, a name or a piece of code do not count."""
    if lang == first:
        return False
    if lang != "ar":
        return bool(ARABIC.search(re.sub(r"`[^`]*`", " ", text)))
    if ARABIC.search(text):
        return False
    plain = re.sub(r"`[^`]*`|\S*[\d/_.:{}<>@#\\]\S*(?=\s|$)", " ", re.sub(r"[.,:;!?)]+(?=\s|$)", "", text))
    return len(re.findall(r"(?<![\w-])[a-z]{2,}(?![\w-])", plain)) >= 2


def _quiet(key, one, beside):
    """The long text of a board is written once for each language: {"text": {"ar": ..., "en": ...}}. Beside a sample word, "use" is another one."""
    return key in SILENT or key == "use" and "word" in beside or key in CODES and isinstance(one, (str, list)) or key in ("text", "words") and isinstance(one, dict)


def _leaves(value, lang):
    if isinstance(value, dict):
        for key, one in value.items():
            if _quiet(key, one, value):
                continue
            own = value.get(key + "s") if key in NAMES else None
            if isinstance(own, dict) and isinstance(own.get(lang), str) and own[lang].strip():
                continue
            if key[:-1] in NAMES and key.endswith("s") and isinstance(one, dict):
                continue
            yield from _leaves(one, lang)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from _leaves(one, lang)
    elif isinstance(value, str) and value.strip() and not value.startswith("<"):      # the note is a page of its own, with both languages in it
        yield value


def _elements(value):
    """The names of the parts of a screen. They are names in the code, so they stand in English there, also when the owner speaks Arabic."""
    if isinstance(value, dict):
        for key, one in value.items():
            if key == "element" and isinstance(one, str) and one.strip():
                yield one
            elif key not in SILENT:
                yield from _elements(one)
    elif isinstance(value, (list, tuple)):
        for one in value:
            yield from _elements(one)


def texts(value, lang, first):
    """Every text in this data that needs words in this language."""
    every = (re.sub(r"^user:\s*", "", text) for text in _leaves(value, lang))
    names = (name for name in _elements(value) if lang == "ar" and not ARABIC.search(name))
    return list(dict.fromkeys([text for text in every if strange(text, lang, first)] + list(names)))


def found(words, text, lang):
    row = words.get(text)
    own = row.get(lang) if isinstance(row, dict) else None
    return own if isinstance(own, str) and own.strip() else ""


def used(value, words, langs, first):
    """{language: {text: words}}: the part of the table that this data needs."""
    out = {}
    for lang in langs:
        rows = {}
        for text in dict.fromkeys(_elements(value) if lang == first else _leaves(value, lang)):
            plain = re.sub(r"^user:\s*", "", text)
            if found(words, plain, lang):
                rows[plain] = found(words, plain, lang)
        if rows:
            out[lang] = rows
    return out


def say(value, words, lang):
    """The same data with every known text in this language."""
    if isinstance(value, dict):
        return {key: one if _quiet(key, one, value) else say(one, words, lang) for key, one in value.items()}
    if isinstance(value, (list, tuple)):
        return [say(one, words, lang) for one in value]
    if isinstance(value, str):
        said = re.match(r"(user:\s*)(.+)$", value, re.S)
        if said:
            return said.group(1) + (found(words, said.group(2), lang) or said.group(2))
        return found(words, value, lang) or value
    return value


def lost(value, words, langs, first):
    """[(text, language)]: what would stand on the boards in the wrong language."""
    return [(text, lang) for lang in langs for text in texts(value, lang, first) if not found(words, text, lang)]


def silent(config, words, board):
    """A warning for each language that the boards could speak and do not speak yet."""
    return [uixlib.Finding("C20", "warning", FILE, 0, 'The boards do not speak "%s" yet, so no reader can choose it. "spoken.py missing" lists what to write.' % lang, board)
            for lang in wanted(config) if lang not in offered(config, words)]


def finding(text, lang, board, begun=True):
    """begun: somebody wrote words already, so a missing one is a mistake."""
    return uixlib.Finding("C20", "error" if begun else "warning", FILE, 0, 'No words in "%s" for: %s' % (lang, text if len(text) <= 90 else text[:87] + "..."), board)


# ---------------------------------------------------------------- the command

def missing(project):
    """{text: {language: ""}} of all boards and all pages of the start."""
    import build
    import start
    source, words, rows = build.Source(project), table(project), {}
    langs = wanted(source.config)
    first = langs[0]
    for board in source.boards:
        if board.get("status") == "retired":
            continue
        content = build.Content(project, source, board, uixlib.Reader(project), [])
        for text, lang in lost([content.data, content.frame], words, langs, first):
            rows.setdefault(text, {})[lang] = ""
    for text, lang in start.lost(project, langs):
        rows.setdefault(text, {})[lang] = ""
    return rows


def add(project, rows):
    """Put these words into the file. Returns how many are new or changed."""
    words, changed = table(project), 0
    for text, row in rows.items():
        if not isinstance(row, dict) or not all(isinstance(one, str) for one in row.values()):
            raise ValueError('"%s" needs {language: words}' % text[:60])
        for lang, said in row.items():
            if said.strip() and found(words, text, lang) != said:
                words.setdefault(text, {})[lang] = said
                changed += 1
    if changed:
        uixlib.write_json(project.path(FILE), {"v": 1, "words": words})
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(prog="spoken.py", description="The words of the project on the boards, in every language of the boards.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("missing", help="print every text that has no words in a language of the boards, ready to fill in")
    two = commands.add_parser("add", help="take the filled list")
    two.add_argument("--from", dest="source", metavar="FILE|-", required=True)
    for command in (one, two):
        command.add_argument("--project", metavar="DIR")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        project = uixlib.find_project(args.project)
        if args.command == "missing":
            print(json.dumps(missing(project), ensure_ascii=False, indent=1))
            return 0
        if args.source == "-":
            rows = json.load(sys.stdin)
        else:
            with open(args.source, encoding="utf-8") as fh:
                rows = json.load(fh)
        if not isinstance(rows, dict):
            raise ValueError("the list must be {text: {language: words}}")
        print("words taken: %d" % add(project, rows))
        return 0
    except (uixlib.NoProject, uixlib.BadJson, OSError, ValueError) as err:
        print("UIX-Map spoken: %s" % err, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
