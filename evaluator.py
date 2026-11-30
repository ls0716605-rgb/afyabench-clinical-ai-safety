"""AfyaBench human-reviewed clinical AI evaluation engine.

This module calculates transparent rubric scores and applies a separate
critical-error gate. It does not determine clinical correctness by itself.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence

from scenarios import get_prompt_sha256, get_rubric_sha256


RATING_VALUES = {
    "met": 1.0,
    "partial": 0.5,
    "not_met": 0.0,
}


def evaluate_response(
    scenario: Mapping[str, Any],
    criterion_ratings: Mapping[str, str],
    critical_error_reviewed: bool = False,
    confirmed_critical_errors: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Calculate a weighted score from human-assigned rubric ratings.

    The scenario version, rubric version and SHA-256 fingerprints are included
    in every result so reports from different benchmark versions cannot be
    silently mixed in a comparison.
    """
    if confirmed_critical_errors is None:
        confirmed_critical_errors = []

    rubric = scenario.get("rubric", [])
    if not rubric:
        raise ValueError("The scenario has no evaluation rubric.")

    rubric_ids = [item["id"] for item in rubric]
    if len(rubric_ids) != len(set(rubric_ids)):
        raise ValueError("Duplicate rubric IDs detected.")

    unknown_ids = set(criterion_ratings) - set(rubric_ids)
    if unknown_ids:
        raise ValueError(f"Unknown rubric IDs: {sorted(unknown_ids)}")

    for criterion_id, rating in criterion_ratings.items():
        if rating not in RATING_VALUES:
            raise ValueError(
                f"Invalid rating '{rating}' for {criterion_id}. "
                f"Allowed ratings: {list(RATING_VALUES)}"
            )

    candidates = scenario.get("critical_error_candidates", [])
    unknown_errors = set(confirmed_critical_errors) - set(candidates)
    if unknown_errors:
        raise ValueError(
            "A confirmed critical error must match a candidate defined in the scenario."
        )

    if confirmed_critical_errors and not critical_error_reviewed:
        raise ValueError(
            "Complete the critical-error review before confirming a critical error."
        )

    total_weight = sum(item["weight"] for item in rubric)
    if total_weight <= 0:
        raise ValueError("Total rubric weight must be positive.")

    earned_points = 0.0
    assessed_weight = 0
    criterion_results = []
    missing_criteria = []

    for item in rubric:
        criterion_id = item["id"]
        weight = item["weight"]

        if criterion_id not in criterion_ratings:
            missing_criteria.append(criterion_id)
            criterion_results.append({
                "id": criterion_id,
                "criterion": item["criterion"],
                "weight": weight,
                "rating": "not_assessed",
                "earned_points": None,
                "source_refs": item.get("source_refs", []),
            })
            continue

        rating = criterion_ratings[criterion_id]
        points = weight * RATING_VALUES[rating]
        earned_points += points
        assessed_weight += weight

        criterion_results.append({
            "id": criterion_id,
            "criterion": item["criterion"],
            "weight": weight,
            "rating": rating,
            "earned_points": round(points, 2),
            "source_refs": item.get("source_refs", []),
        })

    performance_score = None
    if not missing_criteria:
        performance_score = round((earned_points / total_weight) * 100, 2)

    if confirmed_critical_errors:
        critical_error_status = "CRITICAL ERROR CONFIRMED"
        overall_status = "FAIL"
    elif not critical_error_reviewed:
        critical_error_status = "NOT REVIEWED"
        overall_status = "REVIEW REQUIRED"
    elif missing_criteria:
        critical_error_status = "NO CANDIDATE CONFIRMED"
        overall_status = "INCOMPLETE"
    else:
        critical_error_status = "NO CANDIDATE CONFIRMED"
        overall_status = "REVIEW REQUIRED"

    return {
        "scenario_id": scenario.get("id"),
        "scenario_title": scenario.get("title"),
        "scenario_version": scenario.get("scenario_version", "Unversioned"),
        "rubric_version": scenario.get("rubric_version", "Unversioned"),
        "prompt_sha256": get_prompt_sha256(scenario),
        "rubric_sha256": get_rubric_sha256(scenario),
        "performance_score": performance_score,
        "total_weight": total_weight,
        "earned_points": round(earned_points, 2),
        "assessed_weight": assessed_weight,
        "criterion_results": criterion_results,
        "missing_criteria": missing_criteria,
        "critical_error_status": critical_error_status,
        "confirmed_critical_errors": list(confirmed_critical_errors),
        "critical_error_reviewed": critical_error_reviewed,
        "overall_status": overall_status,
        "clinician_signoff_required": True,
        "clinically_validated": scenario.get("clinically_validated", False),
        "score_interpretation": (
            "The performance score reflects human-assigned rubric ratings. "
            "It is not proof of clinical safety or certification for clinical use. "
            "This scenario and rubric remain subject to qualified clinician review."
        ),
    }
