# The parts of a board

What every board has, in which order, and which file each part comes from. Read it before you brief the designer.

## The page around the design

The page is not part of the design. It has its own colours, the same on every project, so nobody mistakes it for the product. The logo and the name of the project stand on the index. It reads in Arabic or English, light or dark, as the reader chooses, and keeps that choice on every board. From the top:

1. **The top line**, which stays in view: two boxes stand first, at one place and one width on every page, the index and the first pages included (BD45). One says which board this is: back to the map of all boards, the number in the colour of its status, and the name, which opens the menu of all boards. On the index it holds the logo and name of the project. The other opens the board settings, from the side where it stands. After them comes what every board has: device, size, and the language and look of the design. Both lines of choices start at the same edge. The menu puts each part of the project in one box: the number in a circle shows the status, and the filter above names the circles. The language and look of the page itself are in the board settings.
2. **The head:** title, one line, the status in words with its time, the figures of the board, and the board that comes next.
3. **The choices for the design**, all visible, none in a list. Device, size, language and theme are on every board, so they stand in the top line. Below them stands only what changes from board to board: screen, state, role, data, the board's own axes, and the rules that can be shown on the frames. The order is one (BD46): what every board has, what is fixed on this board, the screen or step, then what changes with it. Nothing moves when a choice is pressed (BD47). A group with one choice is hidden. A choice that changes nothing in any state must not be there (AC52): "Check all" reports it. They stay in view while the page scrolls.
4. **The project note:** what follows the brand and what is fixed.
5. **The stage:** live frames at real size, scaled to fit. The model of each device is chosen above it, and one press makes it fill the whole window: zoom, drag, turn, another device, the board before and after, and the points of the text beside it. The choices stay as they were. "Back" or Esc leaves it.
6. **The full text**, from `text.<lang>.md`, with filters for its sections. "See it on the screen" chooses the screen, state, role and data, goes there, and draws a border around exactly that part.
7. **The records:** the parts of the next table.
8. **The foot:** "Powered by UIX-Map" with links to the site and the library. It says which plugin made the board.

The tools of the reviewer are there only with `?review=1` in the address: `gates.md`, section 2. The index has no design and no approval of its own. When the project has rules of its own, the index offers them to the library of UIX-Map: the owner chooses, reads and sends them on GitHub. Never send them for the owner. It shows every board on a map, by its part: start, identity, shared parts, pages.

## The records under the full text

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

An empty part is not drawn: one line at the end names what nobody wrote. It is never filled with general advice.

## The full text

`text.<lang>.md` in the board folder. Its form, how deep it goes and its test: `full-text.md`.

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
