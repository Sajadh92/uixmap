A developer takes the finished part from this board with every state, and a designer sees whether a thing exists before drawing a new one.

## F | The family | What makes them one house
### Each part is drawn here first, and only then used on a page
When a page needs a new part, it is added to this board in every state, looked at, and then the page uses it.
- why: a part born inside a page stays there, and the next page draws one that looks like it.
- never: a private copy of a button or a field inside a page.
- source: owner
### A state shows in two signs, never in one
What is chosen has another colour and a mark or a thicker line. What is off has a dashed line and is grey. An error has a thicker edge, an icon and a sentence.
- why: colour alone is lost on a person who cannot tell colours apart, and on a screen in the sun.
- source: rule LK8
### One main button on a screen
The filled blue one is the next step, and the rest have only an edge. Filled red is for what cannot be undone.
- why: with two main buttons a doctor stops and thinks instead of pressing.
- source: rule AC1

## P | Parts of RiverCare | Those that exist nowhere else
### The level square has four sizes
20 in a filter, 28 in a list, 44 in the head of a patient, and one and a half letters high on the hall screen. The number is in the middle, and a screen reader says the name.
- why: it is the most important fact of the system, and it must be known by its shape before it is read.
- figures: 20, 28 and 44 pixels, and 60 on the wall.
- never: the square without a number, or with a number that is not the level.
- source: owner
### The vital signs keep one order
Pulse, pressure, oxygen, temperature. The same place in the row, in the card and in the file. A reading out of range is red and bold, and the words are read with the number.
- why: a nurse remembers the place, and with another order reads the pressure as the pulse.
- server: when the monitor is silent, the server sends the time of the last reading and the number fades.
- source: owner
### The dose line shows safety before the number
Green is the safe range, and the black line is where your dose stands. A sentence below says that it fits or is over the limit.
- why: a doctor types 20 instead of 2 and does not notice. A line outside the green is seen at once.
- figures: the range comes from the weight and age of the patient, it is not fixed.
- source: owner
### The steps of an order never grow or shrink
Four steps at the side on a computer, and a line on top on a phone. A finished one has a check and its summary, such as the medicine and the dose.
- why: a doctor is interrupted every two minutes, and has to know the place on coming back.
- source: project

## D | The parts with hard names and numbers | What happens when the words grow
| Part | Long name | Large number | Nothing |
| --- | --- | --- | --- |
| Figures now | The words wrap under the figure | The figure stays on one line | 0 in black, not in red |
| Filter chips | The row moves and its end fades | The count stays beside the word | The chip stays and says 0 |
| Head of a patient | The name wraps to two lines | Does not apply | With no allergy the line is not drawn |
| Badge | Wraps, is never cut | Over 99 it says 99+ | Is not drawn |
| Vital signs | Does not apply | A pressure of 220/140 fits its place | A short line and the words not received |

## A | Use without a mouse | Keyboard and screen reader
### One focus ring on all parts
A line of 2 pixels around the part with a gap of 2. A fixed bar never covers it, and it is never turned off.
- why: the front desk works faster with a keyboard, and without the ring nobody knows the place.
- source: rule AX1
### Arrows inside a group, Tab between groups
In a list that opens, the arrows move and letters jump to a word. Escape closes it and gives the focus back to the button.
- why: it is what a person knows from Windows and Mac, so there is nothing to learn.
- source: rule AX3
### The names on the platforms are not confirmed yet
Each part has its web name beside it. One that is marked **Not checked** needs the developer to open the official page before relying on it.
- why: a wrong name costs a day of work, and not sure is more honest than a guess.
- source: missing
