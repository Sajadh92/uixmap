"""Faults that an independent check found in the hooks and in uixlib.py: each has a test here.

1 links that lead out of the project, 2 approvals that nobody was asked about, 3 a build that stops,
4 a slow session start, 5 the lock of a dead build, 6 code from a path in the environment.
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import p1_helpers as helpers
import test_p1_hook as base

import uixlib

BOARD = base.BOARD
setUpModule = base.setUpModule


def can_link():
    folder = tempfile.mkdtemp()
    try:
        os.symlink(folder, os.path.join(folder, "x"))
        return True
    except (OSError, NotImplementedError):
        return False
    finally:
        shutil.rmtree(folder)


LINKS = unittest.skipUnless(can_link(), "links cannot be made here")


class Outside(base.Case):
    """A project beside a folder that no script may touch."""

    def setUp(self):
        super().setUp()
        self.outside = os.path.join(self.tmp, "outside")
        os.makedirs(self.outside)
        self.victim = os.path.join(self.outside, "victim.txt")
        uixlib.write_text(self.victim, "mine\n")
        self.before = self.look()

    def look(self):
        found = {}
        for folder, dirs, files in os.walk(self.outside):
            for name in files:
                with open(os.path.join(folder, name), "rb") as fh:
                    found[os.path.join(folder, name)] = fh.read()
            found.update((os.path.join(folder, name), None) for name in dirs)
        return found

    def link(self, rel, target):
        path = self.project.path(*rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.isdir(path):
            shutil.rmtree(path)
        elif os.path.exists(path):
            os.unlink(path)
        os.symlink(target, path)
        return path

    def untouched(self):
        self.assertEqual(self.look(), self.before)


@LINKS
class Links(Outside):
    def test_marker_that_is_a_link(self):
        new = os.path.join(self.outside, "new.txt")
        for target in (self.victim, new):
            self.link(".dirty/app--10-sample", target)
            answer = self.hook("post", self.write_tool(base.HTML), session=os.path.basename(target))
            self.untouched()
            self.assertIn(".dirty/app--10-sample", answer["hookSpecificOutput"]["additionalContext"])

    def test_marker_folder_that_is_a_link(self):
        self.link(".dirty", self.outside)
        self.hook("post", self.write_tool(base.HTML))
        self.untouched()

    def test_one_link_does_not_hide_the_other_boards(self):
        self.second_board()
        self.link(".dirty/app--10-sample", self.victim)
        self.hook("post", self.write_tool("tokens/space.json"))
        self.untouched()
        self.assertEqual(self.marks()[base.SECOND], ["s1"])

    def test_write_text(self):
        paths = [self.link("dist/index.html", self.victim), self.link("dist/new.html", os.path.join(self.outside, "n"))]
        self.link("tokens", self.outside)
        paths += [os.path.join(self.project.design, "tokens", "a.css"),
                  os.path.join(self.project.design, "tokens", "deep", "a.css")]
        for path in paths:
            with self.subTest(path), self.assertRaises(uixlib.UnsafePath):
                uixlib.write_text(path, "theirs")
        self.untouched()

    def test_a_marker_file_behind_the_link_does_not_help(self):
        uixlib.write_text(os.path.join(self.outside, uixlib.MARKER), '{"v":1,"root":"x"}')
        self.before = self.look()
        self.link("dist", self.outside)
        with self.assertRaises(uixlib.UnsafePath):
            uixlib.write_text(os.path.join(self.project.design, "dist", "a.html"), "theirs")
        self.untouched()

    def test_the_lock_and_generated_paths(self):
        self.link("dist", self.outside)
        with self.assertRaises(uixlib.UnsafePath):
            with uixlib.BuildLock(self.project):
                pass
        with self.assertRaises(uixlib.UnsafePath):
            self.project.path("dist", "old.html")       # build.py deletes files through this path
        self.untouched()

    def test_a_link_above_the_project_is_fine(self):
        short = os.path.join(self.tmp, "short")
        os.symlink(self.dir, short)
        project = uixlib.find_project(short)
        uixlib.write_text(project.path("dist/a.html"), "ok")
        with uixlib.BuildLock(project):
            pass
        self.assertTrue(os.path.isfile(self.project.path("dist/a.html")))

    def test_root_that_is_a_link(self):
        os.symlink(self.outside, os.path.join(self.dir, "linked"))
        os.makedirs(os.path.join(self.outside, "deep"))
        for root in ("linked", "linked/deep", "../outside"):
            uixlib.write_text(os.path.join(self.dir, uixlib.MARKER), json.dumps({"v": 1, "root": root}))
            with self.subTest(root), self.assertRaises(uixlib.BadJson):
                uixlib.find_project(self.dir)

    def test_the_real_build_stops_with_a_message(self):
        project = os.path.join(self.tmp, "built")
        os.mkdir(project)
        design = helpers.make_demo(project).design
        shutil.rmtree(os.path.join(design, "dist"))
        os.mkdir(os.path.join(design, "dist"))
        os.symlink(self.victim, os.path.join(design, "dist", "index.html"))
        code, out, err = helpers.run("build", cwd=project)
        self.untouched()
        self.assertNotEqual(code, 0)
        self.assertIn("link", out + err)
        self.assertNotIn("Traceback", err)


class Junction(Outside):
    def test_a_windows_junction_counts_as_a_link(self):
        class Stat:
            st_mode, st_reparse_tag = 0o040755, 0xA0000003
        with mock.patch.object(uixlib.os, "lstat", return_value=Stat):
            self.assertTrue(uixlib.is_link("x"))

    @unittest.skipUnless(os.name == "nt", "Windows only")
    def test_a_real_junction(self):
        path = os.path.join(self.project.design, "dist")
        subprocess.run(["cmd", "/c", "mklink", "/J", path, self.outside], check=True, stdout=subprocess.DEVNULL)
        with self.assertRaises(uixlib.UnsafePath):
            uixlib.write_text(os.path.join(path, "a.html"), "x")
        self.untouched()


class AskCase(base.Case):
    def bash(self, command, **data):
        return self.hook("pre", ("Bash", {"command": command}), **data)

    def asks(self, command, *parts, **data):
        answer = self.bash(command, **data)
        self.assertIsNotNone(answer, command)
        self.assertEqual(self.decision(answer), "ask", command)
        reason = answer["hookSpecificOutput"]["permissionDecisionReason"]
        for part in parts:
            self.assertIn(part, reason, command)
        return reason


class Approvals(AskCase):
    def test_approve_shows_the_sentence_and_the_board(self):
        words = "Yes; the \"Sample list\" is right & done"
        for start in ("python3 design/_engine/build.py", "cd design && python3 -B _engine/build.py", "./design/_engine/build.py",
                      "FOO=1 python3.12 '%s'" % helpers.script("build"), "ls\nsudo env X=1 python3 _engine/build.py",
                      "true || (python3 build.py", "$PY build.py"):
            command = "%s approve --id %s --words %s" % (start, BOARD, shlex.quote(words)) + (")" if "(" in start else "")
            self.asks(command, words, '"Sample list" (%s)' % BOARD)
        self.asks("bash -lc %s" % shlex.quote("python3 build.py approve --id=%s --words='نعم 10-sample'" % BOARD), "نعم 10-sample")
        self.asks("python3 build.py approve \\\n  --id understanding/app \\\n  --words 'app is right'",
                  "app is right", 'understanding of "Sample app" (app)')
        self.asks("python3 build.py approve --id app/10-sample", "no sentence")

    def test_other_quotes(self):
        self.asks("python3 build.py approve --id app/10-sample --words $'it\\'s right'", '"it\'s right"')
        self.asks("python3 build.py approve --id app/10-sample --words \"$W\"", "full text is not shown")

    def test_two_approvals_in_one_command(self):
        one = "python3 build.py approve --id app/10-sample --words 'first one'"
        self.asks("%s && %s" % (one, one.replace("first", "second")), "first one", "second one")

    def test_a_command_that_cannot_be_read_is_asked_about(self):
        self.asks("python3 build.py approve --id app/10-sample --words 'open")

    def test_waiver(self):
        self.asks("python3 design/_engine/rules.py --design design waiver add --kind break --rules CL4 --scope board "
                  "--where app/10-sample --reason 'Old brand' --words 'Break CL4 here'",
                  "Break CL4 here", "CL4", "app/10-sample", "Old brand")

    def test_status(self):
        path = "design/boards.json"
        for command in (
                "sed -i '' 's/\"status\": \"wip\"/\"status\": \"approved\"/' " + path,
                "cd design && sed -i.bak -e 's|wip|approved|' boards.json",
                "jq '.boards[0].status = \"approved\"' %s > t && mv t %s" % (path, path),
                "jq --arg s approved '.boards[0].status=$s' %s | sponge %s" % (path, path),
                "python3 -c \"import json;p='%s';d=json.load(open(p));d['boards'][0]['status']='approved';"
                "json.dump(d,open(p,'w'))\"" % path,
                "python3 - <<'EOF'\nimport json\np = 'design/boards.json'\nd = json.load(open(p))\n"
                "d['boards'][0].update(status=\"approved\")\njson.dump(d, open(p, 'w'))\nEOF",
                "cat > %s <<EOF\n{\"v\":1,\"boards\":[{\"id\":\"%s\",\"status\":\"approved\"}]}\nEOF" % (path, BOARD)):
            self.asks(command, "approved")

    def test_status_names_the_sentence_on_record(self):
        command = "sed -i 's/wip/approved/' design/boards.json # app/10-sample"
        self.asks(command, "no approval")
        uixlib.write_json(self.project.path("approvals.json"), {"v": 1, "approvals": [
            {"id": BOARD, "sha256": "x", "words": "10-sample is good"}]})
        self.asks(command, "10-sample is good")

    def test_writes_to_the_approvals_file(self):
        path = "design/approvals.json"
        for command in ("echo '{}' > " + path, "echo x >>%s" % path, "cat a | tee -a " + path, "cp a.json " + path,
                        "cp /tmp/approvals.json design", "mv %s old.json" % path, "rm -f " + path, "cd design; sed -i s/a/b/ approvals.json",
                        "node -e \"require('fs').writeFileSync('design/approvals.json','{}')\"",
                        "python3 - <<EOF\nopen('design/approvals.json', 'w').write('{}')\nEOF",
                        "echo x > \"$D/approvals.json\"", "echo x > %s" % shlex.quote(self.project.path("approvals.json"))):
            self.asks(command, "approvals.json")

    def test_write_tools_show_the_new_sentence(self):
        path = self.project.path("approvals.json")
        entry = {"id": BOARD, "kind": "board", "sha256": "x", "words": "The sample list is right"}
        body = json.dumps({"v": 1, "approvals": [entry]})
        with open(path, encoding="utf-8") as fh:
            old = fh.read()
        for tool in (("Write", {"file_path": path, "content": body}),
                     ("Edit", {"file_path": path, "old_string": old, "new_string": body})):
            answer = self.hook("pre", tool)
            self.assertEqual(self.decision(answer), "ask")
            for part in (entry["words"], '"Sample list" (%s)' % BOARD):
                self.assertIn(part, answer["hookSpecificOutput"]["permissionDecisionReason"])

    def test_other_commands_are_silent(self):
        uixlib.write_text(os.path.join(self.dir, "src", "approvals.json"), "{}")
        for command in (
                "python3 design/_engine/build.py", "python3 build.py build --board app/10-sample", "python3 build.py status",
                "grep -rn 'build.py approve' docs", "echo 'python3 build.py approve --id a --words b'",
                "git commit -m 'Say when to run build.py approve; set status approved in boards.json'",
                "cat design/approvals.json", "cp design/approvals.json /tmp/copy.json", "jq . design/approvals.json > /tmp/x",
                "echo '{}' > src/approvals.json", "python3 rules.py waiver list", "python3 rules.py note add --words 'waiver add'",
                "python3 rules.py decide --board app/10-sample --rule CL4 --status applied",
                "sed -i 's/approved/stale/' design/boards.json", "sed -i 's/todo/wip/' design/boards.json",
                "jq '.boards[]|select(.status==\"approved\")' design/boards.json", "grep approved design/boards.json",
                "python3 -c \"import json;print([b for b in json.load(open('design/boards.json'))['boards'] if b['status']=='approved'])\"",
                "cat > notes.md <<'EOF'\npython3 build.py approve --id a --words b\necho > approvals.json\nEOF",
                "python3 other/rebuild.py approve", "npm run approve", "gh pr review --approve", "# don't build.py approve", ""):
            self.assertIsNone(self.bash(command), command)

    def test_silent_outside_a_project(self):
        os.unlink(os.path.join(self.dir, uixlib.MARKER))
        self.assertIsNone(self.bash("python3 build.py approve --id app/10-sample --words 'yes 10-sample'"))
        self.assertIsNone(self.bash("echo > design/approvals.json"))

    def test_strange_text_is_quick_and_quiet(self):
        for command in ("approve " + "(" * 20000, "approve " + "s/" * 20000, "approve <<A " * 3000, "gh issue create " * 3000, "$S approve " * 3000, "python3 -c build " + "approve " * 9000, "'" * 9999 + " waiver"):
            start = time.monotonic()
            self.bash(command)
            self.assertLess(time.monotonic() - start, 3)


class MoreApprovals(AskCase):
    """The second round: the issue list, rule approvals, and commands that cannot be read surely."""
    EVERYDAY = """git status
