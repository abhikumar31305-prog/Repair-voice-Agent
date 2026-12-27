"""Agent 2: collect problem, landmark and time slot from free text in Hindi or English."""
from .. import config, db, llm
from .calling import DNC_REPLY, SAFETY, handle_question

QUESTIONS = {
    "problem": "What is the problem with your appliance?",
    "landmark": "Please tell me a landmark near your address.",
    "slot": "Which time suits you tomorrow?",
}


def _labels(slots):
    return ", ".join(config.SLOT_LABEL[s] for s in slots) or "none"


def detail_node(state, config_):
    phone = config_["configurable"]["phone"]
    visit_id = state["visit_id"]
    v = db.visit(visit_id)
    flags = list(state["flags"])
    details = {"problem": None, "landmark": None, "preferred_slot": None, "language": "en"}
    outcome = state["outcome"]

    def unclear(field):
        flags.append("unclear_time" if field == "slot" else f"unclear_{field}")

    def done(**extra):
        db.log("extractions", {"visit_id": visit_id, "final": True, "data": details})
        return {"details": details, "flags": flags, "outcome": outcome, **extra}

    def understand(text, field):
        x = llm.extract(text, field)
        db.log("extractions", {"visit_id": visit_id, "field": field, "input": text,
                               "data": x.model_dump()})
        return x

    for field in ("problem", "landmark", "slot"):
        prompt = QUESTIONS[field]
        if field == "slot":
            prompt += f" Open slots: {_labels(db.free_slots())}."
            if v["slot"]:
                prompt += f" Your current slot is {config.SLOT_LABEL[v['slot']]}."
        full_requested = False
        # At most two tries per question, so a call can never loop forever.
        for attempt in (1, 2):
            phone.say(prompt)
            text = phone.listen()
            if not text.strip():
                if attempt == 2:
                    flags.append("slot_full") if full_requested else unclear(field)
                continue
            try:
                x = understand(text, field)
            except Exception as exc:  # model or network failure: never guess
                if config_["configurable"].get("strict"):
                    raise
                db.log("decision_logs", {"visit_id": visit_id, "error": repr(exc), "sent_to_human": True})
                phone.say("Sorry, I am having trouble. A team member will call you.")
                flags.append("system_error")
                return done()
            details["language"] = x.language

            if x.intent == "do_not_call":
                db.query("UPDATE customers SET do_not_call=TRUE WHERE customer_id=%s", (v["customer_id"],))
                phone.say(DNC_REPLY)
                flags.append("do_not_call")
                outcome = "do_not_call"
                return done()
            if x.urgent:
                details["problem"] = x.problem or text
                phone.say(SAFETY)
                flags.append("urgent")
                return done()
            if x.intent == "not_available":
                # A changed mind is confirmed by key, never assumed.
                phone.say("No problem. Press 2 to cancel or 3 to reschedule.")
                key = (phone.press() or "").strip()
                db.query("INSERT INTO call_responses (visit_id,attempt,response,raw_input) "
                         "VALUES (%s,1,%s,%s)", (visit_id, "changed_mind", f"{text} | key={key}"))
                if key == "2":
                    outcome = "cancelled"
                    phone.say("Your visit for tomorrow is cancelled.")
                    return done()
                if key == "3":
                    outcome = "reschedule"
                    phone.say("Which day suits you? Our team will confirm it.")
                    phone.listen()
                    flags.append("other_day")
                    return done()
                flags.append("unclear_availability")
                return done()
            if x.question:
                flag = handle_question(phone, x.question)
                if flag:
                    flags.append(flag)
                if x.intent == "question" and attempt == 1:
                    continue
            if field == "slot" and x.other_day:
                flags.append("other_day")
                phone.say("Our team will confirm the new day with you.")
                return done()

            if field != "slot":
                details[field] = getattr(x, field)
                if details[field]:
                    break
                if attempt == 2:
                    unclear(field)
                continue

            wanted = x.preferred_slot
            if wanted is None or x.uncertain:
                if attempt == 1:
                    prompt = f"Please pick one exact slot: {_labels(db.free_slots())}."
                    continue
                flags.append("unclear_time")
            elif wanted != v["slot"] and wanted not in db.free_slots():
                full_requested = True
                if attempt == 1:
                    prompt = (f"Sorry, {config.SLOT_LABEL[wanted]} is full. "
                              f"Open slots: {_labels(db.free_slots())}. Which one?")
                    continue
                flags.append("slot_full")
            else:
                details["preferred_slot"] = wanted
                break
    phone.say("Thank you. I have noted your details.")
    return done()
