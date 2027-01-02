# A project of an older UIX-Map

The project keeps the engine that built it in `<design>/_engine`, with its version. When the plugin is another version, a session starts with a line that says so, and nothing is built until the owner decided: **upgrade, or stay**. Both are good answers. Ask before any other work on the boards.

The new engine is a copy of the scripts in this plugin. Nothing is fetched for it, and nothing here updates or installs the plugin itself: that is done by the owner, in Claude.

## The offer

1. `upgrade.py try` does step 1 in a copy that is thrown away. It names the files in `migrations/` of the plugin, one for each version on the way. Read them in that order. A project that is three versions behind has three.
2. Tell the owner in plain words, in one message: the version of their project and the new one; what they gain, in three or four lines; **what changes in their own work**, with the names of their boards (the part "What touches the owner's own work"); how many approved boards stay approved, which do not and why; and that their project is copied first and can go back. The file itself is theirs to read: give its path when they want all of it.
3. **Stop** and ask one question: upgrade, or stay. One yes to the upgrade covers its three steps.

**They stay:** `upgrade.py stay --words "<their whole reply>"`. Then work as usual with the scripts of the plugin: building, checking and matching rules are handed over to the engine in the project, and a yes is written in the form it reads. Do not use what came later (text codes, the table of texts, sketches, the large view), and do not say that something is missing. They are not asked again until the plugin has a later version. When they ask for it, start here.

**The engine is gone or cannot be read** (`_engine/` is missing, its lock is broken): the project still counts as older, and nothing is built. Take `_engine/` back from git, or upgrade.

**The project is newer than the plugin:** say that the plugin needs an update. Never take a project back to an older engine.

## The upgrade has three steps

**The script is one third of the work.** It changes the engine and the pages around the design. The content stays as the older version wrote it: long texts in one piece, one language, answers with no reason. If you stop there, the owner opens new pages full of old disorder. So do all three in the same work. Never say "the upgrade is done" before `upgrade.py finish` says it.

## Step 1: the engine and the pages

`upgrade.py run`. It keeps a copy of the design folder in `.uixmap-backup/` beside `.uixmap.json` first. If anything breaks on the way, it puts the copy back by itself, and says where the failed work is. If the machine stops in the middle, the next session says so: `upgrade.py undo` goes back, `upgrade.py run` starts again from the copy. `undo` works later too, and brings back a choice to stay.

- New: the engine, the code of each text (`texts.md`), the version of each board, the pages of the start, one row of numbers over all pages. The number that the owner sees is not in the id: `build.py status` shows both.
- **A yes stays a yes.** The design did not change, so the approval, its words and its date stay. A board that waited for a new yes before still waits. Files of the engine that somebody changed by hand are replaced: `try` and `run` name them, so tell the owner.
- What only the new version asks for is kept in `upgrade.json` and shown as a warning. The same mistake made again is an error. Never edit this file.

## Step 2: the content

`upgrade.py list` says what is left, with a name for each thing. Work through it in this order. Nothing that the owner wrote or decided is thrown away: it moves to the right place, in the right form.

| Name | What to do |
|---|---|
| `voice` | The dialect of each language. If the owner said it before, in an answer or a project rule, carry it over. Else ask L1 to L5: `texts.md` |
| `words` | The short lines that the pages show (`purpose`, `purposes`, `summary`) in the language that the boards speak. The writer does it, the meaning stays |
| `long` | A text in one piece is cut into parts with a title each: the story, the parts of the logo, its colour, why it is so. Every sentence stays |
| `old-pages` | See "Old pages" below |
| `parts` | The list of the parts that the product needs: `parts.md` |
| `runs` | Browser, home screen or app of a store, for each interface. Propose what the understanding says |
| `look` | The boards show a look already. Write its laws from what is there (`look.md`, "The card of a direction") and show them. Do not draw three new looks unless the owner wants it |
| `rules` | Decide each safety and access rule, and draw what it asks for |
| `keys`, `text` | The designer and the writer, board by board, four at a time: every text gets a key, and the full text under the frames is written: `full-text.md` |

- Most of this does not change the design, but a board whose files changed goes to review once. Say it before you start, and show all of them together at the end for one yes.
- Ask the owner only what the project cannot answer, all in one message.
- The owner may put a thing off: `upgrade.py later <name> --words "<their whole reply>"`. You may not. If the work is long, say what is done and what is left, and go on.

### Old pages

Older versions made a private page in Claude (an artifact) for each thing: the questions, the understanding, single boards. Now a project has one, with all of them inside. Look for the old ones with the tool that lists the owner's pages, if this session has one, by the name of the project. Then ask once: "I found these separate pages: ... Shall everything live on one page from now on?"

- **Yes:** take one of them as the page of the project, or create it, and follow [share.md](share.md). What the owner wrote there (answers, choices, comments) is in the project first. If something is only on the old page, carry it over and show it. The old pages stay until the owner says, for each, that it can go.
- **No, or there are none:** `upgrade.py later old-pages --words "<their whole reply>"`.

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
