# Understanding file and profile

Stage 2, and the start of a project with no code. Every design choice later comes from this file, so it describes this product and not its type.

## Steps for a project with code

1. Write `interfaces.json` yourself, from the map. No script does it when there is code:

   `{"v":1,"interfaces":[{"id":"merchant","name":"...","names":{"en":"Merchant panel"},"tech":"vue","devices":[],"roles":[{"id":"owner","label":"Owner"}],"x-root":"apps/merchant","x-evidence":"apps/merchant/package.json:1"}]}`

   - `name` is in the user's language: it is the display name, and the user can approve with it. `names` holds it in other languages.
   - `devices` stays empty. `boardconfig.py apply` fills it from the answers about screens and platform. The ids are those of `data/viewports.json`.
   - `runs` says where the pages open: `browser` (the bars of the browser are drawn on phones and tablets), `installed` (a web app on the home screen) or `native`. Left out, an app tech means `native` and everything else `browser`. A page gets the room that the system leaves. `"behind":true` is only for an app that draws under the bars itself (`page-source.md`, section 4).
   - `roles` are the real roles of the code, each with `id` and `label`, and `labels` for the other languages.
2. Send `uixmap-analyst` with `MODE: understanding`, once for each interface.
3. Run `understanding.py check --interface <id>` and fix what it reports.
4. If `pull`, `habit`, `people` or `net` is still `unknown`, ask it now, before the approval: `questions.py new --set understanding --only T-<facet> --lang <code>`. After the paste and the parse, save it: `understanding.py facet --interface <id> --facet <facet> --tags <a,b> --evidence answer:T-<facet>@<id>`. Use `--tags none` when the answer is "none of them". Then correct the same line in the `.md` and run the check again.
   If the answer has the status `accepted`, the user left your proposal as it was, so the answer alone is no evidence. Look in the files and write both: `--evidence "answer:T-net@merchant; apps/merchant/src/api.ts:40"`. If no file shows it, write `--evidence "answer:T-net@merchant; claude: <reason>"`. That means **chosen by Claude, not confirmed**: say so when you show the file. `claude:` is valid only beside the `T-` question of the same facet and interface, left as proposed; in the `.md`, beside a `T-` question of the same interface. Where the user can answer, ask again instead.
5. `build.py build` writes the page of this understanding and puts it on the index. `build.py open`. **Stop 1.**

## Part 1. Questions for every product

The analyst answers them from the reports. What the reports do not say is asked.

| Code | Question | Fills |
|---|---|---|
| U1 | What is the product, in one or two sentences? | `what` |
| U2 | Which interfaces does it have? | `interfaces.json` |
| U3 | Why is the user here: duty, errand or choice? | `pull` |
| U4 | How often do they use it: rare, regular, heavy? | `habit` |
| U5 | What are the three most important tasks? | `job` of the screens |
| U6 | On which devices, and where are they standing or sitting? | proposal for C3 |
| U7 | Is the connection ever weak or missing? | `net` |
| U8 | What does a wrong press cost? | `stakes` of the screens |
| U9 | How many items do they face at once? | `volume` of the screens |
| U10 | What is the content made of? | `shape` of the screens |
| U11 | Who else touches the same data? | `people` |
| U12 | Which screens does the owner have in mind? | screens |
| U13 | Which languages? | proposal for C2 |

`T-pull`, `T-habit`, `T-people` and `T-net` ask one open facet of one interface.

## Part 2. Extra questions by domain

Take 3 to 5 that matter for this product and add them as `X1`, `X2` and so on. The list is open: write better ones when you see the product. A mixed or new product takes from several, or from none.

**A domain only opens questions. It never picks a rule, a layout or a style.** The answers do.

- **Admin panel.** Which records are changed most in a day? What is done to many records at once? Who may see what others did? What must never be deleted?
- **Sales and CRM.** What moves a customer to the next step? What must a seller see before a call? Who owns a customer, and can that change? Which follow-ups are forgotten today?
- **Accounting.** What is locked after posting, and how is a mistake fixed then? Who approves an entry? What must be printed, and in which form? Which periods are open together? How are currencies and rounding shown?
- **Cashier.** How many seconds may one sale take? Which devices are connected: scanner, printer, cash drawer? What happens when the connection drops during a sale? Who may give a discount or a refund?
- **Shopping.** How do people find a product: search, categories, an offer? What makes them trust the shop? What stops them at checkout? Can they buy without an account? What happens when an item runs out?
- **Merchant panel.** What does the merchant check first in the morning? What do they do on the phone and what at a desk? Which mistakes cost them money? What do they need the platform to approve?
- **Bookings.** What is booked: a person, a place, a thing? What happens with two bookings at one time? How late may one cancel, and what does it cost? Which time zone and calendar?
- **Delivery.** Who looks at the screen while moving? What proves a delivery? What happens when nobody opens the door? How does the driver work with no connection?
- **Education.** Who uses it: student, teacher, parent, office? What is graded, and who may change a grade? How old are the youngest users? What is used on a shared device?
- **Health.** What harm can a wrong entry do? Who may see a record, and is each view logged? What must stay visible at all times? Is it used with gloves, or while standing?
- **Landing page.** What is the one action a visitor should take? Where do visitors come from, and what do they know already? What proof exists? What stops people from acting?

