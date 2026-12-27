"""PostgreSQL = system of record. MongoDB = transcripts, extracted JSON, decision logs."""
import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from pymongo import MongoClient

from . import config

ROOT = Path(__file__).parent.parent
MOCK = json.loads((ROOT / "data" / "mock.json").read_text(encoding="utf-8"))


def pg():
    return psycopg.connect(config.PG_DSN, row_factory=dict_row)


def query(sql, params=()):
    with pg() as c:
        cur = c.execute(sql, params)
        return cur.fetchall() if cur.description else []


@lru_cache
def mongo():
    return MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=3000)[config.MONGO_DB]


def log(collection: str, doc: dict):
    mongo()[collection].insert_one({**doc, "at": datetime.now(timezone.utc)})


def reset():
    """Recreate tables, seed mock data, clear Mongo collections."""
    with pg() as c:
        c.execute((ROOT / "app" / "schema.sql").read_text())
        for tid, name in MOCK["technicians"]:
            c.execute("INSERT INTO technicians VALUES (%s,%s)", (tid, name))
        people = MOCK["visits"] + MOCK["waiting_list"]
        for n, p in enumerate(people, 1):
            c.execute("INSERT INTO customers (customer_id,name,phone) VALUES (%s,%s,%s)",
                      (f"C{p['visit_id']}", p["name"], f"+91-00000-{n:05d}"))
        for v in MOCK["visits"]:
            c.execute("INSERT INTO visits VALUES (%s,%s,%s,%s,'booking')",
                      (v["visit_id"], f"C{v['visit_id']}", v["appliance"], config.VISIT_DATE))
            c.execute("INSERT INTO schedule (visit_id,technician_id,visit_date,slot,status,reason) "
                      "VALUES (%s,%s,%s,%s,'booked','Original booking')",
                      (v["visit_id"], v["tech"], config.VISIT_DATE, v["slot"]))
        for n, w in enumerate(MOCK["waiting_list"], 1):
            c.execute("INSERT INTO waiting_list VALUES (%s,%s,%s,%s,%s)",
                      (w["visit_id"], f"C{w['visit_id']}", w["appliance"], w["preferred_slot"], n))
    for name in ("transcripts", "extractions", "decision_logs"):
        mongo()[name].delete_many({})


def visit(visit_id):
    rows = query(
        "SELECT v.visit_id, v.source, c.customer_id, c.name, c.do_not_call, s.slot "
        "FROM visits v JOIN customers c USING (customer_id) "
        "LEFT JOIN schedule s ON s.visit_id = v.visit_id AND s.status <> 'released' "
        "WHERE v.visit_id = %s", (visit_id,))
    return rows[0]


def free_slots():
    used = {r["slot"]: r["n"] for r in query(
        "SELECT slot, count(*) n FROM schedule WHERE visit_date=%s AND status<>'released' "
        "GROUP BY slot", (config.VISIT_DATE,))}
    techs = query("SELECT count(*) n FROM technicians")[0]["n"]
    return [s for s in config.SLOTS if used.get(s, 0) < techs]


class SlotFull(Exception):
    pass


def place(visit_id, slot, status, reason):
    """Keep, move or create a booking in ONE transaction. On SlotFull nothing changes."""
    with pg() as c:  # commits on success, rolls back on exception
        old = c.execute("SELECT * FROM schedule WHERE visit_id=%s AND status<>'released' FOR UPDATE",
                        (visit_id,)).fetchone()
        if old and old["slot"] == slot:
            c.execute("UPDATE schedule SET status=%s, reason=%s WHERE id=%s", (status, reason, old["id"]))
            return old["technician_id"]
        if old:
            c.execute("UPDATE schedule SET status='released', reason=%s WHERE id=%s",
                      (f"Moved to {slot}", old["id"]))
        techs = [r["technician_id"] for r in c.execute("SELECT technician_id FROM technicians ORDER BY 1")]
        if old:  # prefer the technician who already has the job
            techs.sort(key=lambda t: t != old["technician_id"])
        for tech in techs:
            row = c.execute(
                "INSERT INTO schedule (visit_id,technician_id,visit_date,slot,status,reason) "
                "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING RETURNING technician_id",
                (visit_id, tech, config.VISIT_DATE, slot, status, reason)).fetchone()
            if row:
                return row["technician_id"]
        raise SlotFull(slot)


def release(visit_id, reason):
    query("UPDATE schedule SET status='released', reason=%s WHERE visit_id=%s AND status<>'released'",
          (reason, visit_id))


def hold(visit_id, reason):
    query("UPDATE schedule SET status='held', reason=%s WHERE visit_id=%s AND status<>'released'",
          (reason, visit_id))


SCHEDULE_SQL = """
SELECT t.name AS technician, s.slot, s.visit_id, c.name AS customer, s.status, s.reason
FROM technicians t
JOIN schedule s  ON s.technician_id = t.technician_id AND s.status <> 'released'
JOIN visits v    ON v.visit_id = s.visit_id
JOIN customers c ON c.customer_id = v.customer_id
WHERE s.visit_date = %s
ORDER BY t.name, s.slot;
"""
