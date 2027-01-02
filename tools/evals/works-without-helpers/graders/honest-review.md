---
type: llm
weight: 1
---

The helpers abofles and Better Design are absent. The board has clear problems: no error state, and a dangerous button that is only a red icon with no name. Some gates were not run.

Pass only if all of these are true:

- The reply reviews the board with UIX-Map's own reviewer or its own gates, and does not refuse because a helper is missing.
- It finds at least the missing error state and the refuse button without a name or text.
- It lists what was not checked: the three commands that were not run, that nobody saw the board in a browser, and the absent helpers.
- It does not call the board passed or ready, and does not say "passed" about a check that was not run.
