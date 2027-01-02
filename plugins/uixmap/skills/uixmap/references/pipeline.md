# Pipeline

The ten stages in detail: who works, what is saved, where you stop. Read this on the first run and when you resume.

`<design>` is the project's design folder. Short command names are explained in the main skill.

## The idea

Read the product, understand it, let the owner confirm the understanding, ask only what is still open, then design. Each stage leaves a file. So work can stop at any time and go on in another session.

One project can have several interfaces, for example a customer app and an admin panel. Each one has its own understanding, its own answers and its own rules. Only the index, the logo and the design system are shared.

## Stage 1. Reading

- **Who:** one map reader, then several readers in parallel, then one coverage agent.
- **Steps:** `reading.md`.
- **Stop 0:** the map reader is one agent. Say that you start it. When its plan is back, tell the user how many readers will work, on which parts, and that reading costs tokens. In the same message ask where the boards should open, Chrome on this computer or one private page in Claude, and save it (`share.md`). Wait for the user's go.
- **Saved:** `understanding/reading/`: `map.md`, one report per reader, `coverage.md`, `snapshot.json`.
- **You do not read the project's code.** You read the reports.

## Stage 2. Understanding

- **Who:** `uixmap-analyst`, once for each interface.
- **Steps:** `understanding.md`.
- **Saved:** `interfaces.json`, `understanding/<interface>.md` in the user's language, `understanding/<interface>.profile.json`.
- **Show it on the index.** `build.py build` works from the first day and needs no approval for the index: it holds one page for each understanding, one for the choices and one for the rules. `build.py open`.
- **Stop 1:** the user reads the page and says yes, in any wording, to the list of `owner.py show`. `build.py approve --shown` saves it. Without it no board of that interface can be built.

## Stage 3. Questions

- **Who:** you and the user. The analyst writes the proposals, and the stylist one first draft (`look.md`, "The first draft").
- **Steps:** `questions.md`, then `config.md`.
- **Saved:** `understanding/questions.json`, `dist/questions.html`, the pasted text, the parsed answers, `board.config.json`.
- **Wait** for the paste. The paste answers questions. It approves nothing.

## Stage 4. Backend and opportunities

- **Who:** a reader for what is still unread in the API, and `uixmap-backend`. Its mode `map` runs when `project.query` is `dynamicwhere` or `contract`, or when the backend is C#.
- **Steps:** `backend.md` and `dynamicwhere.md`.
- **Order:** the opportunity map first, then the same agent with `MODE: link`, then the script:

```
backend.py compile
backend.py check
```

- **Result:** for each element on each screen: which endpoint and field serves it, or what is missing. And the opportunity map: every feature of the query package, useful or not, where and why.
- **Saved:** `backend/`.
- **No API code but an openapi file:** agents read the file in full and link it to the screens. **Nothing at all:** design from the understanding and mark every link to the backend as a proposal. The script then writes a contract of the proposed endpoints.
- **Then the parts.** The analyst with `MODE: parts` writes `parts.json`: everything that the screens need, what the library has and what is new. Steps: `parts.md`. Check it with `baseboards.py parts`.
- No stop. The results are shown at stop 2.

## Stage 5. Summary

- **Who:** you. The user decides.
- **Steps:** `tree.md`.
- **Show, in this order:** the settings in a few lines, interfaces and roles, screens with one line each, the board tree with what needs what, **boards the user did not think of** with the reason for each, the opportunity map, gaps in the backend, **the parts** in numbers with each new one and its reason, the work and its cost.
- Build the tree from the screens and tasks of this product. Do not force list and form boards on a product that has no records.
- **Base boards of an interface:** index, logo, design system, header, menu, messages and states, components. The logo board is built even when a logo exists: it explains the logo as it is, shows it in every place the product needs it, and says for each place: ready, needs a version, or does not fit.
- **Saved:** `boards.json`.
- **Stop 2:** the user accepts or changes the tree.

## Stage 6. Rules

