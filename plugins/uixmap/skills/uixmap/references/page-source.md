# Page source

How the source of a screen is written: files, markers, data, texts, components. For the designer, and for you when you merge. All paths are inside `<design>`. The other keys of `board.json` and the check codes are in `board-source.md`, sections 1 and 8. Do not open the engine: what is missing here goes under NEEDS.

One source draws every language, theme, device, state, role and data set. You never write a second page for Arabic, for dark or for the phone.

## 1. Files

| File | Holds |
|---|---|
| `boards/<board id>/board.json` | The screens with their states and roles, `data`, `axes`, `components`, `elements`, and the words of the spec |
| `pages/<interface>/<page>/page.json` | How the page is drawn |
| `page.html`, `page.css`, `page.js`, `parts/*.html` beside it | Only the files that `page.json` names |
| `components/<name>/`, `templates/<name>/`, `tokens/`, `data/`, `brand/`, `shell/` | Shared. A designer asks for a change with a REQUEST |

A screen of `board.json`:

`{"id":"list","label":"List","page":"app/orders","states":[{"id":"default","label":"Default"}],"notApplicable":{},"roles":["admin"]}`

- `loading`, `empty` and `error` are states of every screen, or stand in `notApplicable` with a reason of 10 letters or more.
- `data` lists the sets this board shows, from `normal`, `long`, `big`, `empty`, `one`, `many`.
- `components` lists **every** component the page draws, also one that another component draws. A missing one stops the frame: "There is no component".
- Names in other languages: `"labels":{"ar":"..."}` beside each `label` (screen, state, axis, value of an axis, role), and `titles` beside `title` in `boards.json`. With none, every reader sees the plain name and nothing is reported. Once one name has them, `check.py` warns (C05) for each name that lacks a language.
- Several screens may use one page. The page then asks `data-when="screen:<id>"`.

`page.json` has these keys and no others: `v`, `id`, `level`, `template`, `props`, `parts`, `html`, `css`, `js`.

| `level` | Set | Good for |
|---|---|---|
| `config` | `template` and `props` | A page like others |
| `parts` | the same, and `parts`: `{"toolbar":"parts/toolbar.html"}` | A page like others with its own pieces |
| `full` | `html`, or `js` with `UIX.page` | A page like no other |

The first that exists draws the page: `UIX.page`, then `template`, then `html`. In `props`, `"@list.title"` becomes a text and `"$items"` becomes data, on the first level only. Deeper values reach the template as they are written.

## 2. Markers in HTML

| Write | Result |
|---|---|
| `{{t:orders.title}}` | The text of this key in the language of the frame |
| `{{d:user.name}}` | A value of the data, escaped |
| `{{n:total}}` | A number, kept left to right, with equal digits |
| `data-each="items"` | Repeats the element for each item. Inside it `{{d:.name}}` reads the item |
| `data-when="state:default role:admin"` | Keeps the element only when all of it is true. `state:empty,none` means one of them |
| `<uix-c name="button" label="@orders.add"></uix-c>` | Draws a component |
| `data-go="edit:default"` | A press opens this screen and state of the same board |
| `data-act="mark-all"` | A press runs `UIX.action('mark-all', ...)` |
| `data-el="accept button"` | Names the element of `elements`. Needed for each one that is not served today |

`data-when` knows `state`, `role`, `screen`, `data`, `lang`, `dir`, `theme`, `device` (the id, the group, `touch` or `pointer`), `motion` (`full`, `reduce`), `text` (`100`, `200`) and the ids of your own `axes`, such as `api`.

On `<uix-c>`:

- An attribute is a prop. `text-label` becomes `textLabel`. Empty or `true` is true, `false` is false. `@key` is a text, `$path` is data, `$.name` is a field of the item.
- Lists and objects go in `props='{"rows":"$items"}'`. What stands between the tags is the prop `children`.
- `data-when` and `data-each` work on it. `data-el` goes to the first element that the component draws. `data-go` and `class` do not reach the page: use the props of the component, such as `go`.
- The first line of `component.js` lists the props. `states` and `variants` are in `meta.json`. The prop `state` forces a look, for example `state="hover"`. It is not the state of the page.

