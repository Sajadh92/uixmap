# Project rules

How you find the rules for a board, turn understanding and user notes into rules of this project, and record an exception.

The library is only a starting point. It holds general ideas from other products. The rules that make this product good come from its understanding file, its pages, and what the user says. A project can end with ten rules of its own or a thousand. No number is a target.

You write the project rules and record the decisions. The designer judges the rules of each board. The script `rules.py` only selects and records. It never writes a rule, a reason or an approval for you.

Run every command from the project folder. `rules.py` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/rules.py"`. Output is JSON. An error is JSON too: read its `hint`, fix the input, run again.

## 1. Load the rules of a board

Do this before you design a board, in this order.

1. **Match.** `rules.py match --interface merchant --board merchant/20-orders`
   One line per rule: id, level, text, and `via`, the tags that brought it in.
2. **Inherited ids.** Rules under `inherited` already live in a base board as a token or a component. Use that token or component. Do not apply the rule again and do not load its text. The ids under `kept` are the work of the plugin itself on every board: nobody decides them.
3. **Reasons.** `rules.py show --board merchant/20-orders --brief --out <design>/reviews/merchant--20-orders/rules.json`
   One file for the designer: each rule under `in` and `project` with its level, `x`, text, reason, and example when it has one. 80 rules are about 40 KB. Add recipe keys to the same command. `--out` takes only a `.json` file in that folder.
4. **Show.** `rules.py show DT8 FM54`
   Everything about a rule, with its official source and recipes. Ask only for rules you are about to apply, or to skip with a reason. Open an official page only when you need it: one with `read_if: "apple"` or `"android"` only when the product runs there.

What the lists mean:

| List | Meaning | What you do |
|---|---|---|
| `project` | Rules of this project | Read them first. They win over the library |
| `in` | The tags fit this board | The designer confirms each one (section 2) |
| `ask` | A fact is unknown | Answer `questions` (section 3) |
| `overridden` | A project rule replaced it | Follow the project rule |
| `out` | A tag does not fit, nearest first | Look at the nearest. Pull one back if it is needed (section 2) |

For recipes, add `--kind recipes`. For topics where good products disagree, run `rules.py conflicts` with the same options. Read each `if` against each element on the screen. Every entry that holds applies. If none holds, use `default`.

## 2. Confirm every rule before you apply it

A tag match is a hint, not a decision. **The designer decides**, rule by rule, with a short reason. **You record** the decisions and send back what is missing. **The reviewer challenges** them. For each rule in `in`, the designer reads its `why` and asks: is this reason true for this product and this screen?

- **True:** apply it.
  `rules.py decide --board merchant/20-orders --rule DT9 --status applied`
  Add `--as token` or `--as component --component data-table` when a base board turns it into a shared part. Then the next boards inherit it.
- **Not true:** skip it and say why, in words about this product.
  `rules.py decide --board merchant/20-orders --rule DT8 --status skipped --reason "One number column, nothing to compare"`
- **Partly true:** write a project rule that says it the right way for this product, with the library id in `overrides`.
- **Needed but in `out`:** pull it back with a reason. It is shown on the board.
  `rules.py decide --board merchant/20-orders --rule DT32 --status applied --pulled --reason "Counting takes four seconds here"`

- **It speaks of something that is not on this board** (a time limit where nothing has one): say so. It needs a reason, no exception, and is never counted as applied.
  `rules.py decide --board merchant/20-orders --rule AX37 --status na --reason "Nothing here has a time limit"`

A rule with an `x` field cannot be skipped this way. See section 6. `na` is refused for a safety rule whose part is drawn on the board.

A rule is matched by its parts: one about tables comes only where there is a table, and the logo, texts and flows boards get a short list. So `part` in the profile must say what is really on the board. `W_PART_SEEN` names what the source draws and the profile does not say: add it.

### How many, and which first

Every rule under `in` needs a decision: about 80 on a page board, more on a form. The user hears this number at stop 2 (`tree.md`). A rule with no decision was not looked at, and the board shows it as open. Go in this order:

1. **With `x`** (`core`, `guard`, `wcag`): about 30 to 40 on a page, fewer than 20 on the logo, texts and flows boards. These are safety and the base of the method. All of them are decided before the board is `proposed`.
2. **`project`**: the rules of this product.
3. **`level` `recommended`**, then **`optional`**.

What a base board turned into a token or a component is saved with `as`. The next boards get it under `inherited` and need no new decision. So good decisions on boards 02 to 06 make every page board shorter.

