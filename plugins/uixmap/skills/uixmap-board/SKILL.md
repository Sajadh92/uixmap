---
name: uixmap-board
description: Build or change one UIX-Map design board (for example the logo board, the design system board, or one page board). Use when the user names a board or a screen to build, fix or update. Refuses to start if the understanding file of that interface is not approved.
argument-hint: "<board id or screen name>"
allowed-tools: Read, Grep, Glob
---

# Build or change one board

You take one board from its place in the tree to the user's approval. Answer the user in the user's own language.

Scripts are in `${CLAUDE_PLUGIN_ROOT}/scripts`. A short name such as `build.py status` means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/build.py" status`, run from the project folder. If the path is not filled in, use the `scripts` folder two levels above this skill's own folder. References are in `../uixmap/references/`. `<design>` is the folder named by `root` in `.uixmap.json`. Write the full path in every command and run one script per command: a path kept in a shell variable, or a `$(...)`, can be refused by the permission check.

## 1. Find the board

1. No `.uixmap.json`: stop. Send the user to the `uixmap` skill.
2. Look for the board in `<design>/boards.json` by id, title or screen.
3. Not there: propose an id, a title, a place in the tree and what it needs. Then stop and wait for the user's answer. After a yes, run `scaffold.py board --id <interface>/<NN-slug> --title "<title>" --purpose "<one line for the owner>" --kind screens --needs <ids> --add`. It writes `board.json` and the entry in `boards.json`. For several boards at once: `scaffold.py boards --from <file>`, a JSON list with `id`, `title`, `purpose`, `kind`, `needs` and `profile`. A number is never used twice, even after a board is retired.

## 2. Gate

Do not start until all of these hold:

- `understanding.py status` says `approved` for the interface of this board. A shared board needs every interface approved.
- No answer this board needs is in `answers.unanswered` or `answers.pending` of `board.config.json`.

If one fails, name the missing stage, send the user to it, and stop. `build.py` refuses such a board too. Do not look for a way around it.

**The design system board also needs a chosen look.** If `look/look.json` has no `choice`, do that first: `../uixmap/references/look.md`. It draws at least three directions and stops for the user.

Then look at the boards in `needs`. If one is not approved, warn the user: a later change there will send this board back to review.

## 3. Collect the input

1. **Fill the board profile.** A new board starts with every facet `unknown` in the `profile` of its `board.json`, and then almost every rule only asks. Set `part`, `job`, `stakes`, `shape` and `volume` from the approved profile: the entry of this screen in `screens`. Use only tags of `data/tags.json`, chosen by their `test`. `[]` means "none of them". A shared board gets the parts it shows. What nobody knows stays `unknown` and is asked in step 3. Store it with `scaffold.py profile --board <board> --from <file>`.
2. Read `../uixmap/references/project-rules.md`. Run `rules.py match --interface <id> --board <board>` and the same with `--kind recipes`, then `rules.py conflicts` with the same options. Every rule under `in` needs a decision. The designer decides, you record, the reviewer challenges (section 2 of that file). Both need the reasons, so save the rules, with the recipes that `match` named, in one file: `rules.py show <recipe keys> --board <board> --brief --out <design>/reviews/<board stem>/rules.json`. The stem of `merchant/20-orders` is `merchant--20-orders`.
3. If `match` returns `questions`, look in the understanding file first. What is still open goes on one small board (`questions.py new --set mid`). Write the answers in the `profile` of this board's `board.json`, never in the approved profile.
4. Read `../uixmap/references/anatomy.md`: the parts every board must have. For a base board, a list page or a form page with no `cover.json`, run `baseboards.py` with `init --board <board> --base <base>` (`list` shows the bases). It writes what the board must cover, and prints the questions to answer and what to avoid. For shared parts, read `../uixmap/references/components.md`.
5. Read open notes with `rules.py note list --open`, and the approved boards this one must agree with.
6. Choose the page source by need, and say why: settings only (`config`) for a repeated kind of page, settings with own parts (`parts`), or full HTML (`full`) for a page like no other. Colours, fonts and components come from the one source in all three. How the files are written: `../uixmap/references/page-source.md` for a board of screens, `../uixmap/references/board-source.md` for every other kind.

**Write no script of your own** for boards, profiles, texts, icons or reviews: the commands `scaffold.py boards`, `profile`, `texts`, `icon` and `gates.py review save` do it. Each reads a file, or the input with `--from -`, and checks what it writes.

The library is a starting point. Before you send the designer, ask what this screen needs that no library rule says, and what the user did not think of: messages, empty and error states, roles, a slow connection, print.

## 4. Design

Before every designer and every reviewer, ask if the user's limit is reached:

```
gates.py budget check --board <board>
```

