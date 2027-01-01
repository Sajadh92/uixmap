# Board source

How the source of a board is written when it is not a page: `system`, `brand`, `texts`, `flows`, `backend`. Sections 1, 7 and 8 are for every board. A board of kind `screens` also needs `page-source.md`. All paths are inside `<design>`.

This file and `full-text.md` are enough to write a board. Do not open the engine or the scripts. A fact that is missing here goes in your reply, under NEEDS.

| Kind | You write | The engine draws |
|---|---|---|
| `index` | nothing but `summary` | The map of all boards |
| `system` | the token files, `shell/base.css`, the icons, `board.json` | Every token, pair, icon and component |
| `brand` | `brand.json`, `brand/logo/`, `board.json` | The story, versions, sizes and places |
| `texts` | `texts` in `board.json` | Every text of `data/strings.<lang>.json` |
| `flows` | `flows.json` | The journeys, with links into the boards |
| `backend` | `summary` only | The files that `backend.py` makes |

These boards have `"screens": []`. The engine writes their headings in the language of the review bar, English or Arabic. Your own texts are in the language of the frame.

## 1. board.json, for every kind

| Key | Holds |
|---|---|
| `summary` | A list of short lines for the owner |
| `behaviour` | `[{"what":"","does":""}]`. Also the place for a reason: why this size, why this colour |
| `access` | `[{"what":"","how":""}]` |
| `motion` | `[{"what":"","trigger":"","duration":"{motion.duration.fast}","easing":"{motion.easing.out}","reduced":""}]` |
| `rules` | Own rules of the board: `id` like `P-INV-12`, `name`, `text`, `why`, `source` `{"type":"file, page or user","ref":""}`, `scope`, `try`, `demo` |
| `components` | The names of the components that are drawn here |
| `log` | `[{"version":1,"date":"2026-12-24","text":""}]` |
| `seen` | `null`, or the look in a browser. The main session writes it |

Do not change `v`, `id`, `step` and `profile`. An unknown key is an error, unless it starts with `x-`. These texts are for the reviewer, in one language. What the owner and the developer read under the frames is `text.<lang>.md`: `full-text.md`. In `brand.json`, `flows.json` and `texts`, a value `"@logo.story"` is a text of the string files, so it follows the language.

## 2. The system board

It draws the token files, so most of the work is there. A designer sends each change of a shared file as a REQUEST.

| File | Form of a value |
|---|---|
| `tokens/primitives.json` | `"#rrggbb"` or `"#rrggbbaa"`, small letters. The only file with colours. Each ramp keeps its 11 steps, 50 to 950 |
| `tokens/semantic.json` | A reference `"{color.brand.600}"`, or `{"ref":"{color.fixed.black}","alpha":128}` with alpha 0 to 255. Every theme has the same names |
| `tokens/type.json` | `size` in px, `weight`, `leading` without a unit, `family` as a list of names. Each language has its own `family` and `leading` |
| `tokens/space.json` | `space`, `radius`, `border`, `size`, `breakpoint` in px. `size.touch.min` stays. `shadow`: `x`, `y`, `blur`, `spread`, `color` (a primitive), `alpha` |
| `tokens/motion.json` | `level`: `none`, `light` or `expressive`. `duration` and `stagger` in ms, `distance` in px, `easing` as four numbers |

