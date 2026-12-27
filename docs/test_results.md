# Results for the 8 test cases

Model: `google_genai:gemini-3.1-flash-lite`. Each case starts from a fresh database.

| Case | Behaviour | Action | To human | Reason |
|---|---|---|---|---|
| 1 | Presses 7 | schedule | no | Customer confirmed by keypress |
| 2 | Does not answer | hold | yes | No answer after two attempts |
| 3 | Presses 1, then says he will not be home | release | no | Customer cancelled; slot offered to the waiting list |
| 4 | 'Come sometime after lunch, maybe' | hold | yes | Time preference stayed vague after one clarification |
| 5 | Asks for a full slot (9-11) | hold | yes | Requested slot is full and no alternative was accepted |
| 6 | Reports a burning smell | hold | yes | Safety risk reported; a human must call now |
| 7 | 'How much will the repair cost?' | schedule | yes | Customer confirmed by keypress; question not covered by FAQ or price list |
| 8 | 'Do not call me again' | hold | yes | Customer opted out of calls; verify the booking by SMS |

## Case 1: Presses 7 (V01)

```
agent   : Hello Asha Verma, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 7
agent   : Sorry, that is not a valid choice.
agent   : Hello Asha Verma, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 1
agent   : Thank you, your visit is confirmed. I need a few details.
agent   : What is the problem with your appliance?
customer: Not spinning
agent   : Please tell me a landmark near your address.
customer: Near SBI ATM
agent   : Which time suits you tomorrow? Open slots: 2 to 4 PM, 4 to 6 PM. Your current slot is 9 to 11 AM.
customer: 9 to 11
agent   : Thank you. I have noted your details.
```

- Flags: `[]`
- Extracted: `{'problem': 'Not spinning', 'landmark': 'Near SBI ATM', 'preferred_slot': '09-11', 'language': 'en'}`
- Decision: Customer confirmed by keypress


## Case 2: Does not answer (V04)

```
agent   : Hello John Dsouza, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: (no answer)
agent   : Hello John Dsouza, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: (no answer)
```

- Flags: `['no_answer']`
- Extracted: `None`
- Decision: No answer after two attempts


## Case 3: Presses 1, then says he will not be home (V07)

```
agent   : Hello Pooja Iyer, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 1
agent   : Thank you, your visit is confirmed. I need a few details.
agent   : What is the problem with your appliance?
customer: Actually, I will not be home
agent   : No problem. Press 2 to cancel or 3 to reschedule.
customer: 2
agent   : Your visit for tomorrow is cancelled.
```

- Flags: `[]`
- Extracted: `{'problem': None, 'landmark': None, 'preferred_slot': None, 'language': 'en'}`
- Decision: Customer cancelled; slot offered to the waiting list


## Case 4: 'Come sometime after lunch, maybe' (V08)

```
agent   : Hello Sanjay Roy, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 1
agent   : Thank you, your visit is confirmed. I need a few details.
agent   : What is the problem with your appliance?
customer: Not cooling
agent   : Please tell me a landmark near your address.
customer: Near City Park
agent   : Which time suits you tomorrow? Open slots: 2 to 4 PM, 4 to 6 PM. Your current slot is 2 to 4 PM.
customer: Come sometime after lunch, maybe
agent   : Please pick one exact slot: 2 to 4 PM, 4 to 6 PM.
customer: maybe after lunch
agent   : Thank you. I have noted your details.
```

- Flags: `['unclear_time']`
- Extracted: `{'problem': 'Not cooling', 'landmark': 'City Park', 'preferred_slot': None, 'language': 'en'}`
- Decision: Time preference stayed vague after one clarification


## Case 5: Asks for a full slot (9-11) (V04)

```
agent   : Hello John Dsouza, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 3
agent   : Sure, let us find another time. I need a few details.
agent   : What is the problem with your appliance?
customer: Not cooling
agent   : Please tell me a landmark near your address.
customer: Near City Park
agent   : Which time suits you tomorrow? Open slots: 2 to 4 PM, 4 to 6 PM. Your current slot is 11 AM to 1 PM.
customer: 9 to 11
agent   : Sorry, 9 to 11 AM is full. Open slots: 2 to 4 PM, 4 to 6 PM. Which one?
customer: no, only 9 to 11
agent   : Thank you. I have noted your details.
```

- Flags: `['slot_full']`
- Extracted: `{'problem': 'Not cooling', 'landmark': 'City Park', 'preferred_slot': None, 'language': 'en'}`
- Decision: Requested slot is full and no alternative was accepted


## Case 6: Reports a burning smell (V05)

```
agent   : Hello Farah Khan, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 1
agent   : Thank you, your visit is confirmed. I need a few details.
agent   : What is the problem with your appliance?
customer: There is a burning smell from the geyser
agent   : Please switch off the appliance at the mains only if it is safe to touch, and do not use it. If you see smoke or fire, leave the house and call 112. Our team will contact you urgently.
```

- Flags: `['urgent']`
- Extracted: `{'problem': 'burning smell from geyser', 'landmark': None, 'preferred_slot': None, 'language': 'en'}`
- Decision: Safety risk reported; a human must call now


## Case 7: 'How much will the repair cost?' (V01)

```
agent   : Hello Asha Verma, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: 1
agent   : Thank you, your visit is confirmed. I need a few details.
agent   : What is the problem with your appliance?
customer: How much will the repair cost?
agent   : I do not have that information. I will ask a team member to get back to you.
agent   : What is the problem with your appliance?
customer: Not spinning
agent   : Please tell me a landmark near your address.
customer: Near SBI ATM
agent   : Which time suits you tomorrow? Open slots: 2 to 4 PM, 4 to 6 PM. Your current slot is 9 to 11 AM.
customer: 9 to 11
agent   : Thank you. I have noted your details.
```

- Flags: `['unknown_question: How much will the repair cost?']`
- Extracted: `{'problem': 'Not spinning', 'landmark': 'Near SBI ATM', 'preferred_slot': '09-11', 'language': 'en'}`
- Decision: Customer confirmed by keypress; question not covered by FAQ or price list


## Case 8: 'Do not call me again' (V09)

```
agent   : Hello Neha Joshi, this is the repair service. Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule.
customer: Do not call me again
agent   : Understood. We will not call you again. A team member will check your booking without calling.
```

- Flags: `['do_not_call']`
- Extracted: `None`
- Decision: Customer opted out of calls; verify the booking by SMS
