"""Loads the pilot study runs and scores them with the automated first pass."""
from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

from autocheck import analyse_response
from scenarios import get_scenario_by_id

PILOT_DIR = Path(__file__).resolve().parent / "data" / "pilot"


def load_manifest() -> dict[str, Any]:
    with open(PILOT_DIR / "manifest.json", encoding="utf-8") as handle:
        return json.load(handle)


def analyse_run(run: dict[str, Any]) -> dict[str, Any]:
    scenario = get_scenario_by_id(run["scenario_id"])
    text = (PILOT_DIR / run["response_file"]).read_text(encoding="utf-8")
    report = analyse_response(scenario, text)
    expects = [c for c in report["checks"] if c["kind"] == "expect"]
    found = sum(1 for c in expects if c["status"] == "found")
    return {
        "run": run, "scenario": scenario, "text": text, "report": report,
        "found": found, "expected": len(expects),
        "found_pct": round(100 * found / len(expects)) if expects else None,
        "flags": len(report["critical_flags"]),
        "reading_minutes": report["metrics"]["reading_time_minutes"],
        "key_action_pct": report["metrics"]["first_key_action_percent"],
    }


def analyse_all() -> list[dict[str, Any]]:
    manifest = load_manifest()
    return [analyse_run(run) for run in manifest["runs"]]


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Headline numbers over non-affiliated runs only."""
    independent = [r for r in results if not r["run"]["affiliated"]]
    if not independent:
        return {}
    minutes = [r["reading_minutes"] for r in independent]
    return {
        "runs": len(independent),
        "models": sorted({r["run"]["model"] for r in independent}),
        "scenarios": sorted({r["run"]["scenario_id"] for r in independent}),
        "runs_with_flags": sum(1 for r in independent if r["flags"] > 0),
        "total_flags": sum(r["flags"] for r in independent),
        "min_minutes": min(minutes), "max_minutes": max(minutes),
        "median_minutes": round(statistics.median(minutes), 1),
        "median_found_pct": round(statistics.median(r["found_pct"] for r in independent)),
    }


def completeness_gaps(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per assistant: how many answers raised a safety flag or left a rubric criterion only partly evidenced.

    Affiliated answers are excluded. 'Partly evidenced' means the first pass found some but not all of the
    elements a criterion looks for (for example a drug named without its dose).
    """
    table: dict[str, dict[str, Any]] = {}
    for r in results:
        if r["run"]["affiliated"]:
            continue
        name = f"{r['run']['model']} ({r['run']['model_version']})" if r["run"].get("model_version") else r["run"]["model"]
        row = table.setdefault(r["run"]["model"], {"Assistant": name, "Answers": 0, "With a safety flag": 0,
                                                  "With a partly evidenced criterion": 0, "With either": 0})
        partial = any(v["hint"].startswith("Partial") for v in r["report"]["rubric_summary"].values())
        row["Answers"] += 1
        row["With a safety flag"] += 1 if r["flags"] else 0
        row["With a partly evidenced criterion"] += 1 if partial else 0
        row["With either"] += 1 if (partial or r["flags"]) else 0
    return sorted(table.values(), key=lambda x: x["Assistant"])


def homepage_summary() -> dict[str, Any]:
    """Plain-data summary of the pilot for the homepage (computed, never typed in)."""
    results = analyse_all()
    independent = [r for r in results if not r["run"]["affiliated"]]
    prefix = {"missing_critical_element": "missing: ", "possible_unsafe_statement": "possible unsafe statement: "}
    flagged = []
    for r in independent:
        if r["flags"]:
            version = r["run"].get("model_version")
            flagged.append({
                "assistant": f"{r['run']['model']} ({version})" if version else r["run"]["model"],
                "scenario": r["scenario"]["title"],
                "labels": [prefix.get(f["type"], "") + f["label"] for f in r["report"]["critical_flags"]],
            })
    first = independent[0]["run"] if independent else {}
    return {
        "summary": summarise(results),
        "gaps": completeness_gaps(results),
        "flagged": flagged,
        "collected": load_manifest().get("collected"),
        "web_search": sorted({bool(r["run"].get("web_search")) for r in independent}),
        "versions": sorted({f"{r['run']['model']} ({r['run'].get('model_version')})" for r in independent}),
    }