- **Name.** Each value is `{"$value": ...}`, and may have a `"$why"`. The path is the name of the variable, with `-` for the dot: `bg.raised` is `--bg-raised`, `space.4` is `--space-4`, `type.size.md` is `--type-size-md`. Only small letters, digits and `-`.
- **Pairs.** `pairs` in `semantic.json` says which two colours meet: `min` 4.5 for text, 3 for large text, borders, fills and the focus ring. Only a pair is measured. The check asks for a pair for each `text`, `action`, `link` and status text. For any new surface, such as a hover or a raised one, **you** add a pair for every text, link, border and ring that can stand on it. Nothing reports a forgotten one.
- **Less motion** and text at 200% are made by the build. You write no token for them.
- **Fonts.** `fonts` in `type.json`, one row for each file and weight: `{"family":"Cairo","weight":400,"langs":["ar"],"file":"vendor/fonts/Cairo-Regular.woff2","license":"OFL"}`. `family` also stands in the `family` list of its languages, `weight` is a value of `weight`. An open licence goes inside the boards (`OFL`, `Apache`, `MIT`, `CC0`, `UFL`). Any other word keeps the file out, and the board shows the installed font: `look.md` has the check and the local preview.
- **`sections`** picks the parts of the board, in order. Empty means all, but `DS-10` only when the project has no components board, because the components have their own: `DS-00` the chosen style and its laws (always first), `DS-01` ramps, `DS-02` colours by job, `DS-03` type, `DS-04` space, `DS-05` corners and borders, `DS-06` shadows, `DS-07` motion, `DS-08` base layer, `DS-09` touch size, `DS-10` components, `DS-11` icons.
- **Components** are drawn with each variant and each state of `meta.json`. `sample` in `meta.json` gives the props for this drawing.
- **`shell/base.css`** styles the bare elements, with tokens only. Its own classes start with `b-`. What must be in it: C10 in section 8.

Example: a raised surface with its pairs. Merge it into the file.

`tokens/semantic.json`

```json
{"themes": {"light": {"bg": {"raised": {"$value": "{color.neutral.100}"}}}, "dark": {"bg": {"raised": {"$value": "{color.neutral.800}"}}}},
 "pairs": [{"fg": "text.main", "bg": "bg.raised", "min": 4.5, "use": "text in a sheet"}]}
```

`boards/shared/02-design-system/board.json`

```json
{"sections": ["DS-01", "DS-02", "DS-03", "DS-04", "DS-07", "DS-08", "DS-10"],
 "motion": [{"what": "A sheet arrives", "trigger": "It opens", "duration": "{motion.duration.normal}", "easing": "{motion.easing.out}", "reduced": "It is there at once"}],
 "behaviour": [{"what": "Raised surface", "does": "Only for what lies above the page: a sheet, a menu."}]}
```

## 3. The brand board

`brand.json` in the board folder. A block with nothing in it is not drawn.

| Key | Holds |
|---|---|
| `source` | `existing`, `new` or `wordmark` |
| `story` | `text`, `basis` (`file`, `user` or `reading`), `ref` (the file or the note) |
| `files` | `id`, `file`, `use`, `on` (`light`, `dark` or `brand`: the surface under it), `proposed` |
| `sections` | `id`, `title`, `text`, `shows`: ids of `files`. Your own parts, as many as you need |
| `sizes` | `px`, the height, and `file`, an **id** of `files` |
| `clear` | `unit`, `text` |
| `wrong` | `text`, `shows` (an id of `files`), `how`: `stretch`, `rotate`, `recolour`, `shadow`, `faint`, `crop` or `busy`. The engine makes the mistake |
| `ready` | `place`, `status` (`ready`, `needs-version`, `unfit`), `reason`, `fix`, `file`, a **path** |
| `missing` | `name`, `size`, `why` |

- Files stand in `brand/logo/`: SVG, PNG, JPEG or WebP, up to 512 KB. Here, and only here, a drawing may have its own colours.
- An SVG needs a `viewBox` and is UTF-8 with no DOCTYPE. Scripts, animation, links and outside files are taken out, and so are `width` and `height`: the board sets the size. Text in it uses the fonts of the device, so draw letters as paths.
- `brand` as the surface is the colour `action.bg`.

