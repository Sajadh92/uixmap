# board.config.json

Where the answers live, how one changes, and what a change does. Read this in stage 3 after the parse, and for every change of a setting.

Do not edit the file by hand. `boardconfig.py` writes it, keeps the history and works out the effect.

## Three layers in one file

| Layer | Keys | Who reads it |
|---|---|---|
| Engine | `project`, `langs`, `themes`, `systemTheme`, `chrome`, `checks`, `demo` | `build.py`, `check.py` |
| Facets | `interfaces.<id>.input`, `screen`, `host`, `lang`, and `project.lang` | `rules.py`, to match rules |
| Answers | `answers.project.<key>`, `answers.interfaces.<id>.<key>` | You and the agents |

The first two layers are worked out from the answers. A facet with no answer yet is `"unknown"`. An empty list is a real answer.

`demo` stays `false`. A demo skips the approval gate.

## One answer

```json
"colour":{"value":"custom","detail":{"hex":"#0a7d4f"},"source":"user","q":"B2","said":"...","rev":4}
```

| Field | Meaning |
|---|---|
| `value` | An option key, a list of keys, or `custom` with `detail` |
| `source` | `user`: chosen or typed. `auto`: our proposal, left as it was. `detected`: clear from the project, not asked |
| `q` | The question it came from |
| `evidence` | Where the project shows it |
| `said` | The user's words, unchanged |
| `waiver` | An exception: the id from `rules.py waiver add` and what you advised |
| `rev` | The version of the answers that last changed it |

`answers.unanswered` lists questions with no answer. `answers.pending` lists free text that is not a value yet. Nothing is filled in silently. If a board needs a missing answer, ask it.

Keys for the project: `styles` (up to three that the user likes), `logo`, `colour`, `fonts`, `icons`, `themes`, `languages`, `backend_access`, `ideal`, `query`, `design_system`, `rules_review`, `review_rounds`, `better_design`, `abofles`, `bar_language`, `publish`.

Keys for each interface: `style`, `density`, `screens`, `platform`, `tech`, `views`, `motion`, and `languages` when one interface differs.

## Commands

| Need | Command |
|---|---|
| Save a parsed paste | `boardconfig.py apply --answers <json>` |
| See the answers | `boardconfig.py show [--interface <id>]` |
| Change one | `boardconfig.py set --key <key> [--interface <id>] --value <value> --said "<words>"` |
| Try first | the same with `--dry-run` |
| Ask what a change does | `boardconfig.py effect --key <key> --value <value>` |
| Effects for a settings board | `boardconfig.py effect --all --preview` |
| Take from another project | `boardconfig.py import --from <file>` |

- `apply` does not replace the user's own choice with a proposal from an older board.
- An unanswered question never removes a value.
- Every change adds one line to `understanding/answers/history.jsonl`.

## An answer is a direction, not a number

"Medium density" does not say how high a row is. You choose the height for this product, its users and its devices, write the reason, and save it as a token. All boards then use the token. The same holds for type sizes, spaces, corners, motion times and page sizes.

## Exceptions

When the user insists on something you advised against:

1. Say what breaks and for whom, and what you advise.
2. Record the user's words: `rules.py waiver add --kind against-advice ...`, or `--kind break` when a core, safety or WCAG rule breaks. The steps are in `project-rules.md`.
3. Save the answer with `--waiver <W-n> --advice "<text>"`.

The boards show the exception. It is never hidden and never copied to another project.

## Effect of a change

The script prints it. This table helps you explain it.

| Key | Change | What runs again | Rebuilt | Approved boards that need review |
|---|---|---|---|---|
| `colour` | any | tokens | all | all |
| `logo` | any | build | all | brand boards, and boards that need one |
| `fonts` | any | tokens, font check | all | all |
| `icons` | any | build | all | all |
| `themes` | added | tokens, frames | all | all |
| `themes` | removed | frames | all | all |
| `languages` | added | texts, font check | all | all, and the check fails until the texts are there |
| `languages` | removed | frames | all | all |
| `screens` | added or removed | frames, rules | the interface | all of the interface |
| `style`, `density`, `motion` | any | tokens | all | all: every interface shares the tokens |
| `platform`, `tech` | any | frames, rules | the interface | all of the interface |
| `views` | any | build | the interface | its screen boards |
| `backend_access`, `ideal`, `query` | any | backend map | all | screen boards |
| `design_system` | any | tokens | all | all |
| `bar_language` | any | build | all | none |
| `styles`, `rules_review`, `review_rounds`, helpers, `publish` | any | nothing | nothing | none |

After a new `style`, also ask whether the chosen look still fits (`look.md`): the look is not changed by itself.

"All of the interface" includes the shared boards. A board that needs a changed board goes back to review with it. An approval belongs to the exact content the user saw, so a new colour or one language less also needs a new look.

What the action names mean:

| Action | What you do |
|---|---|
| `tokens` | A new brand colour: `tokens.py derive --brand "#rrggbb" --force`. It makes the ramps and the button colours again, and prints a note for each pick that was changed by hand. Such a pick stays as it is: show it to the user. `--button brand` or `--button deep` answers how a light brand colour is used on the button. For any other change `build.py build` is enough |
| `frames` | Add or remove frames. Design the new ones, do not only stretch the old |
| `strings` | Write the missing texts in the new language, and add its `family` and `leading` to tokens/type.json: a font that covers its letters and a line height that fits them |
| `glyphs` | Check each font file for that language with `glyphs.py check` |
| `rematch` | Run `rules.py match` again and decide the new rules |
| `backend` | Work out the backend map again |
| `build` | `build.py build` |

The effect is a forecast. After the build, `build.py status` shows what really needs review. Only a new yes of the user clears it.

## Import

An import only makes proposals for the questions board. It never skips the understanding or an approval. Check imported things like anything the user gives.

| From | How |
|---|---|
| Another project's `board.config.json` | `boardconfig.py import --from <file>` writes `understanding/import.json` |
| A tokens file or a design system | `uixmap-reader` with `PART: import`, then the analyst writes proposals |
| A picture or screenshot | The same. The proposals are never preselected |
| Figma | You read it through a Figma connector, if one is connected, and save `reading/import-figma.md` in the report format with evidence `figma:<node-id>`. No connector: say so once and go on |

Then `questions.py new --import <file>` merges it. Where the import and the analyst differ, the imported value is recommended but not selected, and the reason names both.

Never imported: exceptions, approvals, the user's words, and the answers about helpers, issues and publishing. Answers of an interface that does not exist here are listed under `dropped`.

## Versions

`v` is the format of the file. If it is newer than the plugin knows, the script stops: tell the user to update the plugin. `answers.rev` goes up by one with every write.
