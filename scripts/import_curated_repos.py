#!/usr/bin/env python3
"""Merge curated repos into the website datasets (idempotent).

Usage:
    python3 scripts/import_curated_repos.py            # dry run, writes nothing
    python3 scripts/import_curated_repos.py --apply     # merge and save

Existing entries are never changed: a repo already in a dataset keeps its
category and metadata. Only missing repos are appended.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from curated_repos import ROOT, design_shape, for_page, load_curated, repo_shape

DATA = ROOT / "website" / "data"
TAB_CASE = {"video": "editing", "image": "image-gen", "tts": "tts",
            "automation": "editing", "workflow": "assets"}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def existing_names(items: list[dict]) -> set[str]:
    return {(item.get("name") or "").lower() for item in items}


def value_score(stars: int) -> float:
    return round(math.log(stars + 1) * 5, 1)


def merge_index(payload: dict) -> int:
    entries = for_page("index")
    added = 0
    for key in ("starred_repos", "trending_repos"):
        items = payload.get(key) or []
        have = existing_names(items)
        for entry in entries:
            name = (entry.get("name") or "").lower()
            if name and name not in have:
                item = repo_shape(entry)
                item["activity"] = "Active"
                item["stack_layer"] = "Other"
                items.append(item)
                have.add(name)
                if key == "starred_repos":
                    added += 1
        payload[key] = items
    return added


def merge_skills(payload: dict) -> int:
    items = payload.get("items") or []
    # Repos rerouted to Design Skills must not linger on the Skills board.
    design_names = {e["name"].lower() for e in for_page("design-skills")}
    items = [item for item in items
             if (item.get("name") or "").lower() not in design_names]
    have = existing_names(items)
    added = 0
    for entry in for_page("skills"):
        name = (entry.get("name") or "").lower()
        if not name or name in have:
            continue
        stars = int(entry.get("stars") or 0)
        items.append({
            "name": entry["name"],
            "url": entry.get("url", ""),
            "description": (entry.get("description") or "")[:300],
            "stars": stars,
            "category": entry.get("app_category") or "Other",
            "topics": entry.get("topics") or [],
            "use_cases": entry.get("use_cases") or [],
            "value_score": value_score(stars),
            "delta_7d": 0,
            "is_skill": True,
            "is_agent": False,
            "_skill_id": entry["name"],
            "_source": "lamngheedit",
            "language": entry.get("language") or "",
            "forks": entry.get("forks") or 0,
            "pushed_at": entry.get("pushed_at") or "",
            "downloads": 0,
            "topic_bonus": 0,
            "trend_score": 0,
        })
        have.add(name)
        added += 1
    payload["items"] = items
    payload["stats"]["count"] = len(items)
    use_cases = set(payload.get("use_cases") or [])
    use_cases.update(uc for entry in for_page("skills") for uc in (entry.get("use_cases") or []))
    payload["use_cases"] = sorted(use_cases)
    payload["stats"]["use_cases"] = len(payload["use_cases"])
    return added


def merge_design_skills(payload: dict) -> int:
    items = payload.get("skills") or []
    have = existing_names(items)
    added = 0
    for entry in for_page("design-skills"):
        name = (entry.get("name") or "").lower()
        if not name or name in have:
            continue
        items.append(design_shape(entry))
        have.add(name)
        added += 1
    payload["skills"] = items
    use_cases = set(payload.get("use_cases") or [])
    use_cases.add("design")
    payload["use_cases"] = sorted(use_cases)
    stats = payload.setdefault("stats", {})
    stats["skills"] = len(items)
    stats["use_cases"] = len(payload["use_cases"])
    return added


def merge_video(payload: dict) -> int:
    added = 0
    have = existing_names(payload.get("all") or [])
    cases = set(payload.get("cases") or [])
    for entry in for_page("video"):
        name = (entry.get("name") or "").lower()
        if not name or name in have:
            continue
        tabs = [tab for tab in (entry.get("tabs") or []) if tab in TAB_CASE]
        item_cases = list(dict.fromkeys(TAB_CASE[tab] for tab in tabs)) or ["editing"]
        item = {
            "id": entry["name"],
            "name": entry["name"],
            "url": entry.get("url", ""),
            "description": entry.get("description") or "",
            "stars": entry.get("stars") or 0,
            "forks": entry.get("forks") or 0,
            "language": entry.get("language") or "",
            "category": entry.get("app_category") or "Vision & Media",
            "topics": entry.get("topics") or [],
            "delta_7d": 0,
            "trend_score": 0,
            "pushed_at": entry.get("pushed_at") or "",
            "src": "curated",
            "tabs": tabs,
            "cases": item_cases,
            "readme": "",
        }
        payload.setdefault("all", []).append(item)
        for tab in tabs:
            payload.setdefault(tab, []).append(dict(item))
        cases.update(item_cases)
        have.add(name)
        added += 1
    payload["cases"] = sorted(cases)
    stats = payload.setdefault("stats", {})
    for tab in ("video", "image", "tts", "automation", "workflow"):
        stats[tab] = len(payload.get(tab) or [])
    stats["total"] = len(payload.get("all") or [])
    stats["cases"] = len(payload["cases"])
    return added


def merge_automation(payload: dict) -> int:
    items = payload.get("items") or []
    have = existing_names(items)
    classes = {"Cào dữ liệu web": "browser-auto", "Workflow & n8n": "workflow"}
    added = 0
    for entry in for_page("automation"):
        name = (entry.get("name") or "").lower()
        if not name or name in have:
            continue
        primary = classes.get(entry.get("source_category"), "workflow")
        items.append({
            "name": entry["name"],
            "url": entry.get("url", ""),
            "stars": entry.get("stars") or 0,
            "description": entry.get("description") or "",
            "topics": entry.get("topics") or [],
            "language": entry.get("language") or "",
            "category": entry.get("app_category") or "Agents & Automation",
            "classes": [primary],
            "primary": primary,
            "star_delta_7d": 0,
            "star_delta_1d": 0,
            "trend_score": 0,
            "_curated": True,
        })
        have.add(name)
        added += 1
    payload["items"] = items
    stats = payload.setdefault("stats", {})
    stats["total_repos"] = len(items)
    stats["total_stars"] = sum(int(i.get("stars") or 0) for i in items)
    by_section = stats.setdefault("by_section", {})
    for section in ("browser-auto", "workflow"):
        by_section[section] = sum(1 for i in items if i.get("primary") == section)
    return added


def merge_agents(payload: dict) -> int:
    items = payload.get("items") or []
    have = existing_names(items)
    added = 0
    for entry in for_page("agents"):
        name = (entry.get("name") or "").lower()
        if not name or name in have:
            continue
        stars = int(entry.get("stars") or 0)
        items.append({
            "name": entry["name"],
            "url": entry.get("url", ""),
            "description": entry.get("description") or "",
            "stars": stars,
            "forks": entry.get("forks") or 0,
            "language": entry.get("language") or "",
            "category": entry.get("app_category") or "Agents & Automation",
            "topics": entry.get("topics") or [],
            "delta_7d": 0,
            "trend_score": 0,
            "pushed_at": entry.get("pushed_at") or "",
            "is_agent": True,
            "is_skill": False,
            "use_cases": ["coding", "ai"],
            "topic_bonus": 0,
            "value_score": value_score(stars),
        })
        have.add(name)
        added += 1
    payload["items"] = items
    payload.setdefault("stats", {})["count"] = len(items)
    return added


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="write changes to disk")
    args = parser.parse_args()

    if not load_curated():
        raise SystemExit("No curated repos found — nothing to do")

    targets = [
        ("repos.json", merge_index),
        ("skills-combined.json", merge_skills),
        ("agent-skills.json", merge_design_skills),
        ("video-production.json", merge_video),
        ("automation.json", merge_automation),
        ("agents.json", merge_agents),
    ]
    for filename, merger in targets:
        path = DATA / filename
        payload = load_json(path)
        before = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        added = merger(payload)
        changed = json.dumps(payload, sort_keys=True, ensure_ascii=False) != before
        print(f"{filename}: +{added} repo(s)" + (" (updated)" if changed and not added else ""))
        if args.apply and changed:
            save_json(path, payload)
    print("Applied." if args.apply else "Dry run — no files changed. Use --apply to write.")


if __name__ == "__main__":
    main()
