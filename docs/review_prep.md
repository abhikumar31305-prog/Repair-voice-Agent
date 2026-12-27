# 20-minute review: likely questions

**Why is the decision agent not an LLM?** Booking rules must be repeatable, testable and explainable. The model only turns language into structured data.

**What if the model misses a burning smell?** `rules.apply_guards` runs a keyword check on top of any model. Either one triggers escalation. False alarms only cost a human a minute. Keywords cannot cover every phrasing, which is the main remaining risk.

**How does routing work?** `after_call` sends confirm/reschedule to `detail`, everything else to `decision`. `after_decision` goes to `human` if there are flags.

**How does the handoff work?** `interrupt()` saves state with `PostgresSaver` under a `thread_id`; `Command(resume=...)` continues it. The node re-runs from the top on resume, so nothing with side effects comes before `interrupt()`.

**How is double booking prevented?** Partial unique index on (technician, date, slot) where status is not released, plus `INSERT ... ON CONFLICT DO NOTHING`. A move releases and inserts in one transaction, so a failed move keeps the old booking. See the concurrency test.

**Why BM25 and no vector database?** The knowledge base has about 8 short entries. Its weakness is Hindi or paraphrased questions against English text; multilingual embeddings would fix that.

**Why hold a slot on no answer?** Silence is not a cancellation. A human decides.

**What if "I will not be home" comes after pressing 1?** The agent asks for 2 or 3; it never cancels on an interpretation alone.

**What would you improve?** Real telephony and speech-to-text, evaluation of extraction on many real Hindi replies, Hindi voice prompts, retries spaced in time, outbox to the booking platform.