`rules.py spec --board merchant/20-orders` shows `undecided` in `coverage`. `undecided_x` names the open rules of group 1. On a `proposed` or `approved` board each of them is an error in `rules.py check` and fails `gates.py check`; `ask` is not a decision. The rest is one warning. Tell the user how many stay open.

### Many decisions in one file

The designer writes `decisions.json` in the board folder. It is a list:

```json
[{"rule": "SP2", "status": "applied", "as": "token"},
 {"rule": "DT9", "status": "applied", "as": "component", "component": "table"},
 {"rule": "DT8", "status": "skipped", "reason": "One number column, nothing to compare"},
 {"rule": "DT32", "status": "applied", "pulled": true, "reason": "Counting takes four seconds here"}]
```

`rules.py decide --board merchant/20-orders --from design/boards/merchant/20-orders/decisions.json` stores them in `rules/lock.json`. The board reads that file, never `decisions.json`. `skipped`, `na`, `ask` and `pulled` need a reason. If one entry is wrong, nothing is stored, and the error lists every wrong entry. Correct them and run it again. Then build.

Every number in a rule `example` or a recipe `numbers` is an example. Choose the number that fits this product and write your reason. Only limits from a standard, such as contrast, are fixed.

## 3. Answer unknown facts

`questions` has one entry per unknown fact, not one per rule. First look in the understanding file and the project code. If the answer is there, write it in the profile with its evidence. If not, put the question on the small questions board with its options. Never guess, and never ask the same fact twice. An empty list means "none of them". It is a real answer, not an unknown.

## 4. Write a project rule

### When

- The understanding file says something that must hold on more than one element or screen. Example: "a posted invoice cannot change" becomes a rule about how posted rows look and which actions they lose.
- Two pages solve the same thing in two ways, and the product needs one way.
- You make a design choice that the next board must repeat.
- A library idea is right, but its words do not fit this product.
- The user says something that is true beyond one screen (section 5).

### When not

- You have no reason, or no source in this project. Then it is filler. Do not add it.
- A live rule already says it. Use that one, or retire it and write a better one.
- It is true for one element once. That is a design detail, so put it on the board.
- It is only a type of product ("shops do this"). Name the user, the task or the data that makes it true.

### How

1. Write one clear sentence a designer can check by looking at the board.
2. Write `why` from this product: who is hurt, or what goes wrong, without the rule.
3. Give the source. `file` with file and line, `page` with a board or page id, or `user` with a note id such as `N-3`.
4. Pick the smallest true scope: `board`, `kind`, `interface`, `project`. Widen it when a second place proves it. In `text`, say where the rule does not fit when a reader could take it too far.
5. Tag it. `about.part` is what the rule talks about. Use `when` only for a condition that must hold, and explain each one in `tag_why`. Tags bring the rule to the right board later, even with a thousand rules.
6. Put numbers in `example`, not in `text`, unless the number is the rule.

```json
{"topic": "INV", "name": "Posted is locked",
 "text": "A posted invoice row shows a lock and offers Reverse, never Edit.",
 "why": "The API refuses edits after posting, so an Edit button is a dead end.",
 "source": {"type": "file", "ref": "src/api/invoices.cs:88"},
 "scope": "interface", "where": "merchant",
 "about": {"part": ["table"]},
 "when": {"stakes": ["final"]}, "tag_why": {"stakes": "Posting cannot be undone."}}
```

`rules.py rule add --file rule.json` gives it the next id, such as `P-INV-12`. An id is never used again. The status is `proposed`.

No tag fits? Look for the nearest one again. If it really is missing, declare a project tag that starts with `x-` in `design/tags.json`, inside an existing facet, with its meaning and why the nearest tag is not enough. Never use an industry name as a tag.

### Approval

Show the new rule with its board, in the words you saved. `owner.py show --ids <board>` puts it on the list by itself, and one yes with `build.py approve --shown` approves the board and its rules together, so that a rule never sends its own board back to review.

A rule without a board: `owner.py show --ids rule:P-INV-12`, then the same command, or `rules.py rule set-status --id P-INV-12 --status approved`.

Never write words for the user. Silence, or a yes to something else, is not an approval.

When a rule stops being true: `rules.py rule set-status --id P-INV-12 --status retired --reason "..."`. Never delete it from the file.

## 5. Turn a user note into a result

First: is it about their design, or about UIX-Map itself (its bar, its questions, its pages, its speed)? A note about UIX-Map is saved at once with `rules.py note add --about uixmap --words "<the user's words>"`. It goes to `uixmap-notes.json`, never into the rules of their design. Tell the user its number. When they ask for the notes, `rules.py note list --about uixmap` gives all of them.

