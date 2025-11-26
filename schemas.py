# schemas.py
from pydantic import BaseModel, Field
from typing import List


class CriterionEvaluation(BaseModel):
    """Structured output for a single student on a single criterion."""

    student_name: str = Field(..., description="The name of the student being marked.")
    rubric_short_name: str = Field(
        ..., description="The short name of the rubric criterion being evaluated."
    )
    score: float = Field(
        ..., description="The numeric score awarded, to one decimal place."
    )
    feedback: str = Field(
        ...,
        description="Gentle, encouraging feedback justifying the score, with one positive example and one area for improvement.",
    )


class ModerationResult(BaseModel):
    """Structured output from the moderator agent for a single criterion across all students."""

    rubric_short_name: str = Field(..., description="The criterion that was moderated.")
    moderated_evaluations: List[CriterionEvaluation] = Field(
        ...,
        description="The final, adjusted list of evaluations for all students on this criterion.",
    )
    moderation_summary: str = Field(
        ..., description="A summary of any inconsistencies found and changes made."
    )
    flagged_students: List[str] = Field(
        ...,
        description="A list of student names whose scores were flagged for human review.",
    )
