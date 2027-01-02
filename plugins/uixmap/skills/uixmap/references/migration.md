# A finished design comes in

The owner has a design already: boards made elsewhere, a product that runs, only the code of a front end, a Figma file, or pictures. It moves into UIX-Map **as it is**. A rough idea to improve is a sketch (`sketches.md`). A project of an older UIX-Map is an upgrade (`upgrade.md`).

Three promises to the owner, said at the start: the original is only read. Nothing is lost in silence. Nothing is improved in silence.

## The steps

1. **Name the source.** Ask which folder may be read, and nothing beside it. `migrate.py add --id <id> --kind boards|code|figma|pictures --place <folder>` or `--link <address>`. Work in a new design folder, never inside the original. A project can have several sources.
2. **Get what can be seen**, by kind: the next section. Then `migrate.py read --id <id>` counts its colours, fonts, sizes and texts.
3. **Understand.** Stages 1 and 2 as always (`reading.md`, `understanding.md`). The screens are known now, so most questions of stage 3 have an answer in the source: import them (`config.md`), and ask only what is open.
4. **The list.** Send `uixmap:uixmap-migrator` with `MODE: list`. Check with `migrate.py found --id <id> --from <file>`; send errors back. `build.py build` writes `start--moved-<id>.html`: everything that was found, where each thing goes, what is not known, what we would improve. **Stop**, together with the understanding: one yes covers both when both were pinned: `owner.py show --ids moved:<id>,understanding/<interface>`. Then `migrate.py confirm --id <id> --trial <board>`.
5. **The base and one trial board.** `migrate.py next --id <id>` names them. The look is kept, not drawn again: `uixmap:uixmap-stylist` with `MODE: keep`. Then tokens, the design system and the parts that the trial needs, then the trial: the busiest screen, not the easiest.
6. **Compare.** Take the same state of the original and the new board in the same size: `migrate.py picture --id <id> --item <item> --side was|now --from <file>`. Send the migrator with `MODE: compare`, save with `migrate.py compare`, then `migrate.py check --id <id> --board <board>`. Repair each fault and compare again. Two rounds: what is still open is shown to the owner as open.
7. **Show the trial** beside its original on `start--moved-<id>.html`. **Stop.** After the yes the rest comes in batches of `migrate.py next`, each compared like the trial.
8. **Report.** `migrate.py list`: moved, joined, left out, still open, and if the original changed in the meantime. Then the proposals in `better`: the owner takes the ones they want, and each is an ordinary change.

## By kind

- **Boards made elsewhere.** Files, or pages that the owner gives a link to. A page that a script draws has no text in its file: open it in a browser, bring it into each state, run the script that `migrate.py probe` names, and save what it returns: `migrate.py seen --id <id> --name <screen-state> --from <file>`. Take the picture at the same moment. The explanation under the drawings moves too, in full.
- **A product that runs.** The code is the source (`--kind code`). Ask before you start it, use test data and a test account, and never sign in with the owner's own account or press what sends, pays or deletes. Then as above: each screen and state with `probe` and a picture.
- **Only the code.** It works without running. The readers find screens, states and texts. No picture means nobody can compare by eye: say so once, and ask the owner for a few screenshots of the main screens.
- **Figma.** With a Figma connector in the session: for each frame the design, the variables and a picture, saved as `figma/<node>.json` and `figma/<node>.png`, with `-` in place of `:`. The names of layers are hints. Hidden layers and old versions are not part of the design: ask when it is not clear which one is right. With no connector, ask for an export as pictures, and use `--kind pictures`.
- **Pictures.** They show one moment. Colours and sizes are read from them as near values, so each one is `unknown` until the owner or a file confirms it.

## The list

```json
{"lead":"The boards of the counter app, drawn by hand in 2025",
 "items":[{"id":"orders-list","name":"Orders of today","kind":"screen","where":["orders.html:120","seen:orders-default"],
           "says":["Orders today","New order"],"states":["default","empty"],"move":"move","to":"counter/20-orders"},
          {"id":"old-menu","name":"The first menu","kind":"part","where":["menu.html"],"move":"leave","why":"menu-2.html replaced it"}],
 "look":[{"was":"#0a7d4f","kind":"colour","is":"The main button","to":"brand.600"},
         {"was":"#0a7d50","kind":"colour","is":"The same button on one page","why":"One shade off, and nobody asked for two"}],
 "unknown":[{"what":"The amount is red in orders.html and black in details.html","ask":"Which one is right?"}],
 "better":[{"item":"orders-list","what":"A darker grey for the time","why":"It is 2.9:1 and can not be read at the counter","rule":"CL2","must":true}]}
```

- `kind`: screen, part, logo, picture, flow, message, explanation. `move`: move, merge (two become one), leave, later. All but `move` need a `why`.
- `where`: file and line in the source, `seen:<name>` for a page that ran, or the node of a Figma file.
- `to` in an item is the board. `to` in `look` is the token that holds the value: `brand.600`, `text.main`, `family.ar`, `size.sm`. With `why` in its place, the value does not come over.
- `look` is asked for each colour used often and each font. `kind` there: colour, font, size, space, corner, shadow, motion.

## The rules and an old design

The designer decides each rule as always. Where the original goes against one:

- **An ordinary rule:** `skipped`, with the reason "The original has it so", and a line in `better`.
- **A rule marked `x`** (contrast, touch size, focus, safety): it is a proposal with `must`. Show it with the trial, in one short list, and ask once: repair it, or keep it as an exception (`rules.py waiver`). Until the answer, the board shows the original.
- Never repair one of them quietly, and never use a rule to redraw a screen.

## What the check says

`migrate.py check` compares the list with the new boards: each text of the original stands on the board, each state is there, each token holds the value of the original, the pictures and the comparison belong to the board as it is now. A meant difference is named in the comparison, with its text or state in `was`. The yes to a board is the ordinary approval of `owner.py show`.
