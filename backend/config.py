"""Backend configuration for ScholarMate AI."""

from dataclasses import dataclass
import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    ai_mode: str
    gcp_project_id: str
    gcp_location: str
    gemini_model: str
    data_path: Path
    frontend_dir: Path


def get_settings() -> Settings:
    """Return current backend configuration without exposing secrets."""
    raw_mode = os.getenv("SCHOLARMATE_AI_MODE", "mock").strip().lower()
    ai_mode = raw_mode if raw_mode in {"mock", "vertex"} else "mock"

    return Settings(
        ai_mode=ai_mode,
        gcp_project_id=os.getenv("GCP_PROJECT_ID", "devfest-buildathon-516515").strip(),
        gcp_location=os.getenv("GCP_LOCATION", "us-central1").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        data_path=BASE_DIR / "data" / "scholarships.json",
        frontend_dir=BASE_DIR / "frontend",
    )
