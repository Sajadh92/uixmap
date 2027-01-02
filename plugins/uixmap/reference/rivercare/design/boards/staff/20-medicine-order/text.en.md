An emergency doctor writes a medicine order here, standing beside the bed, and the system catches a mistake before it reaches the pharmacy.

## G | Steps | Four steps, each with one question
### The steps show where you are and what you chose
On a computer the steps are a column at the side, and each finished one holds its answer, such as **2 g every 24 hours**. On a phone it is one line, **Step 2 of 4**, with four parts that fill.
- why: A doctor is interrupted in the middle and returns a minute later, and must see where the order stopped without going back.
- figures: The column is 216 wide, a part of the bar is 6 high.
- never: One long page with every field, because the check is lost at its end.
- show: steps on dose/default, device=laptop
- source: owner
### The patient never leaves the eye
Name, age, weight, bed and allergy stand in every step, in a column on a computer and in a card above the content on a phone. A computer adds the current medicines and the lab results of today.
- why: A doctor opens several files in one hour, and the right order for the wrong patient is the worst mistake.
- never: An allergy behind a press.
- show: patient on dose/default, device=laptop
- source: owner
### The draft saves itself
Each change is saved after two seconds, and the last line says **Draft, saved 4 seconds ago**. There is no Save button.
- why: If the screen goes dark or the connection drops, the work is not lost.
- server: `POST /api/orders/draft`. A draft is kept for one day and then removed.
- show: .p-order-foot on dose/default
- source: project

## M | Medicine | How the right one is found
### Two letters are enough, and what is in stock comes first
The search starts at two letters. A result has the name, the form, how many are in the pharmacy and the price. One with **None left** stays in the list with a red word, so the doctor knows that it exists and is only missing.
- why: If it disappeared, the doctor would think the name was wrong and search again.
- figures: 5 results at first, in under half a second.
- server: `GET /api/medicines?q=` returns name, form, stock and price.
- show: medicines on medicine/default
- source: owner
### The name of a medicine is in English in every language
**Ceftriaxone 1 g** stays so in Arabic too, from left to right. The form and the rest are translated.
- why: The pharmacist compares it with the box letter by letter.
- never: A name spelled in Arabic letters.
- try: Change the language of the design and look at the list.
- show: .p-order-choose on medicine/default
- source: owner

## Q | Dose | The figures and their limits
### The suggestion stands beside the field, not in it
The field holds the dose, and **Suggested 1 to 2** stands under it. The doctor types or keeps it. The other fields are the hours between doses, the days, the way, what it is mixed in, the speed, and a note for nursing.
- why: A suggestion inside the field disappears with the first letter, which is when it is needed.
- figures: It is worked out from 82 kg and a kidney value of 74.
- show: dose on dose/default
- source: rule FM89
### The scale shows the limit to the eye
A line has three parts: too little, fitting, and over the limit. A black mark stands at the dose, and the sentence under it says the same in words.
- why: Between 2 and 20 there is one zero, and the eye sees the mark enter the red before it reads the figure.
- never: The colour alone with no sentence.
- show: .c-dose-range on dose/default, device=laptop
- source: owner
### A dose over the limit stops here, not at the end
With 6 g the field turns red and says **6 g is over the daily limit of 4 g**. The button **Run the check** is closed until it is corrected.
- why: The doctor corrects the figure while it is still in mind, not two steps later.
- never: Correcting the figure for the doctor.
- show: .c-field on dose/high
- source: owner

## C | Safety check | Six checks before any signature
### All six are shown, also those that passed
Allergy, current medicines, daily limit, kidneys, age and weight, and a repeated order. Each is a row that says what was checked and what came out.
- why: If only the mistake is shown, the doctor cannot know whether the rest was checked or forgotten.
- server: `POST /api/orders/check` returns all six together. When one does not answer, the order cannot be signed.
- show: checks on check/default
- source: owner
### An allergy stops the order and points to another medicine
The row turns red with **Stops the order**. A strip above says why, and the button **See another medicine** goes back to the list. The signature is closed.
- why: A question such as **Are you sure** is pressed without reading after the fifth time.
- everyone: The head of the department cannot pass an allergy from here either.
- never: A button **Go on at my own risk**.
- show: .p-order-check.is-bad on check/allergy
- source: owner

## N | Signature | Two people sign, then it is prepared
### The doctor first, the pharmacist after
The signature of the doctor stands with its time. The place of the pharmacist says **Waiting for the signature**. **Send to the pharmacy** never works twice.
- why: Every medicine into a vein passes two people.
- server: `POST /api/orders/{id}/sign`. The server refuses it when anything changed after the check.
- show: signatures on sign/default
- source: owner
### After sending, the screen says when it is ready
A green strip: **The order reached the pharmacy at 9:36. It is ready in 6 minutes.** The buttons go, because nothing is left to do here.
- why: The nurse asks when the medicine comes down, and the answer is there.
- show: .c-alert on sign/sent
- source: project

## S | States | What is left of the work when something happens
| State | What they see | What stays | Next step |
| --- | --- | --- | --- |
| Loading | Grey rows in place of the content | The patient and the steps | Wait |
| Error | The check did not arrive, and the pharmacy is on 214 | The draft and the patient | Try again or call |
| Over the limit | A red field with the limit in words | Every field | Correct the figure |
| Allergy | A red row and a strip that explains | The dose is kept | See another medicine |
### An error never erases the draft
The message first says **Your draft is safe**, and then what to do.
- why: The first fear of the doctor is writing it all again.
- show: .c-state-box on medicine/error
- source: owner