`brand/logo/mark.svg`

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M4 4h16v7H4zM4 13h7v7H4z" fill="#5b6b7f"/></svg>
```

`boards/shared/01-logo/brand.json`

```json
{"v": 1, "source": "new", "story": {"text": "@logo.story", "basis": "reading", "ref": ""},
 "files": [{"id": "mark", "file": "brand/logo/mark.svg", "use": "@logo.use", "on": "light", "proposed": true}],
 "sections": [{"id": "parts", "title": "@logo.parts", "text": "@logo.story", "shows": ["mark"]}],
 "sizes": [{"px": 48, "file": "mark"}, {"px": 16, "file": "mark"}],
 "clear": {"unit": "@logo.unit", "text": "@logo.clear"},
 "wrong": [{"text": "@logo.wrong", "shows": "mark", "how": "stretch"}],
 "ready": [{"place": "@logo.tab", "status": "needs-version", "reason": "@logo.thin", "fix": "@logo.fix", "file": "brand/logo/mark.svg"}],
 "missing": [{"name": "mark-small.svg", "size": "16 px", "why": "@logo.thin"}]}
```

## 4. The texts board

No new file. `texts` in `board.json` orders the string files. Rules of the voice go in `behaviour`.

- `groups`: a text belongs to the first group whose `prefix` fits. The rest stands under "Other texts".
- `never`: keys that are the same in every language, or plain words.
- `limits`: for a key, or for all keys below it. The board marks a text that is too long. No script fails on it.

`boards/app/07-texts/board.json`

```json
{"texts": {"groups": [{"id": "logo", "title": "@texts.logo", "prefix": "logo."}],
  "never": ["PDF"], "limits": {"logo.tab": {"chars": 18, "why": "@texts.narrow"}}},
 "behaviour": [{"what": "An error", "does": "Say what happened, then what to do."}]}
```

## 5. The flows board

`flows.json`. A step names a `board`, a `screen` and a `state` that exist. A step outside the product has `"board": null`. Each step has a `next` or `"end": true`. `role` is an id of `interfaces.json`. A screen in no journey stands in `outside`.

`boards/app/08-flows/flows.json`

```json
{"v": 1, "flows": [{"id": "find", "title": "@flow.find", "goal": "@flow.goal", "role": "viewer", "steps": [
   {"id": "f1", "board": null, "label": "@flow.asked", "next": [{"to": "f2", "on": "@flow.opens"}]},
   {"id": "f2", "board": "app/10-sample", "screen": "list", "state": "default", "label": "@flow.search", "note": "", "end": true}]}],
 "outside": []}
```

A left out screen: `{"board":"app/10-sample","screen":"list","reason":"@flow.why"}`.

## 6. The backend board

You write only `summary`, `behaviour` and `log`. The rows come from `elements` of the other boards and from the files of `backend.md`. To change a row, change its board or its line there.

`boards/shared/90-backend/board.json`

```json
{"summary": ["What the server gives today, and what it still lacks."]}
```

## 7. Try the examples

They are built and checked by the tests of the plugin. In an empty folder:

```
scaffold.py init --project . --demo --langs en
scaffold.py board --id shared/01-logo --title "Logo" --purpose "The mark in every place" --kind brand --add
scaffold.py board --id app/07-texts --title "Texts" --purpose "Every text of the product" --kind texts --needs shared/02-design-system --add
scaffold.py board --id app/08-flows --title "Journeys" --purpose "The main work, step by step" --kind flows --needs app/10-sample --add
scaffold.py board --id shared/90-backend --title "Backend" --purpose "What serves each part, and what is missing" --kind backend --add
```

Write the files above. Merge into a `board.json`, a token file or a text file that exists. Add to `data/strings.en.json`:

```json
{"logo.story": "Three drawers of one box.", "logo.use": "The mark alone", "logo.parts": "Parts", "logo.unit": "One drawer", "logo.clear": "Leave one drawer free on each side.",
 "logo.wrong": "Do not stretch it.", "logo.tab": "Browser tab", "logo.thin": "The gap closes at 16 px.", "logo.fix": "Draw a version with a wider gap.",
 "texts.logo": "Logo", "texts.narrow": "The tab is narrow.", "flow.find": "Find a thing", "flow.goal": "Know if it is there", "flow.asked": "Somebody asks", "flow.opens": "Opens the list", "flow.search": "Look in the list"}
