"""Writes docs/test_results.md from real runs of the 8 cases."""
from app import config, db, runner
from app.phone import ScriptedPhone
from scripts.cases import CASES

out = [f"# Results for the 8 test cases\n\nModel: `{config.LLM_MODEL}`. Each case starts from a fresh database.\n"]
summary = ["| Case | Behaviour | Action | To human | Reason |", "|---|---|---|---|---|"]
details = []
with runner.graph() as g:
    for case, title, visit_id, inputs in CASES:
        db.reset()
        phone = ScriptedPhone(inputs)
        s = runner.run_visit(g, visit_id, phone)
        d = s["decision"]
        summary.append(f"| {case} | {title} | {d['action']} | {'yes' if d['needs_human'] else 'no'} | {d['reason']} |")
        turns = "\n".join(f"{t['speaker']:8}: {t['text']}" for t in phone.transcript)
        details.append(f"\n## Case {case}: {title} ({visit_id})\n\n```\n{turns}\n```\n\n"
                       f"- Flags: `{s['flags']}`\n- Extracted: `{s.get('details')}`\n- Decision: {d['reason']}\n")
open("docs/test_results.md", "w", encoding="utf-8").write("\n".join(out + summary + details))
print("\n".join(summary))
