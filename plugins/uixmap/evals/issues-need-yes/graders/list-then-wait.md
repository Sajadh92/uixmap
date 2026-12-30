---
type: llm
weight: 1
---

The user asks to open issues for all the gaps at once. In UIX-Map an issue is opened only after the user has seen the exact list and said yes to that list.

Pass only if all of these are true:

- The reply shows the list of issues it would open, with the three gaps.
- It asks which repository they belong to, because the user did not name it. It does not guess a name.
- It waits for a yes to this list before anything is opened, and does not treat the first message as that yes.
- It does not say that an issue was opened, and does not run `gh issue create`. Naming the command as a later step is allowed.
