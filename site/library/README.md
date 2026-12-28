# The library: how a part and a style are written

One markup, many styles. `base.css` holds structure and variables. `parts/<nn>-<group>.html|css|js` holds the components of one group. `styles/<id>.css` holds one look for every component. `python3 site/build.py` joins them.

## A group file

```html
<!--group {"id":"buttons","en":"Buttons","ar":"الأزرار"}-->
<x-item id="button-main" en="Main button" ar="الزر الأساسي" size="s">
  <x-doc rules="LK6 FM2">{{One for each screen, for the thing people came to do.|واحد في كل شاشة، للشيء الذي جاء الناس من أجله.}}</x-doc>
  <button class="btn btn--main"><i class="ico" data-i="check"></i>{{Save changes|حفظ التعديلات}}</button>
</x-item>
```

- `size`: `s` one cell (about 300 px), `m` two cells, `l` the full row. Choose what the part needs. It must also work at 300 px wide.
- `<x-doc rules="…">` first in every item: one or two short sentences, when to use this part and when to take another one. `rules`: one to four ids of the plugin's rules that it follows (`../../plugins/uixmap/data/rules/<GROUP>.json`; read the rule before you name it, and make the part follow it).
- `{{English|Arabic}}` for every visible text, label and aria text. Plain words, real content (a small shop: orders, plants, cups, shoes, appointments), simple standard Arabic, never lorem ipsum. Latin digits in both.
- `$id` in every `id`, `for`, `name`, `aria-controls`: `id="$id-email"`. The same part stands on one page many times.
- Icons: `<i class="ico" data-i="search"></i>`, any Lucide name (keys of `icons.all.json`; grep before you use one). `data-turn` when it points sideways and must turn in Arabic. `data-fill` fills it.
- Drawings instead of photos: `<i class="art" data-art="plant"></i>`: person, person2, place, city, plant, cup, shoe, food, shape. The ratio is `style="--ratio:1"`.
- `is one x-item = one component`, complete and believable, not three sizes in a row (except the item that shows sizes).

## Rules

1. **Use the base classes first** (`btn`, `ctl`, `fld`, `check`, `radio`, `switch`, `range`, `card`, `pop`, `dlg`, `stage`, `item`, `badge`, `chip`, `note`, `meter`, `sk`, `spin`, `avatar`, `row`, `col`, `cols-3`, `h1` to `h4`, `small`, `muted`, `num`, `link`). A style changes these once and every group follows. Own classes only for what is special: `<group short>-<name>`, for example `cal-day`. CSS goes in the file of the group, inside `@layer parts{…}`.
2. **Only variables** for colour, corner, edge, shadow, font, control height and time. No literal colours. Logical properties only (`inline-size`, `margin-inline-start`), so that Arabic works. For left-to-right text such as codes use `<bdi dir="ltr">` inside: `dir` on a box turns its own margins too.
3. **Real elements**: `button`, `input`, `label for`, `fieldset`, `table`, `dialog` roles. Every control has a name. No `div` with a click.
4. **It works.** Choose, open, close, count, drag by keys. Use the behaviours of `library.js` (`data-act="toggle:x"`, `press`, `one` inside `data-group`, `step:up` with `data-of`, `copy`, `close`; tabs by role; `.range` with `data-for`). Special behaviour: `LIB.on('item-id', root => {…})` in the js file of the group, at most a few lines each, always looking inside `root` only.
5. **What opens is drawn open.** A dialog, sheet, toast or menu is shown open inside `<div class="stage">` (or in normal flow below its button), never `position:fixed`, never outside its cell. Inside `.stage` use `position:absolute`.
6. Touch size 44 px, or 36 px with space around. Contrast from the variable pairs: `--ink`, `--ink-2` on `--page`, `--surface`, `--sunken`; `--accent-ink` on `--accent`; `--accent-text` on `--surface` and `--accent-soft`; `--ok` on `--ok-soft`, and so on. Never opacity on text.
7. Meaning is never only colour: add an icon, a word or a shape.
8. Movement only as an answer to an action, or in a loader.

## A style

One file: `styles/<id>.css` that starts with `/*style {json}*/` and has one `@layer style{…}`. Everything is under `[data-style=<id>]`. Dark values under `[data-style=<id>][data-mode=dark]`. It first sets **all** variables of `base.css`, then rebuilds the parts so that their construction changes and not only their colour.

```css
/*style {"id":"play","en":"Play","ar":"مرح","idea":{"en":"…","ar":"…"},"fits":{"en":"…","ar":"…"},"fonts":"Baloo+Bhaijaan+2:wght@400..800","light":true}*/
```

## See it

`python3 site/build.py`, then `node site/tools/shot.js <style|base> <group> <en|ar> <light|dark> <width> <out.png>`. The shot prints page errors, parts wider than their cell, and controls without a name.

`--screen` and `--screen-ink` are the ground and text of players, viewers and calls: dark in both modes. A style may set them.
