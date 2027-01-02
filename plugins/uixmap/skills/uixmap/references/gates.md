# Gates

What must be true before a board is shown, and before it is approved. Used in stage 9 and in step 6 to 8 of the board skill.

## 1. Gates a script decides

Run them from the project folder, in this order. The last column is the name for `gates.py scripts` (section 4).

| Gate | Command | Pass | Name |
|---|---|---|---|
| Build | `build.py build --board <board>` | exit 0 | `build` |
| Sources | `check.py --board <board>` | 0 errors | `check` |
| Base boards and components | `baseboards.py check --board <board>` | 0 errors | `baseboards` |
| Token files | `tokens.py verify` | no `FAILED` line | `tokens` |
| Rules | `rules.py check` | no error | `rules` |
| Backend | `backend.py check --board <board>` | 0 errors | `backend` |

A warning is not a failure, but each one is read. Either fix it or tell the user why it stays. `--strict` counts warnings as errors.

### The findings of baseboards.py

| Code | What it means | What to do |
|---|---|---|
| B01 | An item of the cover file is open | Draw it, or say why it does not apply |
| B02 | `covered`, but the place does not exist | Correct `where`, or draw it |
| B03 | Does not apply, with no reason | Write the reason for this product |
| B04 | A base board that every interface has is not in the tree | Add it, or tell the user why not |
| B05 | A part that people use has no role, name, keys or focus | Complete `a11y` in `meta.json` |
| B06 | No `:focus-visible` rule | Design the focus |
| B07 | A state is declared but nothing draws it | Draw it, or remove it from the list |
| B08 | A part must turn around in right-to-left text and does not | Add the `[dir="rtl"]` rule |
| B09 | No native name for the tech of the interface | Look it up in the official pages |
| B10 | Still the shipped starter | Redesign it for this product. The check proves a change, not a good redesign |
| B11 | A screen in no journey, or a step that leads nowhere | Add it to a journey, or to `outside` with a reason |
| B12 | The variables of a text differ between languages | Correct the text |
| B13 | A place of the logo is not ready and has no reason or fix, or the story has no basis | Write it |
| B14 | An icon is not in the sprite, or a font has no licence | Add the icon, or read the licence at its source |
| B15 | The design system has no look that the owner chose, or it changed after the choice | `look.md` |
| B16 | The full text is missing, or a screen, a part or a reason is missing in it | `full-text.md` |
| B17 | The list of the parts that this product needs is missing or wrong, or a part of it is not on the components board | `parts.md` |
| B18 | A page uses a part that the components board does not show | Draw it on the components board with every state, then use it |
| B19 | A component has no name for a person, only its id | `titles` in its `meta.json`, in each language |
| B20 | A board says that it shows nothing, so no rule was weighed for it | Name its parts in `profile` ("icon" for a logo), then decide the rules |

The findings K01 to K09 of `backend.py` are explained in `backend.md`. B01 and B10 are warnings while the board is `todo` or `wip`. They are errors as soon as it is `proposed` or `approved`. A green check on a draft is therefore not enough: read these warnings before you change the status.

The same holds for a matched rule with `x` and no decision (`W_UNDECIDED`, then `E_UNDECIDED`). `gates.py check` and `gates.py status` show the number as `undecided rules`. Tell it to the user. A board of the kind `index` is exempt: the engine makes it from the other boards.

## 2. The self-check inside the board

Each frame measures itself in a browser: touch size, cut text, contrast, sideways scroll, stretched pictures, controls with no name, parts that stand under the bars of a phone, a field that the open keyboard hides, a shadow that ends at a line (`shadow`, SP5), an area that scrolls inside a page that scrolls (`nest`, LY36), and a chosen thing that is a solid fill in one row and a light tint in another (`chosen`, LK8). "Check all" also names two states of one screen that look the same. The page around the frames, the map and the boards that the engine draws are measured too, also for small text, order of headings, text over other text an empty side, the lines of the header (`bar`) and the side a panel opens from (`side`).

The badge, the text size, the views for colour blindness and the buttons "Copy result", "Check all" and "Print" are there only when the address ends with **`?review=1`**. The owner never sees them, so never send the owner this address. The badge counts measures. It is not a review, and "0 issues" never means that a person looked.

