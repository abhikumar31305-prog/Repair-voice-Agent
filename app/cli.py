import argparse

from langgraph.types import Command

from . import config, db, runner
from .phone import ConsolePhone, ScriptedPhone


def scripted(visit_id):
    return ScriptedPhone(db.MOCK["day_script"][visit_id])


def show_schedule():
    print(f"\nSchedule for {config.VISIT_DATE}")
    for r in db.query(db.SCHEDULE_SQL, (config.VISIT_DATE,)):
        print(f"{r['technician']:7} {r['slot']}  {r['visit_id']:4} {r['customer']:14} "
              f"{r['status']:10} {r['reason']}")


def show_queue():
    print("\nHuman queue")
    for r in db.query("SELECT * FROM human_queue WHERE status='open' ORDER BY priority, visit_id"):
        print(f"{r['priority']} {r['visit_id']:4} {r['reason']}")


def review(g):
    """Resume every paused graph with a human decision."""
    for r in db.query("SELECT visit_id FROM human_queue WHERE status='open' ORDER BY priority, visit_id"):
        doc = db.mongo()["decision_logs"].find_one(
            {"visit_id": r["visit_id"], "thread_id": {"$exists": True}}, sort=[("at", -1)])
        if not doc:
            continue
        cfg = {"configurable": {"thread_id": doc["thread_id"]}}
        snapshot = g.get_state(cfg)
        if not snapshot.interrupts:
            continue
        info = snapshot.interrupts[0].value
        print(f"\n{r['visit_id']}: {info['decision']['human_reason']}  flags={info['flags']}")
        words = input("confirm <slot> | release | keep | q > ").split()
        if words[:1] == ["q"]:
            break
        if words[:1] == ["confirm"] and len(words) == 2 and words[1] in config.SLOTS:
            answer = {"action": "confirm", "slot": words[1]}
        elif words in (["release"], ["keep"]):
            answer = {"action": words[0]}
        else:
            print("Not understood, skipped.")
            continue
        try:
            g.invoke(Command(resume=answer), cfg)
        except db.SlotFull:
            print("That slot is full. Nothing changed.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["reset", "day", "call", "review", "fill", "schedule", "queue", "fail-demo"])
    p.add_argument("visit_id", nargs="?", default="V01")
    a = p.parse_args()
    if a.command == "reset":
        db.reset()
        print("Database reset and seeded.")
        return
    if a.command == "schedule":
        return show_schedule()
    if a.command == "queue":
        return show_queue()
    with runner.graph() as g:
        if a.command == "day":
            db.reset()
            for visit_id, state in runner.run_day(g, scripted):
                d = state["decision"]
                flag = " -> HUMAN" if d.get("needs_human") else ""
                print(f"{visit_id:4} {d['action']:10} {d['reason']}{flag}")
            show_schedule()
            show_queue()
        elif a.command == "call":
            state = runner.run_visit(g, a.visit_id, ConsolePhone())
            print("\nDetails :", state.get("details"))
            print("Decision:", state["decision"])
        elif a.command == "fill":
            runner.fill_waiting_list(g, lambda _: ConsolePhone())
            show_schedule()
        elif a.command == "review":
            review(g)
            show_schedule()
        elif a.command == "fail-demo":
            # Deliberately bad model id, strict mode: produces the FAILED LangSmith trace.
            config.LLM_MODEL = "google_genai:model-that-does-not-exist"
            db.reset()
            runner.run_visit(g, "V01", scripted("V01"), strict=True)


if __name__ == "__main__":
    main()
