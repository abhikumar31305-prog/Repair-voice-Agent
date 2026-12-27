from typing import Literal, Optional
from pydantic import BaseModel, Field

Slot = Literal["09-11", "11-13", "14-16", "16-18"]


class ReplyExtraction(BaseModel):
    """Structured form of ONE customer reply (Hindi, English or Hinglish)."""
    intent: Literal["provide_details", "not_available", "do_not_call", "question"] = "provide_details"
    problem: Optional[str] = Field(None, description="Appliance problem, in short English")
    landmark: Optional[str] = Field(None, description="Address landmark, in short English")
    preferred_slot: Optional[Slot] = Field(None, description="Only if exactly one slot is clearly meant")
    other_day: bool = Field(False, description="Customer wants a day other than tomorrow")
    uncertain: bool = Field(False, description="Hedged or vague, e.g. 'maybe', 'after lunch'")
    urgent: bool = Field(False, description="Safety risk: burning smell, smoke, spark, shock, gas leak")
    question: Optional[str] = Field(None, description="Question the customer asked, if any")
    language: Literal["en", "hi", "hinglish"] = "en"


class KBAnswer(BaseModel):
    found: bool = Field(description="True only if the context directly answers the question")
    answer: str = ""
    source: str = Field("", description="Title of the context entry used")