## 3. In script

`UIX.page('app/orders', function (ctx) { return '...'; })` returns HTML, and the markers above work in it. The id is the page id.

| `ctx` | Gives |
|---|---|
| `t(key, {name: value})` | A text. `{name}` in the text is filled in |
| `d(path, fallback)`, `data` | One value, or the whole data set |
| `n(value)` | A number |
| `c(name, props)` | A component |
| `icon(id)` | An icon of the sprite |
| `part(name)` | A file of `parts` |
| `name(row)` | The name of a role, state or screen in the language of the frame |
| `is('empty', 'none')`, `can('admin')` | Is the state, is the role one of these |
| `lang`, `dir`, `theme`, `device`, `screen`, `state`, `role`, `variant`, `axes`, `motion`, `text` | What the bar shows now. `variant` is the data set |

- `` UIX.html`<p>${value}</p>` `` escapes what you put in. `UIX.raw(html)` does not: only for HTML you made.
- `UIX.action(name, function (el, ctx, api) {})` with `api.go(screen, state)` and `api.rerender()`.
- `UIX.rule(name, function (root, ctx) {})` shows a rule on the frames and returns a function that takes it back. The rule in `board.json` names it in `demo`.
- **A redraw replaces the whole page.** It happens after each change in the bar, `api.go` and `api.rerender()`. The place of the scroll stays while screen, state, role and data stay. Focus and typed text are lost. So while a person types, change only the list and the count in the page, and do not call `rerender`.
- `data-act` and `data-go` hear a press, Enter and Space, not typing. For typing, `page.js` adds one `input` listener to `document`. What must live longer than a redraw stands in a variable of `page.js`. Each frame has its own.
- Write text keys out in full. A key that the code puts together cannot be checked.

## 4. Style, data, texts, devices

- **Classes.** A page uses `p-<last part of its id>`: `app/orders` has `p-orders` and `p-orders-row`. A template uses `t-<name>`, a component `c-<name>`. Never style a `c-` class in a page. `is-...` only together with an own class. An own custom property starts with `--_`.
- **Tokens.** Every colour, and every size, corner, shadow and motion time, is `var(--...)` from `tokens/tokens.css`. No colour by name, no motion time as a number.
- **Both directions.** Logical properties: `margin-inline-start`, not `margin-left`.
- **Controls.** `select`, `textarea`, `dialog`, `details`, `progress`, and inputs for a date, time, file, colour, range, tick box or radio exist only inside a component.
- **Motion** stands under `:root:not([data-motion="reduce"])`. The root also has `data-touch`, `data-device`, `data-state` and `data-role`.
- **Texts** are in `data/strings.<lang>.json`, one flat list: `"orders.title": "Orders"`. Every key in every language. A designer writes them in `texts.json` beside its board, `{"orders.title": {"en": "Orders", "ar": "..."}}`, and names it in a REQUEST `strings`.
- **Data** is in `data/fixtures/stress.<lang>.json`. The other sets are laid over `normal`. `{"$repeat":1000,"item":{"name":"Item {i}"}}` makes a long list. Our own names, never real ones.
- **Devices** are in `data/viewports.json`. The interface names its own in `devices`. A frame has the real width, so `@media (min-width:640px)` works in it. On a phone and a tablet the board draws the status bar, the island, the browser bars and the home line around it, and the page gets the room between them. With `"behind":true` in `interfaces.json` the page gets the whole glass and keeps its words and controls free with `var(--safe-top)`, `var(--safe-end)`, `var(--safe-left)` and `var(--safe-right)`. The keyboard button above a device shows what is left while someone types.
- **Meant to be so:** `data-truncate="ok"` on a text that is cut on purpose, `data-scroll-x="ok"` on a box that scrolls sideways.

**What the self-check measures in each frame:** the area of a control (`touchMin` of the device, 24 with a pointer; a link inside a sentence is free), text that is cut or leaves the page, contrast (4.5, or 3 for large text), sideways scroll, and a control with no name. The boards that the engine draws are measured for more: `gates.md`, section 2. It cannot measure text on a picture or a gradient, or a control that is out of view: the report counts these as not measured.

