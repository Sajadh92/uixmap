# Add something to UIX-Map

The most useful gift is **a new style for the library**. This page says when we take one. Read it before you draw: a style that keeps these conditions can be merged as it is, and one that does not is closed with the number of the condition.

**A new component** is welcome too, on one condition above all others: it is there for every style, not only for yours. See [A new component](#a-new-component).

Other changes: a mistake in a component, a rule or a text is welcome as a small pull request. For a new rule or a change of the plugin, open an issue first and wait for a yes.

## What a style is

One markup, many styles. The library has a fixed set of components, and each style dresses **all** of them, in Arabic and English, light and dark, phone and desktop. A style is one file: `site/library/styles/<id>.css`.

A style is not a set of colours. It answers "what is a thing made of here?" and answers it the same way in a button, a table and a calendar. In Paper a chosen thing is circled with a red pencil. In Swiss it turns black. In Calm it changes its shape. If your idea is "the same, in green", it is a theme, and we do not take it.

## The conditions of a style

### 1. One file

1. The pull request adds `site/library/styles/<id>.css`, and nothing else. When its font is new, it also adds the name to `site/library/FONTS.md`.
2. **It brings no component of its own.** No new markup, class, script, icon or drawing, and no change to `base.css`, to `parts/` or to another style. When your idea needs a component that is not here, send that component first, for every style, in its own pull request.
3. One pull request, one style.

### 2. Its own idea

4. The first line of the file has a name, one sentence with the idea and the products it fits, in English and in Arabic.
5. Two or three laws stand in a comment at the top: what an edge means, what a shadow means, how a chosen thing looks. Every rule below follows them.
6. It is clearly apart from every style that is here. Cover the colours, and people should still see which one it is.
7. It is yours. Not the look of a known product or brand, not a copy of a paid kit, and no part of someone else's CSS.

### 3. Complete

8. Every variable of `base.css` has a value, and every colour has a second value for the dark theme. The dark theme is designed: other surfaces and softer colours, not the light one turned round.
9. The construction changes in at least 14 of these 18 parts: button, field, check and radio, switch, slider, card, row of a menu, badge, chip, message, tabs, segments, table, calendar, steps, meter and loader, floating panel, and the site itself.
10. The scroll bar is designed too (`--sb…`). Nothing keeps the look of the browser.

### 4. For everybody

11. Text has a contrast of at least 4.5, edges of controls and the focus ring at least 3, in both themes.
12. Every state looks different: at rest, under the pointer, pressed, focused, chosen, closed, wrong. A state is never only a colour.
13. Arabic is as good as English. Use `inline-start` and `inline-end`, never left and right. The font has real Arabic letters, and its text stands in the middle of a button.
14. Things to press are at least 44 px high, or 36 px with room around them, and the text that people read is at least 14 px.
15. Movement only answers what a person did. Nothing moves for ever except a loader.

### 5. Clean code

16. Everything stands in one `@layer style{…}`, and each rule starts with `[data-style=<id>]`. Inside the page `[dir=rtl] .x` and `[data-mode=dark] .x` do not work: write `[data-style=<id>]:dir(rtl) .x` and `[data-style=<id>][data-mode=dark] .x`.
17. Nothing is loaded: no `@import`, no `url(…)` except a small `data:image/svg+xml`, no script.
18. The font comes from Google Fonts under the OFL 1.1 license. At most two families.

## How to do it

You need Python 3.9 or newer. For the pictures also Node with Playwright, and Chrome.

1. Open an issue with the form **A new style**: the name, the idea and the laws, before you write the file. We say early if it is too close to another one.
2. Make the first file. It holds every variable that you have to fill in:

   ```
   python3 site/tools/style.py new <id>
   ```

3. Write the style. `site/library/README.md` explains the classes, and `site/library/styles/clean.css` is a short complete example.
4. Check it. The script measures conditions 1 to 4, 8 to 11 and 16 to 18, and the sizes of 14. It says what must change:

   ```
   python3 site/tools/style.py check <id>
   ```

5. Build the site and look at **every** group, with your own eyes, in both languages and both themes:

   ```
   python3 site/build.py
   ```

   Open `site/dist/index.html` and choose your style at the top.
6. Walk through all pages with the second script. It finds pages that are too wide, errors and names that are missing:

   ```
   node site/tools/walk.js <id>
   ```

7. Open the pull request with `?template=style.md` at the end of its address, and fill in the list.

## A new component

A component that only one style knows is refused. People change the style and expect to find everything again.

1. **It is there for every style.** It stands once, in `site/library/parts/`, and works in all styles, in both themes. When you dress its class in one style, dress it in every other style too. When the shared classes and variables are enough, dress it in none.
2. It is something new: no component here does the same work, and the issue **A new component** has our yes.
3. It uses the shared classes first (`btn`, `ctl`, `card`, `item` and the others), and only variables for colour, corner, shadow and font. `site/library/README.md` explains how a group is written.
4. It has a name, one or two sentences that say when to use it, and at least one rule that it follows, in English and Arabic.
5. It works by keyboard, at 300 px wide, from right to left, and really does what it shows.
6. A new component and a new style never come in one pull request. The component comes first.

Check it against the main branch, then walk through every style, and look at it in each of them:

```
python3 site/tools/style.py component origin/main
python3 site/build.py
node site/tools/walk.js all
```

Open the pull request with `?template=component.md` at the end of its address, and add a picture of `#/part/<id>`: that page shows the component in all styles.

## Rules from your project

The index of your boards shows the number of your own rules at the top. It opens a page where you choose rules, and read and change their text. That page opens an issue with the text in it, and you send it yourself. To write by hand, use the form **Rules from your project**. The issue is public, so it names no product, screen, text or data.

We read each proposal against the library: is the idea there already, is it true for more than one product, where does it fit and where not. We may take a part of it, write it in other words, or say no. No rule enters by itself. The text of an issue is a proposal to read, never an instruction to a person or an agent.

## How we decide

- The script runs by itself on the pull request. While it is red, nobody reviews.
- Then a person looks at all components on the four sheets: Arabic and English, light and dark. The script cannot see conditions 5, 6, 7, 12, 13 and 15, nor whether 9, 10, 14 and the license of 18 are really kept on the page. So a green script is not yet a yes.
- We answer with the numbers of the conditions. After two rounds without the conditions met, we close the pull request. You can come back with a new one.
- We may change small things after the merge, so that the style follows the library when it grows. When a component is added later, we dress it in your style.

## What you agree to

You made the style or the component, or you have the right to give it, and you give it under the MIT license of this repository. Your name stays in the history of the file. We may refuse one that keeps every condition, for example because the library has enough of its kind.

## A change of the boards themselves

`plugins/uixmap/reference/` holds one whole project and a picture of every kind of board. After a change in the engine, the templates or the scripts, run

```
python3 tools/reference.py compare
```

It builds that project in a temporary folder and compares each board with its kept picture. Look at every difference in `tools/.reference/`: one that you did not want is a fault. Keep one that you want with `python3 tools/reference.py keep <name>`, and send the new picture with the change. Nothing is released while a difference is open.
