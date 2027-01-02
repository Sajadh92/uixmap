Patients and their families see it from the chairs of the hall, and know whose turn it is and where to go without standing at the front desk.

## N | Called now | The number that is seen from the end of the hall
### The called number is the largest thing on the screen
The last called number stands in a coloured box with its room. Under it are the three before, because somebody who went for water comes back and finds the number.
- why: People ask one question: is this me?
- figures: The number is 120, the others 60. It is read from six metres on a 43 inch screen.
- never: The name of a patient, because anyone who passes would see it.
- server: `GET /api/hall/calls` sends the last four numbers.
- show: called now on wall/default
- source: owner
### A new call moves the others down
The new number enters at the top and the others go down a row. The voice comes from the speaker of the hall, not from the screen.
- why: Who does not hear can see, and who does not see can hear.
- show: .p-queue-call on wall/default
- source: project

## W | Waiting | Why somebody else went in first
### Five levels, each with its time
Each level has its number, its name, how many wait and how long. Level one says **At once** instead of a figure.
- why: Most quarrels in the hall start when someone who came later goes in first. The table answers before the question.
- server: The time of each level is still missing. It is worked out from the last two hours.
- show: waiting on wall/default
- source: owner
### The last line never goes away
**Order is by level, not by arrival. If you feel worse, tell the nearest nurse.** It stays in every state.
- why: This line can save someone who gets worse while waiting.
- show: .p-queue-foot on wall/default
- source: owner

## S | States | Nobody can touch this screen
| State | What is seen | What stays |
| --- | --- | --- |
| Loading | Loading the turns | Title, clock and last line |
| Nobody waits | Nobody is waiting | The levels with zeros |
| Error | This screen will be back soon, ask the front desk | Title, clock and last line |
### The error has no button
The screen tries again by itself every 20 seconds. The sentence sends people to the front desk, because nobody can press anything.
- why: A button on a hanging screen makes people try to touch it.
- show: .c-alert on wall/error
- source: owner
