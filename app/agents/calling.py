"""Agent 1: place the call, read the key, save every response."""
from .. import config, db, rag, rules

MENU = "Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
KEYS = {"1": "confirmed", "2": "cancelled", "3": "reschedule"}
REPLIES = {
    "confirmed": "Thank you, your visit is confirmed. I need a few details.",
    "cancelled": "Your visit for tomorrow is cancelled. Thank you for letting us know.",
    "reschedule": "Sure, let us find another time. I need a few details.",
}
DNC_REPLY = "Understood. We will not call you again. A team member will check your booking without calling."
SAFETY = ("Please switch off the appliance at the mains only if it is safe to touch, and do not use it. "
          "If you see smoke or fire, leave the house and call 112. Our team will contact you urgently.")


def save(visit_id, attempt, response, raw=None):
    db.query("INSERT INTO call_responses (visit_id,attempt,response,raw_input) VALUES (%s,%s,%s,%s)",
             (visit_id, attempt, response, raw))


def handle_question(phone, question):
    """RAG answer. Returns a handoff flag if the knowledge base does not have it."""
    try:
        result = rag.answer(question)
    except Exception:  # model failure: treat as not known, never invent an answer
        result = None
    if result and result.found:
        phone.say(result.answer)
        return None
    phone.say("I do not have that information. I will ask a team member to get back to you.")
    return f"unknown_question: {question}"


def call_node(state, config_):
    phone = config_["configurable"]["phone"]
    visit_id = state["visit_id"]
    v = db.visit(visit_id)
    if v["do_not_call"]:
        save(visit_id, 0, "skipped_do_not_call")
        return {"outcome": "do_not_call", "flags": state["flags"] + ["do_not_call"]}

    flags = list(state["flags"])
    opening = ""
    if state.get("offered_slot"):
        opening = f"A slot opened tomorrow, {config.SLOT_LABEL[state['offered_slot']]}. "
    wrong = no_answer = 0
    attempt = 0
    while True:
        attempt += 1
        phone.say(f"Hello {v['name']}, this is the repair service. {opening}{MENU}")
        key = phone.press()

        if key is None:
            save(visit_id, attempt, "no_answer")
            no_answer += 1
            if no_answer >= 2:
                return {"outcome": "no_answer", "flags": flags + ["no_answer"]}
            continue

        key = key.strip()
        if key in KEYS:
            outcome = KEYS[key]
            save(visit_id, attempt, outcome, key)
            phone.say(REPLIES[outcome])
            return {"outcome": outcome, "flags": flags}

        # Spoken words instead of a key: safety and opt-out come first.
        if rules.has(rules.DNC, key):
            save(visit_id, attempt, "do_not_call", key)
            db.query("UPDATE customers SET do_not_call=TRUE WHERE customer_id=%s", (v["customer_id"],))
            phone.say(DNC_REPLY)
            return {"outcome": "do_not_call", "flags": flags + ["do_not_call"]}
        if rules.has(rules.URGENT, key):
            save(visit_id, attempt, "urgent", key)
            phone.say(SAFETY)
            return {"outcome": "urgent", "flags": flags + ["urgent"]}

        save(visit_id, attempt, "wrong_key", key)
        if rules.has(rules.QUESTION, key):
            flag = handle_question(phone, key)
            flags += [flag] if flag else []
        wrong += 1
        if wrong >= 3:
            return {"outcome": "wrong_key", "flags": flags + ["wrong_key"]}
        phone.say("Sorry, that is not a valid choice.")
