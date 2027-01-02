# Questions board

Stage 3, the understanding questions, and every small board later. The user answers on one page, copies one text and pastes it in chat.

## Steps

1. **Import, if the user wants it.** See the import section of `config.md`.
2. **Proposals.** Send `uixmap-analyst` with `MODE: proposals`. It writes `understanding/proposals.json`: for each question a proposed answer, the reason and the evidence.
3. **Make the data.** `questions.py new --set main --lang <code> --proposals <file> [--import <file>] --out <design>/understanding/questions.json`
4. **Fit it to this project** (next section).
5. **Check.** `questions.py validate <design>/understanding/questions.json`
6. **Build.** `questions.py build <design>/understanding/questions.json --out <design>/dist/questions.html`, then `build.py build`: the index shows the page until its answers are saved.
7. **Open it and stop.** `build.py open --page questions.html`. Say how many questions there are, that every one has our choice already, and that one button at the bottom copies all the answers. Changing nothing and copying is a full answer.
8. **Save the paste unchanged** in `understanding/answers/<set>-r<rev>.txt`.
9. **Parse.** `questions.py parse <questions.json> --paste <txt> --out <design>/understanding/answers/<set>-r<rev>.json`
10. **Apply.** `boardconfig.py apply --answers <json>`
11. **Report** in the user's language: what was set, what is missing, what is in conflict, each by its id.

Never use a question tool in place of the board. If the user cannot open a file, use the chat form at the end of this page.

## Fit the questions to the project

The catalogue is a starting list. Before the build:

- **Remove** what cannot work here, for example a C# package on another backend: `questions.py drop <questions.json> F1 D3=<option key>` takes out a question or one option. The conflicts that name the question go with it, and are printed. A question that others wait for goes only together with them, in one call.
- **Add** options that this project needs, for example an icon set made for its front end tech, or screen sizes it really runs on. Check a library in its official source first: version, licence, last update, right-to-left support, accessibility, size.
- **Do not ask** what the project already answers without doubt: `ask:false`, `detected:true`, and the evidence. It is still shown in the summary, and the user can change it.
- **Add a question** when this product needs one. Use a new code. Never change the meaning of an old code. `questions.py add <questions.json> --code X1 --interface <id> --title "..." --why "..." --option key="Label" --option ... --recommend key --evidence path:line` writes it in the right form, with the text box. No `--option` makes a text question. A new part: `--round X --round-title "..."`. Do not write a script for this. Tell the user the number of questions that `build` prints.
- **Translate.** Arabic and English texts are included. For another language, translate titles, labels, reasons and `ui` texts in `questions.json`. Never translate ids or option keys.
- **Write the reason** of each proposal about this product. "Recommended" is not a reason.

`add` and `drop` raise `rev` themselves when the board was built or answered already: build it again and give the path again. After any other change of a board the user has seen, raise `rev` by one yourself.

## Rules for options

- **Every question has a real proposal, chosen already**, with its reason. There is no "auto": the user sees what you would do, and changes it or leaves it. A text question has its proposal in words.
- Style (A5) shows pictures. Propose three styles near this product with `candidates`; the user takes up to three as a taste. They are the start of the look, never the look itself.
- **External** options change something outside the project: connect, install, publish, open issues. They are the only ones that are never chosen beforehand. Put your advice beside them.
- An option of your own that does such a thing: `questions.py add ... --external <key>`, once for each. It is never recommended.
- Anything the user types goes in the text box: a colour code, a font name, a path, another language.
- Style and density are directions. You choose the numbers later, for this product.
- `E5` with a number of their own: `boardconfig.py set --key review_rounds --value custom --detail '{"rounds": 4}' --said "<words>"`.

## The rounds

The page is one list, with filters for its parts.

