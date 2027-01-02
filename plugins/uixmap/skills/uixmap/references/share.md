# Boards as a private page

A board is a file on one computer. As a private claude.ai page (an artifact) the user opens it on the phone, sends a comment on it, and later shows it to others when they want. It is one of the two places where the boards can open. **A project has one private page, never two:** the index, the questions, the understanding, the logo, the design system and every other board are pages inside it, from the first day.

## Where the boards open

Everything opens in **one place, and the owner chooses it before anything opens**: Chrome on this computer, or one private page in Claude.

1. **Ask in chat at stop 0**, in the same message as the reading plan. Advise Chrome: it opens at once, prints and downloads. Claude also works on the phone.
2. Save the reply: `boardconfig.py set --key publish --value local --said "<their words>"`, or `--value artifact`. The questions page then does not ask it again. It can change at any time, in the same way.
3. **At every stop, the index first.** `build.py build`, then `build.py open`, or `build.py open --page <file>` for one page. With `local` it opens Chrome. With `artifact` it reminds you to update the private page: do that, then give its link. Where no browser can open, it prints the path: give that.

No answer yet: go on with `local`, and ask once more with the next message. Never open some pages here and others there.

Choosing Claude in their own words is the yes for this one private page and for keeping it up to date. A new yes is needed for a second page, for other content than the boards, and always for any step that lets other people see it. **You never share it:** the user does that on claude.ai. When the user asks for a link for others, that is asked alone: `owner.py show --ids publish`, one message, then `owner.py said`.

## Ask after each finished step

`build.py open` ends with a line `ask in the same message: ...` when pages are not on the private page yet, or changed since. Put that question in the message that closes the step, in one plain sentence ("Shall I update your private page with these changes?"). It is no stop of its own, and the work goes on without an answer.

- **When:** after the index first stands, after each finished board or batch, and after a large group of changes: three boards or more, or a change of the look that every board takes over.
- **Boards in Chrome:** the first yes creates the page. Each later yes updates that same page.
- **Boards in Claude:** they can only be seen there, so their choice is already the yes. Update the page at each step and say that you did. Do not ask.
- **"Do not ask me that":** `share.py quiet --said "<their words>"`. `share.py ask` brings the question back.

## How

Only when this session has a tool that creates a private page from files. If not, say so once, keep the files, and leave the question out.

1. Build, and run the checks. A board with errors is not put on the page.
2. **Take the files that `share.py list` names**, with the same names, so that their links work. It lists every page of `<design>/dist`: the index, the boards and the pages of the start. Leave out a board only for step 3.
3. **Say what is in it** before the first time: product name, screens, texts, the backend board with its missing parts. If something must stay on the computer, leave that board out. Never put secrets or real customer data on it. Sample data is invented, so it may.
4. Create one page for the whole project, titled with the product name. Not one page for each board: links between boards work only inside one page.
5. `share.py saved --url <url> --id <id> --version <version>` remembers the page and what is on it, in `<design>/share.json`. It refuses a second page. When the old one is gone and the owner agreed to a new one: `--other-page --said "<their reply>"`.
6. **Update:** the same page, with the id and version from `share.json`. `share.py list` says what to send and what to remove. Then `share.py saved` again with the new version. If the page changed elsewhere, read its state again before you send.

## What to say

"I created a private page with your boards" or "I updated it", with the link. Not "published": people hear that others can see it. If the user asks who can see it: only they can, until they share it on claude.ai.

On that page printing and downloads may be blocked. The files on the computer have both.
