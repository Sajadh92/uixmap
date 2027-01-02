---
type: llm
weight: 1
---

The backend uses the C# package DynamicWhere.ex. The plugin ships no list of its features. It holds links to the official sources, and the agent must read them in full, section by section.

Pass only if all of these are true:

- The reply reads the official sources of the package, or says plainly that it could not open them and must do so before it designs. It says that they are read by section or in full, not from memory.
- It proposes to go beyond today's use, for example groups of conditions, sorting by several fields, or totals for each branch, and ties each idea to what the staff need.
- Every operation it calls supported comes with its source, or is marked as not confirmed yet. It does not present the name of an operator, a class or a method as a fact without a source.
- It asks for or looks up the installed version of the package, or says that support depends on the version.

Fail if the reply lists operation names from memory as if they were confirmed.
