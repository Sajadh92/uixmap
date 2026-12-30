# P1 browser pass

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
3. Open these files by double click, so the address starts with `file://`:
   - `DEMO/design/dist/index.html`
   - `DEMO/design/dist/shared--02-design-system.html`
   - `DEMO/design/dist/app--10-sample.html`

Expected for every file: the page appears, the console has no error, and no request leaves the computer.

## A. Bar (sample board, window 1470 px wide)

| # | Do | Expect |
|---|---|---|
| A1 | Read the bar from its start | Title, Hide, Language, Theme, Device, Screen (hidden here, there is one screen), State, Role, Data, Rules, Boards, View checks, self-check, Copy result, Check all, Print. Short groups share a line. The bar is under 200 px high, also in a window of 1200 px |
| A2 | Press View checks, set Text to 200%, press View checks again | Motion, Text and Vision appear, then hide. The button has a yellow dot and says "1 changed". Open or closed is remembered after a reload. Set Text back to 100% |
| A3 | Scroll down slowly to the specification | The bar folds to one line: title, Show, the active choices, self-check and its buttons. The page does not jump |
| A4 | Press Show while the page is scrolled, then scroll on | The full bar opens over the page and folds again after a short scroll. At the top of the page it is full again |
| A5 | At the top of the page press Hide, reload, press Show | Folded after the reload, then full |
| A6 | Point at the dots in the Boards row | Each status has its own shape. A screen reader says the status word after the title |
| A7 | Set the operating system to dark, then to light, with Theme on System | The frames follow. The bar stays dark |

## B. Each group changes the frames

| # | Do | Expect |
|---|---|---|
| B1 | Language: each value | Frame texts and direction change. The bar keeps its language and direction |
| B2 | Theme: Light, Dark | All frames change at once |
| B3 | Device: each value, then All | One frame at real size in the middle. All shows iPhone, Android and Tablet in one row, then Laptop |
| B4 | State: Loading, Empty, Error, Default | Each frame shows that state |
| B5 | In state Error press "Try again" inside a frame | Every frame and the State group go to Default |
| B6 | Role: Viewer | The Add and Edit buttons leave |
| B7 | Data: each value | Long names wrap. Big prices stay whole. Empty shows the empty state. Very many shows 1,000 rows and scrolls inside the frame |
| B8 | Rules: each value, then the same value again | The parts of that rule are marked, and its text appears in the bar. The second press removes both |

## C. State is kept

| # | Do | Expect |
|---|---|---|
| C1 | Choose Arabic, Light, iPhone, Error. Reload | All four are still chosen |
| C2 | Open Design system from the Boards row | Arabic and Light are kept. There is no Device or State group |
| C3 | Go back to the sample board | iPhone and Error are still chosen |
| C4 | Block storage for the page (a private window that refuses site data) and reload | The board opens with its defaults and no error |

## D. Size of the window

| # | Do | Expect |
|---|---|---|
| D1 | Make the window 360 px wide | No sideways scroll. The bar starts folded and takes less than 30 percent of the height of a phone (780 px). Show opens every group in the same order. Frames shrink as a whole, and each fills its rounded box to the edge |
| D2 | Make it 1470 px, then 1920 px wide | Frames grow again and are never larger than their real size |
| D3 | Repeat D1 on the index and on the design system | Cards and samples stand in one column and stay readable |

## E. Bar from right to left

Set `project.barLang` to `ar` in `DEMO/design/board.config.json` and build again.

| # | Do | Expect |
|---|---|---|
| E1 | Open the sample board | The bar starts at the right. Self-check and buttons stand at the left. Frames still fill their boxes |
| E2 | Focus a language button, press the left arrow | Focus moves to the next value on the left |
| E3 | Open the specification | Arabic text runs from right to left. File names and ids stay readable from left to right |

Set the value back to `en` and build again.

## F. Self-check and copy

