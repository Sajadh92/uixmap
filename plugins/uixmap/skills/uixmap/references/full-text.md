# The full text of a board

Every board says in words everything that it shows. The owner reads it to understand, a developer reads it to build, and the next agent reads it to continue. **Never shorten it to look tidy.** Order it instead: sections, points, tables. The engine draws the sections, the filters, the cards and the buttons, so you write words only.

Used on boards of kind `screens`, `system` and `brand`. One file for each language of the board: `boards/<board>/text.<lang>.md`. The language of the review bar (`project.barLang` in `board.config.json`) is the first one and must be there. A second language has the same sections with the same codes, and the same number of points.

## The form

```
One sentence for the head of the page, where it leads: who uses this board and what they finish with it. No count of devices or states, because the bar shows them (BD52).

## L | The list | What a row says, and what it never hides
### The price stands at the end of its row
Every price is at the end of the row, with figures of equal width, so the digits of a thousand rows stand under each other.
When the price is wider than the room, it wraps under the note. It is never cut and never shortened to `1.2M`.
- why: people compare prices by running down one column with their eyes.
- figures: 16 px text, 24 px high lines, 12 px between the columns.
- never: a price without its currency in the heading.
- everyone: a viewer sees the same column.
- server: `GET /api/products` returns the amount as a whole number of the smallest unit.
- try: choose **Long text** under Data, then the smallest phone.
- show: price on list/default, data=long
- source: owner

## S | States | What stays, what goes, and what the person can do
| State | What the person sees | What stays | Next step |
| --- | --- | --- | --- |
| Loading | Grey rows in the shape of the list | Title, search, Add | None, it takes under one second |
```

- **Section:** `## CODE | Title | one line`. The code is 1 to 6 capital letters. Points get their number from it: `L1`, `L2`. A code is never used for another section later.
- **Point:** `### Name`, then one to three paragraphs in full sentences. The name says the rule itself, not the topic: "A long name wraps", not "Names".
- **Facts of a point**, each on one line, only those that are true for it:

| Fact | What it says |
|---|---|
| `why` | The reason, from this product and its people. Every point has one |
| `figures` | Sizes, times, limits, counts, with their unit |
| `never` | What must not happen, and the choice that was thrown away |
| `everyone` | What differs or stays the same between roles |
| `server` | What the backend gives, checks or refuses |
| `try` | What to press on this board to see it |
| `show` | Where it stands on the frames. It becomes the button "See it on the screen", which draws a border around exactly this part |
| `source` | `owner`, `project`, `rule <id>`, `proposed` or `missing`. Every point has one. `proposed` is your idea, `missing` is not served yet |

- **`show`** is `<part> on <screen>/<state>`, then what else must be chosen: `role=admin`, `data=long`, `device=iphone`. The part is the `data-el` of an element of the page, or a CSS selector that starts with `.`, `#` or `[`. The build fails when the place does not exist.
- **Table** when things are compared: states, devices, roles, fields, errors. Three columns or more, or five things or more. The same words never stand in a table and in a point.
- `**bold**` for a word that stands on the screen, and code marks for a name of the code.

## How deep

For each screen, go through this list. A subject that this screen does not have is left out, not filled.

1. **Every part, one point or more.** What it is, its exact words, its size, where it stands and why there, what happens on a press, on a long press, on hover, with the keyboard. Each `data-el` of the page is named by at least one `show`.
2. **Behaviour in time.** What comes first, how long each wait is, what is remembered, what is undone and until when.
3. **Order and limits.** How a list is sorted, the longest and the shortest value, what happens at the limit.
4. **States**, as a table: what the person sees, what stays, what is locked, the next step, when it returns.
5. **Messages**, word for word: confirm, toast, inline error, and what each button in them does.
6. **Each device** where it differs, as a table: part by device, with the reason.
7. **Roles.** Who sees it, who may press it, what the others see in its place.
8. **Motion** with its time and its reduced form. **Access:** the name that is read aloud, the keys, where the focus goes and returns.
9. **What the server decides and what the page decides**, the errors it can answer with, and what is missing.
10. **What was thrown away.** The other choice that a reader will ask about, and why not.

The design system board explains each group: what it is for, when to use which step, what is never mixed. The logo board shows first and explains after: the story, each version and its place, the clear space, the wrong uses.

**Test it:** cover the frames and read only the text. Could a developer who never saw them build the same screen? Then uncover them and read again: is there anything on a frame that no sentence speaks of?

## Plain words

- One idea in a sentence. Say what happens, then why. No name of a file or a token outside `server` and `figures`.
- The words that stand on the screen are quoted exactly, in the language of that screen.
- No sentence that is true for every product. "The design is clear and easy" says nothing.
- In Arabic: numbers and names of the code keep their own direction. Write the plural that fits the number.

## What the check wants

`baseboards.py check` reports **B16**, a warning on a draft and an error on a proposed board: no text in the language of the bar, a screen that no point shows, a `data-el` that no point shows, a point without `why` or `source`, or two languages whose sections do not match. It counts. Whether the words are true and enough is for the reviewer.
