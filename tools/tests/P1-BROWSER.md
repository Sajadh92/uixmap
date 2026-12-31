# Browser pass

What a Python test cannot see. Walk it once in two engines, for example Chrome and Safari or Firefox.
Write `ok` or the fault next to each step. If nobody can open a browser, record the pass as "not seen in a browser".

## Prepare

1. Make the demo project and build it (an empty folder of your choice stands for `DEMO`):
   ```
   mkdir -p DEMO
   python3 plugins/uixmap/scripts/scaffold.py init --project DEMO --demo --langs en,ar,ckb --themes light,dark --brand '#3d6bd6' --id sample --name "Sample project"
   python3 plugins/uixmap/scripts/build.py --project DEMO
   ```
2. Turn the network off. Open the browser console and keep it open.
3. Open `DEMO/design/dist/index.html` by double click, so the address starts with `file://`.

Expected for every page: it appears, the console has no error, and no request leaves the computer.

## A. The map (index)

| # | Do | Expect |
|---|---|---|
| A1 | Look at the top | Project name, one line, the numbers, then the folded map. One pill is one board, full when it is approved |
| A2 | Press "See the boards" on a fold | The page moves to that part |
| A3 | Press two statuses, then "Clear" | Only these boards show, with "n of m". The chosen ones take a light tint of their colour and a check. Clear stands at the far side, turns red under the pointer, and brings all back |
| A4 | Search a name, a number, and an Arabic word with another form of its letters | The right boards stay |
| A5 | Look at a board that was not started | A dashed card with its purpose. It cannot be opened |
| A6 | Open Board settings: language, theme, drag a device, change its model, reload | Everything changes at once and is kept |
| A7 | Change "Show as": cards, compact, table. Sort the table, reload | The filter stays, the view is kept, both sides of a card are used |
| A8 | Open the menu of boards | One box for each part, with its name in the border, the status in the circle, and the key below |
| A9 | Do something that shows a message, three times | The messages stand at the top centre, one after the other, have a close button, and leave after about five seconds |

## B. The start of a project

Make a second project without `--demo`, write `interfaces.json`, one understanding file and its profile, and build.

| # | Do | Expect |
|---|---|---|
| B1 | Open the index | The start part shows the understanding ("Waiting for your approval"), the choices and the rules, before any approval |
| B2 | Open the understanding | Every section with its evidence. Unknown lines carry a mark. The filters at the top show one section or several |
| B3 | Switch the theme, go back to the index | The page follows, the index opens |
| B4 | Build a questions page and build again | The index shows it until its answers are saved |
| B5 | On the questions page: choose, write own words, filter "Changed by me", undo, reload, copy | Every question has a choice from the start. Nothing is lost by the reload. The copied text holds every answer |

## C. A board of screens (sample board)

| # | Do | Expect |
|---|---|---|
| C1 | Read the header | Two boxes of one width: back, number in the colour of its status and name, and Board settings below. A press on the name opens the menu. Then the choices of the design: device, size, language, theme, and below them state, role and data. Each label sits in the border of its group. Both lines of choices start at the same edge. No list opens on a click |
| C2 | Press each value | The screen changes at once, and no other choice moves. Restart and full size work |
| C3 | Choose a device and another model of it | The frame takes its size and shape. The sizes are the real ones of that model |
| C4 | Press "See it on the screen" beside a point | The page goes to the screen and a border marks the exact part, with a small cross that takes it away |
| C5 | Choose Arabic and one state, reload | Both are kept |
| C6 | Read the text under the design | Filters go to a section at once, several can be chosen. Every point has its number, reason and place |

## D. Size, direction, print

| # | Do | Expect |
|---|---|---|
| D1 | Make the window 360 px wide, on the index, a start page, the questions page and a board | No sideways scroll, nothing is cut, the header does not cover the design |
| D2 | Make it 1470 px, then 1920 px | The whole width is used. No side stays empty |
| D3 | Set `project.barLang` to `ar` and build again | Everything starts at the right. File names and ids read from left to right |
| D4 | Print a board | Every language, theme and device that was asked for, and the text. The menus are not printed |

## Other projects than the sample

The layout must hold for every project, not for the sample only. Two scripts prove it. They need Node with Playwright:

```
python3 tools/tests/browser/shapes.py SHAPES
node tools/tests/browser/layout.js SHAPES all 1920,1440,1200,1024,820,390
```

The first makes seven projects that are unlike each other: one of everything, Arabic only, 90 boards in 7 languages, very long names, unusual groups of choices, steps with different states, and one that has only a television. The second opens every page in both languages, presses every choice, opens the settings and the menu, and prints each fault, or `clean`. Run both after every change of the shell. A new fault that a person finds by eye becomes a rule, a check here, and a shape that shows it.

## E. Keyboard, zoom, reduced motion

| # | Do | Expect |
|---|---|---|
| E1 | Tab through the index and a board | The focus is always visible and follows the order of the page. Escape closes what is open |
| E2 | Zoom to 200% | Nothing is lost or covered |
| E3 | Ask the system for less motion | Nothing slides. The mark of "See it on the screen" still appears |
