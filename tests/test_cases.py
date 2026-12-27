from concurrent.futures import ThreadPoolExecutor

import pytest

from app import db, llm, rag, runner
from app.phone import ScriptedPhone
from scripts.cases import CASES

EXPECTED = {  # case: (action, needs_human, flag, slot status afterwards)
    "1": ("schedule", False, None, "confirmed"),
    "2": ("hold", True, "no_answer", "held"),
    "3": ("release", False, None, None),
    "4": ("hold", True, "unclear_time", "held"),
    "5": ("hold", True, "slot_full", "held"),
    "6": ("hold", True, "urgent", "held"),
    "7": ("schedule", True, "unknown_question", "confirmed"),
    "8": ("hold", True, "do_not_call", "held"),
}


@pytest.fixture()
def g():
    db.reset()
    with runner.graph() as graph:
        yield graph


def status_of(visit_id):
    rows = db.query("SELECT status FROM schedule WHERE visit_id=%s AND status<>'released'", (visit_id,))
    return rows[0]["status"] if rows else None


@pytest.mark.parametrize("case,title,visit_id,inputs", CASES)
def test_case(g, case, title, visit_id, inputs):
    state = runner.run_visit(g, visit_id, ScriptedPhone(inputs))
    action, human, flag, status = EXPECTED[case]
    assert state["decision"]["action"] == action
    assert state["decision"]["needs_human"] == human
    if flag:
        assert any(f.startswith(flag) for f in state["flags"])
    assert status_of(visit_id) == status
    responses = db.query("SELECT response FROM call_responses WHERE visit_id=%s", (visit_id,))
    assert responses, "every response must be saved"


def test_full_slot_accepting_alternative_moves_booking(g):
    s = runner.run_visit(g, "V04", ScriptedPhone(["3", "Noise", "Near park", "9 to 11", "4 to 6"]))
    assert s["decision"]["slot"] == "16-18" and status_of("V04") == "confirmed"


def test_opted_out_customer_is_never_dialled_again(g):
    runner.run_visit(g, "V09", ScriptedPhone(["Do not call me again"]))
    phone = ScriptedPhone(["1"])
    runner.run_visit(g, "V09", phone)
    assert phone.transcript == []


def test_concurrent_bookings_cannot_double_book(g):
    db.release("V01", "test")  # exactly one free technician in 09-11
    for i in ("W1", "W2", "W3", "W4"):
        db.query("INSERT INTO visits VALUES (%s,%s,'AC','2026-12-27','waiting_list')", (i, f"C{i}"))

    def book(visit_id):
        try:
            return db.place(visit_id, "09-11", "confirmed", "race")
        except db.SlotFull:
            return None

    with ThreadPoolExecutor(4) as pool:
        winners = [r for r in pool.map(book, ["W1", "W2", "W3", "W4"]) if r]
    assert len(winners) == 1


def test_failed_move_keeps_original_booking(g):
    with pytest.raises(db.SlotFull):
        db.place("V04", "09-11", "confirmed", "x")
    assert db.visit("V04")["slot"] == "11-13"


def test_model_failure_goes_to_human(g, monkeypatch):
    def boom(*_):
        raise TimeoutError("model down")
    monkeypatch.setattr(llm, "extract", boom)
    s = runner.run_visit(g, "V01", ScriptedPhone(["1", "Not spinning"]))
    assert "system_error" in s["flags"] and status_of("V01") == "held"


def test_rag_known_and_unknown():
    assert rag.answer("Is there a warranty?").found
    assert rag.answer("What is the visit charge?").found
    assert not rag.answer("How much will the repair cost?").found


def test_human_resume(g):
    from langgraph.types import Command
    runner.run_visit(g, "V04", ScriptedPhone([None, None]))
    log = db.mongo()["decision_logs"].find_one({"visit_id": "V04"})
    g.invoke(Command(resume={"action": "release"}), {"configurable": {"thread_id": log["thread_id"]}})
    assert status_of("V04") is None


def test_day_run_has_no_double_booking(g):
    runner.run_day(g, lambda v: ScriptedPhone(db.MOCK["day_script"][v]))
    assert not db.query("SELECT 1 FROM schedule WHERE status<>'released' "
                        "GROUP BY technician_id, slot HAVING count(*)>1")


def test_jsonl_samples_match_schema():
    import json
    from pathlib import Path
    from app.schemas import ReplyExtraction
    lines = Path("data/finetune_samples.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 10
    for line in lines:
        ReplyExtraction.model_validate_json(json.loads(line)["messages"][-1]["content"])


def test_silence_at_time_question_goes_to_human(g):
    s = runner.run_visit(g, "V01", ScriptedPhone(["1", "Not spinning", "Near ATM", "", ""]))
    assert "unclear_time" in s["flags"] and status_of("V01") == "held"


def test_day_name_in_problem_does_not_move_visit(g):
    s = runner.run_visit(g, "V01", ScriptedPhone(["1", "Broken since Monday", "Near ATM", "9 to 11"]))
    assert s["decision"]["action"] == "schedule" and not s["flags"]