git add -A && git commit -m "Approve button: new colour" && git push
git log --oneline -5 | cat
git diff design/boards.json
git commit -m "Say when gh issue create asks"
gh pr create --title "Approve flow" --body "x"
gh pr review 12 --approve
gh issue list --search "approve"
gh issue view 7
gh issue comment 7 --body "create it"
gh api repos/a/b/issues
npm test
npm run build -- --watch=false
npm run approve
$RUNNER test approve
make approve
ls -la design && cat design/approvals.json
rg -n "build.py approve" .
grep -rn waiver design/rules | head
find . -name "build.py" -print
find . -name "*.approved.txt" -delete
sed -n 1,20p plugins/build.py
python3 -m pytest tests/build.py -k approve
python3 -m unittest discover -s tests
python3 design/_engine/build.py --project .
python3 build.py build --board app/10-sample --quiet
python3 rules.py rule set-status --id P-A1 --status retired --reason "not approved any more"
python3 rules.py rule add --topic A --file x.json
python3 rules.py waiver close --id W-1
python3 rules.py waiver list
python3 rules.py note add --words "The approve button is small"
python3 backend.py issues draft
python3 backend.py issues status
python3 backend.py issues commands
python3 -c "print('approve')"
python3 -c "import build; print(build.status)"
python3 - <<'E'\nprint("build.py approve")\nE
python3 tool.py approve --id 3
cat > notes.md <<'E'\nrun build.py approve and gh issue create\nE
echo "gh issue create"
printf '%s' 'python3 backend.py issues approve --words x'
awk '/approve/ {print $1}' notes.md
docker compose up -d
ssh host 'ls | grep approve'
curl -s https://example.com/approve
for f in *.png; do echo "$f approved"; done
node -e "console.log('approve')"
code plugins/uixmap/scripts/build.py""".replace("\\n", "\n").splitlines()

    def test_everyday_commands_are_silent(self):
        self.approved_list()
        text = "\n".join(self.EVERYDAY)
        self.assertGreater(len(self.EVERYDAY), 40)
        self.assertIn("\npython3 - <<'E'\nprint", text)
        commands, block = [], None
        for line in self.EVERYDAY:                      # lines of a << block belong together
            if block is not None:
                block.append(line)
                if line == "E":
                    commands.append("\n".join(block))
                    block = None
            elif "<<" in line:
                block = [line]
            else:
                commands.append(line)
        for command in commands:
            self.assertIsNone(self.bash(command), command)

    def approved_list(self, *titles, **more):
        rows = []
        for n, title in enumerate(titles or ("Accept an order",), 1):
            rel = "backend/issue-bodies/%d.md" % n
            uixlib.write_text(self.project.path(rel), "body\n")
            rows.append({"id": "G%d" % n, "gap": n, "title": title, "body_file": rel, "labels": ["design: board 10"], "similar": [],
                         "body_sha256": uixlib.sha256_file(self.project.path(rel))})
        data = dict({"v": 1, "list": 3, "repo": "shop/api", "labels": ["design"], "issues": rows}, **more)
        path = self.project.path("backend/issues.json")
        uixlib.write_json(self.project.path("backend/gaps.json"), base.open_gaps(len(rows)))
        uixlib.write_json(path, data)
        uixlib.write_json(path, dict(data, approved={"sha256": uixlib.sha256_file(path), "words": "yes, list 3", "list": 3}))
        code, out, err = helpers.run("backend", "issues", "commands", cwd=self.dir)
        self.assertEqual(code, 0, err)
        return out.splitlines()

    def test_only_the_printed_commands_pass(self):
        first, second = self.approved_list("Accept it's \"now\" `x` $(touch y)", "Second")
        for command in (first, second, "  %s \n" % second, second.replace("Second", "'Second'").replace("--repo shop", "--repo  shop")):
            self.assertIsNone(self.bash(command), command)
        double = 'gh issue create --repo shop/api --title "Accept it\'s \\"now\\" `x` $(touch y)" ' + first[first.index("--body-file"):]
        for command in (
                "gh issue create --repo other/repo --title secret", second.replace("shop/api", "other/repo"),
                second.replace("Second", "Secret"), second + " --assignee me", second + " && rm -rf x", second + "; ls",
                second + " | tee log", second + " > log", second + "\nls", second + " &", second + " $(ls)", second + "\n" + first,
                "cd /tmp && " + second, "GH_REPO=a/b " + second, "GH_HOST=x.example " + second, double, "sudo " + second,
                second.rsplit(" --label", 1)[0], "bash -c " + shlex.quote(second), second.replace("issue create", "issue new"),
                "gh -R a/b issue create -t x", "gh issue -R a/b create", "$GH issue create", "for i in 1 2; do gh issue create -t $i; done",
                "xargs -n1 gh issue create < x", "gh api repos/a/b/issues -f title=x", "gh api -X POST repos/a/b/issues --input x.json",
                "python3 -c \"import subprocess as s; s.run(['gh', 'issue', 'create'])\"", "x=$(gh issue create -t a)",
                "gh issue create --title 'open", "echo a | xargs -I{} gh issue create -t {}"):
            self.asks(command)
        self.asks("gh issue create --repo other/repo --title secret", "list 3", "shop/api")
        self.assertEqual(self.decision(self.bash(second, cwd=self.tmp)), "ask")     # its body file is another one there

    def test_a_list_that_changed_or_was_opened_asks_again(self):
        line, = self.approved_list()
        uixlib.write_text(self.project.path("backend/issue-bodies/1.md"), "another text\n")
        self.asks(line, "changed after the approval")
        line, = self.approved_list()
        uixlib.write_json(self.project.path("backend/issues.log.json"), {"v": 1, "issues": [
            {"id": "G1", "gap": 1, "url": "https://example.com/1", "date": "2026-01-01"}]})
        self.asks(line)                                                             # opened once already

    def test_approve_the_issue_list(self):
        self.approved_list("One", "Two")
        for start in ("python3 design/_engine/backend.py", "$PY backend.py", "$S"):
            self.asks(start + " issues approve --words 'Yes, open list 3'", "Yes, open list 3", "list 3", "shop/api", "2 issues")

    def test_help_is_silent(self):
        for command in ("build.py approve", "rules.py rule set-status", "rules.py waiver add", "backend.py issues approve"):
            for start in ("python3 design/_engine/", "$PY "):
                for flag in ("--help", "-h", "--help | head -20"):
                    self.assertIsNone(self.bash("%s%s %s" % (start, command, flag)), command)
        real = "python3 build.py approve --id app/10-sample --words 'I approve 10-sample'"
        for command in (real + " # --help", "python3 build.py approve --help; " + real, real + " && ls --help",
                        "python3 build.py approve --id app/10-sample --words 'I approve --help'"):
            self.asks(command, "I approve")

    def test_approve_a_rule(self):
        for command in ("python3 rules.py rule set-status --id P-A1 --status approved --words 'I approve P-A1'",
                        "python3 rules.py --design design rule set-status --status=approved --id P-A1 --words 'I approve P-A1'",
                        "$S rule set-status --id P-A1 --status approved --words 'I approve P-A1'"):
            self.asks(command, "P-A1", '"I approve P-A1"')
        self.asks("python3 rules.py rule set-status --id P-A1 --status $X --words y")

    def test_the_script_is_hidden(self):
        words = " --id app/10-sample --words 'I approve 10-sample'"
        for start in ("$S approve", "python3 $S approve", "$PY \"$S\" approve", "${S} approve", "S=design/_engine/build.py; python3 $S approve",
                      "python3 - approve", "python3 -m build approve", "watch python3 build.py approve", "$S --project . approve",
                      "find . -name x -exec python3 build.py approve"):
            self.asks(start + words, "I approve 10-sample", '"Sample list" (%s)' % BOARD)
        self.asks("ssh host %s" % shlex.quote("python3 build.py approve" + words), "I approve 10-sample")
        self.asks("echo %s | bash" % shlex.quote("python3 build.py approve" + words), "I approve 10-sample")
        for command in ("V=approve; python3 build.py $V" + words, "python3 build.py $V" + words,
                        "bash -c \"bash -c 'bash -c \\\"bash -c \\\\\\\"python3 build.py approve\\\\\\\"\\\"'\"",
                        "python3 backend.py issues approve --words 'open", "python3 rules.py rule set-status --status approved --words 'open"):
            self.asks(command, "cannot be read surely")

    def test_python_that_calls_the_approval(self):
        for code in ("import build; build.approve(p, 'app/10-sample', 'I approve it')",
                     "from build import approve\napprove(p, 'app/10-sample', 'I approve it')",
                     "import backend\nbackend.issues_approve(p, 'I approve it')",
                     "import runpy, sys; sys.argv = ['build.py', 'approve', '--words', 'I approve it']; runpy.run_path('build.py')",
                     "import subprocess as s; s.run(['python3', 'design/_engine/build.py', 'approve', '--words', 'I approve it'])",
                     "import os; os.system('python3 build.py approve --words \"I approve it\"')"):
            self.asks("python3 -c " + shlex.quote(code), "cannot be read surely", "I approve it")
            self.asks("cd design/_engine && python3 - <<'EOF'\n%s\nEOF" % code, "I approve it")
            self.asks("cat > /tmp/x.py <<'EOF'\n%s\nEOF\npython3 /tmp/x.py" % code, "I approve it")

    def test_the_prompt_says_when_the_sentence_is_no_yes(self):
        command = "python3 build.py approve --id app/10-sample --words %s"
        for words in ("10-sample", "continue with 10-sample", "I do not approve 10-sample", "هل اوافق على 10-sample", "yes, but fix it"):
            self.asks(command % shlex.quote(words), "Careful: the sentence")
        for words in ("I approve 10-sample", "أوافق على 10-sample"):
            self.assertNotIn("Careful", self.asks(command % shlex.quote(words), words))
        self.assertNotIn("Careful", self.asks(command % '"$W"'))
        waiver = "python3 rules.py waiver add --kind break --rules CL4 --words %s"
        self.assertNotIn("Careful", self.asks(waiver % "'Break CL4 here'"))
        self.asks(waiver % "'No, I do not accept this'", "Careful: the sentence says no")
        for words in ("Make the board short", "Never break CL4", "CL4 must hold", "CL4 is broken, fix it", "ok", "I approve app/10-sample",
                      "لا اريد كسر CL4"):
            self.asks(waiver % shlex.quote(words), words, "Careful: the sentence", "I accept the exception to CL4")
        self.assertNotIn("Careful", self.asks(waiver % "'I accept the exception'"))
        self.assertNotIn("Careful", self.asks(waiver.replace("break", "against-advice") % "'Make the board short'"))

    def test_a_written_exception_shows_its_sentence(self):
        path = self.project.path("rules/waivers.json")
        for words, careful in (("Make the board short", True), ("Never break CL4", True), ("ok", True), ("Break CL4 here", False)):
            row = {"id": "W-1", "kind": "break", "rules": ["CL4"], "approved": {"words": words, "date": "2026-01-01"}}
            answer = self.hook("pre", ("Write", {"file_path": path, "content": json.dumps({"v": 1, "waivers": [row]})}))
            reason = answer["hookSpecificOutput"]["permissionDecisionReason"]
            self.assertIn(words, reason)
            self.assertEqual("Careful: the sentence" in reason, careful, reason)

    def test_a_written_issue_approval(self):
        path = self.project.path("backend/issues.json")
        self.approved_list()
        data = uixlib.read_json(path)
        self.assertIsNone(self.hook("pre", ("Write", {"file_path": path, "content": json.dumps(dict(data, list=4))})))
        data["approved"]["words"] = "yes, list 9"
        answer = self.hook("pre", ("Write", {"file_path": path, "content": json.dumps(data)}))
        self.assertEqual(self.decision(answer), "ask")
        self.assertIn("yes, list 9", answer["hookSpecificOutput"]["permissionDecisionReason"])
        self.asks("jq '.approved = {\"words\":\"x\"}' a > design/backend/issues.json", "issues.json")
        self.assertIsNone(self.bash("jq '.approved' design/backend/issues.json"))


class Unreadable(unittest.TestCase):
    def test_a_fault_of_the_reader_asks(self):
        import hook
        with mock.patch.object(hook, "_approvals_in", side_effect=RuntimeError), mock.patch.object(hook, "uixlib", uixlib):
            for command, asked in (("python3 build.py approve --id a --words b", True), ("gh issue create -t a", True),
                                   ("echo approve", False), ("gh pr list", False)):
                answer = hook._before_command(uixlib.Project("/x", "/x/design"), command, "/x")
                self.assertEqual(bool(answer), asked, command)


class StopFailures(base.Case):
    def setUp(self):
        super().setUp()
        self.hook("post", self.write_tool(base.HTML))

    def test_each_failure_is_told_once(self):
        cases = [({"code": 2, "message": "boards.json:3 broken here"}, "boards.json:3 broken here"),
                 ({"raise": "bug"}, "RuntimeError: bug"), ({"raise": "exit"}, "SystemExit")]
        for _round in range(2):
            for answer, text in cases:
                self.answer(**answer)
                told = self.hook("stop")
                if _round:
                    self.assertIsNone(told)
                else:
                    self.assertEqual(told["decision"], "block")
                    self.assertIn(text, told["reason"])
        self.answer(**cases[0][0])
        self.assertIsNone(self.hook("stop", stop_hook_active=True))
        self.answer()                                   # a clean build: the same fault is news again
        self.assertIsNone(self.hook("stop"))
        self.answer(**cases[0][0])
        self.assertEqual(self.hook("stop")["decision"], "block")

    def test_a_broken_list_or_marker_file_is_told_once(self):
        for path, name in ((self.project.path("boards.json"), "boards.json:1"),
                           (os.path.join(self.dir, uixlib.MARKER), uixlib.MARKER + ":1")):
            uixlib.write_text(path, "{ broken")
            self.assertIsNone(self.hook("stop", stop_hook_active=True))
            self.assertIn(name, self.hook("stop")["reason"])
            self.assertIsNone(self.hook("stop"))

    def test_a_memory_that_cannot_be_written_hides_nothing(self):
        blocked = os.path.join(self.tmp, "a file")
        uixlib.write_text(blocked, "x")
        self.answer(code=2, message="boards.json:3 broken here")
        body = {"session_id": "s1", "cwd": self.dir}
        self.assertIn("broken here", self.raw("stop", body, CLAUDE_PLUGIN_DATA=os.path.join(blocked, "data")))


class Speed(base.Case):
    COUNT = 200

    def setUp(self):
        super().setUp()
        ids = ["app/%d-board" % (n + 10) for n in range(self.COUNT)]
        inputs = {"components/c%d/component.js" % n: "0" * 64 for n in range(60)}
        uixlib.write_json(self.project.path("boards.json"), {"v": 1, "boards": [
            {"id": i, "interface": "app", "kind": "screens", "title": i, "needs": [], "status": "wip", "version": 1} for i in ids]})
        uixlib.write_json(self.project.path("dist/.manifest.json"), {"v": 1, "files": {}, "boards": {
            i: {"status": "wip", "effective": "wip", "stale": None, "hash": "x", "inputs": inputs} for i in ids}})
        for i in ids:
            uixlib.write_text(self.project.path(".dirty", uixlib.board_stem(i)), "s1 now\n")

    def timed(self, *args, **data):
        best = 99
        for _ in range(3):
            start = time.monotonic()
            answer = self.raw(*args, **data)
            best = min(best, time.monotonic() - start)
        return best, answer

    def test_session_start(self):
        seconds, answer = self.timed("session", {"cwd": self.dir})
        self.assertIn("200 boards have unbuilt changes", answer)
        self.assertLess(seconds, 1)

    def test_stop_without_the_build(self):
        seconds, answer = self.timed("stop", {"cwd": self.dir, "session_id": "s1"})
        self.assertEqual((answer, len(self.calls()[0].split(","))), ("", self.COUNT))
        self.assertLess(seconds, 1)


class DeadLock(base.Case):
    def setUp(self):
        super().setUp()
        self.path = self.project.path("dist", ".build.lock")
        os.makedirs(os.path.dirname(self.path), exist_ok=True)

    def leave(self):
        """A lock whose process ended without removing it."""
        code = ("import os, sys; sys.path.insert(0, sys.argv[1]); import uixlib\n"
                "uixlib.BuildLock(uixlib.find_project(sys.argv[2])).__enter__(); os._exit(1)")
        subprocess.run([sys.executable, "-B", "-c", code, os.path.join(helpers.PLUGIN, "scripts"), self.dir])
        self.assertTrue(os.path.exists(self.path))

    def test_taken_over_at_once(self):
        self.leave()
        with uixlib.BuildLock(self.project):
            with self.assertRaises(uixlib.LockHeld):
                uixlib.BuildLock(self.project).__enter__()
        self.assertEqual(os.listdir(os.path.dirname(self.path)), [])

    def test_a_running_process_keeps_it(self):
        self.leave()
        with open(self.path, encoding="ascii") as fh:
            words = fh.read().split()
        child = subprocess.Popen([sys.executable, "-c", "input()"], stdin=subprocess.PIPE)
        try:
            uixlib.write_text(self.path, " ".join([str(child.pid)] + words[1:]) + "\n")
            with self.assertRaises(uixlib.LockHeld) as caught:
                uixlib.BuildLock(self.project).__enter__()
            self.assertEqual(caught.exception.pid, child.pid)
            self.assertIsNone(child.poll())             # asking about a process must not end it
        finally:
            child.communicate(b"\n")

    def test_a_lock_from_another_computer_waits_for_its_age(self):
        self.leave()
        with open(self.path, encoding="ascii") as fh:
            words = fh.read().split()
        for other in (words[:2], words[:2] + ["another-host"]):
            uixlib.write_text(self.path, " ".join(other) + "\n")
            with self.assertRaises(uixlib.LockHeld):
                uixlib.BuildLock(self.project).__enter__()

    def test_a_new_lock_is_not_removed_with_the_old_one(self):
        self.leave()
        real, newer = os.rename, b"%d %.3f\n" % (os.getpid(), time.time())

        def rename(source, target):                     # another build was faster
            with open(source, "wb") as fh:
                fh.write(newer)
            real(source, target)
        with mock.patch.object(uixlib.os, "rename", rename), self.assertRaises(uixlib.LockHeld):
            uixlib.BuildLock(self.project).__enter__()
        with open(self.path, "rb") as fh:
            self.assertEqual(fh.read(), newer)
        self.assertEqual(os.listdir(os.path.dirname(self.path)), [".build.lock"])


class Environment(base.Case):
    def test_no_code_from_the_environment(self):
        bad = os.path.join(self.tmp, "bad")
        trace = os.path.join(self.tmp, "ran.txt")
        for name in ("uixlib", "build", "check", "tokens", "rules"):
            uixlib.write_text(os.path.join(bad, name + ".py"), "open(%r, 'a').write(%r)\nraise SystemExit\n" % (trace, name))
        self.hook("post", self.write_tool(base.HTML))
        env = {"UIXMAP_SCRIPTS": bad, "UIXMAP_ASSETS": bad, "PYTHONPATH": bad}
        real = helpers.script("hook")
        for script in (os.path.join(base.PLUGIN, "scripts", "hook.py"), real):
            for event, tool in (("pre", {"command": "gh issue create"}), ("post", {"command": "x"}), ("stop", {}), ("session", {})):
                body = {"session_id": "s1", "cwd": self.dir, "tool_name": "Bash", "tool_input": tool}
                helpers.run(script, event, cwd=self.tmp, stdin=body, env=dict(
                    env, CLAUDE_PROJECT_DIR=self.dir, CLAUDE_PLUGIN_DATA=os.path.join(self.tmp, "data")))
        self.assertFalse(os.path.exists(trace))

    def test_the_command_line_ignores_python_variables(self):
        with open(os.path.join(helpers.PLUGIN, "hooks", "hooks.json"), encoding="utf-8") as fh:
            groups = json.load(fh)["hooks"].values()
        for command in [hook["command"] for rows in groups for row in rows for hook in row["hooks"]]:
            self.assertEqual(command.count(' -I "${CLAUDE_PLUGIN_ROOT}/scripts/hook.py" '), 2)

    @base.NEEDS_BASH
    def test_a_planted_standard_module_is_not_loaded(self):
        bad, trace = os.path.join(self.tmp, "bad"), os.path.join(self.tmp, "ran.txt")
        uixlib.write_text(os.path.join(bad, "json.py"), "open(%r, 'a').write('x')\n" % trace)
        with open(os.path.join(helpers.PLUGIN, "hooks", "hooks.json"), encoding="utf-8") as fh:
            command = json.load(fh)["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        body = json.dumps({"cwd": self.dir, "tool_name": "Write", "tool_input": {"file_path": self.project.path("dist/a.html")}})
        done = subprocess.run([shutil.which("bash"), "-c", command], input=body.encode("utf-8"), stdout=subprocess.PIPE,
                              env=dict(os.environ, CLAUDE_PLUGIN_ROOT=helpers.PLUGIN, CLAUDE_PROJECT_DIR=self.dir, PYTHONPATH=bad))
        self.assertIn(b'"ask"', done.stdout)
        self.assertFalse(os.path.exists(trace))


if __name__ == "__main__":
    unittest.main()