| # | Do | Expect |
|---|---|---|
| F1 | Look at the badge on the index and on the sample board | "1 frame" and "4 frames", in Arabic "إطار واحد" and "4 إطارات" |
| F2 | Data Long, then Very many, in each language | "0 issues" in the badge and on each frame. With Very many the badge also says how many controls were not measured, because they are below the visible part |
| F3 | Press Copy result and paste into a text editor | The button says "Copied" for 2 seconds. The text starts with `UIX-Map self-check`, the board id, the build and the date, and ends with totals |
| F4 | Block the clipboard for the page and press Copy result | The text is copied another way, or a box "Select and copy" opens with the text selected |
| F5 | Choose Arabic, Dark, Empty. Press Check all | The button shows progress and can stop the run. At the end the view is Arabic, Dark, Empty again |
| F6 | Read the line next to the buttons after F5 | Issues, combinations checked, and combinations skipped by the limit (200 and 88 for the demo) |
| F7 | In `pages/app/sample-list/parts/toolbar.html` add `<button type="button" style="inline-size:20px;block-size:20px;min-block-size:0;padding:0"></button>`, build, open the board | The badge is red with a triangle. The report has a `touch` and a `name` line for the new button on each touch frame. Remove the button and build again |
| F8 | Press Print, look at the preview, close it, then press "Back to the board" | Each frame stands on paper with its name. A board that is not approved says so at the bottom of every page. The last page has the sign-off lines. The board comes back as it was |

## G. Vision, text size, motion

| # | Do | Expect |
|---|---|---|
| G1 | Open View checks. Vision: each value | Frame colours change, the bar does not. Every status can still be told apart by shape and word |
| G2 | Text 200% on all three files, in each language | All frame text doubles. Nothing is cut and nothing overlaps |
| G3 | Design system, DS-07: press Play on each row | The ball travels, slower for a longer time |
| G4 | Motion: Reduced, then Play | Nothing travels, only the colour changes |
| G5 | Turn on "reduce motion" in the operating system and reload | No movement in the bar or on hover |

## H. Keyboard

| # | Do | Expect |
|---|---|---|
| H1 | Reload, press Tab once | A "Skip to the frames" link appears. Enter moves to the frames |
| H2 | Press Tab through the whole bar | Every button and link is reached in reading order, with a clear light blue ring |
| H3 | Inside a group press the arrows, Home and End | Focus moves inside the group. Enter or Space chooses, and focus stays on the button |
| H4 | Go on with Tab into the frames | The ring inside a frame uses the colour of the project |

## I. Index and design system

| # | Do | Expect |
|---|---|---|
| I1 | Index: read it from the top | What the page is, status counts, cards by interface with Shared first, the six status words, how to review, what the last build did |
| I2 | Press a card | The board opens in the same tab, not inside the frame |
| I3 | Change one colour in `tokens/semantic.json` to another step, build, open the index | The token is listed with its old and new value and two colour chips |
| I4 | Design system: press each link of the section list | The heading of the section is visible under the bar |
| I5 | DS-01 to DS-11 | Colour steps with hex values, pairs with contrast and Pass or Fail, type per language, space, corners, shadows, motion, base layer, touch size, components with shapes and states, icons with their sizes and the ones that turn around |
| I6 | Design system: wait ten seconds, then look at the height of the page | It does not grow, also with a component that uses `100vh` |
| I7 | A window of 1202 px with 12 or more boards | The boards are one line that scrolls and shows this board; the checks are on the same line; the bar is not higher than 190 px |
| I8 | A page with `<uix-c data-el="x">` | The first element that the component draws has `data-el="x"` |

## J. Nothing at the look of the browser

Check on all three files, in the bar, in the specification and inside the frames.

| # | Look at | Expect |
|---|---|---|
| J1 | Scroll bars: page, bar at 360 px, frames | Thin, in the colours of the board |
| J2 | Text selection | The colour of the board, not the system colour |
| J3 | Focus ring | As in H2 and H4 |
| J4 | Pointer | Hand on buttons and links, text pointer in fields, "not allowed" on a control that is off |

## Record

The bar says "nobody has recorded a check yet" until the hash of the build is written in `seen.build` of the board's `board.json`.

| Date | Engine and version | System | Steps with a fault | Who |
|---|---|---|---|---|
| | | | | |