Exit code 3: start no agent, tell the user the numbers, and stop. Only the user raises a limit. With no limit it passes.

Then send the agent `uixmap:uixmap-designer`. For a board that shows shared parts (design system, header, menu, messages and states, components) send `uixmap:uixmap-stylist` instead, with the same lines and two more: `MODE: parts` and `HOW: <full path of uixmap-designer.md>`. The prompt starts with these lines. `BOARD` is always there, because the cost of a run is counted by it:

```
BOARD: <id>
INTERFACE: <id, or shared>
FOLDER: <design>/boards/<board id>
PAGE: <design>/pages/<interface>/<page>, or none
PROFILE: <design>/understanding/<interface>.profile.json
CONFIG: <design>/board.config.json
RULES: <design>/reviews/<board stem>/rules.json, and the file with the output of match
RECIPES: <the recipe keys in that file, or none>
SOURCE: <full paths of ../uixmap/references/board-source.md and full-text.md. For a board of screens, page-source.md before them>
OPPORTUNITIES: <design>/backend/opportunities.md, or none
LANG: <user language>
```

`OPPORTUNITIES` is the file on every board with a filter, table, search, sorting, grouping, report or export, whenever the file exists. The designer answers each useful feature of it in `<FOLDER>/opportunities.md`: used, or why not. If the file is missing and `dynamicwhere.md` says that this project needs it, run stage 4 first.

The answer E3 (`project.rules_review`) says which rules the designer lists for the owner in the summary, and you in step 8: `matched-only` the applied ones, `important` core, safety and those that shaped this board, `all-groups` every one, `core-safety` safety only. Conflicts are always listed, and every rule still needs its decision.

Add `ART` when the look has ideas: a file with the output of `look.py art`. Add the user's words about this board, unchanged. If `migrate.py list` moves something to this board, add `ORIGINAL`: the items from `source.json`, their pictures and the full path of `../uixmap/references/migration.md`. In a batch, start one designer for each board. Two designers never share a folder.

The designer reads no engine file and no script. What it could not find stands under NEEDS: answer it from the references or with a command, and send it back with the answer. Never point an agent to `_engine/` or `scripts/`.

## 5. Merge

Handle the designer's `REQUESTS` yourself, one by one:

- `strings`: the designer gives the keys and the meaning in `texts.json`. Send it to `uixmap:uixmap-writer` with `MODE: texts` (`../uixmap/references/texts.md`, section 6; no `data/voice.json` yet: `MODE: card` first). Then add its file in every chosen language, all in one go: `scaffold.py texts --from <file>`, `{"<key>":{"<lang>":"<text>"}}`. A text that is there already changes only with `--replace`. `words` (what the board itself says, in the other board languages): `spoken.py add --from <file>`, section 5.
- `component`: the page waits. Add the part to `parts.json`, let `uixmap-stylist` draw it with every state (`MODE: parts`), build and look at the components board, then send the designer on (`../uixmap/references/parts.md`). An icon goes in the sprite. Never leave a private copy in a page.
- `project-rule`: follow `project-rules.md`. No reason or no source means no rule.
- `status`: change `boards.json`.
- A need of a screen that has no gap yet: `../uixmap/references/backend.md`, section 3.

Compare `decisions.json` with RULES. A rule with a mark `x` (core, safety, WCAG) that has no decision goes back to the designer. Then record them with `rules.py decide --board <board> --from <FOLDER>/decisions.json`. One wrong entry stops the whole file and nothing is written. Exit code 3 means a safety rule was skipped: put the rule back, or tell the user and follow the exceptions section of `project-rules.md`.

## 6. Build and check

1. `build.py build --board <board>`
2. `check.py --board <board>`
3. `baseboards.py` with `check --board <board>`: open items of the cover file, starters that were not redesigned, missing accessibility. B01, B10, B16 (the full text), B17 and B18 (the parts) are warnings on a draft and errors once the board is `proposed`.
4. Tokens, rules and backend. Then save the exit codes of the six gates. Write the real codes, and leave out what you did not run:

```
tokens.py verify
rules.py check
backend.py collect
backend.py check --board <board>
gates.py scripts --board <board> --set build=0 --set check=0 --set baseboards=0 --set tokens=0 --set rules=0 --set backend=0
```

Fix every error in the source. Never edit a file in `dist/` or `_engine/`. A failed check is never hidden and never called a pass.

## 7. Review

**The owner never gets a board that nobody looked at.** After the last build: `pictures.py take --board <board>`. It saves the pictures and the self-check in `<design>/reviews/<board stem>/seen/` (section 2 of `gates.md`). Open a few, lay them beside the reference project (`../uixmap/references/reference.md`), and correct each no before any reviewer.

