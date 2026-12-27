# Repair visit voice agent (text simulation)

Calls customers, confirms tomorrow's visit, collects details and builds the technician schedule.
LangGraph + LangChain + BM25 RAG + PostgreSQL + MongoDB + LangSmith. Mock data only.

## Setup
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d                                  # PostgreSQL and MongoDB
cp .env.example .env                                  # add your keys
python -m app.cli reset
```

## Run
| Command | What it does |
|---|---|
| `python -m app.cli day` | Resets, then runs 10 scripted visits and the waiting list |
| `python -m app.cli call V01` | You play the customer (`na` = no answer) |
| `python -m app.cli review` | Resolve cases paused for a human |
| `python -m app.cli fill` | After review, call waiting-list customers not yet contacted |
| `python -m app.cli schedule` / `queue` | Show schedule or human queue |
| `python -m app.cli fail-demo` | Deliberate failure, for the failed trace |
| `pytest -q` | Tests (offline model; needs both databases; **wipes the data**) |
| `python -m scripts.run_cases` | Regenerates `docs/test_results.md` |
| `python -m scripts.db_demo` | Regenerates `docs/db_demo.md` |

## Models
`LLM_MODEL=offline` needs no key: keyword rules stand in for the model and RAG answers need a
trigger phrase. It exists for repeatable tests and is much weaker on free-form language.
For the real system set `LLM_MODEL=google_genai:gemini-3.1-flash-lite` and `GOOGLE_API_KEY`.

## Layout
`app/agents/` calling, detail, decision, human · `app/graph.py` LangGraph · `app/llm.py` prompts and
structured output · `app/rag.py` + `kb/` FAQ and prices · `app/db.py` + `schema.sql` · `app/rules.py`
safety guards · `docs/` diagrams, results, design.

## Why two databases
**PostgreSQL** holds customers, visits, technicians, waiting list, call responses, schedule and the
human queue. These are related records that need foreign keys, transactions and uniqueness.
**MongoDB** holds transcripts, extracted JSON and decision logs. They are nested, append-only and
their shape changes as prompts change.

**No double booking:** a partial unique index on `(technician_id, visit_date, slot)` for rows that
are not released. The database enforces it even with concurrent workers.

## Business rules and assumptions
- 3 technicians × 4 two-hour slots (9-11, 11-1, 2-4, 4-6).
- No answer: 2 attempts. Wrong key: 3 attempts. Then a human.
- Unclear or urgent cases keep the existing slot as `held`; it is not given away.
- A request for another day frees tomorrow's slot, and a human sets the new date.
- Waiting-list customers are called and must confirm before getting a slot.
- An unknown question does not block a clear confirmation, but a human still answers it.
- Opt-out is stored and checked before every call.

## Limitations
Text simulation only: no real calls or speech-to-text (implement `say/press/listen` in
`app/phone.py` for Twilio or Exotel). Agent prompts are English only. Retries are immediate.
Keyword safety checks cannot catch every phrasing.

## LangSmith traces
- Successful: https://aws.smith.langchain.com/public/95f0aa4e-431b-4957-928e-5f06779d3c55/r
- Failed: https://aws.smith.langchain.com/public/551479ba-0675-486f-bb07-c55b0bee8bb4/r
