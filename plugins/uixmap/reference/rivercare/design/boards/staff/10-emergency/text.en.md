A nurse opens it at the start of the shift and a doctor returns to it after each patient. Both need one answer in a second: who is seen now?

## L | The list of patients | What each row says, and what it never hides
### The most serious on top, then the longest wait
The list is ordered by the level of danger, 1 to 5, and inside one level by the time since arrival. A new and more serious patient goes straight to the top and the others move down one row.
There is no other order to choose. A list that somebody left sorted by name would hide the most serious patient in the middle.
- why: The eye starts at the top, and in emergency the decision is made before the third row.
- figures: 11 patients on a usual day, 120 in a rush. The whole page scrolls, no box scrolls inside it.
- never: Sorting by name, or a sort arrow that is pressed by mistake.
- server: `GET /api/emergency/patients` returns them in order, the page does not sort.
- try: Choose **Many items** under Data and look at the first two rows.
- show: patients on board/default, device=laptop
- source: owner
### The level is a number before it is a colour
Each row starts with a square that holds a number from 1 to 5. The colour helps the eye, but the number says it. A screen reader says the name of the level, such as **Resuscitate** or **Emergency**.
- why: One in twelve men does not tell red from green, and the screen is read under strong light.
- figures: The square is 28 by 28, and 20 by 20 in the filter.
- never: A dot of colour with no number, or a sixth level without the yes of the medical staff.
- show: .c-level on board/default, device=laptop
- source: owner
### The name in full, the complaint as it was said
A long name goes on to a second and third line, and the complaint stands under it in the words of the patient. Nothing ends in dots.
The age follows the name in a quieter colour, because it tells two patients of one name apart.
- why: Two patients can differ only in their last name, and the wrong medicine goes to the wrong person.
- never: A cut name, or the full name only when the pointer rests on it.
- try: Choose **Long text** with the smallest phone.
- show: .p-emergency-who on board/default, data=long
- source: rule TY9
### A reading out of range is red and bold
Pulse, pressure, oxygen and temperature have the same order in every row. A normal reading is plain black. One out of range is red and bold, and is read aloud with the words **out of range**.
- why: The nurse runs over the red only. When everything has a colour, nobody looks.
- figures: Pulse under 50 or over 110, upper pressure under 100 or over 180, oxygen under 94%, temperature under 35 or over 38.5.
- never: Red as decoration, or an arrow with no number.
- server: The figures come from the monitor, the limits from the settings of the department.
- show: .c-vitals on board/default, device=laptop
- source: owner
### The wait turns red when it passes the limit of its level
Time is counted from arrival. Under an hour it is in minutes, over it in hours and minutes, such as **2:32 h**. It turns red when the patient still has no bed and the limit of the level has passed.
- why: Level four can wait, but not for ever. The colour brings it back to the eye of the nurse.
- figures: None for level one, 10 minutes for two, one hour for three, two hours for four, four hours for five.
- never: The time of arrival alone, such as 14:05. Nobody works out the difference in a hurry.
- try: Choose **Large numbers** and see a wait of three days keep its place.
- show: .p-emergency-wait.p-emergency-cell on board/default, device=laptop
- source: owner
### The next step is a word, not an icon
The end of the row says what happens next: **Second ECG**, **Leg X-ray**, **Wrap and discharge**. The colour behind it says how urgent: red for late, yellow for soon, blue for a result on its way, green for going home.
The word is enough alone, and the colour makes it faster.
- why: A doctor asks what comes next, not what has happened.
- server: The step comes from the plan of the patient. The page does not guess it.
- show: .p-emergency-next .c-badge on board/default, device=laptop
- source: project

## F | Figures and filters | What is read before the list
### Four figures answer the head of the shift
Above the list: how many are in, how many of 20 beds are free, how many are critical, and the longest wait. The critical figure is red only when there is one.
On a phone the four stay on one line, and the words **of 20** go away.
- why: The head of the shift asks for one more nurse from these four figures, without counting rows.
- never: Figures that change no decision, such as the patients since the start of the year.
- show: .c-facts on board/default
- source: owner
### One level at a time in the filter
**All** is first, then a square for each level with its count. A press on one level leaves the one before. A level with nobody in it keeps its place with a zero.
On a phone the row moves under the finger and stays one line.
- why: A row that breaks into two lines takes the room of a whole patient on a phone.
- figures: Each button is 44 high on a phone and 36 on a computer, with 8 between them.
- never: Hiding an empty level, because the buttons would change places all the time.
- show: levels on board/default
- source: project
### A list, or the beds
**Beds** replaces the list with the plan of the department: resuscitation 4, acute 8, observation 8. Each bed is a square in its real place. A free one has a dashed border and the word **Free**.
- why: When an ambulance arrives the question is where to put the patient, not who is the most serious.
- never: Colour alone for a free bed.
- try: Choose **Beds** in the group View.
- show: .p-emergency-bed on board/default, view=beds, device=laptop
- source: owner