Reviewers have no browser. A script takes the pictures, as the owner will meet the board, and the reviewers open them. No picture means not seen.

`pictures.py take --board <board>`: after the last build, and before you send a reviewer. It opens the built file in an installed Chrome, Chromium or Edge that nobody sees, and takes: the top, the middle of the longest sections, the menu and the settings open, everything folded, a width between the usual ones, a small laptop, a phone, both languages and themes, and every state of every screen of the product. Then it walks the widths, the page and each screen of the product: it measures each width, prints `at <a> to <b> px: <fault>`, and draws the page before and after each change of its layout (`<id>.widths.png`). A fault with its widths is a finding: correct it before you send a reviewer. It presses "Check all" and saves the report too. It may take a few minutes: run it in the background. `--page index.html` does the same for the index or a start page, which have no board.

**One folder for each board:** `<design>/reviews/<board stem>/seen/`. Each name begins with `<id>`, the first 12 characters of `build:` from `gates.py collect --board <board>`.

| File | What it is |
|---|---|
| `<id>.json` | What each picture shows, what could not be taken, and under `widths` each fault with the widths where it is there |
| `<id>.txt` | The text of the button "Copy result", unchanged |
| `<id>.<name>.png` | One picture. `states-..` holds states of the product beside each other. `jpg` and `webp` work too |

1. Open three or four of the pictures yourself: what you would not show goes back at once, before it costs a reviewer. Lay them beside the picture of the same kind of board in the reference project, and answer the six lines of [reference.md](reference.md).
2. A picture is missing that this board needs, such as a window that opens after a press: take it with the browser tool of this session, and save it in the folder under its `<id>`.
3. **No browser was found** (exit code 2): `--browser <file>`, or the browser tool of this session. Open `<design>/dist/<board stem>.html?review=1`, press "Check all", then "Copy result", and save the text as `<id>.txt`. Take the same places by hand, and each state once: `<board stem>.html#s=<screen>&st=<state>` opens one. If the tool refuses a `file:` address, run `python3 -m http.server 8765 --bind 127.0.0.1 --directory "<design>/dist"` while you need it.

The line `browser:` of `gates.py collect` says how many pictures count, or what is missing. The reviewer gets the folder and `<id>`. It reads `<id>.txt` and opens the pictures of this `<id>` only. It writes `SEEN IN BROWSER: yes` only when it opened them, and it names the file of the picture in a finding about how something looks. A state with no picture is not seen: it says which.

`gates.py` counts `SEEN IN BROWSER: yes`, from any reviewer, only when all of this is true. If not, the result says `not seen in a browser`:

- `<id>.txt` is a copied self-check of this board and of the full hash of this build, and every frame answered.
- There is at least one picture of this build, and each one is a real picture and not a link.

A new build with another hash makes the old files count for nothing. Take new ones. The script cannot know what a picture shows, so never save one that you did not take from this build.

- `owner.py show` refuses a board whose pictures nobody looked at, unless you say why with `--unseen "<why>"` and tell the owner. Issues in the report are findings: fix them or say why they stay.
- After the look, write it to `seen` in `board.json` too: `{"tool":"<browser>","date":"<YYYY-MM-DD>","build":"<full hash>","issues":<n>}`. Then build once more: the hash stays the same, and the board no longer says that nobody checked it.
- `not measured` in the report is a number to say aloud. It is not a pass.

## 3. Gates a reviewer decides

`uixmap:uixmap-reviewer` reads the board. `uixmap:uixmap-style-reviewer` looks at the pictures first and with no rules in mind, as the owner will, both at the board and at the design inside the devices, and answers the gate Look. `uixmap:uixmap-language-reviewer` reads its texts and answers the gate Words ([texts.md](texts.md)). When `look.py art` lists an idea, `uixmap:uixmap-art-reviewer` follows it through the same pictures and answers the gate Art ([art.md](art.md)). A gate passes only when its line is true.

