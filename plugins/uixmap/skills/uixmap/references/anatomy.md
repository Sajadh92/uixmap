# The parts of a board

What every board has, in which order, and which file each part comes from. Read it before you brief the designer.

## The review bar

The bar at the top is not part of the design. It stays dark in every theme, so nobody mistakes it for the product. Its rows, in order:

1. The title: step, name, screens, version, approval, last change. Then Language, Theme and Device.
2. Screen, when the board has more than one.
3. State: the states of the chosen screen.
4. Role, data and the board's own axes, from general to special.
5. Rules that can be shown live on the frames.
6. Boards: links to the other boards, the index, and the twin.

A group with one choice is hidden. Index, Logo, Texts and Flows show only the title, Language and Theme, because they are not drawn on devices.

## The body

1. The project note: what follows the brand and what is fixed.
2. The stage: live frames at real size, scaled to fit.
3. The spec, below the stage.
4. The summary for the owner.

## The 14 parts of the spec

| # | Part | Comes from |
|---|---|---|
| 1 | What is on this board | `board.json`: `screens`, `data`, and `boards.json`: `needs` |
| 2 | The owner's rules | `rules/project/` and `rules` in `board.json` |
| 3 | Method rules, applied or left out, with the reason | `rules/lock.json`. The designer writes `decisions.json` in the board folder, and `rules.py decide --from` copies it there |
| 4 | Components and their source | `components` in `board.json`, `meta.json` of each |
| 5 | Sizes of each screen | the tokens and the page sources |
| 6 | Behaviour | `behaviour` in `board.json`: `[{"what":"","does":""}]` |
| 7 | Motion, with the reduced form | `motion` in `board.json` |
| 8 | Accessibility | `access` in `board.json`: `[{"what":"","how":""}]`, and `a11y` of each component |
| 9 | Texts in every language | `data/strings.<lang>.json` |
| 10 | Link to the backend | `elements` in `board.json` |
| 11 | Gaps of the backend | the backend stage. Empty until that stage has run |
| 12 | Decisions of the owner | `approvals.json`. Only real decisions, with their date |
| 13 | Exceptions | `rules/waivers.json` |
| 14 | Change log | `log` in `board.json` |

An empty part says that it is empty. It is never filled with general advice.

## How a rule is written

Five things, in this order:

1. **A name** of 2 to 4 words, so people can talk about it.
2. **An order**: one sentence that says what to do.
3. **A value**, when the rule has one. It was chosen for this product, and the reason is written.
4. **The exception**: when the rule does not hold.
5. **What to try**: which button of the bar, or which press on the frame, shows the rule at work.

A rule that nobody can see or test on the board is not a rule yet.

## cover.json

A base board has a contract: the list of things it must cover. `baseboards.py init --board <board> --base <base>` writes the list to `cover.json` beside `board.json`, with every item `open`. The same command prints the questions of the contract and what a board of this kind must never do.

```json
{"v":1,"base":"header","items":[
 {"id":"header.narrow","status":"covered","where":"main:default","reason":""},
 {"id":"header.tenants","status":"not-applicable","where":"","reason":"One organisation per account."}]}
```

- `covered` needs a `where` that exists. `not-applicable` needs a reason that is true for this product.
- Add your own items with ids that start with `x-`. The contract is a start, not the end.
- A contract never says how something looks. If an item seems to ask for a fixed look, read it again as a question.

| Kind of board | What `where` can name |
|---|---|
| `screens` | `<screen>:<state>` |
| `system` | a section, for example `DS-03` |
| `brand` | a section id of `brand.json`, or one of its blocks: `story`, `files`, `sizes`, `clear`, `wrong`, `ready`, `missing` |
| `texts` | `key:<text key>` |
| `flows` | the id of a journey, or `outside` |
| every kind | `rule:<rule id>`, `file:<path in the design folder>`, or `spec:<part>` with `behaviour`, `access`, `motion`, `elements`, `components` or `summary` |

`spec:<part>` only proves that this part of `board.json` is not empty. The script does not read it, so one unrelated line is enough to pass. Use it for an item that is told in words, not drawn. Whenever the item can be seen, name `<screen>:<state>`. The reviewer reads the part and says if it answers the item.

## Boards with their own data

The files, keys and one example of each kind: `board-source.md`.

- **Logo:** `brand.json` in the board folder and the files in `brand/logo/`. `story.basis` is `file`, `user` or `reading`. With `reading` the board prints that this is our reading of the shape and that it is not confirmed. Never invent a story. Each place in `ready` is `ready`, `needs-version` or `unfit`; the last two need a reason and a fix.
- **Flows:** `flows.json` in the board folder. Each step names a board, a screen and a state. A step outside the product has `"board":null`. Each step has a `next` or `"end":true`. A screen in no journey goes to `outside` with its reason.
- **Texts:** no new file. The board draws the string files. Groups, words that are never translated and limits of length go to `texts` in `board.json`.

## A gallery of parts

The Components board and other boards that show many parts use **one page with several screens**, for example `actions`, `fields`, `messages`, and `data-when="screen:<id>"` on each section. Rows of a gallery look alike in the source. In several pages, check C03 reports them as copies. How a page is written: `page-source.md`.

## The layout table

A component with more than four facts gets a table before anybody draws it: each fact, how often it decides the next action, where it stands, and what happens to it on the narrowest device. The recipe is `detail-placement-method`.

## The summary for the owner

5 to 8 short lines in the owner's language, in `summary` of `board.json`:

- what this board is for
- what is new since the last version
- what was decided, and what still waits for an answer
- what you propose that nobody asked for, and why it helps
- what was not checked

No names of files, tokens or components.
