# Backend

What the backend serves, what is missing, and how a missing part reaches the developers. Used in stage 4 (link the screens), in step 6 of the board skill (check a board) and in stage 10 (delivery).

Agents read and write lines. `backend.py` numbers, checks and renders them. You never edit a file it makes.

## 1. Files in `<design>/backend/`

| File | Who writes it |
|---|---|
| `api-map.lines.md`, `screens.lines.md`, `gaps.lines.md` | `uixmap-backend`, mode `link` |
| `opportunities.md`, `dynamicwhere-contract.md` | `uixmap-backend`, modes `map` and `contract` |
| `api-map.json`, `gaps.json`, `matrix.json`, `GAPS.md` | `backend.py` |
| `CONTRACT.md` | `backend.py contract`, only when there is no backend |
| `issues.json`, `issue-bodies/`, `issues.log.json` | `backend.py issues ...` |

## 2. Read the API

The answer D1 (`project.backend_access`) decides.

| Case | How it is read |
|---|---|
| Code in the project, or a path | Readers of the part `backend`, then `understanding.py check-reading`. Stage 1 did most of it: send readers only for what is still unread |
| Only an openapi file | Split it into line ranges, one reader for each range. Then `backend.py cover --file <path>` must exit 0. It names the lines nobody read |
| `none` | Nothing to read. Go to section 8 |

A file that was read in part is not read. Send a reader for the rest before the next step.

## 3. The three lines files

First send `uixmap:uixmap-backend` with `MODE: map` when `dynamicwhere.md` asks for it. Then send it again with `MODE: link`. One agent for all interfaces, because the files are shared.

Fields are divided by ` | `. The number of fields is fixed, and an empty one is `-`. Evidence has the forms of `reading.md`.

```
# uixmap-api v1
- <METHOD> <path> | <what it does> | in: <field:type, ...> | out: <field:type, ...> | roles: <a, b or any> | list: <search, sort, page or -> | <evidence>
```

```
# uixmap-screens v1
- <interface> | <screen id> | <need, a few words> | <METHOD path or -> | <field or -> | <status word> | <evidence or -> | <note or ->
```

```
# uixmap-gaps v1
- <key> | <what is missing> | <proposed METHOD path> | <field:type, ...> | <high|medium|low> | <interface>/<screen id>[, ...] | <why the user needs it> | <evidence that it is missing>
```

- `key` is a short name in small letters, like `accept-order`. It stays the same in every run, because the number of the gap belongs to it.
- A `missing` or `later` row names its gap in the note: `gap:accept-order`.
- Keep the line of every gap, open or closed. A line that disappears makes the gap `dropped`. Delete it only when the user gives the gap up.

Then run `backend.py compile`. A broken line stops it and nothing is written. Send the message back to the analyst. Then run `backend.py check`.

## 4. The status words

| Word | Meaning |
|---|---|
| `yes` | Served today |
| `partial` | Served in part. The note says what is not |
| `missing` | Not served. It has a gap |
| `later` | The owner put it off. It has a gap |
| `changed` | The backend serves the old design, and the design moved on |
| `done` | A gap that was closed |

No other word, and no translation in a file. `yes`, `partial`, `changed` and `done` name an endpoint of the api map.

The answer D2 (`project.ideal`) says what to do with a gap:

| D2 | On a board | Hand-over |
|---|---|---|
| `existing-only` | A `missing` or `later` element is an error once the board is `proposed`. Remove it from the design, or ask the user to change the answer | The gap stays in the list as a note |
| `ideal-gaps` | Allowed, and marked | `GAPS.md` |
| `ideal-issues` | Allowed, and marked | `GAPS.md`, and drafts of issues (section 7) |

## 5. On a board

The designer writes one row for each element in `elements` of `board.json`:

`{"screen":"list","element":"accept button","endpoint":"-","field":"gap:accept-order","backend":"missing"}`

With no field, the gap stands in `field`. There is no extra key.

A board that has a `missing`, `later`, `partial` or `changed` element carries this axis in `axes`:

`{"id":"api","label":"API","values":[{"id":"ideal","label":"Ideal"},{"id":"today","label":"API today"}]}`

