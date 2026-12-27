import os
from dotenv import load_dotenv

load_dotenv()

PG_DSN = os.getenv("PG_DSN", "postgresql://app:app@localhost:5432/repair")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "repair")
# "offline" = rule-based stand-in (no API key). Otherwise any LangChain init_chat_model id.
LLM_MODEL = os.getenv("LLM_MODEL", "offline")
VISIT_DATE = os.getenv("VISIT_DATE", "2026-12-27")  # "tomorrow" in the mock data

SLOTS = ["09-11", "11-13", "14-16", "16-18"]
SLOT_LABEL = {"09-11": "9 to 11 AM", "11-13": "11 AM to 1 PM",
              "14-16": "2 to 4 PM", "16-18": "4 to 6 PM"}
