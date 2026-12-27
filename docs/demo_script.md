# 3-minute demo video script

| Time | Show | Say |
|---|---|---|
| 0:00 | `docs/flow.md` | Three agents in one LangGraph, with a human handoff. |
| 0:25 | `python -m app.cli reset` then `call V01`; type `7`, `1`, a cost question, details in Hinglish | Wrong key, unknown price goes to a human, free text becomes JSON. |
| 1:15 | `python -m app.cli day` | All 10 visits plus waiting list, one-line reason each. |
| 1:50 | `python -m app.cli review`; type `confirm 14-16` or `release` | The paused graph resumes from its Postgres checkpoint. |
| 2:15 | psql schedule query and Mongo `sent_to_human` query | Why two databases; unique index stops double booking. |
| 2:40 | LangSmith: one good trace, one failed trace | What failed and how normal mode sends it to a human. |

Run `day` again just before `review` so the queue is full.
