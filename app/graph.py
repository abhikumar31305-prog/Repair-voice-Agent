"""LangGraph: calling -> detail -> decision -> (human) with conditional routing."""
from typing import Optional, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from .agents.calling import call_node
from .agents.decision import decide_node
from .agents.detail import detail_node
from .agents.human import human_node


class VisitState(TypedDict, total=False):
    visit_id: str
    offered_slot: Optional[str]  # set only for waiting-list calls
    outcome: str
    flags: list[str]
    details: dict
    decision: dict
    human: dict


def _calling(state: VisitState, config: RunnableConfig):
    return call_node(state, config)


def _detail(state: VisitState, config: RunnableConfig):
    return detail_node(state, config)


def _decision(state: VisitState, config: RunnableConfig):
    return decide_node(state, config)


def after_call(state):
    return "detail" if state["outcome"] in ("confirmed", "reschedule") else "decision"


def after_decision(state):
    return "human" if state["decision"]["needs_human"] else END


def build(checkpointer=None):
    g = StateGraph(VisitState)
    g.add_node("calling", _calling)
    g.add_node("detail", _detail)
    g.add_node("decision", _decision)
    g.add_node("human", human_node)
    g.add_edge(START, "calling")
    g.add_conditional_edges("calling", after_call, ["detail", "decision"])
    g.add_edge("detail", "decision")
    g.add_conditional_edges("decision", after_decision, ["human", END])
    g.add_edge("human", END)
    return g.compile(checkpointer=checkpointer)
