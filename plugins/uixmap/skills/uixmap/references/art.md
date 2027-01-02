# The ideas of a look

Some looks carry an **artistic idea**: a red pencil that circles what you choose, a stone in a gold setting, a printed map that was folded and opened again. Such an idea is what people remember. It is also what breaks first: it is drawn with care in one picture, and then pasted small, stretched or forgotten everywhere else. This file says how an idea is written down, worked through every detail, and checked.

Read it when a look is chosen, and before you build or review a board of a look with ideas.

## What is an idea, and what is not

- **An idea is a thing from the world that tells people something.** The pencil ring says: chosen. Without its meaning it is decoration, and decoration is taken away.
- A colour, a font, a round corner or a shadow is not an idea. They belong to the `laws` in `look/look.json`. A law says what an edge means. An idea says what the thing is, and what becomes of it in each place.
- **A quiet look needs none.** A hospital ward, a bank desk or an office tool may be better without. Say why in `quiet`, and no art reviewer is sent. Never invent an idea to fill the file.
- At most four, and one is often enough.

## The entry

`uixmap-stylist` writes `<design>/look/art.json` as soon as the owner chose a direction: in `MODE: mix` or `keep`, or at the start of `MODE: parts`. `look.py art` checks it and prints it. `look.py art --style <id>` prints the ideas of a style of the library, as an example of how deep an entry goes, and never as a text to copy.

```
{"v":1,"ideas":[{"id":"fold",
  "idea":"One printed sheet that was folded and opened again: the map of the project.",
  "carries":"Where you are in the project, and how far it is",
  "where":["the map of the index","the head of every board"],
  "never":["behind long text","on cards, fields, menus and tables","inside the device"],
  "small":"The sheet is folded again for its width: fewer panels beside each other, more rows, and the folds run through all rows",
  "dark":"The same inks, a step deeper; the light side of each fold stays lighter",
  "direction":"The folds, the roads and the first panel start at the side where reading starts",
  "still":"The sheet lies open; nothing unfolds",
  "limit":"One sheet on a page, and words stand on a quiet place of it"}]}
```

A look with no idea: `{"v":1,"quiet":"Nurses read it in a hurry, twelve hours a day. Order is the look."}`

| Key | The question it answers |
|---|---|
| `idea` | What is the thing, in one sentence that a person could draw from? |
| `carries` | What does it tell people? One meaning, and the same one everywhere |
| `where` | Which kinds of parts have it? Name kinds ("everything that can be chosen"), not single parts |
| `never` | Where would it be too much, in the way, or say something false? |
| `small` | What is it on a phone, and on a small part? Another drawing of the same thing, not the same drawing squeezed |
| `dark` | What is it in the other theme? |
| `direction` | What turns in the other direction of text, and what must not turn? |
| `still` | What is left for a person who asked for no movement? The meaning must stay |
| `limit` | How much of it is enough in one view? |

## How an idea is carried through

The folded map is the example. It is the idea of UIX-Map itself, and each line below was a real fault of it first.

1. **Understand the real thing.** A folded sheet has folds that run from edge to edge, a light and a shaded side at each fold, and one outline. So: folds run through all rows, the shade turns at each fold, only the four outer corners are round, and no gap opens between panels.
2. **Draw it again for each room.** A wide map squeezed to a phone is a broken map. On a phone the same sheet has two panels beside each other and more rows. The same holds for a small part: a ring around a long row becomes an underline by the same hand.
3. **Nothing is cut, stretched or repeated in pieces.** A ring has one line all around. A screw is round. Lace ends with a whole scallop.
4. **Words win.** The idea makes room for the word, never the other way. Nothing crosses a letter, and text on a drawing stands on a quiet place.
5. **The same thing everywhere.** The same width of line, the same light, the same side. Two hands on one product are two ideas.
6. **Like things all have it.** If a chosen chip has the ring, then so have the chosen day, tab, option and row. A chosen thing with only a blue fill is a hole in the idea.
7. **Movement shows how the thing behaves.** A sheet unfolds, a key sinks, a pencil draws. It is short, it happens once, and it is gone for a person who asked for no movement. The end picture is the same.
8. **Then take some away.** Look at the whole view from a distance. If the idea is seen before the work, it is too much.

A part that cannot carry the idea well goes into `never`, with a plain form that belongs to the same family. That is better than a poor copy.

## The review

`uixmap-art-reviewer` judges the ideas and nothing else. It looks at the pictures of `pictures.py take`. When the look has ideas, that command takes more of them by itself: a board that shows parts of the product at three widths in both themes and without movement, and the first screen on every device, in both themes and two directions.

- It is sent for boards of the kinds `brand`, `system` and `screens`, and only when `look.py art` lists an idea. `gates.py check` stays `incomplete` without it.
- It works beside `uixmap-style-reviewer`, in the same rounds and on the same pictures. The style reviewer leaves the ideas to it.
- `ART` is a file with the output of `look.py art`. Its `<by>` is `uixmap-art-reviewer`, and its findings have the kind `art`.
- A fault in a shared part is marked `[shared]`: `uixmap-stylist` corrects it once in the part, then look at each board that has it.
- **When the entry itself is wrong** (the idea cannot be carried at a size, or says something false in a place), the finding says `[entry]`. Correct `look/art.json` first, then the drawing. A change of what the owner saw and chose is shown to them again.
- After a correction, look at the part again at every size, theme, direction and state of its kind, not only where the fault was seen.

## Library styles

`data/art.json` holds the ideas of the styles of the library. Four are quiet: `calm`, `clean`, `pro` and `swiss`. When a direction is near one of the others, ask what its idea would be for **this** product. Taking the ring of `paper` for a clinic is a copy; asking what a nurse draws by hand on a chart is a start.
