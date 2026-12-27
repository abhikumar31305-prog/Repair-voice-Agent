"""Runs one visit, or the whole day including the waiting list."""
import uuid
from contextlib import contextmanager

from langgraph.checkpoint.postgres import PostgresSaver

from . import config, db
from .graph import build


@contextmanager
def graph():
    with PostgresSaver.from_conn_string(config.PG_DSN) as saver:
        saver.setup()
        yield build(saver)


def run_visit(g, visit_id, phone, offered_slot=None, strict=False):
    thread = f"{visit_id}-{uuid.uuid4().hex[:8]}"
    cfg = {"configurable": {"thread_id": thread, "phone": phone, "strict": strict},
           "run_name": f"visit-{visit_id}", "tags": [visit_id]}
    try:
        state = g.invoke({"visit_id": visit_id, "offered_slot": offered_slot, "flags": []}, cfg)
    finally:
        db.log("transcripts", {"visit_id": visit_id, "thread_id": thread, "turns": phone.transcript})
    db.mongo()["decision_logs"].update_many(
        {"visit_id": visit_id, "thread_id": {"$exists": False}}, {"$set": {"thread_id": thread}})
    return state


def fill_waiting_list(g, phone_for):
    """Offer each free slot to waiting customers in priority order. They are CALLED first."""
    results = []
    for w in db.query("SELECT * FROM waiting_list WHERE status='waiting' ORDER BY priority"):
        free = db.free_slots()
        wanted = w["preferred_slot"]
        if not free or (wanted and wanted not in free):
            reason = (f"{w['visit_id']} stays waiting: " +
                      (f"preferred slot {wanted} is full" if free else "no free slot"))
            db.log("decision_logs", {"visit_id": w["visit_id"], "reason": reason, "sent_to_human": False})
            results.append((w["visit_id"], {"decision": {"action": "waiting", "reason": reason}}))
            continue
        db.query("INSERT INTO visits VALUES (%s,%s,%s,%s,'waiting_list') ON CONFLICT DO NOTHING",
                 (w["visit_id"], w["customer_id"], w["appliance"], config.VISIT_DATE))
        state = run_visit(g, w["visit_id"], phone_for(w["visit_id"]), offered_slot=wanted or free[0])
        db.query("UPDATE waiting_list SET status=%s WHERE visit_id=%s",
                 ("scheduled" if state["decision"]["action"] == "schedule" else "contacted", w["visit_id"]))
        results.append((w["visit_id"], state))
    return results


def run_day(g, phone_for):
    results = [(v["visit_id"], run_visit(g, v["visit_id"], phone_for(v["visit_id"])))
               for v in db.MOCK["visits"]]
    return results + fill_waiting_list(g, phone_for)
