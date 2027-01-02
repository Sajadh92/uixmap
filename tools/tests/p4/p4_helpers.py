"""Shared helper of the P4 acceptance test: the 12-board project "Lending desk" (docs/plan/build/p4-base-boards.md, 7.5)."""
import sys

sys.dont_write_bytecode = True

import os
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

FIXTURE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "dashboard")
STARTERS = os.path.join(h.PLUGIN, "templates", "starters")
LANGS = ("en", "ar", "ckb")


def ok(script, *args):
    """Run a plugin script that must succeed; returns its output."""
    code, out, err = h.run(script, *args)
    if code != 0:
        raise AssertionError("%s %s: exit %d\n%s%s" % (script, " ".join(map(str, args)), code, out[-3000:], err[-3000:]))
    return out


def starters(kind):
    """The names of the shipped starters: kind is "components" or "templates"."""
    return sorted(n for n in os.listdir(os.path.join(STARTERS, kind)) if not n.startswith("."))


def base_of(board_id, bases):
    """The contract of a board in the fixture: the one its cover file names, or None for the index."""
    path = os.path.join(FIXTURE, "boards", *board_id.split("/"), "cover.json")
    base = h.uixlib.read_json(path)["base"] if os.path.isfile(path) else None
    return base if base in bases else None


def make_dashboard(tmp, overlay=True):
    """The route a user takes: scaffold, boards, contracts, starters. Then the finished sources go on top.

    overlay=False stops before that, with every starter still as it ships.
    """
    ok("scaffold", "init", "--project", tmp, "--langs", ",".join(LANGS), "--themes", "light,dark", "--brand", "#6b2e5f",
       "--id", "lend", "--name", "Lending desk")
    project = h.uixlib.find_project(tmp)
    shutil.copy(os.path.join(FIXTURE, "interfaces.json"), project.path("interfaces.json"))
    contract = h.uixlib.read_json(os.path.join(h.PLUGIN, "data", "base-boards.json"))
    bases = {row["base"] for row in contract["boards"] + contract["templates"]}
    for board in h.uixlib.read_json(os.path.join(FIXTURE, "boards.json"))["boards"]:
        if board["kind"] == "index":           # there from the start
            h.edit_json(project.path("boards.json"), lambda data: data["boards"].__setitem__(0, board))
            continue
        args = ["--needs", ",".join(board["needs"])] if board["needs"] else []
        ok("scaffold", "board", "--id", board["id"], "--title", board["title"], "--kind", board["kind"], "--purpose", board.get("purpose") or "P", "--project", tmp, *args)
        # The command only prints the entry of boards.json. Here the finished entry of the fixture is written.
        h.edit_json(project.path("boards.json"), lambda data: data["boards"].append(board))
        base = base_of(board["id"], bases)
        if base:
            ok("baseboards", "init", "--board", board["id"], "--base", base, "--project", tmp)
    for kind, option in (("components", "--component"), ("templates", "--template")):
        for name in starters(kind):
            ok("baseboards", "starter", "add", option, name, "--project", tmp)
    if overlay:
        shutil.copytree(FIXTURE, project.design, dirs_exist_ok=True)
        ok("tokens", "build", "--project", tmp)
    return project


def ship_again(project, name):
    """Put one component back as it ships. meta.json stays: it still names the hash of the starter."""
    for part in ("component.js", "component.css"):
        shutil.copy(os.path.join(STARTERS, "components", name, part), project.path("components", name, part))
