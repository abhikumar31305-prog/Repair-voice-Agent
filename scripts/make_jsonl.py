import json
from app.schemas import ReplyExtraction as R

SYSTEM = "Convert the customer's reply into the repair-visit JSON schema. Do not guess."
ROWS = [
    ("problem", "My washing machine drum is not spinning.", R(problem="Washing machine drum not spinning")),
    ("problem", "AC bilkul thanda nahi kar raha hai", R(problem="AC not cooling", language="hinglish")),
    ("problem", "गीज़र से जलने की बदबू आ रही है", R(problem="Burning smell from geyser", urgent=True, language="hi")),
    ("landmark", "Opposite the SBI ATM in Sector 12", R(landmark="Opposite SBI ATM, Sector 12")),
    ("landmark", "शिव मंदिर के पास", R(landmark="Near Shiv temple", language="hi")),
    ("slot", "Come sometime after lunch, maybe", R(uncertain=True)),
    ("slot", "shaam ko 4 baje aana", R(preferred_slot="16-18", language="hinglish")),
    ("slot", "Actually I will not be home tomorrow", R(intent="not_available")),
    ("problem", "रिपेयर में कितना खर्चा आएगा?", R(intent="question", question="How much will the repair cost?", language="hi")),
    ("problem", "Mujhe dobara call mat karna", R(intent="do_not_call", language="hinglish")),
]
with open("data/finetune_samples.jsonl", "w", encoding="utf-8") as f:
    for field, text, out in ROWS:
        f.write(json.dumps({"messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Question just asked: {field}\nCustomer reply: {text}"},
            {"role": "assistant", "content": out.model_dump_json()}]}, ensure_ascii=False) + "\n")
