# A project of an older UIX-Map

The project keeps its own copy of the engine in `<design>/_engine`. When the plugin is newer, nothing is built until the project is brought up. Do it before any other work on the boards.

**The script is one third of the work.** It changes the engine and the pages around the design. The content stays as the older version wrote it: long texts in one piece, one language, answers with no reason. If you stop there, the owner opens new pages full of old disorder. So one upgrade has three steps, and you do all of them in the same work. Never say "the upgrade is done" before `upgrade.py finish` says it.

## Before

`upgrade.py try` does step 1 in a copy that is thrown away. Tell the owner in plain words: from which version to which, how many approved boards stay approved, which do not and why, and that you will then put the content in order and look at every page. **Stop** and ask. One yes covers the three steps.

## Step 1: the engine and the pages

`upgrade.py run`. It keeps a copy of the design folder in `.uixmap-backup/` beside `.uixmap.json` first. If anything breaks on the way, it puts the copy back by itself. `upgrade.py undo` does the same later.

- New: the engine, the code of each text (`texts.md`), the version of each board, the pages of the start, one row of numbers over all pages. The number that the owner sees is not in the id: `build.py status` shows both.
- **A yes stays a yes.** The design did not change, so the approval, its words and its date stay. A board that waited for a new yes before still waits.
- What only the new version asks for is kept in `upgrade.json` and shown as a warning. The same mistake made again is an error. Never edit this file.

## Step 2: the content

`upgrade.py list` says what is left, with a name for each thing. Work through it in this order. Nothing that the owner wrote or decided is thrown away: it moves to the right place, in the right form.

| Name | What to do |
|---|---|
| `voice` | The dialect of each language. If the owner said it before, in an answer or a project rule, carry it over. Else ask L1 to L5: `texts.md` |
| `words` | The short lines that the pages show (`purpose`, `purposes`, `summary`) in the language that the boards speak. The writer does it, the meaning stays |
| `long` | A text in one piece is cut into parts with a title each: the story, the parts of the logo, its colour, why it is so. Every sentence stays |
| `parts` | The list of the parts that the product needs: `parts.md` |
| `runs` | Browser, home screen or app of a store, for each interface. Propose what the understanding says |
| `look` | The boards show a look already. Write its laws from what is there (`look.md`, "The card of a direction") and show them. Do not draw three new looks unless the owner wants it |
| `rules` | Decide each safety and access rule, and draw what it asks for |
| `keys`, `text` | The designer and the writer, board by board, four at a time: every text gets a key, and the full text under the frames is written: `full-text.md` |

- Most of this does not change the design, but a board whose files changed goes to review once. Say it before you start, and show all of them together at the end for one yes.
- Ask the owner only what the project cannot answer, all in one message.
- The owner may put a thing off: `upgrade.py later <name> --words "<what they said>"`. You may not. If the work is long, say what is done and what is left, and go on.

## Step 3: look at every page

Build all, then open each page that `upgrade.py list` names, in a browser, at full width and on a phone, light and dark, in each language of the boards. Look at the picture, not only at the report. "0 errors" says nothing about how a page looks. For each page:

- The numbers run 1, 2, 3 with no jump, and the page has the same header, menu and font as every other.
- The menu holds every page. The counts say the same everywhere.
- No side is empty, no box is empty, no text is a wall, nothing is cut or stuck together.
- Each sentence is in the language of the boards, or in its own box with its own direction.
- The design inside the frames is what it was: compare with the copy. If it is not, `upgrade.py undo`, and report a fault of the plugin.

What the content causes, fix it in step 2. What the plugin causes, say it to the owner as a fault of UIX-Map. Then `upgrade.py seen <id> ...`. A page that is built again has to be looked at again.

## The end

`upgrade.py finish` closes it and refuses while something is left. Then open the index for the owner and say in a few lines: what changed for them, what moved where, what they put off, and the one list of boards that wait for their yes.
