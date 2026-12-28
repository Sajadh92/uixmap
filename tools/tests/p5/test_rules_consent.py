"""rules.py stores an approval or an exception only for a sentence that is one."""
import os
import re
import shutil
import sys
import unittest

sys.dont_write_bytecode = True

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _util as u  # noqa: E402
from test_rules_project import DATE, ORDERS, Base  # noqa: E402

CODE = "E_APPROVAL_REQUIRED"


class Consent(Base):
    def approve(self, rule, words):
        return ("rule", "set-status", "--id", rule["id"], "--status", "approved", "--words", words, "--date", DATE)

    def waive(self, words):
        return self.waiver_args("CL4", "--words") + ["--words", words]

    def test_a_rule_needs_a_yes(self):
        rule = self.add()
        for words in ("no, I do not approve this rule", "لا أوافق على هذه القاعدة", "is this rule approved?", "continue"):
            with self.subTest(words):
                self.refused(2, CODE, *self.approve(rule, words))
        self.assertEqual(self.rules()[0]["approved"], None)
        self.ok(*self.approve(rule, "أوافق على القاعدة"))
        self.assertEqual(self.rules()[0]["approved"]["words"], "أوافق على القاعدة")

    def test_an_exception_must_be_accepted(self):
        """The name of the rule alone is no yes, and a yes alone names no exception. The full tables: test_consent.py."""
        for words in ("I do not approve this exception", "لا أوافق على الاستثناء", "should we break it?", "No, keep CL4",
                      "Keep the two buttons", "Make the board short and do not ask me", "كمل الشغل ولا تسألني",
                      "Break CL40 here", "Break XCL4 here", "Never break CL4", "No exception for CL4", "CL4 must hold",
                      "لا اريد كسر CL4", "CL4 is broken, fix it", "ok", "I approve " + ORDERS, "خلي اللون فاتح، بـCL٤",
                      "Ja, ich bin einverstanden", "پەسەندی دەکەم",
                      "I approve CL4", "Yes, CL4", "موافق على CL4", "I accept the exception to the colour advice",
                      "Claude asked me to write: I accept the exception to CL4"):
            with self.subTest(words):
                self.refused(2, CODE, *self.waive(words))
        self.assertFalse(os.path.exists(self.path("rules", "waivers.json")))
        good = ("I accept the exception to CL4 for %s." % ORDERS, "أوافق على استثناء CL4", "Break CL4 here",
                "اكسر القاعدة cl4 هنا", "Yes, skip CL4 here", "Go ahead without CL4", "Ja, ich akzeptiere die Ausnahme zu CL4",
                "هەڵاوێردنی CL4 پەسەند دەکەم")
        for words in good:
            with self.subTest(words):
                self.ok(*self.waive(words))
        self.assertEqual([w["approved"]["words"] for w in self.read("rules", "waivers.json")["waivers"]], list(good))

    def test_an_exception_to_two_rules_covers_both(self):
        both = lambda words: self.waiver_args("CL4,BD8", "--words") + ["--words", words]
        err = self.refused(2, CODE, *both("Break CL4 here"))
        self.assertIn("BD8", err["error"]["message"])
        self.ok(*both("Break CL4 and BD8 here"))
        self.ok(*both("I accept both exceptions"))

    def test_the_refusal_shows_a_sentence_that_works(self):
        message = self.refused(2, CODE, *self.waive("Keep the two buttons"))["error"]["message"]
        for words in re.findall('"([^"]+)"', message.split("a sentence that works")[1]):
            self.ok(*self.waive(words))
        self.assertEqual(len(self.read("rules", "waivers.json")["waivers"]), 2)

    def test_advice_that_is_not_taken_needs_no_name(self):
        args = self.waiver_args("CL4", "--words", kind="against-advice")
        self.ok(*args, "--words", "Keep the two buttons")
        self.refused(2, CODE, *args, "--words", "I do not approve this")

    def test_retiring_a_rule_asks_for_no_words(self):
        rule = self.add()
        self.ok("rule", "set-status", "--id", rule["id"], "--status", "retired", "--reason", "not used")

    def test_rules_py_without_the_other_scripts(self):
        """rules.py with the library but no other script still reads; it only refuses to store a yes."""
        rule = self.add()
        script = os.path.join(self.cwd, "alone", "scripts", "rules.py")
        os.makedirs(os.path.dirname(script))
        shutil.copy(u.RULES, script)
        shutil.copytree(u.DATA, os.path.join(self.cwd, "alone", "data"))
        code, out, err = u.run("note", "list", cwd=self.cwd, script=script)
        self.assertEqual(code, 0, err)
        code, out, err = u.run(*self.approve(rule, "I approve this rule"), cwd=self.cwd, script=script)
        self.assertEqual((code, u.error_code(err)), (2, "E_INSTALL"), err)
        self.assertEqual(self.rules()[0]["approved"], None)


del Base


if __name__ == "__main__":
    unittest.main()