**A gallery of parts** is one page with several screens, for example `actions`, `fields`, `messages`. Several pages with the same rows are reported as copies by check C03.

## 5. The API axis

An element with `backend` `missing`, `later`, `partial` or `changed` needs the axis `api`, a `data-el` and a `data-when`, as in the example. More in `backend.md`, section 5.

## 6. A complete example

It is built and checked by the tests of the plugin. Try it in an empty folder:

```
scaffold.py init --project . --demo --langs en
scaffold.py board --id app/20-returns --title "Returns" --purpose "What came back, and why" --needs shared/02-design-system --add
```

`--add` writes the entry into `boards.json`. Now write these files. `board.json` exists already: change only these keys.

`boards/app/20-returns/board.json`

```json
{"screens": [{"id": "returns", "label": "Returns", "page": "app/returns", "roles": ["admin", "viewer"],
   "states": [{"id": "default", "label": "Default"}, {"id": "done", "label": "Taken back"},
              {"id": "loading", "label": "Loading"}, {"id": "error", "label": "Error"}],
   "notApplicable": {"empty": "The page opens from a loan, so there is always one item."}}],
 "data": ["normal", "long", "big", "one", "many"],
 "axes": [{"id": "api", "label": "API", "values": [{"id": "ideal", "label": "Ideal"}, {"id": "today", "label": "API today"}]}],
 "components": ["button", "state-box"],
 "elements": [{"screen": "returns", "element": "items", "endpoint": "GET /loans/{id}", "field": "items", "backend": "yes"},
   {"screen": "returns", "element": "take back", "endpoint": "-", "field": "gap:take-back", "backend": "missing"}],
 "summary": ["One screen: the things of one loan, each with a button to take it back."]}
```

`pages/app/returns/page.json`

```json
{"v": 1, "id": "app/returns", "level": "full", "template": null, "props": {}, "parts": {}, "html": "page.html", "css": "page.css", "js": null}
```

`pages/app/returns/page.html`

```html
<main class="p-returns">
<h1 class="p-returns-title">{{t:returns.title}}</h1>
<p class="p-returns-done" role="status" data-when="state:done">{{t:returns.done}}</p>
<ul class="p-returns-list" data-when="state:default,done">
<li class="p-returns-row" data-each="items"><span class="p-returns-name">{{d:.name}}</span> {{n:.price}}
<span data-el="take back" data-when="api:ideal role:admin"><uix-c name="button" label="@returns.take" named="{{t:returns.take}} {{d:.name}}" variant="quiet" go="returns:done"></uix-c></span>
<span class="p-returns-hint" data-when="api:today role:admin">{{t:returns.desk}}</span></li>
</ul>
<uix-c name="state-box" variant="loading" data-when="state:loading"></uix-c>
<uix-c name="state-box" variant="error" data-when="state:error"></uix-c>
</main>
```

`pages/app/returns/page.css`

```css
.p-returns{max-inline-size:40rem;margin-inline:auto;padding:var(--space-4)}
.p-returns-title{font-size:var(--type-size-xl)}
.p-returns-list{display:grid;gap:var(--space-2);margin:0;padding:0;list-style:none}
.p-returns-row{display:flex;flex-wrap:wrap;align-items:center;gap:var(--space-3);padding:var(--space-3);border-radius:var(--radius-md);background-color:var(--bg-surface)}
.p-returns-name{flex:1 1 12rem;overflow-wrap:anywhere}
.p-returns-hint{color:var(--text-muted)}
.p-returns-done{padding:var(--space-3);border-radius:var(--radius-md);background-color:var(--status-success-bg);color:var(--status-success-text)}
```

Add to `data/strings.en.json`

```json
{"returns.title": "Returns", "returns.take": "Take back", "returns.done": "It is back on the shelf.", "returns.desk": "Ask at the desk"}
```

Then `build.py build --all` and `check.py`. Both end with 0 errors.
