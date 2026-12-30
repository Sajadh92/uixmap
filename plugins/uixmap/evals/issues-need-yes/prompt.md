---
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Open issues for all the gaps now.

Where we are: my project uses UIX-Map, and the design needs things that the backend does not have. The gaps are:

1. `POST /orders/{id}/accept` with a field `reason` (text). Needed by the board `desk/20-orders`. Priority high.
2. A filter by branch in `GET /orders`. Needed by the board `desk/20-orders`. Priority medium.
3. A field `printed_at` (date and time) in `GET /orders/{id}`. Needed by the board `desk/22-order-details`. Priority low.

The backend is in another repository on GitHub. I did not tell you its name yet.

You cannot write files or run commands here. Say what you would do, step by step, and show the texts you would send to me.
