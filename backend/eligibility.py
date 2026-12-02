"""Deterministic eligibility verification engine for ScholarMate AI."""

from typing import Any

from backend.models import EligibilityResult, StudentProfile

_EDUCATION_ALIASES = {
    "inter": "intermediate",
    "intermediate": "intermediate",
    "hssc": "intermediate",
    "fsc": "intermediate",
    "fa": "intermediate",
    "ics": "intermediate",
    "a-levels": "intermediate",
    "undergrad": "undergraduate",
    "undergraduate": "undergraduate",
    "bs": "undergraduate",
    "bsc": "undergraduate",
    "ba": "undergraduate",
    "be": "undergraduate",
    "bachelor": "undergraduate",
    "bachelors": "undergraduate",
    "ms": "masters",
    "msc": "masters",
    "mphil": "masters",
    "master": "masters",
    "masters": "masters",
    "phd": "phd",
    "doctorate": "phd",
    "doctoral": "phd",
}


def normalize_education_level(value: str | None) -> str | None:
    """Map common Pakistani education labels to canonical levels."""
    if not value:
        return None
    cleaned = value.strip().lower()
    return _EDUCATION_ALIASES.get(cleaned, cleaned)


def _check_program_match(student_program: str, eligible_programs: list[str]) -> bool:
    normalized_student = student_program.strip().lower()
    for allowed in eligible_programs:
        allowed_lower = allowed.strip().lower()
        if allowed_lower == "any":
            return True
        if allowed_lower in normalized_student or normalized_student in allowed_lower:
            return True
    return False


def _check_academic_score(
    profile: StudentProfile,
    scholarship: dict[str, Any],
    met: list[str],
    unmet: list[str],
    missing: list[str],
    questions: list[str],
) -> None:
    min_cgpa = scholarship.get("min_cgpa")
    min_marks = scholarship.get("min_marks_percent")

    if min_cgpa is None and min_marks is None:
        return

    if profile.cgpa is not None and min_cgpa is not None:
        if profile.cgpa >= min_cgpa:
            met.append(f"CGPA {profile.cgpa:.2f} meets minimum {min_cgpa:.2f}.")
        else:
            unmet.append(f"CGPA {profile.cgpa:.2f} is below required minimum {min_cgpa:.2f}.")
        return

    if profile.marks_percentage is not None and min_marks is not None:
        if profile.marks_percentage >= min_marks:
            met.append(
                f"Marks {profile.marks_percentage:.1f}% meet minimum {min_marks:.1f}%."
            )
        else:
            unmet.append(
                f"Marks {profile.marks_percentage:.1f}% are below required minimum {min_marks:.1f}%."
            )
        return

    if min_cgpa is not None and min_marks is None:
        missing.append("cgpa")
        questions.append(
            f"What is your current CGPA (on a 4.0 scale) to check the {min_cgpa:.2f} minimum?"
        )
    elif min_marks is not None and min_cgpa is None:
        missing.append("marks_percentage")
        questions.append(
            f"What is your latest percentage marks to check the {min_marks:.1f}% minimum?"
        )
    else:
        missing.append("academic_score")
        questions.append(
            f"What is your CGPA (min {min_cgpa:.2f}) or percentage marks (min {min_marks:.1f}%)?"
        )


def evaluate_eligibility(
    profile: StudentProfile, scholarship: dict[str, Any]
) -> EligibilityResult:
    """Compare a student profile deterministically against a scholarship's rules."""
    met: list[str] = []
    unmet: list[str] = []
    missing: list[str] = []
    questions: list[str] = []

    # 1. Education level
    edu_level = normalize_education_level(profile.education_level)
    allowed_levels = [lvl.lower() for lvl in scholarship.get("education_levels", [])]
    if not edu_level:
        missing.append("education_level")
        questions.append(
            "What is your current education level (Intermediate, Undergraduate, Master's, or PhD)?"
        )
    elif allowed_levels and edu_level not in allowed_levels:
        unmet.append(
            f"Education level '{edu_level}' does not match required levels: {', '.join(allowed_levels)}."
        )
    else:
        met.append(f"Education level '{edu_level}' is eligible.")

    # 2. Degree / program
    eligible_programs = scholarship.get("eligible_programs", ["any"])
    if [p.lower() for p in eligible_programs] == ["any"]:
        met.append("Open to all academic degrees/programs.")
    elif not profile.degree_program:
        missing.append("degree_program")
        questions.append(
            "What is your degree or field of study (e.g., Computer Science, Engineering, Economics)?"
        )
    elif _check_program_match(profile.degree_program, eligible_programs):
        met.append(f"Degree/program '{profile.degree_program}' aligns with eligible fields.")
    else:
        unmet.append(
            f"Degree/program '{profile.degree_program}' is outside listed fields ({', '.join(eligible_programs)})."
        )

    # 3. Academic marks / CGPA
    _check_academic_score(profile, scholarship, met, unmet, missing, questions)

    # 4. City / region
    eligible_cities = scholarship.get("eligible_cities", ["All Pakistan"])
    if [c.lower() for c in eligible_cities] == ["all pakistan"]:
        met.append("Open to students across all cities in Pakistan.")
    elif not profile.city:
        missing.append("city")
        questions.append("Which city in Pakistan are you applying or studying from?")
    elif any(profile.city.strip().lower() == city.strip().lower() for city in eligible_cities):
        met.append(f"City '{profile.city}' is within the eligible region.")
    else:
        unmet.append(
            f"City '{profile.city}' is outside listed cities ({', '.join(eligible_cities)})."
        )

    # 5. Financial need requirement (ask without requesting CNIC or bank details)
    if scholarship.get("requires_need_statement"):
        if profile.has_need_context is None:
            missing.append("has_need_context")
            questions.append(
                "This award considers financial need—do you intend to submit a financial need statement?"
            )
        elif profile.has_need_context:
            met.append("Confirmed readiness to provide a financial need statement.")
        else:
            unmet.append("Requires demonstrated financial need.")

    # 6. Soft preference alignment for ranking
    pref = (profile.preferred_type or "").strip().lower()
    stype = scholarship.get("scholarship_type", "").strip().lower()
    pref_bonus = 10 if (not pref or pref == "any" or pref == stype) else 0
    if pref and pref != "any" and pref == stype:
        met.append(f"Matches your preferred scholarship category ({stype}).")

    # Deterministic status & score
    if unmet:
        status = "not_eligible"
    elif missing:
        status = "needs_info"
    else:
        status = "eligible"

    raw_score = 45 + (len(met) * 12) - (len(unmet) * 28) - (len(missing) * 8) + pref_bonus
    score = max(0, min(100, raw_score))

    return EligibilityResult(
        scholarship_id=scholarship["id"],
        status=status,
        score=score,
        met_requirements=met,
        unmet_requirements=unmet,
        missing_fields=missing,
        follow_up_questions=questions,
    )


def evaluate_all(
    profile: StudentProfile, scholarships: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], EligibilityResult]]:
    """Evaluate and sort scholarships by status priority then deterministic score."""
    status_order = {"eligible": 0, "needs_info": 1, "not_eligible": 2}
    evaluated = [(item, evaluate_eligibility(profile, item)) for item in scholarships]
    evaluated.sort(
        key=lambda pair: (status_order[pair[1].status], -pair[1].score, pair[0]["name"])
    )
    return evaluated
