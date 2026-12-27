"""Human handoff. interrupt() pauses the graph; a later Command(resume=...) finishes it."""
from langgraph.types import interrupt

from .. import db


def human_node(state):
    # Nothing with side effects before interrupt(): this node re-runs from the top on resume.
    answer = interrupt({"visit_id": state["visit_id"], "decision": state["decision"],
                        "flags": state["flags"],
                        "options": ["confirm <slot>", "release", "keep"]})
    visit_id, action = state["visit_id"], answer["action"]
    note = f"Human decision: {action} {answer.get('slot', '')}".strip()
    if action == "confirm":
        db.place(visit_id, answer["slot"], "confirmed", note)
        db.query("UPDATE visits SET status='confirmed' WHERE visit_id=%s", (visit_id,))
    elif action == "release":
        db.release(visit_id, note)
        db.query("UPDATE visits SET status='cancelled' WHERE visit_id=%s", (visit_id,))
    db.query("UPDATE human_queue SET status=%s, resolution=%s WHERE visit_id=%s",
             ("open" if action == "keep" else "resolved", note, visit_id))
    db.log("decision_logs", {"visit_id": visit_id, "human": answer, "sent_to_human": True})
    return {"human": answer}
