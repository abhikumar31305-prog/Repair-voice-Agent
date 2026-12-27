# Database demo (real output)

## PostgreSQL schema
```sql
DROP TABLE IF EXISTS human_queue, schedule, call_responses, waiting_list, visits, technicians, customers CASCADE;

CREATE TABLE customers (
  customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
  do_not_call BOOLEAN NOT NULL DEFAULT FALSE);

CREATE TABLE technicians (technician_id TEXT PRIMARY KEY, name TEXT NOT NULL);

CREATE TABLE visits (
  visit_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
  appliance TEXT NOT NULL, visit_date DATE NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('booking','waiting_list')),
  status TEXT NOT NULL DEFAULT 'pending');

CREATE TABLE waiting_list (
  visit_id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers,
  appliance TEXT NOT NULL, preferred_slot TEXT, priority INT NOT NULL UNIQUE,
  status TEXT NOT NULL DEFAULT 'waiting');

CREATE TABLE call_responses (
  id BIGSERIAL PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits,
  attempt INT NOT NULL, response TEXT NOT NULL, raw_input TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());

CREATE TABLE schedule (
  id BIGSERIAL PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits,
  technician_id TEXT NOT NULL REFERENCES technicians, visit_date DATE NOT NULL,
  slot TEXT NOT NULL CHECK (slot IN ('09-11','11-13','14-16','16-18')),
  status TEXT NOT NULL CHECK (status IN ('booked','confirmed','held','released')),
  reason TEXT NOT NULL);

-- The database, not the application, forbids double booking.
CREATE UNIQUE INDEX one_job_per_tech_slot ON schedule (technician_id, visit_date, slot)
  WHERE status <> 'released';
CREATE UNIQUE INDEX one_slot_per_visit ON schedule (visit_id) WHERE status <> 'released';

CREATE TABLE human_queue (
  visit_id TEXT PRIMARY KEY REFERENCES visits, priority TEXT NOT NULL, reason TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open', resolution TEXT);
```

## Tomorrow's schedule by technician
```sql
SELECT t.name AS technician, s.slot, s.visit_id, c.name AS customer, s.status, s.reason
FROM technicians t
JOIN schedule s  ON s.technician_id = t.technician_id AND s.status <> 'released'
JOIN visits v    ON v.visit_id = s.visit_id
JOIN customers c ON c.customer_id = v.customer_id
WHERE s.visit_date = '2026-12-27'
ORDER BY t.name, s.slot;
```
| technician | slot | visit | customer | status | reason |
|---|---|---|---|---|---|
| Imran | 11-13 | V05 | Farah Khan | held | Safety risk reported; a human must call now |
| Imran | 14-16 | V08 | Sanjay Roy | confirmed | Customer confirmed by keypress |
| Imran | 16-18 | V10 | Arjun Das | held | Time preference stayed vague after one clarification |
| Ravi | 09-11 | V01 | Asha Verma | confirmed | Customer confirmed by keypress |
| Ravi | 11-13 | V04 | John Dsouza | held | No answer after two attempts |
| Ravi | 16-18 | V09 | Neha Joshi | held | Customer opted out of calls; verify the booking by SMS |
| Sunita | 09-11 | V03 | Meena Gupta | held | No valid key after three attempts |
| Sunita | 16-18 | V06 | Vikram Singh | confirmed | Customer asked to move from 11-13 to 16-18 |

## One saved MongoDB document (`decision_logs`)
```json
{
  "visit_id": "V05",
  "outcome": "confirmed",
  "flags": [
    "urgent"
  ],
  "decision": {
    "action": "hold",
    "slot": "11-13",
    "technician": null,
    "reason": "Safety risk reported; a human must call now",
    "needs_human": true,
    "human_reason": "Safety risk reported; a human must call now"
  },
  "sent_to_human": true,
  "model": "google_genai:gemini-3.1-flash-lite",
  "at": {
    "$date": "2026-12-27T12:24:09.100Z"
  },
  "thread_id": "V05-673769a9"
}
```

## Cases sent to a human
```js
db.decision_logs.find({sent_to_human: true}, {_id: 0, visit_id: 1, "decision.human_reason": 1}).sort({visit_id: 1})
```
```json
[
  {
    "visit_id": "V03",
    "decision": {
      "human_reason": "No valid key after three attempts"
    }
  },
  {
    "visit_id": "V04",
    "decision": {
      "human_reason": "No answer after two attempts"
    }
  },
  {
    "visit_id": "V05",
    "decision": {
      "human_reason": "Safety risk reported; a human must call now"
    }
  },
  {
    "visit_id": "V08",
    "decision": {
      "human_reason": "Question not covered by FAQ or price list"
    }
  },
  {
    "visit_id": "V09",
    "decision": {
      "human_reason": "Customer opted out of calls; verify the booking by SMS"
    }
  },
  {
    "visit_id": "V10",
    "decision": {
      "human_reason": "Time preference stayed vague after one clarification"
    }
  },
  {
    "visit_id": "W1"
  },
  {
    "visit_id": "W1",
    "decision": {
      "human_reason": "Agent failed during the call; nothing was assumed"
    }
  },
  {
    "visit_id": "W2"
  },
  {
    "visit_id": "W2",
    "decision": {
      "human_reason": "Agent failed during the call; nothing was assumed"
    }
  },
  {
    "visit_id": "W3"
  },
  {
    "visit_id": "W3",
    "decision": {
      "human_reason": "Agent failed during the call; nothing was assumed"
    }
  },
  {
    "visit_id": "W4"
  },
  {
    "visit_id": "W4",
    "decision": {
      "human_reason": "Agent failed during the call; nothing was assumed"
    }
  }
]
```
