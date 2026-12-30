# Boards as a private page

A board is a file on one computer. As a private claude.ai page (an artifact) the user opens it on the phone, sends a comment on it, and later shows it to others when they want. Propose it: many users do not know that it is possible.

## When

1. **At the start.** The questions board asks it in its first round (F4, `project.publish`). The proposal is "yes". It is an external choice, so it is never chosen for the user.
2. **After the first thing that can be seen**, the directions of the look or the first board: with `artifact`, ask once in chat, for example "May I create a private page with the boards, and update it after each one?" With `auto` or no answer, propose it once here. With `local`, say nothing.
3. **After that yes**, keep the same page up to date after every batch. No new question. Say in one line what changed.

This yes is asked alone: `owner.py show --ids publish`, one message, and `owner.py said` before you create the page.

A new yes is needed for a second page, for other content than the boards, and always for any step that lets other people see it. **You never share it:** the user does that on claude.ai.

## How

Only when this session has a tool that creates a private page from files. If not, say so once, and keep the files.

1. Build, and run the checks. A board with errors is not put on the page.
2. **Choose the files** in `<design>/dist`: `index.html` and the board files, with the same names, so that their links work. `look.html` too, until the look is chosen. Leave out `questions*.html`, `tokens/`, and every file whose name starts with a dot.
3. **Say what is in it** before the first time: product name, screens, texts, the backend board with its missing parts. If something must stay on the computer, leave that board out. Never put secrets or real customer data on it. Sample data is invented, so it may.
4. Create one page for the whole project, titled with the product name. Not one page for each board: links between boards work only inside one page.
5. Save `<design>/share.json`: `{"v":1,"url":"...","id":"...","version":"...","date":"..."}`.
6. **Update:** the same page, with the id and version from `share.json`. Send only files that changed, and remove boards that were retired. If the page changed elsewhere, read its state again before you send.

## What to say

"I created a private page with your boards" or "I updated it", with the link. Not "published": people hear that others can see it. If the user asks who can see it: only they can, until they share it on claude.ai.

On that page printing and downloads may be blocked. The files on the computer have both.