- The labels are in the language of the review bar. The ids and their order stay.
- In the page, each such element has `data-el="<element name>"` and `data-when="api:ideal"`. The user then switches between the ideal screen and the screen the API can serve today.
- A simpler form for today may stand beside it with `data-when="api:today"`. The task must still be possible in it, or the board says that it is not.
- A board where all is `yes` or `done` has no such axis. A project with no backend has none either.

After the designer is done: `backend.py collect`, then `backend.py check --board <board>`.

| Code | What it means | What to do |
|---|---|---|
| K01 | A broken line, or a lines file is missing | Correct the line |
| K02 | An unknown status word | Use a word of section 4 |
| K03 | The endpoint is not in the api map, or the project has no backend | Correct the endpoint, or the status |
| K04 | `missing` or `later` with no gap | Name the gap, or write its line first |
| K05 | A gap with no screen or board | Say where it is needed |
| K06 | The evidence does not hold | Open the place and correct it |
| K07 | Not served, and D2 is `existing-only` | Remove it, or ask about the answer |
| K08 | The axis `api` is needed and absent, or there for nothing | Add or remove it. A warning means that `data-el` is missing |
| K09 | The compiled files are older than their sources | `backend.py collect`, or `backend.py compile` after a change in a lines file |

Board 90 shows the whole matrix, the gaps and the issues of all boards on one page. Its kind is `backend`, and it needs no page source.

## 6. When the backend gets better

1. Send a reader for the changed files. The analyst adds the new line to the api map. The line of the gap stays.
2. `backend.py compile`, then `backend.py gap close --n <number> --evidence <file>:<line>`. The place is where the code now serves it.
3. Set the element to `done` in each board the command names, with the endpoint. Add an entry to `log` and raise `version` in `boards.json`. Remove the axis if nothing else needs it.
4. Collect, build and check. An approved board goes back to review. Show it again.

A number is never used twice.

## 7. Issues, only after a yes

An issue is seen by other people and cannot be taken back quietly. An answer on the questions board is not a yes. Do the steps in this order.

1. `backend.py issues draft` writes one draft for each open gap that has no issue.
2. Ask the user which repository. It may be another one than this project. Save it: `backend.py issues repo --name <owner>/<name> --said "<the user's words>"`.
3. Look for similar issues, reading only: `gh issue list --repo <owner>/<name> --search "<words>"`. Save each hit: `backend.py issues similar --id G3 --url <url>`.
4. Show the full list with `backend.py issues status`: every title, the similar issues, the repository, how many, and "list <n>". Pin it with `owner.py show --ids issues`. It is asked alone, with nothing else in the message. **Stop.**
5. After a plain yes: `backend.py issues approve`. "Continue", "do not ask me" and a yes for an older list are refused. Do not look for a way around it. Only where no hook ran it needs `--words` with a sentence of the user that holds the number of the list.
6. `backend.py issues commands` prints one command for each draft. Exit code 3 means that the yes does not hold any more: show the list again.
7. Run them one by one. After each one: `backend.py issues record --id G3 --url <url>`. The address then stands in `GAPS.md` and on the boards.

A change of a title, a text or the repository makes a new list number, and the old yes ends. A yes covers the full list. If the user gives some gaps up, take them out of the design and out of `gaps.lines.md`, compile, make the drafts again and show the new list.

If `gh` is missing or not signed in, no issue is opened. `GAPS.md` is the hand-over. Say so. If `gh` refuses a label, tell the user and do not create it yourself.

## 8. A project with no backend

- Every element is `missing`, with a proposed endpoint and its gap in the row. The analyst writes the gaps from the screens.
- `backend.py contract` writes `CONTRACT.md`: the proposed endpoints for each screen, with fields and types.
- Say in the project note of each board that every link to the backend is a proposal. The words are "proposed, not built".
- No drafts of issues, unless the user asks for them and names a repository.

## 9. Delivery

Give the user, in short lines: how many elements have each status, the open gaps with high priority first, the file to hand over, the issues that were opened with their addresses, the token files in `dist/tokens/`, and what was not checked.
