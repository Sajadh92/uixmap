---
name: uixmap-settings
description: Change an answer in a UIX-Map project (colour, fonts, languages, themes, screen sizes, style, density, backend choices, helpers) and show what the change does to the boards. Use when the user wants to change a setting or asks what a change would affect.
argument-hint: "[what to change]"
allowed-tools: Read, Grep, Glob
---

# Change a setting

You change one answer, or one round of answers, and show what it does to the boards. Answer the user in the user's own language.

Scripts are in `${CLAUDE_PLUGIN_ROOT}/scripts`. A short name such as `boardconfig.py show` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/boardconfig.py" show`, run from the project folder. If the path is not filled in, use the `scripts` folder two levels above this skill's own folder. References are in `../uixmap/references/`. `<design>` is the folder named by `root` in `.uixmap.json`. Write the full path in every command and run one script per command: a path kept in a shell variable, or a `$(...)`, can be refused by the permission check.

## 1. Start

1. Read `../uixmap/references/config.md`.
2. Run `boardconfig.py show`. If there is no project, or `answers` is empty, stop and send the user to the `uixmap` skill: the first answers come from its questions board.
3. Find the key and, for a key that belongs to an interface, which interface. If the user has more than one interface and did not say which, ask in one plain sentence.

## 2. Only asking?

If the user asks what a change would do, run `boardconfig.py effect --key <key> [--interface <id>] --value <value>`, explain the result, and change nothing.

## 3. Check what the user gives

A logo, colour, font, icon set or design system from the user is checked before it is used: contrast, letters for every chosen language, licence, small sizes, fit with the front end.

- **It fits:** go on.
- **It does not fit:** say what breaks and for whom, and offer another way. Stop and wait.
- **The user still wants it:** record it with the user's own words, using `rules.py waiver add` as the exceptions section of `project-rules.md` says. Then apply it with `--waiver <W-n> --advice "<what you advised>"`. The boards show it.

## 4. Apply

**The message states the new value clearly.** Apply it at once:

`boardconfig.py set --key <key> [--interface <id>] --value <value> --said "<the user's words, unchanged>"`

Use `--detail` for a typed value, for example `--value custom --detail '{"hex":"#0a7d4f"}'`. Add `--dry-run` first when approved boards may need review, so you can tell the user the size of the change.

**The message is not clear, or the user wants to see the options.** Use a settings board for one round or one question:

1. `boardconfig.py effect --all --preview` and save the output to a file.
2. `questions.py new --set settings --only <round or codes> --lang <code> --effects <file> --out <design>/understanding/questions-settings-<n>.json`. The board shows the current answer and the effect of each change.
3. Translate if needed, then `questions.py validate` and `questions.py build ... --out <design>/dist/questions-settings.html`.
4. Give the path and stop. Wait for the paste. Never ask through a question tool.
5. Save the paste unchanged, `questions.py parse`, then `boardconfig.py apply`. The steps and the problem codes are in `questions.md`.

One round at a time. An unanswered question keeps its old value.

An external choice (install, connect, publish, open issues) is saved as an answer only. The user installs and connects by themselves, never you. Publishing and opening issues are separate steps that need the user's clear yes at that time.

## 5. Report the effect

From the output of the script, in the user's language:

- what changed, from what to what
- what is rebuilt: all boards, one interface, or nothing
- which approved boards will need review, by title
- what stops the check until it is done, for example missing texts in a new language or a font without some letters
- the next step

Then run the actions the script listed, in its order. Say that you will rebuild before you do. `config.md` explains each action.

## Never

- Never approve a board or an understanding file here. A board that needs review goes back to the `uixmap-board` skill and waits for the user's yes.
- Never edit `board.config.json`, `boards.json` or `approvals.json` by hand for a setting.
- Never set `demo` to true.
- Never change the approved understanding file from here. If the new answer shows that it is wrong, say so and send the user to stage 2 of the `uixmap` skill.
