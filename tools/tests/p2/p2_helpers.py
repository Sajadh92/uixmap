"""Shared helpers of the P2 script tests: a temporary project, and a small copy of the board's serializer."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SCRIPTS = os.path.join(ROOT, "plugins", "uixmap", "scripts")
FIXTURES = os.path.join(HERE, "fixtures")
STUB_BOARD = os.path.join(FIXTURES, "board")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import boardconfig  # noqa: E402
import questions  # noqa: E402
import understanding  # noqa: E402


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(data if isinstance(data, str) else json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def paste(data, given=None, skip=(), extra=None):
    """The text the board copies. given: {id: answer as written}; every other question keeps its proposal."""
    given, rows, out = given or {}, [], []
    speaks = next((q["per"]["*"]["recommended"] for q in data["questions"] if q["code"] == "C2"), [])
    skip = set(skip) | {q["code"] for q in data["questions"] if q["code"][0] == "L" and q["code"] not in given and q["said_lang"] not in speaks}
    for rnd in data["rounds"]:
        out.append("%s · %s" % (rnd["id"], rnd["title"]))
        for qid, (question, name) in questions.index(data).items():
            if question["round"] != rnd["id"] or qid in skip:
                continue
            per = question["per"][name]
            answer = given.get(qid)
            if answer is None:
                mark = "+" if per["preselect"] else ""
                mark = "!" if question["ask"] is False else mark
                answer = "%s%s (%s)" % (mark, ",".join(per["recommended"]), "وصف") if mark else "? (ما مجاوب)"
            rows.append("%s | %s | %s" % (qid, question["title"].replace("|", "/"), answer))
            out.append(rows[-1])
    if extra:
        rows += extra
        out += extra
    head = "#uixmap answers v=1 project=%s set=%s rev=%d lang=%s" % (data["project"], data["set"], data["rev"], data["lang"])
    return "\n".join([head] + out + ["#uixmap end lines=%d sum=%s" % (len(rows), questions.checksum(rows))]) + "\n"


class ProjectCase(unittest.TestCase):
    """Every test gets its own copy of the fixture project, and the stub board texts."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="uixmap-p2-")
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        shutil.copytree(os.path.join(FIXTURES, "project"), self.root, dirs_exist_ok=True)
        self.design = os.path.join(self.root, "design")
        self.addCleanup(setattr, questions, "BOARD_DIR", questions.BOARD_DIR)
        questions.BOARD_DIR = STUB_BOARD

    def path(self, *parts):
        return os.path.join(self.design, *parts)

    def project(self):
        return understanding.find_project(self.root)

    def run_script(self, module, *args):
        """(exit code, stdout, stderr) of one command."""
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def ok(self, module, *args):
        code, out, err = self.run_script(module, *args)
        self.assertEqual(code, 0, out + err)
        return out

    def new(self, set_name="main", *args):
        out = self.ok(questions, "new", "--project", self.root, "--set", set_name, "--lang", "ar", *args)
        return load(out.strip().splitlines()[-1][len("wrote "):].split(" (set ")[0])

    def main_board(self):
        return self.new("main", "--proposals", self.path("understanding", "proposals.json"))

    def parse(self, data, text, *flags):
        """(exit code, parsed answers or None, output). The files are where the real flow keeps them."""
        stem = self.path("understanding", "answers", "%s-r%d" % (data["set"], data["rev"]))
        source = os.path.join(self.root, "asked.json")
        save(source, data)
        save(stem + ".txt", text)
        code, out, err = self.run_script(questions, "parse", source, "--paste", stem + ".txt", "--out", stem + ".json", *flags)
        return code, load(stem + ".json") if code < 2 else None, out + err

    def apply(self, data, given=None, code=0):
        """Paste, parse and apply one board. Returns the config."""
        self.parse(data, paste(data, given))
        found, out, err = self.run_script(boardconfig, "apply", "--project", self.root, "--answers",
                                          self.path("understanding", "answers", "%s-r%d.json" % (data["set"], data["rev"])),
                                          "--questions", os.path.join(self.root, "asked.json"))
        self.assertEqual(found, code, out + err)
        self.output = out
        return load(self.path("board.config.json"))
