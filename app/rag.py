"""Small RAG: BM25 retrieval over the FAQ and price list, then a grounded answer."""
import re
from functools import lru_cache
from pathlib import Path

from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda
from rank_bm25 import BM25Okapi

from . import config, llm
from .schemas import KBAnswer

KB_DIR = Path(__file__).parent.parent / "kb"


def _tokens(text: str):
    return re.findall(r"[a-z0-9\u0900-\u097F]+", text.lower())


@lru_cache
def _index():
    docs = []
    for path in sorted(KB_DIR.glob("*.md")):
        for block in path.read_text(encoding="utf-8").split("## ")[1:]:
            title, body = block.split("\n", 1)
            text, _, triggers = body.partition("Triggers:")
            docs.append(Document(page_content=text.strip(), metadata={
                "title": title.strip(), "file": path.name,
                "triggers": [t.strip() for t in triggers.split(",") if t.strip()]}))
    bm25 = BM25Okapi([_tokens(f"{d.metadata['title']} {d.page_content} "
                              f"{' '.join(d.metadata['triggers'])}") for d in docs])
    return docs, bm25


def _retrieve(question: str, k: int = 3):
    docs, bm25 = _index()
    scores = bm25.get_scores(_tokens(question))
    ranked = sorted(zip(scores, range(len(docs))), reverse=True)
    return [docs[i] for s, i in ranked[:k] if s > 0]


def _offline_answer(question: str, docs) -> KBAnswer:
    for d in docs:
        if any(t in question.lower() for t in d.metadata["triggers"]):
            return KBAnswer(found=True, answer=d.page_content, source=d.metadata["title"])
    return KBAnswer(found=False)


def answer(question: str) -> KBAnswer:
    docs = RunnableLambda(_retrieve, name="kb_retriever").invoke(question)
    if not docs:
        return KBAnswer(found=False)
    if config.LLM_MODEL == "offline":
        return _offline_answer(question, docs)
    context = "\n\n".join(f"[{d.metadata['title']}] {d.page_content}" for d in docs)
    result = llm.answerer().invoke({"context": context, "question": question})
    # An answer that cites nothing we retrieved is treated as not found.
    if result.found and not any(d.metadata["title"] in result.source for d in docs):
        return KBAnswer(found=False)
    return result
