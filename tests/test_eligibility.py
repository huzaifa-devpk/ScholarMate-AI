"""Unit tests for ScholarMate AI deterministic eligibility and dataset rules."""

from backend.eligibility import evaluate_all, evaluate_eligibility
from backend.models import StudentProfile
from backend.scholarship_store import load_scholarships, search_scholarships


def test_dataset_records_are_labelled_demo_with_sources() -> None:
    records = load_scholarships()
    assert len(records) >= 5
    for item in records:
        assert item["is_demo"] is True
        assert "DEMO" in item["demo_label"].upper()
        assert item["source"]["label"]
        assert item["source"]["url"]


def test_eligible_undergrad_stem_student() -> None:
    profile = StudentProfile(
        education_level="undergraduate",
        degree_program="Computer Science",
        cgpa=3.5,
        city="Lahore",
        preferred_type="stem",
        has_need_context=False,
    )
    stem_records = search_scholarships(query="STEM")
    assert len(stem_records) == 1

    result = evaluate_eligibility(profile, stem_records[0])
    assert result.status == "eligible"
    assert result.unmet_requirements == []
    assert result.missing_fields == []


def test_missing_profile_fields_prompt_instead_of_assuming() -> None:
    profile = StudentProfile(education_level="undergraduate")
    records = load_scholarships()
    evaluated = evaluate_all(profile, records)

    stem_pair = next(pair for pair in evaluated if pair[0]["id"] == "demo-pk-stem-tech")
    result = stem_pair[1]
    assert result.status == "needs_info"
    assert "degree_program" in result.missing_fields
    assert "academic_score" in result.missing_fields
    assert len(result.follow_up_questions) >= 2


def test_city_and_cgpa_mismatch_marks_not_eligible() -> None:
    profile = StudentProfile(
        education_level="masters",
        degree_program="Computer Science",
        cgpa=2.7,
        city="Quetta",
    )
    sindh_records = search_scholarships(query="Sindh")
    assert len(sindh_records) == 1

    result = evaluate_eligibility(profile, sindh_records[0])
    assert result.status == "not_eligible"
    assert len(result.unmet_requirements) == 2