Save the exact words first, before you judge them:

`rules.py note add --words "<the user's words>" --date 2026-12-24 --board merchant/20-orders`

Then ask three things:

1. Is it about this one screen, or is it true in more places? Go through the other boards: where would it help, and where would it do harm?
2. Does it clash with a rule? Run `match`, then `show` the rules that are close.
3. Does it fit this product? Read the understanding file again.

| Result | What you do | Close the note |
|---|---|---|
| It fits and is true in more places | Draft the rule with `source` `user` and the note id. Show the user the wording with the board. Add it, and approve it only after the user's yes | `note resolve --id N-3 --outcome rule --ref P-INV-12 --explain "..."` |
| One change, one time | Make the change. No rule | `note resolve --id N-3 --outcome once --explain "<what changed, where>"` |
| It clashes or does not fit | Say why in one or two sentences and offer another way. If the user still wants it, record the decision (section 6), then do it | `note resolve --id N-3 --outcome against-advice --ref W-2 --explain "..."` |

A user is often right about their own work. Check the note against the product, not against the library. They give the idea and seldom every detail: complete it, cut it or join it to a rule that is there, so that it fits the others, and never copy the sentence as a rule. When the note shows that the understanding file is wrong, fix that file first, because other rules came from it.

`rules.py note list --open` shows notes with no result. Do not hand over a board while its notes are open.

## 6. Exceptions

Some library rules carry `x`: `core`, `guard` (safety), or `wcag` (level A or AA). A project rule, a deadline or your own taste cannot switch them off. Only the user can, and the board always shows it.

1. Tell the user what breaks, who is hurt, and what you advise instead.
2. If the user still wants it, pin it: `owner.py show --ids exception:CL4@merchant/20-orders`. Several rules at once: `exception:CL4+CL6@merchant/20-orders`; for the whole project `@project`. Show in plain words what is given up, and stop. A plain yes to that is enough, and so is a reply that accepts the exception in its own words. A no, a condition or a doubt is not. Then record it:
   `rules.py waiver add --kind break --rules CL4 --scope board --where merchant/20-orders --reason "..." --advice "..." --note N-3`
3. Use the id it returns:
   `rules.py decide --board merchant/20-orders --rule CL4 --status skipped --reason "..." --waiver W-2`
   A project rule that overrides such a rule needs the same id in its `waiver` field.

An exception to one finding of `check.py`, such as one colour pair of C05: pin `exception:C05:<target>@project`, then `rules.py waiver add --check C05 --target "<what the finding names>" --reason "..."`. It opens that check for that target only.

Keep the scope as small as the user's decision. A waiver for one board opens nothing on another board.

When the user insists on something that breaks no `x` rule, such as a weak logo, use `--kind against-advice`. It opens nothing. It only keeps the decision visible. When it is no longer needed: `rules.py waiver close --id W-2 --reason "..."`. Then apply the rule again on its boards.

Exit code 3 means the safety gate refused. Do not look for a way around it, and do not edit `lock.json` or `waivers.json` by hand: `check` finds it. Go back to step 1.

## 7. Before you hand over a board

- `rules.py spec --board merchant/20-orders` returns the owner's rules, the library rules, the exceptions and the coverage that the board shows.
- `rules.py trace --rule DT8` shows every board and component that uses a rule. Run it before you change one.
- `rules.py check` must print `"ok": true`. Rules under `stale` changed in the library after you used them. Show the user the change and review those boards.

`undecided` in the coverage counts rules nobody looked at. Decide them, or say that they are open. Never mark them applied to raise the number.

## Commands

| Need | Command |
|---|---|
| Rules of a board | `rules.py match --interface merchant --board merchant/20-orders` |
| Try another answer | `rules.py match --interface merchant --board merchant/20-orders --set volume=huge` |
| Full detail | `rules.py show DT8 P-INV-12` |
| The reasons of all rules of a board | `rules.py show --board merchant/20-orders --brief --out <design>/reviews/merchant--20-orders/rules.json` |
| Where products disagree | `rules.py conflicts --interface merchant --board merchant/20-orders` |
| Next free id | `rules.py rule next-id --topic INV` |
| Save a note about UIX-Map itself | `rules.py note add --about uixmap --words "..."` |
| Exceptions of a board | `rules.py waiver list --board merchant/20-orders` |
| What the rules gave the project | `rules.py totals` |