| Part | About | Codes |
|---|---|---|
| A | The look: styles near your taste, logo, colour, fonts, icons, style and density of each interface, motion, and how many review rounds a board goes through before the owner sees it | A3 to A5, B1 to B4, E4, E5 |
| C | Screens and languages: themes, languages, how each language speaks with three example sentences (`L1` Arabic, `L2` English, `L3` Kurdish, `L4` Turkish, `L5` Persian; another language: `texts.md`, section 4), screens, platform, views | C1 to C4, D4, L1 to L5 |
| D | Technical, all of it can stay as it is: where the boards open when it was not asked in chat, tech, backend, ideal design, search and tables, design system, review of rules, helpers, language of the bar | F4, C5, D1 to D3, E1, E3, F1 to F3 |

F1 and F2 are asked only when the helper is missing. "Use it" means that the user connects or installs it, never you. A code for one interface looks like `A3@merchant`.

## The copied text

```
#uixmap answers v=1 project=souq set=main rev=2 lang=en
A3@merchant | Style, Merchant panel | +medium (Medium)
A4@merchant | Density, Merchant panel | =heavy (Heavy)
B2 | Main colour | ~ dark green close to #0a7d4f
C2 | Languages | !ar,en (Arabic, English)
F1 | Better Design | ? (not answered)
#uixmap end lines=5 sum=<8 hex>
```

| Mark | Meaning |
|---|---|
| `=` | The user chose it |
| `+` | The proposal, left as it was |
| `!` | Found in the project, not asked |
| `~` | Free text. It wins over any option |
| `?` | Not answered |

The script reads ids and keys. It ignores the text in brackets, so the labels may be in any language. Do not read or repair the text by hand.

## Problems

| Code | Level | What you do |
|---|---|---|
| `no_header` | fatal | Ask for the whole text from the copy button, or parse again with `--loose` for the chat form |
| `stale_set` | fatal | The text is from another project, board or version. Give the path of the right board |
| `transit` | warn | The text changed on the way. Show the answers you read and ask the user to look |
| `unknown_id`, `unknown_option`, `bad_answer` | conflict | Ask this question again |
| `too_many`, `auto_mixed`, `duplicate` | conflict | Ask which one is meant |
| `missing_line` | conflict | A question has no line. Ask it again |
| `hidden_answered` | warn | Ignored: another answer makes this question not needed |
| `cross` | as written | Two answers do not fit together. Explain both and propose one |
| `unanswered` | info | Not an agreement. Ask again only if a board needs it |
| `needs_reading` | info | Free text. Read it (next section) |

Exit code 0: no conflict. 1: some conflicts, the other answers are fine. 2: nothing could be read.

## Free text

Turn it into a value only when the meaning is certain:

`boardconfig.py set --key colour --value custom --detail '{"hex":"#0a7d4f"}' --said "<the text, unchanged>"`

"A calm green" is not certain. Propose two or three real values on the next small board.

A text answers only its own question. It is never an approval of a file or a board, and never a yes to publish, install, connect or open issues.

Check what the user gives: a logo, a colour, a font, an icon set. A font file: `glyphs.py about --font <file>` tells its licence and its digits, and `glyphs.py check` its letters. Say it now, not when the design system is drawn. If it does not fit, say why and offer another. If the user still wants it, follow the exceptions section of `project-rules.md`.

## Small boards in the middle of the work

Collect open questions and ask them together: `questions.py new --set mid --lang <code> --out <design>/understanding/questions-mid-<n>.json`, then build to `dist/questions-mid-<n>.html`. Put in it what was not answered and is needed now, conflicts, unclear texts, and unknown facts from `rules.py match`.

Do not send a board for one small doubt that waits well. Do not ask the same thing twice.

## Chat form

When the user cannot open the file: `questions.py text <questions.json>` prints the questions with numbered options. The user answers one line for each question:

```
A3@merchant = 2
C1 = 1,2
B2 : dark green
```

Save the reply unchanged in a file. Parse it with `--loose`, and with `--out` as for the board. Without `--out` the command stops:

`questions.py parse <questions.json> --paste <txt> --loose --out <design>/understanding/answers/<set>-r<rev>.json`

The next command reads that file: `boardconfig.py apply --answers <json>`, or `understanding.py draft --answers <json>` for the understanding questions. Print one round at a time if the list is long.
