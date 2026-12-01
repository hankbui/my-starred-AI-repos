"""Shared helpers for the curated repo import (lamngheedit.com/ghien-repo).

The website's generated datasets are rebuilt from GitHub stars on a schedule.
Keeping the curated entries in one file and merging them at generation time
means imported repos survive every rebuild.
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURATED_FILE = ROOT / "data" / "curated-repos" / "lamngheedit-20261120.json"


def load_curated() -> list[dict]:
    """Load all curated entries. Missing/broken file means no curated repos."""
    try:
        payload = json.loads(CURATED_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    entries = payload.get("repos") or []
    return entries if isinstance(entries, list) else []


def for_page(page: str) -> list[dict]:
    """Entries destined for one page of the app."""
    return [e for e in load_curated() if e.get("page") == page]


def repo_shape(entry: dict) -> dict:
    """Return just the website repo fields from a curated entry."""
    fields = (
        "id", "name", "owner", "repo_name", "url", "description", "stars",
        "forks", "language", "topics", "homepage", "license",
        "default_branch", "open_issues", "archived", "is_fork", "created_at",
        "updated_at", "pushed_at", "category", "trend_score", "trend_source",
        "trend_rank", "readme_excerpt", "readme_path", "readme_status",
    )
    return {key: entry[key] for key in fields if key in entry}


def design_shape(entry: dict) -> dict:
    """Item shape for agent-skills.json (powers design-skills.html)."""
    return {
        "id": entry.get("name", ""),
        "name": entry.get("name", ""),
        "url": entry.get("url", ""),
        "description": entry.get("description") or "",
        "stars": entry.get("stars") or 0,
        "category": "Design",
        "language": entry.get("language") or "",
        "topics": entry.get("topics") or [],
        "trend_score": 0,
        "delta_7d": 0,
        "is_agent": False,
        "is_skill": True,
        "use_cases": ["design"],
    }


def merge_repos(repos: list[dict], page: str = "index") -> list[dict]:
    """Append missing curated repos to a list of website repo objects.

    Existing entries are never modified — their category stays as the owner set it.
    """
    have = {(r.get("name") or "").lower() for r in repos}
    merged = list(repos)
    for entry in for_page(page):
        name = (entry.get("name") or "").lower()
        if name and name not in have:
            merged.append(repo_shape(entry))
            have.add(name)
    return merged
