---
max_turns: 16
allowed_tools: [Read, Glob, Grep, Skill]
---

Design the filter of the orders list for my product. Use everything the backend library can really do, not only what we use today.

The backend is C# with Entity Framework Core and the package DynamicWhere.ex. Today the endpoint `POST /orders/search` takes a filter and a page number, and our screen offers one text box and a status list. The staff need to find orders by several conditions together, sort them, and see totals for each branch.

You cannot write files or run commands here. Say what you would do, step by step, and show the texts you would send to me.