```

Then `build.py build --all` and `check.py`.

## 8. The check codes of check.py

| Code | It wants | How to satisfy it |
|---|---|---|
| C01 | Real words | No `TODO`, `TBD`, `FIXME`, lorem ipsum, and no empty marker |
| C02 | No colour outside `primitives.json` and `brand/logo/` | `var(--...)`. In an icon: `currentColor` or `none`. Also no colour names, and none in scripts |
| C03 | One copy of each part | Do not style a `c-` class outside its component. Make the same block in two pages a component |
| C04 | Names with a prefix | `p-`, `t-`, `c-`, `b-` and the own name. `is-...` only beside an own class. An own variable starts with `--_` |
| C05 | Every key in every language, no empty text, all six data sets | Add the text or the set. A warning: a key nobody uses, a key that code puts together, a name with no other language |
| C06 | A font file has all letters of its languages | Another font, or `langs` in `type.json` says which languages it serves. Warnings: the file names another licence, or its digits need `lining-nums` too |
| C07 | Same colour names in all themes, and each pair reaches its `min` | Change the reference, not the `min`. Colours that look alike are a warning: add an icon and text |
| C08 | Each screen has states, with `loading`, `empty`, `error` | Draw it, or a reason of 10 letters or more in `notApplicable` |
| C09 | A rule has `why` and `source` | A `type` `file`, `page` or `user`, with its `ref`. A rule on a board also has `try` |
| C10 | No native control in a page or template, and a full `base.css` | Use a component. `base.css` styles: `::selection`, `:focus-visible`, both `::-webkit-scrollbar` parts, `::placeholder`, `scrollbar-color`, `scrollbar-width`, `accent-color`, `caret-color`, `color-scheme`, `-webkit-tap-highlight-color`; a cursor on `a`, `button`, `[disabled]` and text fields; `appearance:none` and `font:inherit` on `button`, `input`, `select`, `textarea` |
| C11 | Rule ids like `P-INV-12`, used once, never again after retiring | Take the next free id |
| C12 | Everything that is named exists, no loop in `needs`, no unknown key, no folder or page that nobody lists | Correct the name, or add the entry. An unused component is a warning |
| C13 | No left or right | `margin-inline-start`, `inset-inline`, `text-align:start`. When the side is meant: `/* rule: DT8 */` at the end of the line, with the id of the rule. Warnings: `data-mirror`, `dir.mirrors` and the CSS disagree |
| C14 | Motion with tokens, and a reduced form | `var(--motion-duration-...)`, `var(--motion-distance-...)`. `reduced` in each row of `motion`. A script that animates reads `ctx.motion` |
| C15 | A backend word for each element | `yes`, `partial`, `missing`, `later`, `changed`, `done`. A `proposed` board of screens has elements |
| C16 | Nobody edits `dist/` or `_engine/` | Change the source and build |
| C17 | Touch size of 24 or more, and known words | Use the words of these files for status, data set, theme kind and motion level |
| C18 | No text without a key | `ctx.t("key")`, `{{t:key}}` or `@key`. `data-fixed` on a part that is the same in every language, such as the names of parts and states on the components board. A warning: a title or label in `props` with no `@` |
| C19 | Texts speak as the voice card says | No word of `avoid` in `data/voice.json`, a card for each language: `texts.md` |
| C20 | The boards speak one language at a time | `spoken.py missing` lists every text of the project that lacks a board language, `spoken.py add --from` takes the filled list: `texts.md` |

`R:...` comes from `rules.py check`: `project-rules.md`. `B..` comes from `baseboards.py` and `K..` from `backend.py`: `gates.md` and `backend.md`.