## P | The file of a patient | What opens when a row is pressed
### Beside the list on a computer, in its place on a phone
On a computer the file is a fixed column beside the list and changes with the chosen row. On a phone it takes the place of the list, with the button **Back to the list**, and going back finds the same place and the same filter.
The chosen row keeps its tint, so it is clear whose file this is.
- why: A doctor at a computer compares two patients. A nurse with a phone in one hand wants one.
- figures: The file is 336 wide.
- never: A window over the list, because it covers the next patient.
- show: panel on board/default, device=laptop
- source: owner
### An allergy is a full line that cannot be closed
A patient with an allergy has a red line with a warning sign under the name. No button closes it, and every role sees it.
- why: This line stops a wrong medicine before it is written.
- everyone: The front desk sees it too, because it asks the patient and confirms it.
- never: An icon alone, or a line that hides behind a press.
- show: .c-patient-head on board/default, device=laptop
- source: owner
### A task is pressed anywhere in its row
Each task is a row 48 high with its time. One press marks it done and a second one takes that back. A finished task is struck through and keeps its place.
- why: The nurse wears gloves, and a small square alone is missed.
- server: Each press is saved with the name and the time. With no connection it waits and is sent later.
- never: Removing a finished task, because the next shift asks about it.
- try: Press a task in the file of Karrar Mahdi.
- show: .c-task-list on board/default, device=laptop
- source: owner

## R | Roles | One screen, and each person sees what concerns them
| Role | Last columns | First button in the file | What it does not see |
| --- | --- | --- | --- |
| Doctor | Vital signs, doctor, next step | Write an order | What the file lacks |
| Nurse | Vital signs, doctor, due next | Record vitals | Writing a medicine order |
| Front desk | File, insurance | Finish the file | Vital signs |
### The front desk does not see vital signs
Two columns stand in their place: whether the file is complete, and who pays. The medical reading never reaches that computer.
- why: The front desk is not medical staff, and the reading is private to the patient.
- server: The server does not send these fields to this role. Hiding the column alone is not enough.
- show: .p-emergency-file.p-emergency-cell on board/default, role=desk, device=laptop
- source: owner

## S | States | What stays, what goes, and what the person can do
| State | What they see | What stays | Next step |
| --- | --- | --- | --- |
| Loading | Grey rows in the shape of the list | Title, places, room of the figures | Wait, under one second |
| Empty | A line about the last patient and **Register a patient** | Title and places | Register the first one |
| Error | What failed and where the paper board is | Title and places | Try again, or use paper |
| Offline | The last copy with its time, readings in italics | Everything, and writing works | Go on working |
| Critical result | A red strip with the name, the figure and the time left | The whole list | Confirm it |
### A critical result is a strip, not a window
The strip stands above the list: **Critical result: Karrar Mahdi, troponin 2.8. Confirm within 5 minutes.** It has one button, **Confirm**. It does not block the screen and does not leave by itself.
- why: A window interrupts a nurse who is writing for another patient. The strip stays in sight and lets the nurse finish the line.
- server: When nobody confirms within 5 minutes, the server tells the head of the shift.
- never: A loud sound that repeats, because every machine in the department rings.
- show: .c-alert on board/critical
- source: owner
### Work goes on without a connection
A yellow strip gives the time of the last copy. Old readings turn pale and italic so that nobody takes them for now. Whatever is written is kept on the device and sent when the connection returns.
- why: The network drops on the ground floor several times a day, and the patient does not wait for it.
- never: A **No connection** page that blocks the list.
- show: .c-vitals.is-old on board/offline, device=laptop
- source: owner
### An error points to a place, not only to a button
The message says that the board did not open and that it is the server, and points to the paper board in the desk drawer. Under it is the button **Try again**.
- why: A patient in danger does not wait for a server.
- show: .c-state-box on board/error
- source: owner

## D | Devices | What changes from one to the other, and why
| Part | Phone | Tablet | Computer |
| --- | --- | --- | --- |
| Patients | A card each | A table without the doctor | The whole table |
| File | In place of the list, with Back | Under the list | A column beside it |
| Places | Five at the bottom | Five at the bottom | A column at the side |
| Level filter | One line that moves | One line | One line |
### The whole row can be pressed, and the name is the button
A press anywhere in the row opens the file. With the keyboard, `Tab` goes from name to name and `Enter` opens, and the ring stands around the whole row. A screen reader says **Open Karrar Mahdi**.
- why: A nurse presses with a glove, the billing desk moves with keys. Both reach the same place.
- figures: A row is at least 48 high.
- show: .p-emergency-open on board/default
- source: rule AX28

## X | What was left out | Other choices, and why not
### No update moves the rows under a finger
Figures are renewed in place each minute. A new patient enters only when nobody is pressing the screen, and a press makes it wait two seconds.
- why: If a row moves in the moment of a press, the file of another patient opens.
- never: Renewing the whole page at once.
- server: Changes arrive one by one, not as a whole list.
- show: patients on board/default
- source: proposed
