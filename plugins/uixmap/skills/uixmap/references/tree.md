# The board tree

How to turn an approved understanding file into the list of boards. Used in stage 5, before stop 2.

The tree comes from this product: its screens, its journeys, its roles. The numbers below give the order. They do not say that a product needs every board.

## Steps

1. Read the understanding file and the profile of each interface. List its screens and its main jobs.
2. Run `baseboards.py plan --interface <id>` for each interface. It proposes the base boards and writes nothing. Each row says:
   - `match`: every interface has it, or the profile has the tag it waits for
   - `ask`: the profile does not say, or only you can judge it. Look in the understanding file first
   - `no`: the profile says that it is not needed
3. Decide each `ask` with a reason. When the file does not answer, put the question on the next questions board.
4. Add the page boards from the screens and journeys (see below).
5. Add the boards the user did not think of, each with the reason for this product.
6. For each board, in the order of `needs`, run `scaffold.py board --id <interface>/<NN-slug> --title "<title>" --purpose "<one line>" --kind <kind> --needs <ids> --add`. It makes the folder and writes the entry into `boards.json` with the status `todo`. Many boards go in one command, `scaffold.py boards --from <file>`: a JSON list with `id`, `title`, `purpose`, `kind`, `needs` and `profile`. Do not write a script for it.
7. `purpose` is one line for the owner: what this board is for in this product. The map shows it on the card, and it leads the head of the board: say who uses the page and what they finish with it. With more than one language, add `titles` and `purposes`, an object with a text for each language. The index is there from the first day: do not add it.
8. `build.py build`, then `build.py open`. The user sees the tree on the map, at stop 2.

## The fixed numbers

| Number | Board | Place |
|---|---|---|
| 00 | Index: every board with its status. The engine draws it | shared |
| 01 | Logo: built also when a logo exists | shared |
| 02 | Design system: the one source of colour, type, space, motion | shared |
| 03 | Header: what stays while pages change | each interface |
| 04 | Menu: only when there is more than one place to go | each interface |
| 05 | Feedback: messages, loading, empty, error, no permission | each interface |
| 06 | Components: every shared part with all its states | each interface |
| 07 | Texts: every text in every language, and the voice | each interface |
| 08 | Flows: the main journeys, step by step | each interface |

## When the others are added

| Number | Board | Added when |
|---|---|---|
| 10 | Sign in, register, reset, confirm | people sign in to this interface |
| 11 | Account | the interface has an own place for the person. Its contract asks questions; it does not list screens |
| 20 | Pages that show records, one mother board and `20-NN` for each page | people look at, find or compare records |
| 30 | Create and update, one mother board and `30-NN` for each form | people add or change records |
| 40 | Update alone | the form for a change is really different |
| 50 | Special pages: legal, first steps, public errors | such pages exist |
| 90 | Backend: what serves each element and what is missing | there is a backend to link to |

Page numbers follow the order of the menu. The same page has the same number in 20 and in 30. Pages outside the menu come last.

## Rules

- **A number is used once.** `scaffold.py board` refuses a number that was used in the same interface, also by a retired board.
- **A board is retired, never deleted.** Set its status to `retired`. Its approval history stays readable.
- **`needs` is the order of work.** A board needs the boards it inherits from. Name only real needs, because a change in one of them sends the board back to review.
- **Shared boards.** Index, Logo and Design system are shared by all interfaces. When two interfaces look or work very differently, ask the user if one design system can serve both.
- **Create and update are one board** when the form is the same. Split them when the fields, the roles or the steps differ, or when the user asks.
- **A page with nothing to add or change** has no board 30. Write the reason in the understanding file.

## Products without records

A TV app, a kiosk, a game, a single page: do not force 20 and 30 on them. Take the main jobs of the understanding file. Give each journey its own page boards, numbered from 20 in the order in which people meet them. Boards 00 to 02 and 05 still hold. For 03 and 04, ask what the person uses to move: a remote, a finger, a keyboard, or nothing.

## Boards the user did not think of

Go through this list for each interface. Offer a board, or a state on an existing board, only with a reason from this product.

| Ask | Often forgotten |
|---|---|
| What does the product say when something works, fails or takes long? | confirm, toast, warning, progress |
| What is there on the first day, with no data at all? | first run, first item, sample data |
| What does each role see that another does not? | read only pages, no permission, asking for access |
| What happens with a weak or lost connection? | what still works, what waits, what was not sent |
| Does anybody print, export or send this? | print page, file name, header on paper |
| How does the work end? | sign out, end of a shift, handing over to another person |
| What happens to a thing that is gone? | deleted record, old link, closed account |
| Who gets a message outside the product? | e-mail, push, printed letter |
| What do people do when they are stuck? | help beside the field, contact, a way back |

## What stop 2 shows

In the user's language, in this order:

1. The settings that shape the tree, in a few lines.
2. Interfaces and roles.
3. The screens, one line each.
4. The tree: number, title, one line of purpose, what it needs. Mark what the plan proposed and what you added.
5. The boards the user did not think of, each with its reason.
6. What was left out, each with its reason.
7. The opportunity map, if there is one (`backend/opportunities.md`): the best new ideas first, then every useful feature with its screen, then how many were left out and why. The user can move an idea to another screen or drop it.
8. What the backend cannot serve yet.
9. The work and its cost: how many boards there are, and that a page board takes about 80 rule decisions, more on a form, with at least one designer and one reviewer. Tokens are not measured before the first board. After it, give the real number of `gates.py cost report --board <board>`, and ask if the user wants a limit (`gates.md`, section 6).

Then stop. The user accepts or changes the tree. This is not an approval of any board.

## After stop 2

For each board, in the order of `needs`:

1. The folder is there from step 6 above. For a board that the user added at stop 2, run the same command now.
2. `baseboards.py init --board <board> --base <base>` writes its cover file. For a page board, the base is `list-page` or `form-page` when one of them fits. A page like no other has no base, and no cover file.
3. The skill `uixmap-board` takes it from there.
