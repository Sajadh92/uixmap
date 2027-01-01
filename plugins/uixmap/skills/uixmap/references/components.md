# Components

How to start a shared component, redesign it, and keep it honest. Used with boards 05 and 06, and whenever a page needs a new part.

Every part of the product is on the list `parts.json` first: `parts.md`. A part that is not on it is added there before it is drawn.

## First look, then start

Its family on the list is drawn together with it, by `uixmap-stylist`, so that they look like one.
1. Does the front end of this project have the part already? Then the board shows that one, with its real states.
2. Is a well-known library in use that has it? Name the library. Adding a new library is the user's decision.
3. Only then start from a starter, or from nothing.

`baseboards.py starter list` shows the starters. `baseboards.py starter add --component <name>` copies one into `components/<name>/`, and `--template <name>` copies a page template into `templates/<name>/`. A starter never replaces a folder that exists. The command also prints the texts, icons and other components that the project still has to add.

Add a starter only for a part that this product needs. Nobody needs all of them.

## What a starter is

It holds behaviour, states, accessibility and both directions. It has no look: no colour of its own, no shadow, no font, no size that was chosen for a product. It is plain on purpose, so that nobody ships it: shipped as it is, it looks twenty years old.

**A starter must be redesigned.** While its files are the ones that were shipped, `baseboards.py check` reports B10: a warning on a draft, an error on a proposed board. Changing one line makes the finding go away, but the part is still not designed.

## The contract

Each line holds for a starter, and for every component you make yourself.

1. **Files.** `component.js` with one `UIX.component(name, fn)`, `component.css`, `meta.json`. Classes start with `c-<name>`. The first line of the script is a comment that lists the props.
2. **States.** What a person can use has `default`, `hover`, `focus`, `pressed` and `disabled`. A field adds `filled`, `error` and `readonly`. A part that waits adds `loading`. The prop `state` forces each one, so a board can show them side by side.
3. **Accessibility.** The right element or role, a name for every control, the keys written in `a11y.keys`, a visible focus. What opens above the page says where the focus goes and where it returns. Nothing is said by colour alone.
4. **Both directions.** Logical properties only. A part that points is listed in `dir.mirrors` and has a `[dir="rtl"]` rule. Numbers go through `ctx.n`.
5. **Sizes.** Touch frames use the touch token. Pointer frames may be smaller.
6. **Motion.** Times and easings from the motion tokens, and a reduced form.
7. **Texts.** No words in the code. Each text is a prop, or a key in `strings` of `meta.json` that starts with `c.<name>.`.
8. **Tokens only.** No literal colour, shadow, corner or font.

## Redesigning a starter

1. **Read the contract of its board** and the understanding file. Who uses this part, how often, with what in their hands?
2. **List the facts** that the part shows. More than four: write the layout table first (see `anatomy.md`).
3. **Decide the look** from the direction the owner chose (`look/look.json`, drawn in `look/directions.html`) and the design system: how the control is built, fill, edge, corner, size, weight, how a press feels. Changing the colours of a starter is not a design. Give a reason for each number.
4. **Change the CSS, and the markup when the product needs it.** Remove states and variants that this product does not have.
5. **Keep `a11y` true.** When the markup changes, correct the role, the keys and the focus in `meta.json`.
6. **Try to break it**: the longest name, the largest number, one item, very many, every language, both directions, text at 200%.
7. **Name it as the product does.** If it became another thing, give it another name and set its own contract.

Two products that started from the same starter must not look alike when you are done. If they do, step 3 was skipped.

## meta.json

What the checks want from the CSS and the script: `board-source.md`, section 8.

| Key | Holds |
|---|---|
| `states`, `variants` | What the part can be. Each one is drawn, and shown on the Components board |
| `titles` | The name for a person in each language: `{"en": "Dose range", "ar": "..."}`. The board shows it, with the id beside it |
| `words` | The same for a state or variant of your own: `{"late": {"en": "Late", "ar": "..."}}`. Common ones and all starters are known already |
| `strings` | The text keys it needs |
| `rules` | The ids of the rules it follows |
| `a11y` | `role`, `name`, `keys`, `focus`, `announces`, `touch`, `reduced`, `source`. `role` is one word; every other text may be `{"en", "ar"}`, and is when the boards are not in English |
| `dir` | `mirrors`: parts that turn around. `fixed`: parts that never do |
| `native` | The name of the part on each platform |
| `starter` | Where it came from, and the hash of the shipped files. Do not edit it |

## Icons

All icons of the project are in one file, `brand/icons/sprite.svg`. You make it with board 02 and add to it later. A designer asks with a REQUEST `component`. Add one with `scaffold.py icon --id <name> --mirror yes|no --svg <file> --source "<set and version>" --licence "<licence>"`, or many with `--from <file>`. The command takes plain shapes in one colour only, and it cannot check that a licence is true. `scaffold.py init` makes an empty one, with a `README.md` beside it for the set, its licence, grid and line: fill that in. An older project may have no file. The form:

```
<svg xmlns="http://www.w3.org/2000/svg">
<symbol id="arrow-back" viewBox="0 0 24 24" data-mirror="yes"><path d="M19 12H5M11 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2"/></symbol>
</svg>
```

- One `<symbol>` for each icon, with an `id` in small letters and a `viewBox`. All on one grid, with one line weight.
- Only `currentColor` and `none` as colours. The icon takes the colour of its text. A line icon needs `fill="none"`, because the base style fills.
- `ctx.icon("arrow-back")` draws it, hidden from a screen reader. The control around it has the name.
- The set comes from the answer `icons`. Copy the drawings from its official source after you read the licence there. Draw a missing one on the same grid.
- `baseboards.py check` reports B14 for an icon that is used and not in the file.
- **`data-mirror`** is the list of icons that turn around in right-to-left text: `yes` for one that points forward or back, `no` for a clock or a check mark. With no mark the design system board says that nobody decided it.
- **Turning it.** The mark only says it. The CSS of the component that draws the icon does it: `[dir="rtl"] .c-pager-next{scale:-1 1}`, and `"dir":{"mirrors":["next"]}` in its `meta.json`. An entry is the last part of the class name, and B08 looks for the rule. `fixed` names the parts that must not turn.

## Native names

Developers of an app ask: which native part is this? `native` answers for `web`, `swiftui`, `compose`, `flutter` and `react-native`.

- A name that ships with a starter comes from memory. It has `"checked":null`, and the board prints "not checked" beside it.
- To check a name, open the official page of the platform. Compare what it does, not only what it is called.
- Then write `"checked":{"date":"YYYY-MM-DD","url":"<official page>"}`. Without a page that was really opened, leave `null`.
- When no native part fits, write that in `name`, for example "made for this product".
- Check only the platforms of this interface. The answer `tech` of the interface says which.

## The report

`baseboards.py report` shows for each component:

- the boards that list it, and the boards and pages that really draw it
- listed but not used, and used but not listed
- variants and states that the Components board never shows
- whether it is still the shipped starter
- native names that nobody checked
- private copies in pages, from check C03

After that come the components that no board uses. Run it before the Components board is proposed, and again before delivery. A component that nobody uses is removed, or gets a page. A private copy goes back to the shared part.

The report reads the sources. A name that the code builds while it runs cannot be seen, so read a surprising line before you act on it.
