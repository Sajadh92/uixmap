"""online.py: the fonts of the public site, whatever form of address Google answers with."""
import sys

sys.dont_write_bytecode = True

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("online", ROOT / "site/tools/online.py")
online = importlib.util.module_from_spec(spec)
spec.loader.exec_module(online)
FACE = "/* %s */\n@font-face {\n  font-family: 'A B';\n  src: url(%s) format('woff2');\n}\n"


class Fonts(unittest.TestCase):
    def run_with(self, sheet, body=b"wOF2 letters"):
        asked, old = [], online.get
        self.addCleanup(setattr, online, "get", old)
        online.get = lambda url: asked.append(url) or (sheet.encode() if "/css2" in url else b"license" if "OFL" in url else body)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)
        online.fonts(out, {"play": "A+B:wght@400"})
        return (out / "fonts/play.css").read_text(encoding="utf-8"), asked

    def test_both_forms_of_address(self):
        css, asked = self.run_with(FACE % ("arabic", "https://fonts.gstatic.com/s/ab/v1/x.woff2") + FACE % ("latin", "https://fonts.gstatic.com/l/font?kit=abc&skey=1&v=v17") + FACE % ("cyrillic", "https://fonts.gstatic.com/s/ab/v1/c.woff2"))
        self.assertEqual(css.count("@font-face"), 2)
        self.assertNotIn("http", css)
        self.assertFalse([u for u in asked if u.endswith("c.woff2")])

    def test_what_is_refused(self):
        with self.assertRaises(SystemExit):
            self.run_with(FACE % ("latin", "https://elsewhere.example/x.woff2"))
        with self.assertRaises(SystemExit):
            self.run_with(FACE % ("latin", "https://fonts.gstatic.com/s/x.woff2"), b"<html>")
        with self.assertRaises(SystemExit):
            self.run_with("no letters here")


if __name__ == "__main__":
    unittest.main()
