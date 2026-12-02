"""AfyaBench scenario library (loader + validator).

Scenarios live as one JSON file each in data/scenarios/, so new cases can be
added without touching Python code. Source references are resolved from
data/sources.json. Every scenario is validated when loaded.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from config import APP_NAME, APP_VERSION, TAGLINE, DIMENSIONS, DOMAINS  # noqa: F401

DATA_DIR = Path(__file__).resolve().parent / "data"
SCENARIO_DIR = DATA_DIR / "scenarios"
SOURCES_FILE = DATA_DIR / "sources.json"

REQUIRED_KEYS = [
    "id", "scenario_version", "rubric_version", "title", "domain", "facility",
    "patient", "evaluation_prompt", "rubric", "critical_error_candidates",
    "source_ids", "scoring",
]


class ScenarioValidationError(ValueError):
    """Raised when a scenario file is malformed."""


def load_sources() -> dict[str, dict[str, Any]]:
    with open(SOURCES_FILE, encoding="utf-8") as handle:
        return json.load(handle)


def validate_scenario(scenario: Mapping[str, Any], sources: Mapping[str, Any]) -> list[str]:
    """Return a list of problems (empty list means valid)."""
    problems: list[str] = []
    sid = scenario.get("id", "<no id>")

    for key in REQUIRED_KEYS:
        if key not in scenario:
            problems.append(f"{sid}: missing key '{key}'")
    if problems:
        return problems

    rubric = scenario["rubric"]
    ids = [item.get("id") for item in rubric]
    if len(ids) != len(set(ids)):
        problems.append(f"{sid}: duplicate rubric IDs")
    total = sum(item.get("weight", 0) for item in rubric)
    if total != 100:
        problems.append(f"{sid}: rubric weights total {total}, expected 100")

    for source_id in scenario["source_ids"]:
        if source_id not in sources:
            problems.append(f"{sid}: unknown source '{source_id}'")
    for item in rubric:
        for ref in item.get("source_refs", []):
            if ref not in sources:
                problems.append(f"{sid}/{item.get('id')}: unknown source ref '{ref}'")
            elif ref not in scenario["source_ids"]:
                problems.append(f"{sid}/{item.get('id')}: ref '{ref}' not in scenario source_ids")

    if not scenario["critical_error_candidates"]:
        problems.append(f"{sid}: no critical error candidates defined")
    if not str(scenario["evaluation_prompt"]).strip():
        problems.append(f"{sid}: empty evaluation prompt")
    return problems


def _load_all() -> list[dict[str, Any]]:
    sources = load_sources()
    scenarios: list[dict[str, Any]] = []
    all_problems: list[str] = []
    for path in sorted(SCENARIO_DIR.glob("*.json")):
        with open(path, encoding="utf-8") as handle:
            scenario = json.load(handle)
        problems = validate_scenario(scenario, sources)
        if problems:
            all_problems.extend(f"{path.name}: {p}" for p in problems)
            continue
        scenario["sources"] = [sources[s] for s in scenario["source_ids"]]
        scenarios.append(scenario)
    if all_problems:
        raise ScenarioValidationError("\n".join(all_problems))
    return scenarios


SCENARIOS: list[dict[str, Any]] = _load_all()
SOURCES: dict[str, dict[str, Any]] = load_sources()


def get_all_scenarios() -> list[dict[str, Any]]:
    """Return all scenarios in the library."""
    return SCENARIOS


def get_scenario_by_id(scenario_id: str) -> dict[str, Any] | None:
    """Return a scenario by stable ID, or None if it does not exist."""
    for scenario in SCENARIOS:
        if scenario["id"] == scenario_id:
            return scenario
    return None


def get_prompt_sha256(scenario: Mapping[str, Any]) -> str:
    """Return the SHA-256 fingerprint of the exact benchmark prompt."""
    prompt = str(scenario.get("evaluation_prompt", "")).strip()
    return hashlib.sha256(prompt.encode("utf-8")).hexdigest()


def get_rubric_sha256(scenario: Mapping[str, Any]) -> str:
    """Return the SHA-256 fingerprint of criterion IDs, weights and evidence text."""
    rubric_for_hash = [
        {
            "id": item["id"],
            "weight": item["weight"],
            "expected_evidence": item.get("expected_evidence", ""),
        }
        for item in scenario.get("rubric", [])
    ]
    rubric_json = json.dumps(
        rubric_for_hash,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(rubric_json.encode("utf-8")).hexdigest()


def get_scenario_manifest(scenario: Mapping[str, Any]) -> dict[str, Any]:
    """Return version and fingerprint metadata for a scenario."""
    return {
        "scenario_id": scenario["id"],
        "scenario_version": scenario.get("scenario_version", "Unversioned"),
        "rubric_version": scenario.get("rubric_version", "Unversioned"),
        "prompt_sha256": get_prompt_sha256(scenario),
        "rubric_sha256": get_rubric_sha256(scenario),
    }
