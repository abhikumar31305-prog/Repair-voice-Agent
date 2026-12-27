"""Runs the day, then writes docs/db_demo.md: schema, SQL query, Mongo document and query."""
from pathlib import Path

from bson import json_util

from app import config, db, runner
from app.phone import ScriptedPhone

db.reset()
with runner.graph() as g:
    runner.run_day(g, lambda v: ScriptedPhone(db.MOCK["day_script"][v]))

rows = db.query(db.SCHEDULE_SQL, (config.VISIT_DATE,))
table = ["| technician | slot | visit | customer | status | reason |", "|---|---|---|---|---|---|"]
table += ["| " + " | ".join(str(v) for v in r.values()) + " |" for r in rows]
doc = db.mongo().decision_logs.find_one({"visit_id": "V05"}, {"_id": 0})
human = list(db.mongo().decision_logs.find(
    {"sent_to_human": True}, {"_id": 0, "visit_id": 1, "decision.human_reason": 1}).sort("visit_id"))

Path("docs/db_demo.md").write_text(f"""# Database demo (real output)

## PostgreSQL schema
```sql
{Path('app/schema.sql').read_text()}```

## Tomorrow's schedule by technician
```sql
{db.SCHEDULE_SQL.strip().replace('%s', f"'{config.VISIT_DATE}'")}
```
{chr(10).join(table)}

## One saved MongoDB document (`decision_logs`)
```json
{json_util.dumps(doc, indent=2, ensure_ascii=False)}
```

## Cases sent to a human
```js
db.decision_logs.find({{sent_to_human: true}}, {{_id: 0, visit_id: 1, "decision.human_reason": 1}}).sort({{visit_id: 1}})
```
```json
{json_util.dumps(human, indent=2)}
```
""", encoding="utf-8")
