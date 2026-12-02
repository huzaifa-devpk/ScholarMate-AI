"""FastAPI entry point for ScholarMate AI."""

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.config import get_settings
from backend.eligibility import evaluate_all, evaluate_eligibility
from backend.gemini_service import (
    explain_and_prioritize,
    generate_application_assistant,
)
from backend.models import (
    AssistantRequest,
    AssistantResponse,
    MatchRequest,
    MatchResponse,
    ScholarshipMatchItem,
    SourceInfo,
)
from backend.scholarship_store import (
    get_scholarship_by_id,
    load_scholarships,
    search_scholarships,
)

settings = get_settings()

app = FastAPI(
    title="ScholarMate AI",
    description="AI scholarship discovery and application assistant for Pakistani students.",
    version="0.1.0",
)

if settings.frontend_dir.exists():
    app.mount(
        "/static",
        StaticFiles(directory=str(settings.frontend_dir)),
        name="static",
    )


@app.get("/")
def serve_index() -> FileResponse:
    """Serve the ScholarMate AI web application."""
    index_path = settings.frontend_dir / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found.")
    return FileResponse(str(index_path))


@app.get("/api/health")
def health_check() -> dict:
    """Return non-sensitive service status for the frontend status banner."""
    records = load_scholarships(settings.data_path)
    return {
        "status": "ok",
        "app": "ScholarMate AI",
        "ai_mode": settings.ai_mode,
        "gcp_project_id": settings.gcp_project_id,
        "scholarships_loaded": len(records),
        "dataset_contains_demo_records": any(r.get("is_demo", False) for r in records),
    }


@app.get("/api/scholarships")
def list_scholarships(
    q: str = Query(default="", max_length=120),
    scholarship_type: str = Query(default="", max_length=40),
    education_level: str = Query(default="", max_length=40),
) -> dict:
    """Search the curated scholarship dataset deterministically."""
    items = search_scholarships(
        query=q,
        scholarship_type=scholarship_type,
        education_level=education_level,
        path=settings.data_path,
    )
    return {"count": len(items), "scholarships": items}


@app.post("/api/match", response_model=MatchResponse)
def match_scholarships(request: MatchRequest) -> MatchResponse:
    """Run deterministic search + eligibility checks, then explain and rank with Gemini/Mock AI."""
    candidates = search_scholarships(
        query=request.search_query or "",
        path=settings.data_path,
    )
    evaluated = evaluate_all(request.profile, candidates)

    unique_questions: list[str] = []
    for _, elig in evaluated:
        for question in elig.follow_up_questions:
            if question not in unique_questions:
                unique_questions.append(question)

    ai_mode_used, ai_notice, ranked = explain_and_prioritize(
        request.profile, evaluated, settings=settings
    )

    matches = [
        ScholarshipMatchItem(
            id=item["id"],
            name=item["name"],
            provider=item["provider"],
            is_demo=bool(item.get("is_demo", True)),
            demo_label=item.get("demo_label", "SAMPLE / DEMO RECORD"),
            scholarship_type=item["scholarship_type"],
            deadline=item["deadline"],
            award_summary=item["award_summary"],
            eligibility_summary=item["eligibility_summary"],
            required_documents=item.get("required_documents", []),
            source=SourceInfo(**item["source"]),
            eligibility=elig,
            priority_rank=rank,
            ai_explanation=explanation,
        )
        for item, elig, rank, explanation in ranked
    ]

    return MatchResponse(
        ai_mode_used=ai_mode_used,
        ai_notice=ai_notice,
        total_found=len(matches),
        missing_profile_questions=unique_questions,
        matches=matches,
    )


@app.post("/api/assistant", response_model=AssistantResponse)
def build_application_assistant(request: AssistantRequest) -> AssistantResponse:
    """Generate a personalized checklist and editable personal statement for a chosen scholarship."""
    scholarship = get_scholarship_by_id(request.scholarship_id, path=settings.data_path)
    if scholarship is None:
        raise HTTPException(
            status_code=404,
            detail=f"Scholarship '{request.scholarship_id}' was not found in curated dataset.",
        )

    eligibility = evaluate_eligibility(request.profile, scholarship)
    ai_mode_used, ai_notice, checklist, draft, notes = generate_application_assistant(
        profile=request.profile,
        scholarship=scholarship,
        eligibility=eligibility,
        student_notes=request.student_notes,
        settings=settings,
    )

    return AssistantResponse(
        scholarship_id=scholarship["id"],
        scholarship_name=scholarship["name"],
        is_demo=bool(scholarship.get("is_demo", True)),
        demo_label=scholarship.get("demo_label", "SAMPLE / DEMO RECORD"),
        source=SourceInfo(**scholarship["source"]),
        ai_mode_used=ai_mode_used,
        ai_notice=ai_notice,
        eligibility=eligibility,
        checklist=checklist,
        personal_statement_draft=draft,
        notes_for_student=notes,
    )
