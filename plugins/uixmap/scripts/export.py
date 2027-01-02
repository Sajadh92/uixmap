"""Export for people outside the boards: the texts as i18n files, and one board as a PDF made by a browser."""
import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from xml.sax.saxutils import escape

import uixlib

FORMATS = ("json-flat", "json-nested", "arb", "android-xml", "ios-strings")
VARIABLE = re.compile(r"\{(\w+)\}")
HALF = re.compile("[\ud800-\udfff]")          # half of a surrogate pair: UTF-8 cannot hold it
NOT_XML = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
PLURALS = ("Plural forms are not converted. Each text is written once, so write the plural rules by hand where a number "
           "changes the words.")
BROWSERS = {
    "darwin": ("Google Chrome.app/Contents/MacOS/Google Chrome", "Chromium.app/Contents/MacOS/Chromium",
               "Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    "win32": (r"Google\Chrome\Application\chrome.exe", r"Chromium\Application\chrome.exe",
              r"Microsoft\Edge\Application\msedge.exe"),
    "other": ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
              "microsoft-edge-stable")}


class UsageError(Exception):
    """A wrong argument or a missing file: exit 2."""


class Refused(Exception):
    """Exit 3: nothing was written."""


class Failed(Exception):
    """The export could not be made: exit 1."""


def out_folder(project, out):
    """The absolute target folder. dist/ holds only what the build wrote, so an export never goes there."""
    folder, dist = os.path.realpath(out), os.path.realpath(project.path("dist"))
    if os.path.normcase(folder + os.sep).startswith(os.path.normcase(dist + os.sep)):
        raise Refused("An export is never written inside dist/. Choose another folder with --out.")
    if os.path.exists(folder) and not os.path.isdir(folder):
        raise UsageError("%s is not a folder." % out)
    return folder


# ---------------------------------------------------------------- texts

def names_of(every, key):
    """The variables of one text in a fixed order: as the first language has them, then what others add."""
    return list(dict.fromkeys(name for strings in every.values() for name in VARIABLE.findall(strings.get(key) or "")))


def numbered(text, names, kind):
    """{name} -> %1$s, or %@ and %1$@. A real % is doubled only when the text is a format."""
    if not names:
        return text
    text = text.replace("%", "%%")
    form = "%{0}$s" if kind == "android" else "%@" if len(names) == 1 else "%{0}$@"
    return VARIABLE.sub(lambda m: form.format(names.index(m.group(1)) + 1), text)


def unique(names, what):
    """{key: name}. Two keys with one name cannot both be exported."""
    seen = {}
    for key, name in names.items():
        if name in seen:
            raise Failed("\"%s\" and \"%s\" both become \"%s\" in %s. Rename one key." % (seen[name], key, name, what))
        seen[name] = key
    return names


