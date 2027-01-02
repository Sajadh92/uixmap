The insurance accountant prepares the claims of the month here, sends them together, and finds what came back and why.

## T | The table | How a thousand rows are read
### Claims are grouped by insurer, and each insurer has its sum
Each insurer is a wide row with its name, the number of claims and the sums. The rows under it hold the number, the patient, the service, the amount, the share of the insurer, the share of the patient, the age and the status.
- why: Sending happens for one insurer at a time, and the accountant compares the sum with the book of that insurer.
- figures: 1,284 claims a month, 12 rows on a page on a computer.
- never: One table with no sums, with the adding done on paper.
- server: `GET /api/claims` returns the rows and the sums. The page does not add.
- show: claims on list/default, device=laptop
- source: owner
### Amounts stand digit under digit
Every amount is at the end of its column with figures of equal width. The currency is written once, in the head, not in each row.
- why: The eye runs down one column and finds the odd figure without reading.
- never: A short form such as 2.8M, because the difference between two claims is lost.
- try: Choose **Large numbers**.
- show: .p-claims-main.p-claims-cell on list/default, device=laptop
- source: rule DT3
### The age turns red after 30 days
**Age in days** counts from the day of the bill. After 30 days the figure is red and bold.
- why: An insurer refuses a claim after 45 days, so two weeks are left to save it.
- show: .p-claims-age.is-late on list/default, device=laptop
- source: owner
### A tight density for those who work on it all day
**Tight** puts the patient and the service on one line and takes out free room, so nearly twice the rows fit. The choice is kept for each person.
- why: Who checks 1,284 claims wants less scrolling. Who opens it once a month wants room.
- try: Choose **Tight** in the group Density on a computer.
- show: claims on list/default, density=tight, device=laptop
- source: project

## F | Figures and filters | Where the day starts
### The rejected figure is red, because work starts there
Above the table: all claims, ready, rejected, older than 30 days, and paid this month. A phone keeps the first three.
- why: A rejected claim is lost money if it is not corrected today.
- show: .c-facts on list/default, device=laptop
- source: owner
### More than one status at a time
There are five filters: ready, paper missing, sent, paid, rejected. Several can be chosen together, and a chosen one is filled with a dark colour. With none chosen all claims are shown.
- why: The accountant works on the missing and the rejected ones in one sitting.
- show: status filter on list/default
- source: owner

## B | Choosing and sending | Hundreds at once
### The total is seen before sending
With the first chosen claim a bar stands at the bottom: **Chosen: 3, total: 3,412,000**. It has two buttons, **Leave the choice** and **Send them**. The figure changes with each choice.
- why: Sending to an insurer is not taken back by a press. This is the last place where a mistake is seen.
- never: A question after the button. The bar itself is the question.
- server: `POST /api/claims/send` is still missing: it must answer what was accepted and what was not, one by one.
- try: Open **Chosen** and leave one out.
- show: bulk bar on list/picked
- source: owner
### A large box, and a row with a tint
The check box starts the row and has 44 of room on a phone. A chosen row is tinted, so the choices are seen from a distance. With the keyboard, Space chooses and the focus stays.
- why: One wrong row means a wrong claim for a large amount.
- show: .p-claims-pick on list/picked, device=laptop
- source: rule AX28
### When some come back, the sent ones are not sent again
A red strip says **214 of 220 were sent. 6 came back over the approval number.** The button **See the six** shows only the rejected ones.
- why: If it said that sending failed, the accountant would send all of them again and the insurer would receive them twice.
- server: The server refuses a claim that was sent before, even when the button is pressed twice.
- show: .c-alert on list/partial
- source: owner

## S | States | What stays, and the next step
| State | What they see | What stays | Next step |
| --- | --- | --- | --- |
| Loading | Grey rows | The title and the room of the figures | Wait |
| Empty | The first claim shows when a bill with insurance is closed | Title and places | Nothing |
| No match | The filter that caused it | Figures and filters | Remove the filter |
| Error | Since when the insurer has not answered | Title and places | Try again |
### Empty is not the same as no match
Empty means that there are no claims at all. No match means that 241 are there and a filter hides them, so the button removes the filter.
- why: An empty table at the end of the month frightens the accountant.
- show: .c-state-box on list/none
- source: owner

## D | Devices | Which columns stay
| Part | Phone | Tablet | Computer |
| --- | --- | --- | --- |
| Claim | A card: name, status, share of the insurer, age | A table without **Patient pays** | Every column |
| Sum of an insurer | Name and count | With the amounts | With the amounts |
| Figures | 3 | 4 | 5 |
| Pages | Previous and next | Previous and next | Page numbers |
### Pages, not a list without an end
A computer shows page numbers, a phone shows **Page 1 of 105**. Filter and choice stay when the page changes.
- why: The accountant tells a colleague to look at page 12. A list without an end has no such number.
- show: .c-pagination on list/default, device=laptop
- source: project