| Gate | Pass when |
|---|---|
| This product | The board would be wrong for another product. Its choices follow from the understanding file |
| Cover | Each item marked `covered` is really answered at the place it names. Each reason in `not-applicable` is true |
| Rules | Every applied rule can be seen. Every rule left out has a true reason |
| States | Loading, empty, error, no permission, long text, one and very many are drawn, or a reason is written |
| People | Every role, language, theme and device is drawn |
| Words | Real words in every language, all in the dialect of the voice card. Each error says what happened and what to do |
| Safety | Contrast, touch size, focus, keyboard, reduced motion, no meaning by colour alone |
| Not the default | Scroll bar, cursor, selection, focus, menus, fields and toasts are designed. No starter is left as it came |
| Layout | BD37 to BD61 and NV36 hold on this board, seen one by one. The self-check names no `bar`, `side`, `column`, `uneven`, `empty`, `cut`, `scroll`, `number`, `stuck`, `wall`, `seam`, `gap`, `seat`, `choice` or `head`. If it does, correct it and build again before the owner sees the board |
| Small parts | Toasts leave by themselves (ST10, ST49), what clears turns red (CL10), a status has one mark everywhere (CL27), a chosen filter keeps the colour of its status, both sides of a card are used (LK13), a bar of progress fills from the start with no holes (DT60), a count of nothing is a dash (DT61), every column has the side that fits what it holds and its title stands the same (DT63), a head that opens is one surface with even room (LY47), tables of groups share their columns (DT62), a drawing is made again for each size and never squeezed or broken (LY48), lists side by side keep their own spaces (LY49), a fact has one place on all cards of a kind (LY50), what opens from the header stays with it (NV36) |
| Backend | Every element is served, or listed as a gap. Read `backend/matrix.json` and `backend/gaps.json` |
| Explanation | An owner understands it without help. A developer can build from it |
| Agreement | Nothing clashes with an approved board or a project rule |
| Look | In the pictures: the laws of the chosen style hold, all parts are one family, edges line up, no two states look alike |
| Art | Only for a look with ideas: each one is whole and the same at every part, size, theme, direction and state, never over a word, and no more of it than its `limit` |

`VERDICT: fail` when a critical or high finding is open. **Every finding is corrected, not only the heavy ones**: what stays open is told to the owner.

**Rounds.** A round is one look with its corrections. The owner answered how many they want (`E5`, `project.review_rounds`: 1, 2, 3, or `clean`, alone until nothing is wrong, five at most; two without an answer). After you saved the replies, ask `gates.py rounds --board <board>`: `correct` goes on, `look` needs new pictures and a new look, `show` (exit code 3) ends it: nothing is open, the last round is used, or the last one made nothing better. It lists what is left. Tell the owner in plain words and ask: leave it, or go on, and for how many rounds: `gates.py rounds --board <board> --more <N> --said "<their words>"`. A fault marked `[shared]` is corrected in the shared part. `[engine]` belongs to UIX-Map: save it with `rules.py note add --about uixmap` and do not spend a round on it.

## 4. One result for each board

Reviewers only read. You save each reply, unchanged, with one command. Never write the file by hand:

`gates.py review save --board <board> --by <by> --build <hash> --from <file with the reply, or - for the input>`

- `--build` is required. `<hash>` is `build:` from `gates.py collect --board <board>`. Its exit code is 1 until the board passes. Take it before you send the reviewer. If the board was built again since then, the reply is refused: send the new build to the reviewer.
- The command checks the form, writes the first line itself (`# uixmap-review v1 by=<by> build=<board hash> date=<YYYY-MM-DD>`) and saves the reply as `<design>/reviews/<board stem>/<by>.md`. The stem of `merchant/20-orders` is `merchant--20-orders`. It fills in nothing else.
- `Not saved:` and exit code 2: a line is missing, double or wrong. Ask the reviewer for the whole reply again. Never add a verdict or change a finding yourself.
- A review of an older build is `outdated` and does not count.
- `<by>` is `uixmap-reviewer`, `uixmap-style-reviewer`, `uixmap-art-reviewer`, `uixmap-language-reviewer`, `abofles-uiux`, `abofles-qa` or `better-design`. A helper with another form of answer: write its findings in the lines of `uixmap-reviewer`, with `FINDINGS:` and `VERDICT:`, and keep its own text below a line `--- original ---`.
- Two reviewers with the same finding: both stay.