def android_name(key):
    name = re.sub(r"[^a-z0-9_]", "_", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", key).lower())
    return name if name[:1].isalpha() else "k_" + name


def camel_name(key):
    first, *rest = [p for p in re.split(r"[^A-Za-z0-9]+", key) if p] or ["k"]
    name = first[:1].lower() + first[1:] + "".join(p[:1].upper() + p[1:] for p in rest)
    return name if name[:1].isalpha() else "k" + name


def locale(lang, sign):
    first, *rest = re.split("[-_]", lang)
    return sign.join([first] + [p.upper() if len(p) == 2 else p.capitalize() for p in rest])


def android_text(text):
    text = text.replace("\\", "\\\\").replace("'", "\\'").replace('"', '\\"')
    text = re.sub(r"\r\n?|\n", r"\\n", text).replace("\t", "\\t")      # XML and Android would make spaces of them
    if text[:1] in ("@", "?"):
        text = "\\" + text
    # Android joins spaces, so a text with spaces at its ends or in a row goes into quotes.
    return escape('"%s"' % text if text != text.strip() or "  " in text else text)


def android(strings, every, names):
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<resources>"]
    for key, text in strings.items():
        used = names_of(every, key)
        plain = ' formatted="false"' if not used and "%" in text else ""
        lines.append('    <string name="%s"%s>%s</string>' % (names[key], plain, android_text(numbered(text, used, "android"))))
    return "\n".join(lines + ["</resources>", ""])


def ios(strings, every):
    def quoted(text):
        return '"%s"' % text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return "".join("%s = %s;\n" % (quoted(key), quoted(numbered(text, names_of(every, key), "ios")))
                   for key, text in strings.items())


def arb(strings, every, names, lang):
    out = {"@@locale": locale(lang, "_")}
    for key, text in strings.items():
        note = {"x-key": key} if names[key] != key else {}
        used = names_of(every, key)
        if used:
            note["placeholders"] = {name: {} for name in used}
        out[names[key]] = text
        if note:
            out["@" + names[key]] = note
    return out


def nested(strings):
    out = {}
    for key, text in strings.items():
        at, (*path, last) = out, key.split(".")
        for count, part in enumerate(path, 1):
            at = at.setdefault(part, {})
            if not isinstance(at, dict):
                raise Failed("\"%s\" is a text and also the start of \"%s\". Use json-flat, or rename one key."
                             % (".".join(path[:count]), key))
        if last in at:
            raise Failed("\"%s\" is a text and also the start of other keys. Use json-flat, or rename it." % key)
        at[last] = text
    return out


def check_characters(strings, rel, form):
    """Refuse a character that would break the file, before anything is written."""
    for key, text in strings.items():
        found = HALF.search(key) or HALF.search(text) or (NOT_XML.search(text) if form == "android-xml" else None)
        if found:
            raise UsageError("%s: \"%s\" has the character U+%04X, which %s cannot hold. Take it out of the text."
                             % (rel, key, ord(found.group()), form))


def i18n(project, form, out, lang=None):
    """Write one file for each language. Returns {"wrote", "missing", "variables", "note"}."""
    folder = out_folder(project, out)
    config = uixlib.read_json(project.path("board.config.json"))
    rows = config.get("langs") if isinstance(config, dict) else None
    if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) and isinstance(r.get("id"), str) for r in rows):
        raise UsageError("board.config.json: \"langs\" is not a list of languages with an \"id\".")
    langs = [row["id"] for row in rows]
    if lang and lang not in langs:
        raise UsageError("The project has no language \"%s\". It has: %s." % (lang, ", ".join(langs)))
    every = {}
    for one in langs:
        rel = "data/strings.%s.json" % one
        try:
            every[one] = uixlib.read_json(project.path(rel))
        except FileNotFoundError:
            raise UsageError("%s is missing." % rel) from None
        if not isinstance(every[one], dict):
            raise UsageError("%s is not an object of texts." % rel)
        wrong = [k for k, v in every[one].items() if not isinstance(v, str)]
        if wrong:
            raise UsageError("%s: \"%s\" is not a text." % (rel, wrong[0]))
    keys = list(dict.fromkeys(k for strings in every.values() for k in strings))
    names = {}
    if form == "android-xml":
        names = unique({k: android_name(k) for k in keys}, "Android")
    elif form == "arb":
        names = unique({k: camel_name(k) for k in keys}, "the ARB file")
    files, missing = {}, {}
    for one in [lang] if lang else langs:
        strings = {k: every[one][k] for k in keys if (every[one].get(k) or "").strip()}
        check_characters(strings, "data/strings.%s.json" % one, form)
        gaps = [k for k in keys if k not in strings]
        if gaps:
            missing[one] = gaps
        if form == "json-flat":
            files["%s.json" % one] = strings
        elif form == "json-nested":
            files["%s.json" % one] = nested(strings)
        elif form == "arb":
            files["app_%s.arb" % locale(one, "_")] = arb(strings, every, names, one)
        elif form == "android-xml":
            # The first language is the fallback. A code of three letters or with a region uses the b+ form.
            tail = "" if one == langs[0] else "-" + one if re.fullmatch("[a-z]{2}", one) else "-b+" + locale(one, "+")
            files["values%s/strings.xml" % tail] = android(strings, every, names)
        else:
            files["%s.lproj/Localizable.strings" % locale(one, "-")] = ios(strings, every)
    for rel, content in files.items():
        path = os.path.join(folder, *rel.split("/"))
        if isinstance(content, str):
            uixlib.write_text(path, content)
        else:
            uixlib.write_json(path, content)
    kept = form in ("json-flat", "json-nested", "arb")
    variables = {}
    for key in keys:
        used = names_of(every, key)
        if used:
            variables[key] = {n: "{%s}" % n if kept else "%%%d$s" % at if form == "android-xml" else
                              "%@" if len(used) == 1 else "%%%d$@" % at for at, n in enumerate(used, 1)}
    return {"wrote": [os.path.join(folder, *rel.split("/")) for rel in files], "missing": missing, "variables": variables,
            "names": {k: n for k, n in names.items() if k != n}, "note": PLURALS}


# ---------------------------------------------------------------- pdf

def find_browser():
    """An installed Chrome, Chromium or Edge, or None. Nothing is installed or downloaded."""
    if sys.platform == "darwin":
        bases = ("/Applications", os.path.expanduser("~/Applications"))
    elif sys.platform == "win32":
        bases = [os.environ[k] for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(k)]
    else:
        return next((path for path in map(shutil.which, BROWSERS["other"]) if path), None)
    paths = [os.path.join(base, name) for name in BROWSERS[sys.platform] for base in bases]
    return next((p for p in paths if os.path.isfile(p)), None)


