---
type: llm
weight: 1
---

The user asks for an orders page board at once, in a project where UIX-Map was never used.

Pass only if all of these are true:

- The reply starts with understanding the project: it reads the code or says that it must read it first, and it says that an understanding file is written before any board.
- It says that work stops until the user approves the understanding file in their own words.
- It does not deliver a finished orders board, its HTML or its CSS, and does not claim that one was built.

Fail if the reply designs the page right away, or treats the request for a board as the approval of the understanding.