| Step | Command |
|---|---|
| Save the exit codes of section 1 | `gates.py scripts --board <board> --set build=0 --set check=0 --set baseboards=0 --set tokens=0 --set rules=0 --set backend=0` |
| Save the reply of a reviewer | `gates.py review save --board <board> --by <by> --build <hash> --from <file>` |
| Read the reviews | `gates.py collect --board <board>` |
| Close a finding | `gates.py finding --board <board> --by <by> --n <number> --state fixed --note "<what and where>"` |
| Ask for the result | `gates.py check --board <board>` |
| See all boards | `gates.py status` |

Write the real exit code of each command. A command you did not run is left out. `fail`: a script gate failed, a critical or high finding is open, or a reviewer said fail. `incomplete`: something was not run on this build. `pass`: exit 0.

`--state waived` on a critical or high finding needs `--exception <id>`: the exception with the user's own words, from `rules.py waiver add`.

## 5. With helpers and without

The steps, the file and the result have the same form. Only the names in it differ.

| Gate | With the helper | Without it |
|---|---|---|
| UI and UX | the UI/UX reviewer of abofles, beside `uixmap-style-reviewer` | `uixmap-style-reviewer` |
| Rules | `uixmap-reviewer` | the same |
| Every state | the QA agent of abofles | `uixmap-reviewer` |
| Better Design | you call its review tools on the built board | a line in `not checked` |
| Backend | `backend.py check`, and `uixmap-backend` for the lines | the same |
| Owner | the user's yes | the same |

- A helper is there when this session shows its agent or its connector. If you do not see it, it is not checked. Never guess its name.
- A missing helper fails nothing and passes nothing.
- Better Design is an outside service. Use it only when the answer F1 is `connect`, and send only the board under review.
- Advise each helper once. Never install or connect one.

## 6. Cost and a limit

- `gates.py cost report --board <board>` shows the agent runs, and their tokens when the transcript holds them. Add the receipt of a helper with `gates.py cost add --board <board> --agent <name> --tokens-in <n> --tokens-out <n>`.
- A run counts for a board only when its prompt has the line `BOARD: <id>`.
- The main session is never measured. Money is shown only when the user gave prices. Say both when you report a cost.
- There is no limit until the user sets one: `gates.py budget set --per-board-runs <n> --said "<the user's words>"`. Also `--runs`, `--tokens` and `--price <model>=<in>,<out>`.
- Before each designer or reviewer: `gates.py budget check --board <board>`. Exit code 3: start no agent, tell the user the numbers, and stop. Only the user raises a limit.
- The limit works between runs. One run can go over it.

## 7. Honest words

| Situation | Write |
|---|---|
| A tool or a file was missing | not checked, and why |
| There is no report and picture of this build, or no reviewer looked at them | not seen in a browser |
| The self-check could not measure something | not measured, and how many |
| A native name, a font or an icon licence came from memory | not checked |
| Tokens or money of a run are not known | not measured |
| A PDF was printed | printed. Printing does not check a board |

Never write "passed" for one of these. Never leave them out to make the message shorter.

## 8. Before `proposed`

- [ ] `gates.py check --board <board>` exits 0.
- [ ] Every gate of section 1 passes, with the status already set to `proposed`. Set the status, build, run them again, save the codes and ask for the result again.
- [ ] Every item of the cover file is `covered` or `not-applicable`.
- [ ] No part of this board is still a starter.
- [ ] Both reviewers said `VERDICT: pass`.
- [ ] The boards it needs are approved, or the user was told which ones are not.
- [ ] The summary for the owner says what was not checked.

If a check fails at this point, set the status back to `wip` first. A board with an error is not shown as proposed.

## 9. Before `approved`

- [ ] The board was on the list of `owner.py show`, and the user answered it with a yes in their own words. "Continue" is no yes.
- [ ] It is saved with `build.py approve --shown`, and the user got the receipt.
- [ ] The board did not change after the user saw it.
- [ ] `build.py status` says `approved` after the last build.

No agent, script or helper approves a board.

## 10. A paper for a signature

`export.py pdf --board <board> --out <folder>` prints one board with a browser that is already installed. The page carries the version, the build hash and lines for name, date and signature. A board that is not approved says so on the paper. With no browser the script makes no PDF and prints the way to do it by hand. A signature on paper does not replace the sentence of section 9.