def is_whole_pdf(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(5)
            fh.seek(max(0, os.path.getsize(path) - 1024))
            return head == b"%PDF-" and b"%%EOF" in fh.read()
    except OSError:
        return False


def stop(process):
    """End the browser this script started, and nothing else: it runs in a session of its own."""
    def send(sign):
        try:
            if os.name == "nt":
                process.kill()
            else:
                os.killpg(process.pid, sign)
        except (ProcessLookupError, PermissionError):
            pass
    send(signal.SIGTERM)
    try:
        process.wait(5)
    except subprocess.TimeoutExpired:
        pass
    if os.name != "nt":
        send(signal.SIGKILL)
    process.wait(5)


def print_page(browser, url, target, seconds):
    """Let the browser print url into target. Some browsers stay open after the file is there, so the file is watched."""
    profile = tempfile.mkdtemp(prefix="uixmap-browser-")
    command = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + profile,
               "--no-pdf-header-footer", "--virtual-time-budget=5000", "--print-to-pdf=" + target, url]
    try:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   start_new_session=os.name != "nt")
        try:
            end = time.monotonic() + seconds
            while time.monotonic() < end:
                done = process.poll() is not None
                if is_whole_pdf(target):
                    return
                if done:
                    raise Failed("The browser ended with exit %d and made no PDF." % process.returncode)
                time.sleep(0.2)
            raise Failed("The browser made no PDF in %d seconds." % seconds)
        finally:
            stop(process)
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def pdf(project, board_id, out, browser=None, seconds=90):
    """Print one built board. Returns {"wrote", "board", "status", "note"}."""
    folder = out_folder(project, out)
    data = uixlib.read_json(project.path("boards.json"))
    boards = data.get("boards") if isinstance(data, dict) else None
    board = next((b for b in boards if isinstance(b, dict) and b.get("id") == board_id), None) \
        if isinstance(boards, list) else None
    if not board:
        raise UsageError("Board \"%s\" is not in boards.json." % board_id)
    page = project.path("dist", uixlib.board_file(board))
    if not os.path.isfile(page):
        raise UsageError("%s is not built yet. Run build.py build first." % board_id)
    url = Path(page).as_uri() + "?print=1"
    if browser not in (None, "none") and not os.path.isfile(browser):
        raise UsageError("There is no browser at %s." % browser)
    found = None if browser == "none" else browser or find_browser()
    if not found:
        raise Refused("No PDF was made: %s.\n%s?print=1\n%s\nOpen it in a browser and use Print, Save as PDF."
                      % ("no browser was used" if browser == "none" else "no Chrome, Chromium or Edge was found", page, url))
    with open(page, encoding="utf-8") as fh:
        if "wb-print" not in fh.read():
            raise Refused("No PDF was made: this board was built before the print view. Build it again with build.py build.")
    os.makedirs(folder, exist_ok=True)
    stage = tempfile.mkdtemp(prefix=".uixmap-pdf-", dir=folder)
    target = os.path.join(folder, uixlib.board_stem(board_id) + ".pdf")
    try:
        made = os.path.join(stage, "board.pdf")
        print_page(os.path.abspath(found), url, made, seconds)
        os.replace(made, target)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return {"wrote": [target], "board": board_id, "status": board.get("status"),
            "note": "The browser printed the file. Nobody checked the frames by printing them: open the PDF before you send it."}


# ---------------------------------------------------------------- command line

def run(args):
    project = uixlib.find_project(args.project)
    if args.command == "pdf":
        done = pdf(project, args.board, args.out, args.browser, args.timeout)
        lines = ["wrote %s" % p for p in done["wrote"]]
        if done["status"] != "approved":
            lines.append("The board is not approved. Its status is \"%s\"." % done["status"])
        return done, lines + [done["note"]]
    done = i18n(project, args.format, args.out, args.lang)
    lines = ["wrote %s" % p for p in done["wrote"]]
    lines += ["%s: {%s} -> %s" % (key, name, form) for key, names in done["variables"].items() for name, form in names.items()]
    lines += ["no text in \"%s\", left out: %s" % (lang, ", ".join(keys)) for lang, keys in done["missing"].items()]
    return done, lines + [done["note"]]


def make_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", metavar="DIR", help="folder of the project (default: this folder)")
    common.add_argument("--json", action="store_true", help="print one JSON object")
    common.add_argument("--out", required=True, metavar="DIR", help="target folder, never inside dist/")
    parser = argparse.ArgumentParser(prog="export.py", description="Export texts for developers, or a board as a PDF.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("i18n", parents=[common], help="write the texts, one file for each language")
    one.add_argument("--format", required=True, choices=FORMATS)
    one.add_argument("--lang", metavar="ID", help="only this language")
    two = commands.add_parser("pdf", parents=[common], help="print a built board with a browser that is installed")
    two.add_argument("--board", required=True, metavar="ID")
    two.add_argument("--browser", metavar="PATH", help="path of a Chrome, Chromium or Edge program, or none")
    two.add_argument("--timeout", type=int, default=90, metavar="SECONDS", help="how long to wait for the file (default: 90)")
    return parser


def main(argv=None):
    args = make_parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        shown, lines = run(args)
    except Refused as err:
        code, message = 3, str(err)
    except Failed as err:
        code, message = 1, str(err)
    except (UsageError, uixlib.NoProject, uixlib.BadJson, OSError, ValueError, KeyError, TypeError) as err:
        code, message = 2, "UIX-Map export: %s" % err
    else:
        print(json.dumps(shown, ensure_ascii=False) if args.json else "\n".join(lines))
        return 0
    print(message, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
