"""Pydantic schemas for ScholarMate AI requests and responses."""

from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


def _clean_optional_str(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned if cleaned else None


class StudentProfile(BaseModel):
    """Non-sensitive student profile used for scholarship matching."""

    education_level: Optional[str] = Field(
        default=None,
        description="Education level: intermediate, undergraduate, masters, or phd.",
    )
    degree_program: Optional[str] = Field(
        default=None,
        description="Degree or field of study, e.g. BS Computer Science.",
    )
    marks_percentage: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Percentage marks (0-100).",
    )
    cgpa: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=4.0,
        description="CGPA on a 4.0 scale.",
    )
    city: Optional[str] = Field(
        default=None,
        description="City of residence or study in Pakistan.",
    )
    preferred_type: Optional[str] = Field(
        default=None,
        description="Preferred scholarship category: merit, need, stem, research, or any.",
    )
    has_need_context: Optional[bool] = Field(
        default=None,
        description="Whether the student wishes to be considered for need-based financial support.",
    )
    career_goal: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Optional academic or career goal for drafting a personal statement.",
    )

    @field_validator(
        "education_level",
        "degree_program",
        "city",
        "preferred_type",
        "career_goal",
        mode="before",
    )
    @classmethod
    def normalize_strings(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_str(value)


class SourceInfo(BaseModel):
    """Attribution for a scholarship record."""

    label: str
    url: str


class EligibilityResult(BaseModel):
    """Deterministic rule-check result for a single scholarship."""

    scholarship_id: str
    status: Literal["eligible", "needs_info", "not_eligible"]
    score: int = Field(ge=0, le=100)
    met_requirements: list[str]
    unmet_requirements: list[str]
    missing_fields: list[str]
    follow_up_questions: list[str]


class MatchRequest(BaseModel):
    """Request payload for matching and prioritizing scholarships."""

    profile: StudentProfile
    search_query: Optional[str] = Field(default=None, max_length=120)

    @field_validator("search_query", mode="before")
    @classmethod
    def normalize_query(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_str(value)


class ScholarshipMatchItem(BaseModel):
    """Combined curated record, deterministic eligibility, and AI explanation."""

    id: str
    name: str
    provider: str
    is_demo: bool
    demo_label: str
    scholarship_type: str
    deadline: str
    award_summary: str
    eligibility_summary: str
    required_documents: list[str]
    source: SourceInfo
    eligibility: EligibilityResult
    priority_rank: int
    ai_explanation: str


class MatchResponse(BaseModel):
    """Structured response returned by /api/match."""

    ai_mode_used: str
    ai_notice: str
    total_found: int
    missing_profile_questions: list[str]
    matches: list[ScholarshipMatchItem]


class AssistantRequest(BaseModel):
    """Request payload for generating a checklist and editable personal statement."""

    profile: StudentProfile
    scholarship_id: str
    student_notes: Optional[str] = Field(default=None, max_length=800)

    @field_validator("student_notes", mode="before")
    @classmethod
    def normalize_notes(cls, value: Optional[str]) -> Optional[str]:
        return _clean_optional_str(value)


class AssistantResponse(BaseModel):
    """Structured application assistant output."""

    scholarship_id: str
    scholarship_name: str
    is_demo: bool
    demo_label: str
    source: SourceInfo
    ai_mode_used: str
    ai_notice: str
    eligibility: EligibilityResult
    checklist: list[str]
    personal_statement_draft: str
    notes_for_student: list[str]
