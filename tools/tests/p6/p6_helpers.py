"""Shared helpers of the P6 tests: a small project with two built boards and an exception of the user."""
import sys

sys.dont_write_bytecode = True

import json
import os
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h
import tokens
import uixlib

BOARD, OTHER = "app/10-sample", "app/20-orders"
HASH, OLD = "a" * 64, "b" * 64
HIGH = "- high | CL4 | text is too pale | pages/app/sample-list/page.css:1 | fix: use text.main"
LOW = "- low | Words | a word is unclear | pages/app/sample-list/page.html:1 | fix: say order"


def board_row(name, **more):
    return dict({"id": name, "interface": "app", "kind": "screens", "title": name, "needs": [], "status": "wip",
                 "version": 1, "twin": None}, **more)


def exception(name, **more):
    return dict({"id": name, "kind": "break", "rules": ["CL4"], "scope": "board", "where": BOARD, "reason": "brand",
                 "advice": "darker", "approved": {"words": "keep the pale text", "date": "2026-01-01"},
                 "status": "active"}, **more)


def review(by="uixmap-reviewer", findings=(), verdict="pass", build=HASH, seen="no", board=BOARD, status="done"):
    lines = ["# uixmap-review v1 by=%s build=%s date=2026-01-01" % (by, build), "STATUS: " + status,
             "BOARD: " + board, "SEEN IN BROWSER: " + seen, "FINDINGS:"]
    return "\n".join(lines + (list(findings) or ["- none"]) + ["VERDICT: " + verdict, ""])


class Case(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.tmp = holder.name
        self.project = h.make_min(self.tmp, files={
            "boards.json": {"v": 1, "boards": [board_row(BOARD), board_row(OTHER)]},
            "dist/.manifest.json": {"v": 1, "files": {}, "boards": {
                BOARD: {"hash": HASH, "inputs": {}}, OTHER: {"hash": HASH, "inputs": {}}}},
            "rules/waivers.json": {"v": 1, "waivers": [
                exception("W-1"), exception("W-2", status="closed"), exception("W-3", rules=["CL18"]),
                exception("W-4", where=OTHER), exception("W-5", approved=None),
                exception("W-6", scope="interface", where="app")]}})
        tokens.build(self.project)      # with old tokens every board counts as changed

    def path(self, rel):
        return self.project.path(*rel.split("/"))

    def gates(self, *args, env=None, stdin=None):
        """(code, the JSON on stdout or None, stderr)"""
        code, out, err = h.run("gates", *args, "--project", self.tmp, "--json", env=env, stdin=stdin)
        return code, json.loads(out) if out else None, err

    def ok(self, *args):
        code, data, err = self.gates(*args)
        self.assertEqual(code, 0, err)
        return data

    def refuse(self, *args, code=2):
        got, data, err = self.gates(*args)
        self.assertEqual((got, data), (code, None), err)
        self.assertTrue(err.strip())
        return err

    def add_evidence(self, build=HASH, board=BOARD, total="total: 1 issues, 4 of 4 frames answered", pictures=("list-default",),
                     name=None, raw=b"\x89PNG\r\n\x1a\n" + b"x" * 4000):
        """What the main session saves after a look in a browser: the copied self-check and the pictures."""
        start = "reviews/app--10-sample/seen/%s" % (name or build[:12])
        uixlib.write_text(self.path(start + ".txt"), "\n".join([
            "UIX-Map self-check \u00b7 %s \u00b7 build %s \u00b7 2026-01-01" % (board, build),
            "iphone | en light | list/default | - normal | touch | button | 20 x 20 px", total, "not measured: 3"]))
        for picture in pictures:
            with open(self.path("%s.%s.png" % (start, picture)), "wb") as fh:
                fh.write(raw)

    def add_review(self, by="uixmap-reviewer", *args, **more):
        look = self.path("reviews/app--10-sample/uixmap-style-reviewer.md")
        if by in ("uixmap-reviewer", "uixmap-style-reviewer") and not os.path.exists(look):
            uixlib.write_text(look, review("uixmap-style-reviewer", build=more.get("build", HASH)))
        text = review(by, *args, **more)
        uixlib.write_text(self.path("reviews/app--10-sample/%s.md" % by), text)
