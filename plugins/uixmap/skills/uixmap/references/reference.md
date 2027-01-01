# The reference project

One invented hospital, built only with this plugin and looked at board by board. It shows how each kind of board must come out. Use it as the measure of quality, never as a source: the product, its look, its words and its layout are made for that hospital, and copying them into another project is a fault.

## The pictures

They are in `${CLAUDE_PLUGIN_ROOT}/reference/pictures/`. Open only the one or two of the kind you work on.

| File | What it shows |
|---|---|
| `index.webp` | The index: the map, the filters and every board with its state |
| `understanding.webp` | What was understood: each fact at one side, where it comes from at the other |
| `choices.webp` | What the owner decided, and when |
| `logo.webp` | The logo first, its explanation below |
| `design-system.webp` | Colours, type, spacing and the other foundations |
| `components.webp` | Every shared part with its states and what it promises |
| `texts.webp` | Every text with its code, in every language |
| `flows.webp` | The journeys by the names of the work |
| `backend.webp` | What serves each part, and what is missing |
| `page-head.webp` | The top of a page board: what it is for, its state, its numbers |
| `page-list.webp` | A working list with a side panel, on a laptop |
| `page-cards-dark.webp` | The same page as cards, in the dark |
| `page-phone.webp` | All the devices beside each other |
| `page-steps.webp` | A form in steps, with its checks |
| `page-table.webp` | A heavy table with groups, sums and picked rows, in English |
| `page-wall.webp` | A screen on a wall, read from far |
| `explanation.webp` | The full explanation under a board, one section open |
| `settings.webp` | The settings panel over a board |
| `menu.webp` | The menu of the boards |
| `large-view.webp` | One device in the large view, with its own zoom and the same choices above it |

## Compare before you show

After the last build, when you look at the board (section 2 of `gates.md`), open the picture of the same kind beside your own pictures and answer each line with yes or no:

1. The same shared parts stand in the same places: the header, the page head with its figures, the filters, the devices, the explanation.
2. Both sides of the page are used, and nothing is cut, covered or crooked.
3. The explanation has the same weight: each point says what, why, its limits, and where to see it.
4. The data looks real and is as rich: long names, big numbers, many rows, each in its own set.
5. Every state is a full page with words of its own, not a grey box.
6. The board speaks the language of the owner everywhere, also in the names of parts and states.

A no is a fault of your board: correct it before the owner sees it. A difference that comes from the product itself, such as another kind of page, is no fault. When a shared part looks different, do not patch the board: run `build.py build --all` first, because the engine copy may be old.

## The source

`${CLAUDE_PLUGIN_ROOT}/reference/rivercare/design/` is the whole source, without the engine copy and the built pages. Open a file there when a form is not clear from `page-source.md`, `board-source.md` or `full-text.md`: one file, for its form.

| You need | Open |
|---|---|
| A full explanation | `boards/staff/10-emergency/text.en.md` |
| A page with roles, views and states | `pages/staff/emergency/` |
| A form in steps | `pages/staff/order/` |
| A component with its promises | `components/facts/` |
| What the server gives and what is missing | `backend/` |

Never write in that folder, and never build it in place. To look at the finished boards, copy it to a temporary folder, then run `scaffold.py engine` and `build.py build --all` there.
