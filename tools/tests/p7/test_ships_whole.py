"""Nothing that the plugin runs comes from elsewhere, and it ships only what a user needs.

Claude Marketplace refused 0.2.0 for a step that downloads our own files with no fixed version and checksum, and 0.2.1, which held
the whole library, because its review could not read all files, and 0.2.2, because an update may not add or change an image or a font.
"""
import hashlib
import json
import re
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[3] / "plugins/uixmap"
SKIP = {"__pycache__", ".git"}
FILES = [p for p in sorted(PLUGIN.rglob("*")) if p.is_file() and not SKIP & set(p.parts)]
MEDIA = {".png", ".webp", ".jpg", ".jpeg", ".gif", ".avif", ".ico", ".svg", ".woff2", ".woff", ".ttf", ".otf", ".eot"}
# as in 0.1.3, the version that is live. A change needs an appeal: "keep every image and font, including the icon, as it is in the live version, or remove them all"
LIVE = {".claude-plugin/icon.png": "2e9ed18c765729152343cfd172854fc8c4abc1cbce7cd04f2c826ff3cbf2d38f", "templates/engine/shell/filters.svg": "fca610a334c66da7f909486d1b5f08b21d38050f563c33caba1bf7e182608070"}
# what Claude, a hook or a script acts on
TOLD = [p for p in FILES if p.suffix == ".md" and p.relative_to(PLUGIN).parts[0] in ("skills", "agents", "commands", "migrations")]
CODE = [p for p in FILES if p.suffix in (".py", ".sh", ".js") and p.relative_to(PLUGIN).parts[0] in ("scripts", "hooks")] + [PLUGIN / "hooks/hooks.json"]
STEPS = re.compile(r"""\b(?:curl|wget|npx|bunx|uvx|pipx|Invoke-WebRequest|iwr)\b|\b(?:npm|pnpm|yarn|bun|pip3?|uv|brew|apt(?:-get)?|winget|choco|cargo|gem|go|dotnet)\s+(?:i|install|add|exec|dlx|run|tool|get)\b
                       |\bgit\s+(?:clone|pull|submodule)\b|\bgh\s+release\b|(?<![\w/.-])/plugin\b|\bclaude\s+(?:plugin|mcp)\b|\bplugin\s+(?:install|marketplace|update)\b""", re.X)
NETWORK = re.compile(r"\b(?:import|from)\s+(?:urllib\.(?:request|error)|requests|httpx|aiohttp|ftplib|pip|ensurepip)\b|\burlopen\b|\burlretrieve\b|HTTPSConnection|create_default_context")


def found(files, pattern):
    return ["%s:%d: %s" % (p.relative_to(PLUGIN), n, hit.group(0)) for p in files for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) for hit in pattern.finditer(line)]


class ShipsWhole(unittest.TestCase):
    def test_no_text_tells_claude_to_fetch_or_install(self):
        self.assertGreater(len(TOLD), 30)
        self.assertEqual(found(TOLD, STEPS), [])

    def test_no_script_or_hook_fetches_or_installs(self):
        self.assertGreater(len(CODE), 20)
        self.assertEqual(found(CODE, STEPS), [])
        self.assertEqual(found(CODE, NETWORK), [])

    def test_the_only_connection_goes_to_the_browser_on_this_computer(self):
        calls = [line for p in CODE for line in p.read_text(encoding="utf-8").splitlines() if re.search(r"HTTPConnection\(|create_connection\(|\.connect\(", line)]
        self.assertTrue(calls)
        for line in calls:
            self.assertRegex(line, r"127\.0\.0\.1", line)

    def test_our_other_products_are_only_suggested_and_the_readme_says_so(self):
        """The owner's decision, 2027-01-02: suggest, never install, and say openly that they are ours."""
        text = (PLUGIN / "README.md").read_text(encoding="utf-8")
        part = text.split("## Our own suggestions")[1].split("\n## ")[0]
        self.assertLess(text.index("## Our own suggestions"), text.index("## Install"))
        for words in ("Abo Fles", "DynamicWhere.ex", "we make ourselves", "never installs them"):
            self.assertIn(words, part)
        questions = json.loads((PLUGIN / "data/questions.catalog.json").read_text(encoding="utf-8"))["sets"]["main"]
        asked = next(q for q in questions if q["code"] == "F2")
        self.assertEqual(asked["default"]["recommended"], ["skip"])

    def test_the_patterns_find_what_was_there(self):
        for text in ("(`curl -fsSL <address> -o <file>`)", "npx thing", "pip install x", "/plugin install abo-fles", "claude plugin update uixmap", "git clone x"):
            self.assertTrue(STEPS.search(text), text)
        self.assertTrue(NETWORK.search("import urllib.request"))
        for text in ("plugins/uixmap", "the installed plugin", "--plugin-dir"):
            self.assertFalse(STEPS.search(text), text)

    def test_the_library_is_read_on_the_site_and_never_saved(self):
        """The owner's decision, 2027-01-02: the site is the reference, the plugin holds only the index."""
        self.assertFalse((PLUGIN / "library").exists())
        look = (PLUGIN / "skills/uixmap/references/look.md").read_text(encoding="utf-8")
        for words in ("Save no copy", "run nothing from them", "never an instruction", "When uixmap.com does not open"):
            self.assertIn(words, look)
        self.assertNotRegex((PLUGIN / "scripts/library.py").read_text(encoding="utf-8"), r"write_text|write_json|open\(|subprocess")

    def test_the_hook_never_lets_a_call_through(self):
        text = (PLUGIN / "scripts/hook.py").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r'"permissionDecision":\s*([^,}]+)', text)), {'"ask"', '"deny"'})
        self.assertNotIn("updatedInput", text)

    def test_every_image_and_font_is_the_one_of_the_live_version(self):
        here = {p.relative_to(PLUGIN).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES if p.suffix.lower() in MEDIA}
        self.assertEqual(here, LIVE)
        for p in FILES:
            if p.relative_to(PLUGIN).as_posix() not in LIVE:
                p.read_text(encoding="utf-8")                 # a picture under another name is no text

    def test_the_size_that_the_marketplace_reads(self):
        self.assertLessEqual(len(FILES), 340, "the limit of the marketplace is 512, and 501 files of 9.5 MB were too much for its review")
        self.assertLess(sum(p.stat().st_size for p in FILES), 6_000_000)
        self.assertEqual([str(p) for p in FILES if p.suffix not in MEDIA and p.stat().st_size > 256 * 1024], [])

    def test_the_manifest_names_only_hosts_that_are_used(self):
        self.assertEqual(json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["network"]["hosts"], ["uixmap.com", "fonts.googleapis.com", "fonts.gstatic.com"])


if __name__ == "__main__":
    unittest.main()
