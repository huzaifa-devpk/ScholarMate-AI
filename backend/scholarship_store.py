"""Curated scholarship dataset loader and search tool."""

import json
from pathlib import Path
from typing import Any, Optional

from backend.config import get_settings


def load_scholarships(path: Optional[Path] = None) -> list[dict[str, Any]]:
    """Load curated scholarship records from disk."""
    target = path or get_settings().data_path
    with target.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("Scholarship dataset must be a JSON array.")
    return data


def get_scholarship_by_id(
    scholarship_id: str, path: Optional[Path] = None
) -> Optional[dict[str, Any]]:
    """Find a single curated scholarship by its unique ID."""
    for item in load_scholarships(path):
        if item.get("id") == scholarship_id:
            return item
    return None


def search_scholarships(
    query: str = "",
    scholarship_type: str = "",
    education_level: str = "",
    path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Filter curated scholarships using deterministic keyword and attribute matching."""
    records = load_scholarships(path)
    q = query.strip().lower()
    stype = scholarship_type.strip().lower()
    edu = education_level.strip().lower()

    results: list[dict[str, Any]] = []
    for record in records:
        if stype and stype != "any" and record.get("scholarship_type", "").lower() != stype:
            continue

        levels = [lvl.lower() for lvl in record.get("education_levels", [])]
        if edu and levels and edu not in levels:
            continue

        if q:
            haystack = " ".join(
                [
                    str(record.get("name", "")),
                    str(record.get("provider", "")),
                    str(record.get("scholarship_type", "")),
                    str(record.get("eligibility_summary", "")),
                    " ".join(record.get("eligible_programs", [])),
                    " ".join(record.get("eligible_cities", [])),
                ]
            ).lower()
            if q not in haystack:
                continue

        results.append(record)

    return results
