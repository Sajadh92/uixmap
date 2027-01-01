A designer learns here what the mark is and where it goes, and a developer takes the right file for each place.

## I | The idea | Why this shape
### The mark is water and a person at once
Two lines come down from above, meet in the middle and go on as one. That is a stream that joins a river. The circle on top makes the same shape a person with raised arms.
- why: the hospital is named after a stream, and people come to go on with their lives. One drawing has to say both.
- never: a cross, a heart or a pulse line. Every hospital has one, and nobody can tell them apart.
- source: owner
### Each part has one colour
The main line and the circle are dark blue `#1f3168`, and the second stream is water `#0f93a8`. On a dark surface they become `#b9c8ff` and `#4fd0dd`.
- why: the blue is also the colour of the buttons, so the mark and the screen look like one house.
- never: one of the five colours of danger. A nurse who sees red in the mark reads it as an alarm.
- source: project

## U | Use | Size, room and place
### The smallest size is 16 pixels
The mark was tried at 96, 48, 32 and 16. The two lines stay apart down to 16, and below that they touch.
- why: a browser tab shows it at 16, and that is the place where it is seen most.
- figures: the line is 13 of 80, which is 2.6 pixels at 16.
- source: proposed
### Around it stays free a quarter of its width
The free room comes from the width of the mark itself and not from a fixed number, so it grows and shrinks with it.
- why: in the head of a phone screen the bell and the search are close, and without room the mark looks like a third button.
- figures: a mark 40 pixels wide has 10 pixels on each side.
- never: a word or an icon inside this room.
- source: proposed
### The stamp needs a version of its own
The stamp on a paper prescription prints with ink, and ink closes the gap between the two lines. It needs a version with a wider gap before the first stamp is made.
- why: the paper prescription leaves the hospital and reaches other pharmacies, so it is the page that is seen most outside.
- source: missing

## F | Files | Which file for which place
| Place | File | Colour |
| --- | --- | --- |
| White or light surface | `brand/logo/mark.svg` | Blue and water |
| Dark surface | `brand/logo/mark-dark.svg` | Light blue and light water |
| On the main colour, and print in one colour | `brand/logo/mark-white.svg` | White |
| App store | Still missing | A picture of 1024 pixels with no transparent part |
### The files are drawings, not pictures
The three files are SVG, each under one kilobyte. They grow to the hall screen without breaking.
- why: the same mark stands on a phone and on a 43 inch screen.
- figures: the drawing board is 80 by 80.
- source: project
