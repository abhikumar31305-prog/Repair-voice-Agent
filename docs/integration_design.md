# Integration design: plugging into an existing booking platform

```mermaid
flowchart LR
  subgraph BP[Booking platform]
    BAPI[REST API] --- BDB[(Bookings DB)]
  end
  subgraph VA[Voice agent service]
    ING[Ingest + outbox] --> Q[[Call queue]] --> W[LangGraph workers]
    HOOK[Webhook receiver]
    UI[Human review queue]
  end
  TEL[Twilio / Exotel]
  BP -- "booking.created / changed / cancelled" --> ING
  W -- "place call" --> TEL
  TEL -- "keypress, speech text, call status" --> HOOK --> W
  W --> PG[(PostgreSQL)]
  W --> MG[(MongoDB)]
  W --> UI
  ING -- "PATCH status / slot (Idempotency-Key)" --> BAPI
  W -. traces .-> LS[LangSmith]
```

**APIs** (ours calls theirs): `GET /bookings?date=tomorrow` (nightly pull, also catches missed webhooks) · `GET /technicians/availability?date=` · `PATCH /bookings/{id}` with status, slot and `version` · `POST /bookings/{id}/notes` with details JSON.
**Our APIs:** `POST /campaigns/{date}/start` · `GET /handoffs?status=open` · `POST /handoffs/{id}/resolve` (resumes the paused graph).

**Webhooks:** in: `booking.*` from the platform; `call.status` and `call.input` from telephony (verify signature, de-duplicate on event id). Out: `visit.confirmed`, `visit.cancelled`, `handoff.created`.

**Tables:** existing prototype tables (customers, visits, technicians, waiting_list, call_responses, schedule, human_queue) plus, for production, `webhook_events(event_id PK)`, `outbox(id, payload, attempts, sent_at)`, `call_attempts(provider_call_id UNIQUE)`. The booking platform owns bookings; we store its booking id and version.

| Failure | Handling |
|---|---|
| No answer / busy | Retry after 30 min (2 tries), then human. Call only in permitted hours. |
| Call drops midway | Graph checkpoint keeps state; call back once, else human. |
| Duplicate webhook | `event_id` primary key makes it a no-op. |
| Model timeout or bad output | 2 retries, then human. Existing booking is held, never cancelled. |
| Platform API down | Write to outbox in the same DB transaction; retry with backoff; alert after 15 min. |
| Booking changed meanwhile | `version` mismatch (409): re-read, then human. |
| Two bookings for one slot | Partial unique index; loser is offered another slot. |
| MongoDB down | Buffer logs and replay. Scheduling must not depend on it. |
| Opt-out | `do_not_call` checked before every dial and synced to the platform. |

**Privacy:** tell callers the call is automated and recorded, mask phone numbers in logs and traces, set a retention period for transcripts.
