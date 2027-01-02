# The parts that this product needs

A page board is good the first time only when its parts exist already: agreed, drawn in every state, and one family. So the parts are counted before anything is drawn. `parts.json` in the design folder is that list. It is made after the understanding is approved, shown to the owner with the board tree, and kept true until the end.

## Who writes it

`uixmap-analyst` with `MODE: parts`, for all interfaces together, after the backend stage. It reads each understanding file, its profile and the gaps of the backend. Then run `baseboards.py parts`: it checks the file and prints the numbers.

## How it is found

Go screen by screen and task by task. Do not start from a list of components: the lists know what products have, not what this one needs. For each screen write down everything that a person sees or presses:

1. **To read:** the row, the card, the figure, the badge, the picture, the chart, the empty place between them.
2. **To act:** each button, menu, choice, filter, field and its message, upload, search.
3. **To move:** header, menu, tabs, steps, back, paging.
4. **When it is not normal:** first day, loading, empty, no result, error, no permission, no connection, partly done, very many, closed for now.
5. **To answer:** confirm, toast, inline error, warning before a loss, progress of long work, undo.
6. **What only this product has.** A part that no list has a name for is the most valuable line of the file.

Then put the same thing on two screens into one part.

## Where a part comes from

`data/library.json` of the plugin holds the names of all components of the library, which is in the plugin and can be seen on [uixmap.com](https://uixmap.com). `library.py list` prints them; `--group <id>` and `--find <word>` narrow it, in English or Arabic.

| `from` | When | Also |
|---|---|---|
| `library` | The library has it, also when it must change a lot | `library`: its id |
| `project` | The front end of the project has it already | `why`: which file |
| `new` | Nobody has it | `why`: what the library lacks, in one sentence |

The library shows how a part can work. It is never the look of this product: `look.md`.

## The file

```json
{"v": 1, "parts": [
 {"id": "order-row", "group": "Lists", "from": "library", "library": "list-orders", "why": "",
  "screens": ["admin/orders"], "states": ["default", "hover", "focus", "late", "locked"]},
 {"id": "split-bill", "group": "Money", "from": "new", "why": "The library divides a sum by people, not by what each one took.",
  "screens": ["app/pay"], "states": ["default", "empty", "error", "done"]}]}
```

- `id` is the name of the component in `components/`. Another name goes in `component`.
- `screens` holds `<interface>/<screen id>` of the profiles. Every screen has at least one part.
- `states` are those that this part really has here, with the words of the product.

## What the owner sees

At stop 2, in short lines: how many parts there are, how many in each group, how many start from the library, how many are new, and **each new one with its reason**. Ask what is missing. An answer goes into the file.

## Parts first, then pages

1. The components board draws **every** part of the list, in every variant and every state. It is a board of kind `system`, so the engine draws each component from its `meta.json` and none can be forgotten. It has one filter for each part.
2. `baseboards.py check` reports B17 when a part of the list is not on it. The board cannot be proposed then.
3. **A page that needs a new part stops for it.** The designer sends a REQUEST `component`. You add the part to `parts.json`, `uixmap-stylist` draws it into the family, the components board is built and looked at, and only then the page uses it. B18 stops a page that uses a part which the components board does not show.
4. A note of the owner about one part holds for all parts of its kind. Before you answer, look which others have the same fault, correct them together, and say which ones.
