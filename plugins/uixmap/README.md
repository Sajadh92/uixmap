# UIX-Map: UI/UX Design Boards

Powered by [Jamkhana LLC](https://jamkhana.com)

**Claude studies your product first, then designs it as boards that live in your repository as code.**

UIX-Map makes the design of a whole product: brand, design system, menus, page boards, texts and flows. Each board is one HTML file. It opens in a browser without a network, and shows the design in every language, theme, screen size and state you chose. Colours, type and spacing come from one set of token files, so one change reaches every board.

[What is new in each version](https://uixmap.com/changes/) · [The library, the rules and a whole project to open](https://uixmap.com)

## Our own suggestions

**UIX-Map may suggest two other free products that we make ourselves.** The questions page asks once if you want [Abo Fles](https://abofles.com), our plugin that picks the model for each agent. The answer "no" is chosen for you. When your backend is C#, or you ask for it, Claude may also suggest [DynamicWhere.ex](https://doc.dynamicwhere.com), our library for filters, search and tables.

These are suggestions only. UIX-Map never installs them or anything else, and Claude gets no line to install them with. If you want one, you add it yourself from its own page. Everything here works without them.

بالعربية: قد تقترح UIX-Map منتجين مجانيين آخرين من صنعنا: Abo Fles وDynamicWhere.ex. هذا اقتراح فقط، ولا تثبّت الإضافة شيئا أبدا. إن أردت أحدهما فأضفه بنفسك من صفحته، وكل شيء هنا يعمل من دونهما.

## Who it is for

Product owners, designers and developers who want a complete, checked design before the code is written, or a clear map of a product that already exists. It is made for software: web, mobile and desktop.

## Install

In Claude Code:

```
/plugin install uixmap-ui-ux-design-boards
```

Or add it from [its page on Claude Marketplace](https://claude.ai/plugins/id/5e2e771e-1b68-45c0-a55d-be42d81f4a96%40anthropic-plugin-directory).

Then restart Claude Code or the Claude app: a session that was open before the install does not see the plugin.

## Try it

- "Make the design boards for this project."
- "Continue the UIX-Map boards."
- "Build the login board."
- "Change the main colour to #0b6e4f and show me what it affects."

Or call a skill by name: `/uixmap:uixmap`, `/uixmap:uixmap-board`, `/uixmap:uixmap-settings`.

## How it works

1. **Understand.** Agents read your project, or ask you if there is no code yet. Each fact names its file and line. A second agent checks them.
2. **You approve the understanding.** No design board is built before that. Right after it you see one screen as a first draft.
3. **Ask.** The open questions come on one page, shortest first. Each has a proposal with its reason. You choose or write your own answer, then paste the result back.
4. **Choose the look.** At least three directions are drawn on one real screen of your product, with every form control. You take one, or ask for a mix and see it drawn before you say yes. No two products get the same look from a template.
5. **Build.** Boards are built in order, from the brand and the design system to the pages. A part that a page needs is drawn on the components board first, so every page uses the same one.
6. **Check.** Scripts and the board itself measure contrast, missing texts, sizes, loose values, covered controls and states that look the same. One agent reviews the board against its rules, and another one looks at real pictures of it, its frame and your design, finds what is wrong and has it corrected. You choose how many rounds it may take before you see the board.
7. **You approve each board.** Any plain yes is enough. If its source changes later, the approval no longer counts.

## Bring what you have

- **A sketch.** Upload a photo of a drawing on paper. Claude says what it read in it, then draws it twice: close to yours, and improved.
- **A finished design.** Boards made elsewhere, a product that runs or only its front-end code, a Figma file, or pictures. You see a list of everything that was found and where it goes. One board moves first, and you see it beside the original. The original is only read, and an improvement is a proposal until you say yes. Figma needs a Figma connector in Claude, or an export as pictures.
- **A project of an older UIX-Map.** You read what you gain and what changes in your own boards, then you choose: upgrade, or stay on the version that built it and work on. The upgrade is tried on a copy first, your approvals stay, and one command takes it back.

## What a board shows

- **The index** lists every board with its number, purpose, status and the time of your yes. It also holds the pages of the start: what was understood, what you chose, the looks and the rules. It counts what the rules gave your project, for the whole project and for each board.
- **Devices** have the real size of current models. A phone shows its status bar, the island, the bars of the browser, the home line and the keyboard, upright and turned, and your page gets the room between them.
- **Any device opens large**, to press through the screen, zoom and turn it.
- **Every text** has a short code. Take the texts of one board or of all as a CSV file, let a person correct them, and bring them back.
- **The full text** under the screens says what each part is and why. Filters bring you to a topic, and "see it on the screen" draws a border around the exact part.
- **The footer** says "Powered by UIX-Map" and links to the website and the component library. It is not an ad: it names the plugin that built the board. The links open only when you press them, and the board loads nothing.

## What is inside

| Part | What it does |
| --- | --- |
| 3 skills, 12 agents | Plan, read, move a finished design in, draw the look and follow its artistic idea through every part, design, write the words in the dialect you chose, review, change a setting |
| 712 design rules, 169 page and component recipes | Matched to your product by its users, tasks and risks. In English and Arabic |
| 20 starter components, 3 starter pages | Working keyboard use, right to left and dark theme. They must be redesigned for your product |
| The index of the component library | The names of more than 500 components and what each of the 22 styles fits. The components themselves are on [uixmap.com](https://uixmap.com): Claude reads there the ones you choose, as material to redesign for your product. This needs the internet |
| Exports | Tokens for CSS, Tailwind, Dart, Swift, Kotlin and JSON. Texts for developers. PDF of a board |

## What it runs, sends and changes

- **Runs:** Python 3.9 or newer, standard library only. If Python is missing, the hooks do nothing and the boards cannot be built. The PDF export and the pictures for the reviewers (`pictures.py`) start a Chrome, Chromium or Edge you already have, out of sight, with an empty profile that is deleted afterwards and with the network closed. They open only the built boards of your project. The token check uses Node, Swift, Dart or Kotlin tools only if they are installed.
- **Permission:** the scripts run as `python3` commands, so Claude Code may ask you before each one. To allow only the scripts of this plugin, add one rule with `/permissions`, with your own home folder: `Bash(python3 "/Users/you/.claude/plugins/cache/anthropic-plugin-directory/uixmap-ui-ux-design-boards/*)`. When you try the plugin from a folder with `--plugin-dir`, write that folder instead: `Bash(python3 "/path/to/uixmap/*)`. Inside a settings file, write each `"` of the rule as `\"`. When your reply is not a clear yes, a hook still asks you once in a window.
- **Opens:** the first question is where your boards open: in your own browser, or on a private page. `build.py open` starts that browser with the index, and does nothing else.
- **Hooks:** they work only in a project that has a UIX-Map design folder. They mark changed boards, build and check them when Claude stops, and check that an approval of the understanding, a board, a rule, an exception or an issue list rests on a yes that you wrote. This guards against accidents. It is not a security boundary.
- **Your replies:** so that a plain "ok" is enough, a hook keeps the messages you write in such a project, and the list you were shown, in one file on your computer: `~/.claude/uixmap/owner-<number>.jsonl`. It holds the last 200 entries at most, 400 KB, and up to 4,000 letters of each message, and only your user account can read it. It is never sent anywhere and stands outside your project, so it does not get into your repository. An approval in the project holds a fingerprint and the time, not your words. To delete it, ask Claude or run `owner.py clear`.
- **Reads outside:** a backend, another product or a finished design in a folder beside your project is read only after you allow that folder (`scaffold.py source`). It is written in `.uixmap.json`, and nothing there is changed.
- **Changes:** files in the design folder of your project, a small `.uixmap.json` at its root, and the folder you name for an export. The hooks and the build refuse to write through links that lead outside it.
- **Sends:** the scripts and hooks collect no data. No script and no hook makes a network request, and none of them fetches or installs anything. The pictures for the reviewers talk to the browser on your own computer only. The plugin needs no account or key. Claude itself may open web pages with its own web tool, which follows your permissions: the parts of the component library that you chose and a picture of a finished sample board to compare yours with, both on uixmap.com, and official pages to check a library, a font, an icon set or a native name, and the DynamicWhere.ex site when a project uses that library or its ideas. It reads a part there as a reference and runs nothing from it. Such a request holds only the address of the page. A font that your design needs is a file you add, or one that Claude fetches from the address it shows you, after your yes to that file. As in any Claude session, what Claude reads goes to your model provider.
- **Your rules:** when your project has rules of its own, their number at the top of the index opens a page where you can offer them to our library, if you want. You choose them, read and change the text that is sent, and a link opens a new issue on GitHub with that text in it. The issue is public. Nothing is sent before you press Create there, with your own account. The text holds the rule, its reason and where it fits, and the name of your project is taken out. Look for other private names yourself.
- **Private page:** if you say yes, Claude puts the boards on one private claude.ai page, so that you can open them on your phone. Only you see it until you share it yourself. The page with the drawn looks may load Google Fonts. Boards load nothing.
- **Issues:** it writes drafts only. Opening them needs your yes to that exact list, asked alone.
- **Cost:** reading a large project uses several agents and many tokens. So do the review rounds of a board: you choose how many in the first questions, two if you say nothing.

## Limits

- The parts of the component library and the pictures of the sample project need the internet. When uixmap.com cannot be opened, Claude says so and goes on without them: everything else works offline.
- The checks find many faults, not all. A person should still review the result.
- Arabic and Kurdish texts need a native reader before release.
- It is tested on macOS. Windows and Linux are not tested yet.
- The design folder itself cannot be a link to another place.
- The boards carry their own font, made from IBM Plex Sans Arabic and named UIX Sans, so a board looks the same on every computer. The font is under the SIL Open Font License 1.1; its text is in `templates/engine/shell/font-license.txt`. It is only for the frame around your design, never for the design itself.
- Font and icon suggestions are not licence advice. Check each licence before you use one. A font with no confirmed licence stays out of the boards; `build.py preview` shows it in a file for your computer only.
- The bars of phones and browsers are drawn at their usual sizes. A real phone may differ by some pixels.

## More free plugins from us

This is our own promotion: we, [Jamkhana LLC](https://jamkhana.com), make these two as well. Each one works alone, and you do not need them here.

- **[Abo Fles](https://abofles.com)** picks the model and effort for every Claude Code subagent, and ends the task with a receipt in real tokens and dollars. For anyone who runs agents. [On Claude Marketplace](https://claude.com/marketplace/plugins/abo-fles)
- **[DynamicWhere.ex](https://doc.dynamicwhere.com)** is a .NET library that turns a JSON filter into an Entity Framework Core query, and its plugin gives Claude the full reference. For ASP.NET Core and EF Core projects. [On Claude Marketplace](https://claude.com/marketplace/plugins/dynamicwhere-ex)

If Abo Fles is installed, UIX-Map can use its reviewers. If your product uses DynamicWhere.ex, UIX-Map can show which of its features fit your screens. For its full reference without that plugin, save [its page for language models](https://doc.dynamicwhere.com/llms.txt) as `backend/llms.txt` in your design folder.

## Credits

The rules are written in our own words, with links to the public guidance behind them. See [SOURCES.md](SOURCES.md).

MIT license. Published by [Jamkhana LLC](https://jamkhana.com). Not made or endorsed by Anthropic or by the owners of the sources.