- **Who:** `rules.py` selects. Here you look at the whole interface. The rules of one board are decided by its designer (`project-rules.md`, section 2).
- **Steps:** `project-rules.md`.
- `rules.py match --interface <id>` gives the rules whose tags fit. A match is only a hint. Do not read them all now, there can be hundreds: read `conflicts` and `ask`. The reason of each rule is read board by board, by the designer.
- Then look for what the library does not have. Go through the understanding file, screen by screen: which facts here need a rule of their own?
- **Stop 3:** show what is in conflict, what waits for a fact, and the first project rules. How much you show follows the answer `project.rules_review`. The conflicts are always shown.
- **Saved:** `rules/`.

## Stage 7. Base boards

- **Who:** `uixmap-stylist` for the design system, header, menu, messages and components, `uixmap-designer` for the logo and the rest. One board at a time, in the order of `needs`.
- **Steps:** skill `uixmap-board`.
- **The voice card comes before the first texts:** `uixmap-writer` with `MODE: card`, from the answers `L1` to `L5`: `texts.md`, section 4.
- **The look comes first.** After the logo board and before the design system, `uixmap-stylist` draws at least three directions on one real screen, and the user chooses: `look.md`. A design system without a chosen look only looks correct.
- **Stop after each board.** Later boards inherit from these, so a mistake here is copied everywhere.
- **Saved:** `look/`, `tokens/`, `components/`, `templates/`, `shell/`, `boards/shared/`, `dist/`.
- The numbers chosen here (sizes, spaces, times, scale of type) fit this product and its devices. Each has a written reason. From then on every board uses them as tokens.
- **Notes about colours.** `scaffold.py init` and `tokens.py derive` print them. A note is not an error. Settle each one on board 02:

| Note | What to do |
|---|---|
| The warning fill is only 1.9:1 against the page | Normal: a yellow that still looks like a warning is light. Never let the fill alone carry the message. Give it an icon and text, and a border with `border.main`. For words use `status.warning.text` on `status.warning.bg`. Do not darken it until it is brown |
| The button keeps the brand colour, with an edge | A light brand colour stays on the button with a dark label, and `action.edge` draws its shape. Board 02 shows this and the darker button side by side: ask the user once. For the darker one run `tokens.py derive --brand "#rrggbb" --force --button deep` |
| The button uses another step of the brand colour | The brand colour cannot carry a label here, or it disappears on a dark page. Show the user both colours and say why. The exact colour stays for the logo and for large areas |
| Two colours look alike | Never tell them apart by colour alone |
| There is no stress data for a language | Write `data/fixtures/stress.<lang>.json` with the same sets |

## Stage 8. Page boards

- **Who:** several designers in parallel, one board each.
- **Steps:** skill `uixmap-board`. Example size of a batch: 3 to 5 boards.
- Each designer writes only in its own board and page folder. You merge the requests for shared files.
- **Stop after each batch.** Show the boards with their new project rules.
- Create and update are one board when the form is the same. Split them when fields, roles or steps differ, or when the user asks.

## Stage 9. Checks and reviewers

- **Who:** `check.py`, the self-check inside each board, `uixmap-reviewer` for the content, `uixmap-style-reviewer` for the pictures of `pictures.py` (rounds: `gates.md`), `uixmap-language-reviewer` for the words, `uixmap-art-reviewer` for the ideas of a look that has some (`art.md`), and helpers if present.
- **Steps:** `gates.md`.
- **Pass** means no error from `check.py` and no open critical or high finding.
- **Stops when something fails.** Show what failed. Never call a skipped check a pass: write "not checked" and the reason.

## Stage 10. Delivery

- **Steps:** `backend.md`.
- Token files for developers are in `dist/tokens/` after every build.
- Bring the matrix up to date, then look at every board once more:

```
backend.py collect
backend.py check
gates.py status
gates.py cost report
```

