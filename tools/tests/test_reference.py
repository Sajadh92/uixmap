"""The reference project builds clean with the engine of today, and has a picture of every kind of board."""
import importlib.util, json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLUGIN = os.path.join(ROOT, "plugins", "uixmap")
SOURCE = os.path.join(ROOT, "site", "reference", "rivercare", "design")


def read(*path):
    with open(os.path.join(ROOT, *path), encoding="utf-8") as fh:
        return fh.read()


class Reference(unittest.TestCase):
    def test_every_picture_is_there_and_is_explained(self):
        names = [one["name"] for one in json.loads(read("tools", "reference.json"))["pictures"]]
        for folder in (os.path.join(PLUGIN, "reference", "pictures"), os.path.join(ROOT, "site", "reference", "pictures")):
            self.assertEqual(sorted(name + ".webp" for name in names), sorted(os.listdir(folder)))
        told = re.findall(r"^\| ([a-z-]+) \|", read("plugins", "uixmap", "skills", "uixmap", "references", "reference.md"), re.M)
        self.assertEqual(names, told)

    def test_the_plugin_holds_only_the_smaller_pictures(self):
        self.assertEqual(os.listdir(os.path.join(PLUGIN, "reference")), ["pictures"])
        size = lambda *path: sum(os.path.getsize(os.path.join(*path, n)) for n in os.listdir(os.path.join(*path)))
        self.assertLess(size(PLUGIN, "reference", "pictures"), 1000 * 1024)

    def test_only_the_source_is_kept(self):
        for folder in ("_engine", "dist", "reviews", ".dirty"):
            self.assertFalse(os.path.exists(os.path.join(SOURCE, folder)), folder)
        for base, _, files in os.walk(os.path.join(ROOT, "site", "reference")):
            for name in files:
                with open(os.path.join(base, name), "rb") as fh:
                    text = fh.read()
                self.assertNotRegex(text, rb"/home/|/Users/|/tmp/", os.path.join(base, name))

    def test_it_builds_and_passes_every_check(self):
        spec = importlib.util.spec_from_file_location("reference_tool", os.path.join(ROOT, "tools", "reference.py"))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        with tempfile.TemporaryDirectory() as folder:
            project = os.path.join(folder, "rivercare")
            dist = tool.build(project)
            self.assertTrue((dist / "index.html").exists())
            for script, args in (("check.py", []), ("baseboards.py", ["check"]), ("backend.py", ["check"])):
                done = subprocess.run([sys.executable, os.path.join(PLUGIN, "scripts", script)] + args + ["--project", project], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
                self.assertEqual(0, done.returncode, done.stdout[-2000:])


if __name__ == "__main__":
    unittest.main()
