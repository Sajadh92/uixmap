"""A real project of 0.1, made and approved with the plugin as it was published, meets this version.

old/project-0.1.tgz holds 12 boards, 11 of them approved, with the engine that built them and no built pages.
"""
import os
import shutil
import tarfile
import tempfile
import unittest

import p1_helpers as h

import uixlib

OLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "old", "project-0.1.tgz")


class OldProject(unittest.TestCase):
    def setUp(self):
        top = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, top)
        with tarfile.open(OLD) as box:
            box.extractall(top)
        self.dir = os.path.join(top, "مشروع قديم")          # a name that nobody expected
        os.rename(os.path.join(top, "11-no-dist"), self.dir)
        self.before = self.files()

    def files(self):
        out = {}
        for folder, inner, names in os.walk(self.dir):
            inner[:] = [one for one in inner if one not in (".uixmap-backup", "__pycache__")]
            for name in names:
                path = os.path.join(folder, name)
                out[os.path.relpath(path, self.dir)] = uixlib.sha256_file(path)
        return out

    def say(self, name, *args):
        return h.run(name, *args, "--project", self.dir)

    def approved(self):
        return [line for line in self.say("build", "status")[1].splitlines() if ": approved" in line]

    def test_who_does_nothing_loses_nothing(self):
        self.assertEqual(len(self.approved()), 11)
        code, out, err = self.say("build", "build", "--all")
        self.assertEqual(code, 2)
        self.assertIn("Nothing was changed", out + err)
        self.assertEqual(self.say("upgrade", "try")[0], 0)
        self.assertEqual(self.files(), self.before)

    def test_who_stays_goes_on_working(self):
        self.assertEqual(self.say("upgrade", "stay", "--words", "I stay on the old one")[0], 0)
        code, out, err = self.say("build", "build", "--all")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.approved()), 11)
        now = self.files()
        self.assertEqual([one for one in self.before if now.get(one) != self.before[one]], [".uixmap.json"])

    def test_the_upgrade_keeps_every_yes_and_goes_back(self):
        code, out, err = self.say("upgrade", "run")
        self.assertEqual(code, 0, out + err)
        self.assertIn("11 of 11 stay", out)
        code, out, err = self.say("build", "build", "--all")
        self.assertEqual(code, 0, out + err)
        self.assertEqual(len(self.approved()), 11)
        now = self.files()
        for one in self.before:
            if one.replace(os.sep, "/").startswith("design/pages/"):
                self.assertEqual(now.get(one), self.before[one], one + " is the design of the owner")
        self.assertEqual(self.say("upgrade", "undo")[0], 0)
        self.assertEqual(self.files(), self.before)


if __name__ == "__main__":
    unittest.main()
