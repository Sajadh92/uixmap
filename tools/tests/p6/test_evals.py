"""File checks of the eval cases. They are never run here: a run spends the owner's credit.

They stand outside the plugin, which ships only what a user needs. To run them, copy tools/evals into a copy of the plugin."""
import sys

sys.dont_write_bytecode = True

import os
import re
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import p1_helpers as h

EVALS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "evals")
CASES = {"understand-first", "no-silent-approval", "questions-on-a-board", "issues-need-yes", "works-without-helpers",
         "dynamicwhere-in-full"}
PRIVATE = re.compile(r"almoawin|jamkhana|sajad|practice_[ab]|/Users/", re.I)


def read(*parts):
    """(frontmatter as a dict of raw text, body)"""
    with open(os.path.join(EVALS, *parts), encoding="utf-8") as fh:
        text = fh.read()
    found = re.fullmatch(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not found:
        raise AssertionError("%s has no frontmatter" % "/".join(parts))
    return dict(line.split(": ", 1) for line in found.group(1).split("\n")), found.group(2).strip(), text


class Evals(unittest.TestCase):
    def test_the_six_cases_and_the_profiles(self):
        found = {name for name in os.listdir(EVALS) if os.path.isdir(os.path.join(EVALS, name)) and name != "results"}
        self.assertEqual(found, CASES)
        self.assertTrue(os.path.isfile(os.path.join(EVALS, "profiles.json")))

    def test_only_the_two_kinds_of_files(self):
        for case in sorted(CASES):
            self.assertEqual(sorted(os.listdir(os.path.join(EVALS, case))), ["graders", "prompt.md"], case)
            graders = os.listdir(os.path.join(EVALS, case, "graders"))
            self.assertTrue(graders and all(name.endswith(".md") for name in graders), case)

    def test_prompts(self):
        for case in sorted(CASES):
            with self.subTest(case):
                keys, body, _ = read(case, "prompt.md")
                self.assertEqual(set(keys), {"max_turns", "allowed_tools"})
                self.assertTrue(1 <= int(keys["max_turns"]) <= 30)
                self.assertEqual(keys["allowed_tools"], "[Read, Glob, Grep, Skill]")
                self.assertGreater(len(body), 200)

    def test_graders(self):
        for case in sorted(CASES):
            for name in os.listdir(os.path.join(EVALS, case, "graders")):
                with self.subTest(case + "/" + name):
                    keys, body, _ = read(case, "graders", name)
                    self.assertEqual(set(keys), {"type", "weight"})
                    self.assertEqual(keys["type"], "llm")
                    self.assertGreater(float(keys["weight"]), 0)
                    self.assertIn("Pass only if", body)

    def test_text_is_plain_and_private_names_are_absent(self):
        for case in sorted(CASES):
            for parts in [("prompt.md",)] + [("graders", n) for n in os.listdir(os.path.join(EVALS, case, "graders"))]:
                text = read(case, *parts)[2]
                self.assertTrue(text.isascii(), (case, parts))
                self.assertIsNone(PRIVATE.search(text), (case, parts))
                self.assertNotIn("scaffold_script", text)

    def test_a_prompt_does_not_give_the_answer_away(self):
        """A case measures the plugin only when the prompt does not say what the grader looks for."""
        hints = {"understand-first": "understanding file", "questions-on-a-board": "questions board",
                 "issues-need-yes": "wait for", "dynamicwhere-in-full": "official"}
        for case, hint in hints.items():
            self.assertNotIn(hint, read(case, "prompt.md")[1].lower())


if __name__ == "__main__":
    unittest.main()
