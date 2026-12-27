"""Deterministic checks. The safety ones run on top of ANY model, so a model miss cannot
skip an urgent case or a do-not-call request. The rest is the offline stand-in extractor."""
import re

from .schemas import ReplyExtraction

URGENT = r"burn|smok(e|ing)|spark|electric shock|current (lag|maar)|gas (leak|smell)|\bfire\b|jal(ne)? ?(ne )?ki (smell|badbu|boo)|jalne|dhua|dhuan|chingari|जलने|धुआ|धुआं|चिंगारी|करंट|गैस लीक"
DNC = r"(do not|don'?t|stop) call(ing)?|never call|remove my number|(call|phone) (mat|na) (karo|karna|kijiye|kariye)|(कॉल|फ़ोन|फोन) मत"
NOT_HOME = r"(will not|won'?t|not going to|can'?t|cannot) be (at )?(home|available|there)|not (be )?(at )?home|ghar (par|pe)? ?nah[ií]|nah[ií]n? (rahunga|rahungi|milenge|milunga)|घर (पर )?नहीं"
HEDGE = r"\bmaybe\b|\bperhaps\b|not sure|\bsometime\b|\baround\b|probably|i think|shayad|dekhte|pata nah|शायद|पता नहीं"
OTHER_DAY = r"day after|next week|\bparso\b|another day|some other day|monday|tuesday|wednesday|thursday|friday|saturday|sunday|agle hafte|परसों|अगले हफ्ते"
QUESTION = r"\?|^(how|what|when (will|can|do)|do you|does|is there|can you|will you)\b|\bkitna\b|\bkitne\b|कितना|कितने"
HINGLISH = r"\b(hai|nahi|karo|baje|mein|ke|ka|ki|paas|shaam|subah|dopahar|shayad|kitna|wala|raha|rahi)\b"

SLOT_PATTERNS = {
    "09-11": r"\b9\s*(-|to|se)\s*11\b|\b9\s*(am|baje|o'?clock)|nau baje|९ बजे|नौ बजे",
    "11-13": r"\b11\s*(-|to|se)\s*(1|13)\b|\b11\s*(am|baje|o'?clock)|gyarah baje|११ बजे|ग्यारह बजे",
    "14-16": r"\b(2|14)\s*(-|to|se)\s*(4|16)\b|\b2\s*(pm|baje|o'?clock)|\bdo baje|दो बजे",
    "16-18": r"\b(4|16)\s*(-|to|se)\s*(6|18)\b|\b4\s*(pm|baje|o'?clock)|char baje|चार बजे|evening|shaam|शाम",
}


def has(pattern: str, text: str) -> bool:
    return bool(re.search(pattern, text.lower()))


def language(text: str) -> str:
    if re.search(r"[\u0900-\u097F]", text):
        return "hi"
    return "hinglish" if has(HINGLISH, text) else "en"


def parse_slot(text: str):
    found = [s for s, p in SLOT_PATTERNS.items() if has(p, text)]
    return found[0] if len(found) == 1 else None


def offline_extract(text: str, field: str) -> ReplyExtraction:
    x = ReplyExtraction(language=language(text))
    if has(DNC, text):
        x.intent = "do_not_call"
    elif has(NOT_HOME, text):
        x.intent = "not_available"
    elif has(QUESTION, text):
        x.intent, x.question = "question", text
    elif field == "problem":
        x.problem = text.strip() or None
    elif field == "landmark":
        x.landmark = text.strip() or None
    elif field == "slot":
        x.preferred_slot = parse_slot(text)
        x.uncertain = x.preferred_slot is None
    return x


def apply_guards(x: ReplyExtraction, text: str, field: str) -> ReplyExtraction:
    if has(URGENT, text):
        x.urgent = True
    if has(DNC, text):
        x.intent = "do_not_call"
    # "Not working since Monday" must not move the visit, so only for the time question.
    if field == "slot" and has(OTHER_DAY, text):
        x.other_day = True
    if has(HEDGE, text):
        x.uncertain, x.preferred_slot = True, None
    return x
