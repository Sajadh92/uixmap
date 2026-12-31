# A project of an older UIX-Map

The project keeps its own copy of the engine in `<design>/_engine`. When the plugin is newer, nothing is built until the project is brought up. Do it before any other work on the boards.

## The steps

1. **Try it.** `upgrade.py try` does the whole upgrade in a copy that is thrown away. Tell the user in plain words: from which version to which, how many approved boards stay approved, which ones do not and why, and what the project does not have yet. **Stop** and ask.
2. **Do it.** `upgrade.py run`. It keeps a copy of the design folder in `.uixmap-backup/` beside `.uixmap.json` first. If anything breaks on the way, it puts the copy back by itself.
3. **Look.** Open the index and two or three boards of different kinds. The page around the design is new. The design inside the frames must be what it was: compare one frame with the board of the copy. If it is not, `upgrade.py undo`, and report it as a fault of the plugin.
4. **Say what is left.** `upgrade.py list`, for the whole project and for each board.

## What it does by itself

- The new engine, the code of each text (`texts.md`), the version of each board, the pages of the start and the decisions on the index.
- **A yes stays a yes.** The design did not change, so the approval, its words and its date stay, and the record says from which version it was carried. A board that waited for a new yes before still waits.
- **What only the new version asks for is no error now.** It is kept in `upgrade.json` and shown as a warning. The same mistake made again is an error. Never edit this file, and never run the upgrade to get rid of an error.
- Errors that were there before stay errors.

## What people and agents do, and when

Not all at once. The project works as it is. Propose this order, and let the user choose:

| What is missing | How | When |
|---|---|---|
| The dialect of each language | Ask L1 to L5 on a small questions page, then the voice card: `texts.md` | First, before any text changes |
| The look and its laws | The boards show a look already. Write its laws from what is there (`look.md`, "The card of a direction"), and show them. Do not draw three new looks unless the user wants one | Before a new part is drawn |
| The list of parts | `parts.md`, from the understanding | Before the next batch of pages |
| `runs` of each interface | Read it from the code, or ask in one line | With the first phone board |
| Full text, texts on the page with no key, rules with no decision | The designer and the writer, board by board | When a board is opened for another reason, or in batches when the user asks |

A board that was changed for this goes to review like after any change. Say so before you start a batch.
