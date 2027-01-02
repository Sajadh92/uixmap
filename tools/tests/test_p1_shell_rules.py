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
        self.assertEqual(set(), {"ST10", "ST49", "LY45", "AC52", "CL27", "CL10", "DT1", "DT42", "DT60", "DT61", "DT63", "LY47", "LY48", "LY49", "LY50", "LY51", "LY35", "LY52", "NV37", "CL28", "LK13", "BD39", "BD41", "BD45", "BD46", "BD47", "BD48", "BD49", "BD50", "BD51", "BD52", "BD53", "BD54", "BD55", "BD56", "BD57", "BD58", "BD59", "BD60", "BD61", "SR45", "LY46", "NV36"} - known)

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

    def test_bd46_every_line_of_the_header_starts_at_the_same_edge(self):
        places = dict(re.findall(r"\.wb:has\(\.uix-lead\) \.(uix-[a-z]+)\{grid-area:([\d/]+)", SHELL_CSS))
        self.assertEqual({"uix-lead": "1/1/3/2", "uix-own": "1/2", "uix-about": "1/2/3/3", "uix-ctl": "2/2"}, places)
        self.assertNotRegex(block(".uix-own") + block(".uix-ctl,.uix-review"), r"margin-inline-start:auto|justify-content:(?:end|flex-end)")

    def test_ly51_the_order_of_the_header_holds_on_a_narrow_window(self):
        name, words = (int(re.search(r"%s\{order:(-\d)" % re.escape(part), SHELL_CSS).group(1)) for part in (".uix-lead .uix-nav", ".uix-about > div"))
        self.assertLess(name, words)
        self.assertNotRegex(SHELL_CSS, r"\.uix-gear\{(?:[^}]*;)?order:")
        self.assertIn(".uix-lead,.uix-about,.uix-own:has(.grp:not([hidden])){display:contents}", SHELL_CSS)

    def test_ly35_the_bar_of_the_page_is_coloured_at_the_root(self):
        self.assertRegex(LOOK, r":root:has\(> \.uix-ui\)::-webkit-scrollbar-thumb")
        self.assertRegex(LOOK, r":root:has\(> \.uix-ui\),[^{]*\{scrollbar-color:")
        with open(os.path.join(ROOT, "scripts", "pictures.py"), encoding="utf-8") as fh:
            self.assertNotIn("hide-scrollbars", fh.read())

    def test_bd46_the_order_and_the_free_room_are_measured(self):
        self.assertIn("function pack(", SCRIPTS["host.js"])
        self.assertIn("function barOf(", SCRIPTS["selfcheck.js"])

    def test_bd45_every_page_takes_its_first_two_boxes_from_one_place(self):
        with open(os.path.join(SHELL, "..", "questions-board", "board.html"), encoding="utf-8") as fh:
            questions = fh.read()
        for name, text in (("host.js", SCRIPTS["host.js"]), ("doc.js", SCRIPTS["doc.js"]), ("board.html", questions)):
            self.assertIn("look.lead(", text, name)
            self.assertRegex(text, r"look\.lead\([\s\S]{0,1500}?gear", name)
        for name, text in SCRIPTS.items():
            if name != "look.js":
                self.assertNotIn("'uix-lead'", text, name)

    def test_bd45_the_boxes_keep_one_width_and_their_words_stand_in_the_middle(self):
        lead = SCRIPTS["look.js"][SCRIPTS["look.js"].index("function lead("):SCRIPTS["look.js"].index("function longest(")]
        self.assertIn("'data-wide'", lead)
        self.assertRegex(SHELL_CSS, r"\.uix-lead\{grid-area[^}]*inline-size:max-content;[^}]*max-inline-size:\d+px")
        self.assertRegex(SHELL_CSS, r"\.uix-name-w::after\{content:attr\(data-wide\)")
        self.assertIn("justify-items:center", block(".uix-name-w"))

    def test_bd47_nothing_moves_when_a_choice_is_pressed(self):
        self.assertIn("dataset.most", SCRIPTS["host.js"])
        self.assertRegex(SHELL_CSS + LOOK, r"::after\{content:attr\(data-w\)")

    def test_nv36_a_panel_opens_from_the_side_of_its_button(self):
        self.assertIn("function from(", SCRIPTS["look.js"])
        self.assertIn("look.from(", SCRIPTS["panel.js"])
        self.assertIn("function sides(", SCRIPTS["selfcheck.js"])

    def test_cl27_a_status_has_one_definition(self):
        colours = re.findall(r"--_(?:go|ask|no|do):#", STYLES)
        self.assertEqual(7, len(colours), "the colours of the statuses are written once for light and once for dark")
        for name in ("map.js", "panel.js"):
            self.assertIn("look.mark(", SCRIPTS[name])
            self.assertNotRegex(SCRIPTS[name], r"class: 'uix-(?:pin|ring)'")

    def test_cl27_each_status_has_a_form_and_a_key(self):
        for status in ("todo", "wip", "stale", "proposed", "approved", "retired", "info"):
            self.assertRegex(LOOK, r'\[data-st="%s"\]:is\(\.uix-ring,\.uix-pin\)' % status)
        self.assertNotIn("uix-key", SCRIPTS["panel.js"], "the filter above the list names every mark already")

    def test_sp3_ly28_what_opens_and_what_filters(self):
        found = re.search(r"\.uix-leaf-b\{padding:(\d+)px 0 (\d+)px\}", LOOK)
        above, below = int(found.group(1)), int(found.group(2))
        self.assertTrue(above < below < 2 * above, "what a section holds is nearer to its own title, and the next one is not far")
        self.assertIn(".uix-leaf-b > :last-child,.uix-leaf-b > div:last-child > :last-child{margin-block-end:0}", LOOK, "two spaces that meet count once")
        self.assertRegex(LOOK, r":root:has\(> \.uix-host\):not\(\[data-big\]\)\{overflow-y:scroll\}")
        self.assertIn(".uix-chips[data-full]{inline-size:100%}", LOOK)

    def test_sp5_lk8_shadows_and_one_look_for_chosen(self):
        for part in ("function shade(", "function picked("):
            self.assertIn(part, SCRIPTS["selfcheck.js"])
        self.assertRegex(LOOK, r"\.uix-head\{position:relative;z-index:10;", "the ground of a held row must not end the shadow of the map")
        with open(os.path.join(SHELL, "shell.css"), encoding="utf-8") as fh:
            rules = re.findall(r'[^{}]*\[aria-pressed="true"\]\{[^}]*\}', fh.read())
        self.assertGreater(len(rules), 3)
        for rule in rules:
            self.assertNotIn("background:var(--wb-on)", rule, "a solid fill is a button that does something")

    def test_the_rules_of_a_project_are_offered_by_the_owner_alone(self):
        text = SCRIPTS["offer.js"]
        self.assertIn("issues/new'", text)
        self.assertIn("'&body='", text)
        self.assertNotIn("template=", text, "a board lives for years: its link may not need a form or a field that can get another name")
        with open(os.path.join(ROOT, "..", "..", ".github", "ISSUE_TEMPLATE", "config.yml"), encoding="utf-8") as fh:
            self.assertIn("blank_issues_enabled: true", fh.read(), "the boards open a plain issue")
        self.assertNotIn("issues/new", SCRIPTS["map.js"], "the index has a link to the page, and no form")
        self.assertIn("split(name).join('(product)')", text)
        self.assertNotRegex(text, r"fetch\(|XMLHttpRequest|sendBeacon|\.submit\(", "nothing is sent by the page")

    def test_cl10_what_clears_turns_red_for_mouse_finger_and_keyboard(self):
        found = re.search(r":is\(\[data-clear\],\[data-restore\]\)(?::not\(:disabled\))?:is\(([^)]*)\)\{([^}]*)\}", LOOK)
        self.assertEqual({":hover", ":focus-visible", ":active"}, set(found.group(1).split(",")))
        self.assertIn("background:var(--wb-clear);color:var(--wb-clear-fg)", found.group(2))
        self.assertRegex(LOOK, r"search-cancel-button:is\(:hover,:active\)")

    def test_dt1_the_index_has_three_views_and_remembers_the_choice(self):
        self.assertIn("['cards', 'compact', 'table']", SCRIPTS["map.js"])
        self.assertIn("view: tool.view", SCRIPTS["host.js"])

    def test_dt42_the_sorted_column_says_so(self):
        self.assertIn("'aria-sort'", SCRIPTS["map.js"])

    def test_dt60_a_bar_of_progress_has_no_holes(self):
        self.assertIn("list.filter(ok).concat(", SCRIPTS["map.js"])
        self.assertIn("holes(out)", SCRIPTS["selfcheck.js"])

    def test_nv37_the_links_of_the_foot_lead_to_three_places(self):
        foot = SCRIPTS["look.js"][SCRIPTS["look.js"].index("function foot("):]
        foot = foot[:foot.index("\n  }")]
        for place in ("out(w.site, '')", "out(w.library, '#/library')", "'#/style/' + one.near"):
            self.assertIn(place, foot)
        self.assertIn("places(out)", SCRIPTS["selfcheck.js"])
        with open(os.path.join(ROOT, "..", "..", "site", "app", "app.js"), encoding="utf-8") as fh:
            site = fh.read()
        for page in ("library: () =>", "style: id =>"):
            self.assertIn(page, site, "the site has this page")
        with open(os.path.join(ROOT, "data", "library.json"), encoding="utf-8") as fh:
            named = {one["id"] for one in json.load(fh)["styles"]}
        built = {name[:-4] for name in os.listdir(os.path.join(ROOT, "..", "..", "site", "library", "styles"))}
        self.assertEqual(built, named, "every style that a foot can name has its page")

    def test_cl28_a_chosen_choice_keeps_the_colour_of_its_text(self):
        for rule in re.findall(r"([^{}]*\[aria-current\][^{}]*)\{([^}]*)\}", LOOK):
            if "uix-chips" in rule[0]:
                self.assertNotRegex(rule[1], r"(?:^|;)color:", rule[0])

    def test_bd45_the_name_of_a_board_is_one_line_in_the_middle(self):
        self.assertIn("white-space:nowrap;text-overflow:ellipsis", block(".uix-nav :is(strong,h1 b)"))
        self.assertIn("px beside the middle", SCRIPTS["selfcheck.js"])

    def test_no_rule_says_a_sentence_twice(self):
        folder = os.path.join(ROOT, "data", "rules")
        for name in sorted(os.listdir(folder)):
            with open(os.path.join(folder, name), encoding="utf-8") as fh:
                for rule in json.load(fh)["rules"]:
                    for text in (rule.get("en", ""), rule.get("ar", "")):
                        parts = re.split(r"(?<=[.؟])\s+", text)
                        self.assertEqual(len(parts), len(set(parts)), rule["id"])

    def test_lk13_a_card_uses_both_sides(self):
        self.assertIn("grid-template:1fr auto/38px minmax(0,1fr) 18px", block(".uix-board > span"))
        self.assertIn("function oneSided(", SCRIPTS["selfcheck.js"])

    def test_ac52_a_choice_that_changes_nothing_is_reported(self):
        self.assertIn("idle(axes)", SCRIPTS["host.js"])

    def test_bd41_a_group_in_the_menu_never_splits(self):
        self.assertNotRegex(block(".uix-cols"), r"columns:\s*\d")
        self.assertIn("border:1px solid", block(".uix-cols section"))

    def test_bd48_one_row_of_numbers_one_list_and_one_count(self):
        self.assertIn("function oneRow(", SCRIPTS["selfcheck.js"])
        for name in ("map.js", "panel.js"):
            self.assertIn("asked(", SCRIPTS[name], "one meaning of the count of approvals")
        self.assertIn("panel.asked(", SCRIPTS["map.js"])
        for name in ("host.js", "doc.js"):
            self.assertIn("look.foot(", SCRIPTS[name], name)

    def test_bd48_the_pages_of_the_start_are_measured_and_have_the_font_of_the_boards(self):
        with open(os.path.join(ROOT, "scripts", "start.py"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertRegex(text, r'"CSS": ours\("font\.css", "look\.css"')
        self.assertIn('ours("selfcheck.js", ', text)
        self.assertIn("UIXCHECK.measure", SCRIPTS["doc.js"])

    def test_bd49_nothing_empty_is_drawn(self):
        self.assertIn("function blank(", SCRIPTS["selfcheck.js"])
        self.assertIn("'data-wide': many", SCRIPTS["map.js"], "the map has a second side only when something stands on it")

    def test_bd49_the_logo_stands_above_its_words(self):
        with open(os.path.join(SHELL, "..", "templates", "brand", "template.js"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertRegex(text, r"tools: html`\$\{gallery\}")
        self.assertNotIn("lead: w('lead')", text)

    def test_bd50_a_wall_and_words_that_stick_together_are_reported(self):
        for word in ("'wall'", "'stuck'", "'number'"):
            self.assertIn(word, SCRIPTS["selfcheck.js"])

    def test_what_a_page_hides_or_breaks_is_reported(self):
        for part in ("function buried(", "function broken(", "function reach("):
            self.assertIn(part, SCRIPTS["selfcheck.js"])
        self.assertIn("uix-soon", SCRIPTS["frame.js"], "a board nobody began says so, and is not an error")
        self.assertRegex(SCRIPTS["look.js"], r"all === null", "the sum of a filter row counts whole numbers only")

    def test_bd51_the_sides_of_a_folded_sheet_are_counted_together(self):
        self.assertIn("function seams(", SCRIPTS["selfcheck.js"])
        self.assertRegex(SCRIPTS["look.js"], r"crease\(box, Array\.prototype\.slice\.call\(box\.querySelectorAll\('\.uix-head-t,\.uix-head-n li,\.uix-head-l'")
        self.assertIn("this panel ends where the sheet has no fold", SCRIPTS["selfcheck.js"])
        self.assertIn("look.sheet(map, sides)", SCRIPTS["map.js"])
        for name, text in (("look.css", LOOK), ("shell.css", SHELL_CSS)):
            for rule in re.findall(r"([^{}]+)\{[^{}]*clip-path:polygon", text):
                self.assertNotIn("nth-child", rule, name + ": a fold that is counted by its place among its own kind breaks with another number of sides")

    def test_bd51_what_stands_on_the_head_shares_one_middle_line(self):
        self.assertIn("justify-content:center", block(".uix-head-t", LOOK))
        self.assertIn("1fr auto auto 1fr", block(".uix-head-n", LOOK), "figures on one line, their words on the next")
        self.assertIn("subgrid", block(".uix-head-n li", LOOK))
        self.assertIn("stands off the middle line of the head", SCRIPTS["selfcheck.js"])

    def test_nv36_what_opens_from_the_header_stays_with_it(self):
        for name in (".uix-host .uix-menu", ".uix-set"):
            self.assertIn("position:fixed", block(name), name)
        self.assertRegex(SCRIPTS["panel.js"], r"\['scroll', 'resize'\]")
        self.assertIn("scrolls away while its button stays", SCRIPTS["selfcheck.js"])

    def test_dt61_a_count_of_nothing_is_a_dash(self):
        for name in ("doc.js", "spec.js", "map.js"):
            self.assertIn("look.nil(", SCRIPTS[name], name)
        self.assertRegex(SCRIPTS["look.js"], r"uix-nil' \}, \[el\('span', \{ class: 'uix-vh', text: '0'", "read aloud and copied as 0")

    def test_bd52_the_head_says_what_the_bar_does_not(self):
        figures = SCRIPTS["host.js"].split("function figures()")[1].split("function related()")[0]
        self.assertEqual(re.findall(r"add\('(\w+)'", figures), ["rule", "new", "wait"])
        self.assertIn("if (n || noun === 'wait')", figures)
        for noun in ("scr", "st", "dev", "role", "part", "lang"):
            self.assertNotIn("f_%s_" % noun, SCRIPTS["host.js"])
        for part in ("made", "edited", "approvedAt"):
            self.assertIn("board." + part, SCRIPTS["host.js"])
        self.assertIn("function heading(", SCRIPTS["selfcheck.js"])
        self.assertIn("heading(out);", SCRIPTS["selfcheck.js"])

    def test_bd45_the_words_beside_the_boxes_start_at_the_top(self):
        self.assertIn("align-items:flex-start", block(".uix-about"))
        self.assertNotRegex(SHELL_CSS, r"\.uix-ctl\{[^}]*align-self:center")
        self.assertIn("the words start", SCRIPTS["selfcheck.js"])

    def test_bd40_all_and_two_others_is_a_choice_of_one(self):
        self.assertIn("function single(others) { return others <= 2; }", SCRIPTS["look.js"])
        self.assertIn("function choices(", SCRIPTS["selfcheck.js"])
        for name in ("pages.js", "look.js"):
            self.assertIn("radiogroup", SCRIPTS[name], name)

    def test_bd40_a_row_is_never_without_a_choice(self):
        self.assertIn("press(button, button.dataset.id ? chosen.indexOf(button.dataset.id) !== -1 : !chosen.length, one())", SCRIPTS["look.js"])
        self.assertIn("nothing is chosen, not even", SCRIPTS["selfcheck.js"])

    def test_bd58_nothing_changes_while_the_page_moves(self):
        """The line of a section has its last shape from the start: the scroll only says which border is drawn.
        Paint may differ (a shift with translate, a ground): it moves no line, and browser/steady.js measures that."""
        for text in (LOOK, SHELL_CSS):
            self.assertNotRegex(text, r"clip-path:inset\(0 0 calc")
            # The one head that grows while it is held: it has filters, and it takes the room of its own padding from below, so the line of the page stays (54 px). steady.js measures it.
            held = re.search(r"\.uix-leaf\[data-open\]\[data-stuck\] > header:has\(> \.uix-own-rows\)\{block-size:(\d+)px;margin-block-end:-(\d+)px;padding-block:9px 10px\}\n\.uix-leaf\[data-open\]\[data-stuck\]:has\(> \.uix-under\) > header:has\(> \.uix-own-rows\)\{margin-block-end:-33px\}[^\n]*\n\.uix-leaf\[data-open\]\[data-stuck\] > header > \.uix-own-rows\{margin-block:0;padding-block-start:8px\}", text)
            if held:
                self.assertEqual(int(held.group(1)) - int(held.group(2)), 54)
                text = text.replace(held.group(0), "")
            for rule in re.findall(r"[^{}]*\[data-(?:stuck|gone)\][^{}]*\{([^}]*)\}", text):
                self.assertRegex(rule, r"^(?:border-block-end-color:[^;]+|opacity:0|position:relative;z-index:7|translate:[^;]+|--_t:[^;]+(?:;z-index:8;background:[^;]+)?)$")
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "browser", "read.js"), encoding="utf-8") as fh:
            self.assertIn("moved sideways", fh.read())

    def test_bd58_the_group_the_columns_and_the_filter_stay_too(self):
        """The first check looked at sections in the page only. A page inside a frame, its groups and its tables were never asked about."""
        for word in ("groups: groups, tables: tables, row:", "type === 'press'"):
            self.assertIn(word, SCRIPTS["pages.js"])
        for word in ("uix-at", "uix-heads", "function twin(row)"):
            self.assertIn(word, SCRIPTS["read.js"])
        folder = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(folder, "browser", "stick.js"), encoding="utf-8") as fh:
            text = fh.read()
        for word in ("the group is not said", "heads of columns are gone", "filter pressed under the header"):
            self.assertIn(word, text)

    def test_dt63_every_column_takes_its_side_from_what_it_holds(self):
        self.assertIn("sides(root);", SCRIPTS["look.js"], "every page that is laid out looks at its columns")
        self.assertIn(".uix-ui table .uix-mid.uix-mid{text-align:center}", LOOK)
        self.assertIn("a column of numbers that does not stand in the middle", SCRIPTS["selfcheck.js"])

    def test_ly47_the_whole_head_of_a_section_opens_it(self):
        self.assertIn(".uix-leaf > header,.uix-leaf > .uix-under'", SCRIPTS["read.js"])
        self.assertIn("off the middle of the name and its line", SCRIPTS["selfcheck.js"])

    def test_ly48_the_map_is_folded_anew_for_its_room(self):
        self.assertIn("plan(parts, box.clientWidth)", SCRIPTS["look.js"], "the room of the map decides, not the device")
        self.assertIn("stands across a fold of the sheet", SCRIPTS["selfcheck.js"])
        self.assertNotRegex(SHELL_CSS, r"\.uix-map\{[^}]*flex-wrap", "a sheet that wraps is a broken sheet")

    def test_ly49_lists_beside_each_other_keep_their_own_spaces(self):
        self.assertIn(".uix-help dl{columns:2", SHELL_CSS)
        self.assertIn("apart(nodes, styleOf, out);", SCRIPTS["selfcheck.js"])

    def test_ly50_a_fact_has_one_place_on_every_card(self):
        self.assertNotIn("@container", SHELL_CSS, "a card never changes its form by itself")
        self.assertIn("seat(out);", SCRIPTS["selfcheck.js"])

    def test_dt62_tables_of_groups_share_their_columns(self):
        folder = os.path.join(SHELL, "..", "templates")
        for name, word in (("backend", ".t-backend-group table{table-layout:fixed}"), ("system", ".t-system-table{table-layout:fixed}")):
            with open(os.path.join(folder, name, "template.css"), encoding="utf-8") as fh:
                self.assertIn(word, fh.read())
        with open(os.path.join(folder, "backend", "template.js"), encoding="utf-8") as fh:
            self.assertIn("<colgroup>", fh.read())

    def test_bd61_the_border_is_asked_again_after_every_change(self):
        text = SCRIPTS["host.js"]
        self.assertIn("function follow()", text)
        change = text[text.index("function set(key, value)"):text.index("document.addEventListener('click'", text.index("function set(key, value)"))]
        self.assertNotIn("dropSpot()", change)
        self.assertIn("follow()", change)


class TheCodeOfTheShell(unittest.TestCase):
    def test_no_function_is_written_twice_in_one_file(self):
        """The later one wins without a word, and the head of a board once said [object Object]."""
        for name, text in SCRIPTS.items():
            names = re.findall(r"^  function (\w+)\(", text, re.M)
            self.assertEqual(sorted({one for one in names if names.count(one) > 1}), [], name)

    def test_a_value_of_the_code_on_a_page_is_reported(self):
        self.assertIn("codeWord(node, out)", SCRIPTS["selfcheck.js"])


class OneOfAKind(unittest.TestCase):
    """What a project with few things shows: no half row left empty, and no line turned around by a code in it."""

    def test_one_logo_takes_the_whole_row(self):
        folder = os.path.join(SHELL, "..", "templates", "brand")
        with open(os.path.join(folder, "template.css"), encoding="utf-8") as fh:
            self.assertRegex(fh.read(), r'data-size="alone"\]\{grid-column:1/-1')
        with open(os.path.join(folder, "template.js"), encoding="utf-8") as fh:
            self.assertIn("files.length === 1 ? 'alone'", fh.read())

    def test_a_code_does_not_choose_the_direction_of_its_line(self):
        for name in ("spec.js", "doc.js"):
            with open(os.path.join(SHELL, name), encoding="utf-8") as fh:
                for made in re.findall(r"el\('code', \{[^}]*\}", fh.read()):
                    self.assertIn("dir: 'ltr'", made, name)

    def test_the_line_of_a_board_is_in_the_language_of_the_reader(self):
        for name in ("map.js", "host.js"):
            with open(os.path.join(SHELL, name), encoding="utf-8") as fh:
                self.assertIn(".purposes || {})[", fh.read(), name)


if __name__ == "__main__":
    unittest.main()
