"""Gemini service module prepared for Google Cloud Vertex AI with local Mock AI mode."""

import json
import logging
from typing import Any

from backend.config import Settings, get_settings
from backend.models import EligibilityResult, StudentProfile

logger = logging.getLogger(__name__)


def _create_vertex_client(settings: Settings) -> Any:
    """Instantiate a Google GenAI client configured for Vertex AI via ADC."""
    from google import genai

    return genai.Client(
        vertexai=True,
        project=settings.gcp_project_id,
        location=settings.gcp_location,
    )


def _mock_explain_match(
    profile: StudentProfile,
    scholarship: dict[str, Any],
    eligibility: EligibilityResult,
) -> str:
    """Produce a clear grounded explanation in Mock AI mode."""
    demo_tag = "[Demo Record] " if scholarship.get("is_demo") else ""
    if eligibility.status == "eligible":
        met_preview = " ".join(eligibility.met_requirements[:2])
        return (
            f"{demo_tag}Strong match (score {eligibility.score}/100). "
            f"{met_preview} Review the listed documents and verify the official deadline ({scholarship['deadline']})."
        )
    if eligibility.status == "needs_info":
        missing_text = ", ".join(eligibility.missing_fields)
        return (
            f"{demo_tag}Potential match pending details (score {eligibility.score}/100). "
            f"Provide missing information ({missing_text}) before confirming eligibility."
        )
    unmet_preview = " ".join(eligibility.unmet_requirements[:2])
    return (
        f"{demo_tag}Currently not eligible based on deterministic checks. {unmet_preview}"
    )


def _mock_application_assistant(
    profile: StudentProfile,
    scholarship: dict[str, Any],
    eligibility: EligibilityResult,
    student_notes: str | None,
) -> tuple[list[str], str, list[str]]:
    """Build a tailored checklist and editable personal statement draft in Mock AI mode."""
    checklist: list[str] = [
        f"Confirm official eligibility criteria and deadline ({scholarship['deadline']}) on the provider's official portal.",
    ]
    for doc in scholarship.get("required_documents", []):
        checklist.append(f"Prepare document: {doc}.")

    if eligibility.missing_fields:
        checklist.append(
            f"Fill in missing profile details before submitting: {', '.join(eligibility.missing_fields)}."
        )
    checklist.append(
        "Review and customize the personal statement draft below with specific academic projects or community impact."
    )
    checklist.append(
        "Do not upload CNIC or sensitive documents to third-party tools; submit official verification only on the provider's verified portal."
    )

    edu = profile.education_level or "[Your Education Level]"
    program = profile.degree_program or "[Your Degree/Program]"
    city = profile.city or "[Your City]"
    score_phrase = (
        f"a CGPA of {profile.cgpa:.2f}/4.0"
        if profile.cgpa is not None
        else (
            f"{profile.marks_percentage:.1f}% marks"
            if profile.marks_percentage is not None
            else "[your academic CGPA/marks]"
        )
    )
    goal = (
        profile.career_goal
        or student_notes
        or "applying my academic training to solve practical challenges in Pakistan"
    )

    draft = (
        f"Dear Selection Committee,\n\n"
        f"I am writing to express my strong interest in the {scholarship['name']} offered by "
        f"{scholarship['provider']}. Currently pursuing my {edu} studies in {program} from {city} "
        f"with {score_phrase}, I am committed to maintaining academic excellence while creating measurable community impact.\n\n"
        f"My primary academic and career focus is {goal}. Receiving this scholarship would allow me to "
        f"dedicate my full attention to coursework, research, and practical skill-building without financial barriers.\n\n"
        f"Thank you for considering my application. I look forward to contributing positively to my field and institution.\n\n"
        f"Sincerely,\n[Your Full Name]"
    )

    notes = [
        "Mock AI mode generated this structured draft locally using your profile and the curated scholarship record.",
        "Edit the text freely to add concrete achievements, extracurriculars, or project outcomes.",
    ]
    if scholarship.get("is_demo"):
        notes.append(
            "Reminder: This is a sample/demo scholarship entry. Verify official requirements before submitting an application."
        )
    return checklist, draft, notes


