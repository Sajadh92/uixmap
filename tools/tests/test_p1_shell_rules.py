"""The shell of a board obeys the rule library itself (BD44). One test for each rule that the owner once had to point out by eye."""
import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "uixmap")
SHELL = os.path.join(ROOT, "templates", "engine", "shell")


def read(name):
    with open(os.path.join(SHELL, name), encoding="utf-8") as fh:
        return re.sub(r"/\*.*?\*/", "", fh.read(), flags=re.S)


LOOK, SHELL_CSS = read("look.css"), read("shell.css")
STYLES = LOOK + SHELL_CSS
SCRIPTS = {name: read(name) for name in os.listdir(SHELL) if name.endswith(".js")}


def block(selector, css=SHELL_CSS):
    found = re.search(r"(?:^|[}\n])" + re.escape(selector) + r"\{([^}]*)\}", css)
    return found.group(1) if found else ""


class ShellObeysTheRules(unittest.TestCase):
    def test_every_rule_named_here_exists(self):
        with open(os.path.join(ROOT, "data", "rules", "index.json"), encoding="utf-8") as fh:
            known = {one["id"] for one in json.load(fh)["rules"]}
        self.assertEqual(set(), {"ST10", "ST49", "LY45", "AC52", "CL27", "CL10", "DT1", "DT42", "LK13", "BD39", "BD41"} - known)

    def test_st10_a_message_stands_at_the_top_centre(self):
        news = block(".uix-news")
        self.assertIn("inset-block-start", news)
        self.assertNotIn("inset-block-end", news)
        self.assertRegex(news, r"justify-items:center|align-items:center|translate|margin-inline:auto")

    def test_st10_there_is_one_place_for_messages(self):
        for name, text in SCRIPTS.items():
            if name != "look.js":
                self.assertNotRegex(text, r"uix-say", name)
        self.assertRegex(SCRIPTS["look.js"], r"function notice\(")

    def test_st49_a_message_leaves_by_itself_and_waits_for_the_reader(self):
        text = SCRIPTS["look.js"]
        seconds = int(re.search(r"duration: (\d{4})", text).group(1))
        self.assertTrue(3000 <= seconds <= 8000)
        for word in ("pointerover", "focusin", "visibilitychange", "hover: hover"):
            self.assertRegex(text, word)

    def test_ly45_groups_of_choices_do_not_stretch(self):
        self.assertIn("flex:0 1 auto", block(".grp"))
        self.assertRegex(SHELL_CSS, r"\.uix-host \.seg button\{display:inline-flex;flex:0 1 auto")

    def test_bd39_both_lines_of_the_header_start_at_the_same_edge(self):
        places = dict(re.findall(r"\.wb:has\([^{]*\) \.(uix-[a-z]+)\{grid-area:(\d/\d)", SHELL_CSS))
        self.assertEqual("1/3", places["uix-own"])
        self.assertEqual("2/3", places["uix-ctl"])
        self.assertEqual("2", places["uix-who"][-1])
        self.assertNotRegex(block(".uix-own") + block(".uix-ctl,.uix-review"), r"margin-inline-start:auto|justify-content:(?:end|flex-end)")

    def test_cl27_a_status_has_one_definition(self):
        colours = re.findall(r"--_(?:go|ask|no|do):#", STYLES)
        self.assertEqual(7, len(colours), "the colours of the statuses are written once for light and once for dark")
        for name in ("map.js", "panel.js"):
            self.assertIn("look.mark(", SCRIPTS[name])
            self.assertNotRegex(SCRIPTS[name], r"class: 'uix-(?:pin|ring)'")

    def test_cl27_each_status_has_a_form_and_a_key(self):
        for status in ("todo", "wip", "stale", "proposed", "approved", "retired"):
            self.assertRegex(LOOK, r'\[data-st="%s"\]:is\(\.uix-ring,\.uix-pin\)' % status)
        self.assertIn("'uix-key'", SCRIPTS["panel.js"])

    def test_cl10_what_clears_turns_red_for_mouse_finger_and_keyboard(self):
        found = re.search(r":is\(\[data-clear\],\[data-restore\]\):is\(([^)]*)\)\{([^}]*)\}", LOOK)
        self.assertEqual({":hover", ":focus-visible", ":active"}, set(found.group(1).split(",")))
        self.assertIn("color:var(--wb-bad)", found.group(2))
        self.assertRegex(LOOK, r"search-cancel-button:is\(:hover,:active\)")

    def test_dt1_the_index_has_three_views_and_remembers_the_choice(self):
        self.assertIn("['cards', 'compact', 'table']", SCRIPTS["map.js"])
        self.assertIn("view: tool.view", SCRIPTS["host.js"])

    def test_dt42_the_sorted_column_says_so(self):
        self.assertIn("'aria-sort'", SCRIPTS["map.js"])

    def test_lk13_a_card_uses_both_sides(self):
        self.assertIn("grid-template-columns:38px minmax(0,1fr) auto 18px", block(".uix-board > span"))
        self.assertIn("function oneSided(", SCRIPTS["selfcheck.js"])

    def test_ac52_a_choice_that_changes_nothing_is_reported(self):
        self.assertIn("idle(axes)", SCRIPTS["host.js"])

    def test_bd41_a_group_in_the_menu_never_splits(self):
        self.assertNotRegex(block(".uix-cols"), r"columns:\s*\d")
        self.assertIn("border:1px solid", block(".uix-cols section"))


if __name__ == "__main__":
    unittest.main()