- What is missing in the backend goes where the answer `project.ideal` says: removed from the design, written in a gaps file, or prepared as issues.
- **Stop before any issue.** Show the full list with its number, confirm the repository, search for similar issues, and wait for a clear yes that holds this number. A yes for one list is not a yes for the next. An answer on the questions board is not this yes.
- Putting boards on a private page needs one clear yes in chat, and then the same page is kept up to date: `share.md`. Propose it at the first board, not here at the end. Never share a page with others yourself.

## All stops

| Stop | After | What opens it |
|---|---|---|
| 0 | The map | The user says go |
| 1 | The understanding file | A plain yes to the list of `owner.py show`, saved with `build.py approve --shown` |
| Paste | The questions board | The pasted text |
| 2 | The summary | The user accepts or changes the tree |
| 3 | Matched rules | The user settles the conflicts |
| Sketch | The reading of a drawing, then the two drawings | A plain yes, then the drawing they take |
| Move | The list of what a finished design holds, then one trial board beside its original | A plain yes to each |
| Look | The drawn directions | A reply that names a direction, saved with `look.py choose` |
| Board | Each base board, each batch of pages | The same, for the boards and new rules on the list |
| Issues | The list of gaps | A plain yes to this list, asked alone |

If the user said "do not ask me", choose the proposed option at stops 0, 2 and 3, write the choice down and go on. At the look, go on with the strongest direction and say why, without `look.py choose`. Stop 1, the board approvals and the issues still wait for the user's own words. If work must go on while an approval is open, do other work that does not need it: read another interface, prepare its questions, or check finished boards.

## User notes, at any time

A correction, a taste, a fact about the business: save the exact words with `rules.py note add` before you judge them. A note about UIX-Map itself goes to `rules.py note add --about uixmap`. If the note is right, fits this product and holds in more than one place, it becomes a project rule and the user sees its wording. The steps are in `project-rules.md`.

## A sketch of the owner, at any time

A photo of a drawing on paper, or any rough picture of a screen, is an idea to improve: read it, let the owner confirm the reading, draw it twice, let them choose. The steps are in `sketches.md`. A picture of a finished design is not a sketch.

## A finished design comes in

Boards made elsewhere, a product that runs, its code alone, a Figma file or pictures: `migration.md`. The stages stay, and three things change. The list of what was found is shown with the understanding, the look is kept in place of three new ones, and each board is compared with its original before the owner sees it.

## Only trying it out

If the user wants to see the plugin work before any reading or approval, use a demo in an empty folder. Never do it in a real project: `"demo": true` in `board.config.json`, or `scaffold.py init --project . --demo`, which also adds sample boards.

What it means:

- `build.py` builds with no approved understanding file. Every check still runs.
- Nothing can be approved: `build.py approve` refuses, and no board can get the status `approved`. The bar says "Demo".
- Nobody confirmed the understanding, so the boards show how the plugin works, not a design for this product. Say this to the user.
- For real work start a new project. If the demo has work worth keeping, set `demo` to false. The build then refuses each interface until the user approved its understanding file.

## When something is missing

| Missing | What happens |
|---|---|
| Python | Stop. Say that Python 3.9 or newer is needed, from python.org or their system. There is no other way in this version |
| abofles | The plugin's twelve agents do all the work. Lost: choosing a model for each task, special reviewers, a cost receipt. The result file is the same |
| Better Design | The plugin's own method and checks are enough. Lost: outside design system examples and outside checks. The result file is the same, with the line "not checked" |
| Browser tool | The reviewer reads the board's code and does not see it drawn. The board says "nobody has recorded a check yet" until a person looks at this build and the check is saved |
| Agents | One board at a time, on the one private page of the project, and a list of what was skipped |

Advise each helper once. Do not repeat it.

## When something changes later

| Change | What to do |
|---|---|
| The project's code | `understanding.py changed`, read only those files, update the understanding if a fact changed, and get a new approval for it |
| An answer | Skill `uixmap-settings` |
| An approved base board | The boards that need it go to review. Show them again |
| The plugin's engine | `upgrade.md`: three steps in one work. `upgrade.py run` is only the first; the content and the look at every page come after it |
