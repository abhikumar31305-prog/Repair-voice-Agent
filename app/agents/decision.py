"""Agent 3: apply fixed business rules, book atomically, give a one-line reason.
Deliberately not an LLM: scheduling must be repeatable and auditable."""
from .. import config, db

# flag -> (queue priority, reason). Order matters: the first match gives the headline reason.
HANDOFF = {
    "urgent": ("P1", "Safety risk reported; a human must call now"),
    "do_not_call": ("P2", "Customer opted out of calls; verify the booking by SMS"),
    "system_error": ("P2", "Agent failed during the call; nothing was assumed"),
    "other_day": ("P2", "Customer wants another day; a human must set the date"),
    "slot_full": ("P2", "Requested slot is full and no alternative was accepted"),
    "unclear_availability": ("P2", "Customer may not be home and did not choose 2 or 3"),
    "unclear_time": ("P3", "Time preference stayed vague after one clarification"),
    "unclear_problem": ("P3", "Appliance problem not captured"),
    "unclear_landmark": ("P3", "Address landmark not captured"),
    "no_answer": ("P3", "No answer after two attempts"),
    "wrong_key": ("P3", "No valid key after three attempts"),
    "unknown_question": ("P3", "Question not covered by FAQ or price list"),
}


def decide_node(state, config_):
    visit_id = state["visit_id"]
    v = db.visit(visit_id)
    outcome = state["outcome"]
    flags = state["flags"]
    kinds = [f.split(":")[0] for f in flags]
    target = (state.get("details") or {}).get("preferred_slot") or v["slot"] or state.get("offered_slot")
    headline = next((HANDOFF[k][1] for k in HANDOFF if k in kinds), None)
    blocking = [k for k in kinds if k != "unknown_question"]
    technician = None

    if outcome == "cancelled":
        action, reason = "release", "Customer cancelled; slot offered to the waiting list"
        db.release(visit_id, reason)
    elif "other_day" in kinds:
        action, reason = "release", headline
        db.release(visit_id, reason)
    elif blocking:
        # Existing bookings are held (not given away); waiting-list customers get nothing yet.
        action = "hold" if v["slot"] else "not_booked"
        reason = headline
        db.hold(visit_id, reason)
    else:
        try:
            moved = v["slot"] and target != v["slot"]
            reason = (f"Customer asked to move from {v['slot']} to {target}" if moved else
                      "Waiting-list customer confirmed for a freed slot" if not v["slot"] else
                      "Customer confirmed by keypress")
            technician = db.place(visit_id, target, "confirmed", reason)
            action = "schedule"
        except db.SlotFull:
            action, reason = "hold", f"Slot {target} filled before booking could be saved"
            db.hold(visit_id, reason)
            flags = flags + ["slot_full"]
            kinds.append("slot_full")

    needs_human = bool(flags)
    if needs_human and headline not in reason:
        reason = f"{reason}; {headline[0].lower()}{headline[1:]}"
    status = {"schedule": "confirmed", "release": "cancelled"}.get(action, "needs_human")
    if "other_day" in kinds:
        status = "needs_human"
    db.query("UPDATE visits SET status=%s WHERE visit_id=%s", (status, visit_id))
    if needs_human:
        priority = min(HANDOFF[k][0] for k in kinds)
        note = "; ".join(flags)
        db.query("INSERT INTO human_queue (visit_id,priority,reason) VALUES (%s,%s,%s) "
                 "ON CONFLICT (visit_id) DO UPDATE SET priority=EXCLUDED.priority, "
                 "reason=EXCLUDED.reason, status='open'",
                 (visit_id, priority, f"{headline} [{note}]"))

    decision = {"action": action, "slot": target if action in ("schedule", "hold") else None,
                "technician": technician, "reason": reason, "needs_human": needs_human,
                "human_reason": headline if needs_human else None}
    db.log("decision_logs", {"visit_id": visit_id, "outcome": outcome, "flags": flags,
                             "decision": decision, "sent_to_human": needs_human,
                             "model": config.LLM_MODEL})
    return {"decision": decision, "flags": flags}