Ask the limit again (step 4). Then send `uixmap:uixmap-reviewer` with `BOARD`, `FOLDER`, `DIST` (the built file), `RULES` (the same file as for the designer, and `decisions.json`), `OPPORTUNITIES` (the map and the designer's answers, or none), `SOURCE` (the same as for the designer), `GATES` (`../uixmap/references/gates.md`, and a file with the output of step 6) and `SEEN` (the folder `seen` and the `<id>` of this build, or none). If abofles is installed, its UI and QA reviewers may work beside it.

**The look is judged apart.** Send `uixmap:uixmap-style-reviewer` beside it, with `BOARD`, `SEEN`, `STYLE` (`look/look.json` and the pictures of the chosen direction), `FAMILY` (the newest pictures of the design system and components boards), `REFERENCE` (the picture of the same kind in `${CLAUDE_PLUGIN_ROOT}/reference/pictures/`), `LOOK` (`../uixmap/references/look.md`), `SIGNS` (the output of `look.py signs`), `NOTES` (what the owner said before about how things look: `rules.py note list`) and, from the second round, `LAST` (its findings of the round before). Its `<by>` is `uixmap-style-reviewer`. **When `look.py art` lists an idea** and the board shows the product, send `uixmap:uixmap-art-reviewer` beside it: `BOARD`, `SEEN`, `ART` (a file with that output), `STYLE`, `ENTRY` (`../uixmap/references/art.md`), `MOTION` (the `component.css` of the parts that move), `NOTES` and `LAST`. `[entry]` in a finding means: correct `look/art.json` first. A fault in a shared part goes to the stylist, not to this board. **So are the words:** send `uixmap:uixmap-language-reviewer`, with `BOARD`, `LANGS`, `VOICE`, `TEXTS`, `SHOWN` (the output of `texts.py csv --boards <board>`), `SEEN` and `NOTES`. Tell the user its `UNSURE`.

Save each reply unchanged, then ask for the result. `<by>` is the name of the reviewer, `uixmap-reviewer` for ours. `<hash>` is `build:` from `gates.py collect --board <board>`, taken before you send the reviewer (`gates.md`, section 4). A reply that is not saved goes back to its reviewer: never repair it yourself.

```
gates.py review save --board <board> --by <by> --build <hash> --from <file>
gates.py collect --board <board>
gates.py check --board <board>
```

`check` exits 0 only when the board passes. `incomplete` means that something was not run on this build. A missing helper is written as not checked. It fails nothing and passes nothing.

`VERDICT: fail` goes back to step 4 with the findings of all reviewers together. `gates.py rounds --board <board>` says after each round whether to go on: the owner chose how many rounds they pay for (`E5`). At `show` stop, tell them in plain words what is still open, and ask whether to leave it or go on (`gates.md`, section 3). A fault that could come back on other boards is a rule to propose, not only a correction.

## 8. Show and stop

1. Only when the check of step 7 exits 0: set the board to `proposed` in `boards.json`, repeat step 6 with its exit codes, and ask for the result again. If it does not pass now, set it back to `wip` and fix it first.
2. Tell the user, in short lines: the path of the board, what it holds, new project rules with their exact words, exceptions, gaps of the backend, what you proposed that they did not ask for, how many matched rules are still `undecided` (`coverage` in `rules.py spec --board <board>`), and every line `not checked` of the result.
3. Follow `../uixmap/references/share.md`: ask in this message whether to put the change on the project's one private page, or update it when their boards open in Claude.
4. `owner.py show --ids <board>` pins what they are about to approve, with the new rules of the board. Show that list. Any plain yes covers it: ask for no name and no set sentence. **Stop.**

After their message:

- **It is a yes, in any wording:** `build.py approve --shown`. It saves the board and its new rules together and sets the status in `boards.json` too. Build again, tell the user in one line what was approved and when, and tell them if it notes a base board that is not approved yet.
- **It is not clear:** run the same command as a plain command of its own. The user is asked in a window. "Continue" and "do not ask me" approve nothing.
- **It is about UIX-Map itself** (its bar, its questions, its own pages), not about their design: `rules.py note add --about uixmap --words "<exact words>"`, and tell them the number it gives. It makes no project rule.
- **It has notes:** save the exact words with `rules.py note add`, then follow the user note section of `project-rules.md`. A note that is right and holds in more places becomes a project rule. **One note is enough:** before you change anything, find every part and every board with the same fault, correct them together, and tell the user which ones. Then go back to step 4.

## Changing an approved board

A change sends it back to review, and every approved board that needs it. Say which ones before you change it: `build.py status` shows them after the build.

## No agents on this surface

Build the board by the same rules, put it on the project's one private page (an artifact) and never on a page of its own, and say what was skipped: separate reading, review, script checks. The understanding still comes first and the user still approves it.