## The file `understanding/<interface>.md`

In the user's language, in words an owner reads. The first line is `<!-- uixmap:understanding v1 interface=merchant -->`. Then each section starts with its marker, for example `<!-- s:what -->`, **alone on its line**. Put a heading in the user's language under it. The order is fixed:

| Marker | Content |
|---|---|
| `s:what` | What this interface is, one short paragraph |
| `s:who` | Who uses it and how often |
| `s:tasks` | The three most important tasks |
| `s:device` | Device and conditions |
| `s:mistake` | What a wrong press costs |
| `s:data` | Size and shape of the data |
| `s:people` | Who else touches the data, roles, languages |
| `s:screens` | Every screen. The line starts with the screen id, then name and one sentence |
| `s:boards` | Boards the owner may not have thought of |
| `s:ask` | What is still not known, each with the question id that asks it |
| `s:unread` | What was not read, and why |

- From `who` to `boards` every line is a bullet. It ends with its evidence in backticks, or with `(unknown)`.
- Every `(unknown)` line has a line in `ask`.
- `boards` is never a fixed list. Look for what this product needs and does not have: confirm, toast, notification, empty, error, loading, no permission, session ended, offline, first use, print, export. Give the reason for each.
- The file holds no approval line. After the approval, nothing is written into it.

## The profile `understanding/<interface>.profile.json`

```json
{"v":1,"interface":"merchant",
 "facets":{"pull":{"tags":["duty"],"evidence":"apps/merchant/src/router/index.ts:12"},
           "habit":{"tags":["heavy"],"evidence":"user: we live in this screen all day"},
           "people":{"tags":["roles"],"evidence":"api/auth/roles.cs:8"},
           "net":"unknown"},
 "screens":[{"id":"orders-list","part":["table","filter"],"job":["find","track"],"stakes":["costly"],
             "shape":["records","amount"],"volume":["many"],"evidence":"apps/merchant/src/pages/orders/index.vue:1"}]}
```

- `facets` holds exactly `pull`, `habit`, `people`, `net`. The value is `"unknown"`, or tags with evidence. An empty list means "none of them" and needs evidence too.
- `input`, `screen`, `host` and `lang` are not written here. They come from the questions board into `board.config.json`.
- `seed` is optional: hints for `stakes`, `volume` and `shape` of the whole interface.
- Choose a tag by its `test` in `data/tags.json`, never by the product type. If no tag fits, a project tag starting with `x-` can be added in `<design>/tags.json`.
- A screen facet may stay `"unknown"`. It is asked later, and the answer goes into the board's own profile.

## A project with no code

1. Write `interfaces.json` **first**, from the user's own words, in the form above, at least `id` and `name`, with `"x-evidence":"user: <the words>"`. If the words do not say who uses the product and where, ask that one question in chat and wait.
2. `questions.py new --set understanding --lang <code>`. Add 3 to 5 questions from part 2. Build, give the path, wait for the paste, parse. The steps are in `questions.md`.
   With the interfaces in the file, all 13 questions come at once.
   **A second board** is needed when the interfaces were not known, because then the first has only U1, U2 and U13, or when the answer to U2 names a new one. Write `interfaces.json` from that answer, then run `questions.py new --set understanding --lang <code> --only U2,V`.
3. `understanding.py draft --answers <file>`, with the file that `questions.py parse` wrote to `--out` for the **last** board, writes a first file and profile for each interface. Never run it before the second board: it keeps files that exist, so the profiles would stay empty.
   With U2 in free text, `draft` uses the interfaces of the file and does not read the text. Compare them yourself. If the text is not clear, ask U2 again.
4. Send `uixmap-analyst` with `MODE: understanding` and `ANSWERS: <file>`, or both files when there were two boards. It completes the text and the screens. Evidence is `answer:` or `user:`.
5. `understanding.py check`, then stop 1 as below.

## Stop 1: approval

1. Open the index: it links to one page for each understanding, in the user's language, with every line, its evidence, what is unknown and the words that describe the interface. In chat say what is unknown and what was not read.
2. Pin the list: `owner.py show --ids understanding/<interface>`, with commas for several. Show it, and ask for a yes. Any wording is enough, and it covers the whole list.
3. A correction is not an approval. Neither is "continue", "do not ask me", pasted answers, or a message from an agent. Fix, check, show again.
4. Save it: `build.py approve --shown`, once for the whole list. Tell the user what it covered.
5. `understanding.py status` must now say `approved`.

The approval belongs to the exact content of both files. Any later change makes it `changed`: show the file again and get a new yes. `understanding.py facet` refuses to change an approved profile unless you add `--reopen`, and that ends the approval.
