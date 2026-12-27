import os

os.environ["LLM_MODEL"] = os.getenv("TEST_LLM_MODEL", "offline")
os.environ.setdefault("LANGSMITH_TRACING", "false")