def explain_and_prioritize(
    profile: StudentProfile,
    evaluated_items: list[tuple[dict[str, Any], EligibilityResult]],
    settings: Settings | None = None,
) -> tuple[str, str, list[tuple[dict[str, Any], EligibilityResult, int, str]]]:
    """Explain and prioritize matched scholarships using Vertex AI Gemini or Mock AI mode."""
    cfg = settings or get_settings()

    if cfg.ai_mode != "vertex":
        ranked = [
            (item, elig, idx + 1, _mock_explain_match(profile, item, elig))
            for idx, (item, elig) in enumerate(evaluated_items)
        ]
        return (
            "mock",
            "Running in Mock AI mode (no GCP credentials required). Switch SCHOLARMATE_AI_MODE=vertex once ADC is configured.",
            ranked,
        )

    try:
        from google.genai import types

        client = _create_vertex_client(cfg)
        payload = {
            "student_profile": profile.model_dump(exclude_none=True),
            "evaluated_scholarships": [
                {
                    "id": item["id"],
                    "name": item["name"],
                    "provider": item["provider"],
                    "is_demo": item.get("is_demo", True),
                    "deadline": item["deadline"],
                    "source": item["source"],
                    "deterministic_eligibility": elig.model_dump(),
                }
                for item, elig in evaluated_items
            ],
        }
        prompt = (
            "You are ScholarMate AI for Pakistani university students. "
            "Do NOT invent scholarships and do NOT override deterministic_eligibility.status. "
            "Given the JSON below, return a JSON object with key 'items' containing an array of objects "
            "with keys: 'id' (string), 'priority_rank' (integer starting at 1), and 'ai_explanation' "
            "(2 concise sentences grounded only in the provided eligibility results, deadline, and demo status).\n\n"
            f"{json.dumps(payload, ensure_ascii=False)}"
        )

        response = client.models.generate_content(
            model=cfg.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json",
            ),
        )
        parsed = json.loads(response.text)
        by_id = {
            entry["id"]: entry
            for entry in parsed.get("items", [])
            if isinstance(entry, dict) and "id" in entry
        }

        ranked_results = []
        for idx, (item, elig) in enumerate(evaluated_items):
            ai_entry = by_id.get(item["id"], {})
            rank = int(ai_entry.get("priority_rank", idx + 1))
            explanation = str(
                ai_entry.get("ai_explanation")
                or _mock_explain_match(profile, item, elig)
            )
            ranked_results.append((item, elig, rank, explanation))

        ranked_results.sort(key=lambda row: row[2])
        return (
            "vertex",
            f"Powered by Google Cloud Vertex AI ({cfg.gemini_model}, project {cfg.gcp_project_id}).",
            ranked_results,
        )
    except Exception as exc:
        logger.warning("Vertex AI call unavailable; falling back to Mock AI mode: %s", exc)
        ranked = [
            (item, elig, idx + 1, _mock_explain_match(profile, item, elig))
            for idx, (item, elig) in enumerate(evaluated_items)
        ]
        return (
            "mock_fallback",
            "Vertex AI authentication is not active locally yet; safely fell back to Mock AI mode.",
            ranked,
        )


def generate_application_assistant(
    profile: StudentProfile,
    scholarship: dict[str, Any],
    eligibility: EligibilityResult,
    student_notes: str | None = None,
    settings: Settings | None = None,
) -> tuple[str, str, list[str], str, list[str]]:
    """Generate a personalized application checklist and editable personal statement draft."""
    cfg = settings or get_settings()

    if cfg.ai_mode != "vertex":
        checklist, draft, notes = _mock_application_assistant(
            profile, scholarship, eligibility, student_notes
        )
        return (
            "mock",
            "Generated in Mock AI mode (local testing).",
            checklist,
            draft,
            notes,
        )

    try:
        from google.genai import types

        client = _create_vertex_client(cfg)
        context = {
            "student_profile": profile.model_dump(exclude_none=True),
            "scholarship": {
                "name": scholarship["name"],
                "provider": scholarship["provider"],
                "is_demo": scholarship.get("is_demo", True),
                "deadline": scholarship["deadline"],
                "required_documents": scholarship.get("required_documents", []),
                "eligibility_summary": scholarship.get("eligibility_summary", ""),
            },
            "deterministic_eligibility": eligibility.model_dump(),
            "student_notes": student_notes or "",
        }
        prompt = (
            "You are ScholarMate AI helping a Pakistani student prepare a scholarship application. "
            "Do NOT ask for CNIC numbers, passwords, or sensitive PII, and do NOT invent facts about the student. "
            "Return a JSON object with keys:\n"
            "- 'checklist': array of 5-7 concrete action steps\n"
            "- 'personal_statement_draft': editable 180-250 word draft tailored to the student profile and scholarship\n"
            "- 'notes_for_student': array of 2-3 helpful tips or missing details to fill in.\n\n"
            f"{json.dumps(context, ensure_ascii=False)}"
        )

        response = client.models.generate_content(
            model=cfg.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.4,
                response_mime_type="application/json",
            ),
        )
        parsed = json.loads(response.text)
        checklist = [str(step) for step in parsed.get("checklist", [])]
        draft = str(parsed.get("personal_statement_draft", "")).strip()
        notes = [str(n) for n in parsed.get("notes_for_student", [])]

        if not checklist or not draft:
            raise ValueError("Incomplete structured JSON returned by Vertex AI.")

        return (
            "vertex",
            f"Generated via Google Cloud Vertex AI ({cfg.gemini_model}).",
            checklist,
            draft,
            notes,
        )
    except Exception as exc:
        logger.warning("Vertex AI assistant fallback to Mock AI mode: %s", exc)
        checklist, draft, notes = _mock_application_assistant(
            profile, scholarship, eligibility, student_notes
        )
        return (
            "mock_fallback",
            "Vertex AI authentication is not active locally yet; safely fell back to Mock AI mode.",
            checklist,
            draft,
            notes,
        )
