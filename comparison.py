"""AfyaBench model-comparison utilities.

Compares evidence-linked, qualified-reviewer-attested reports only when the
scenario, versions, rubric, prompt and reviewer review state all match.
"""

from __future__ import annotations

from typing import Any, Mapping, Sequence


class ComparisonError(ValueError):
    """Raised when reports are incomplete or not directly comparable."""


def _evaluation_from_record(record: Mapping[str, Any]) -> Mapping[str, Any]:
    report = record.get("report", record)
    if not isinstance(report, Mapping):
        raise ComparisonError("Each model record must contain a report object.")
    evaluation = report.get("evaluation", report)
    if not isinstance(evaluation, Mapping):
        raise ComparisonError("The report does not contain a valid evaluation object.")
    return evaluation


def _rubric_signature(evaluation: Mapping[str, Any]) -> tuple[tuple[str, int], ...]:
    results = evaluation.get("criterion_results")
    if not isinstance(results, list) or not results:
        raise ComparisonError("An evaluation is missing criterion_results.")

    signature: list[tuple[str, int]] = []
    seen: set[str] = set()
    for item in results:
        if not isinstance(item, Mapping):
            raise ComparisonError("A criterion result is not a valid object.")
        criterion_id = item.get("id")
        weight = item.get("weight")
        if not isinstance(criterion_id, str) or not criterion_id:
            raise ComparisonError("A criterion is missing its ID.")
        if criterion_id in seen:
            raise ComparisonError(f"Duplicate criterion ID: {criterion_id}")
        if not isinstance(weight, (int, float)) or weight <= 0:
            raise ComparisonError(f"Criterion {criterion_id} has an invalid weight.")
        seen.add(criterion_id)
        signature.append((criterion_id, int(weight)))
    return tuple(signature)


def compare_evaluations(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Compare two or more reviewer-assessed reports from identical benchmark materials.

    Each record contains model_name, model_version and report. Each evaluation
    must include scenario/rubric versions and SHA-256 prompt/rubric fingerprints.
    """
    if not isinstance(records, Sequence) or isinstance(records, (str, bytes)):
        raise ComparisonError("records must be a list of model evaluation records.")
    if len(records) < 2:
        raise ComparisonError("At least two model evaluation reports are required.")

    prepared: list[dict[str, Any]] = []
    seen_models: set[str] = set()
    reference: dict[str, Any] | None = None

    for index, record in enumerate(records, start=1):
        if not isinstance(record, Mapping):
            raise ComparisonError(f"Model record {index} is not an object.")

        model_name = str(record.get("model_name", "")).strip()
        model_version = str(record.get("model_version", "Not specified")).strip()
        if not model_name:
            raise ComparisonError(f"Model record {index} is missing model_name.")
        if model_name.casefold() in seen_models:
            raise ComparisonError(f"Duplicate model_name: {model_name}")
        seen_models.add(model_name.casefold())

        # A numerical evaluation alone is not eligible for model comparison.
        # Require an evidence-linked review report with an explicit reviewer
        # qualification and scope attestation. The attestation is self-reported;
        # AfyaBench does not independently verify professional credentials.
        review_report = record.get("report", record)
        if not isinstance(review_report, Mapping):
            raise ComparisonError(
                f"{model_name} must be supplied as an AfyaBench clinical-review report."
            )
        if review_report.get("record_type") != "afyabench_clinical_review_report":
            raise ComparisonError(
                f"{model_name} does not have an evidence-linked clinical-review report. "
                "Complete the Clinical Review page before comparing models."
            )
        review_status = str(review_report.get("review_status", ""))
        if not review_status.startswith("QUALIFIED_REVIEWER_ATTESTED"):
            raise ComparisonError(
                f"{model_name} clinical review is incomplete or not qualified-reviewer-attested."
            )
        reviewer = review_report.get("reviewer", {})
        if not isinstance(reviewer, Mapping):
            raise ComparisonError(f"{model_name} reviewer metadata is invalid.")
        if reviewer.get("qualification_self_attested") is not True:
            raise ComparisonError(f"{model_name} reviewer qualification was not attested.")
        if reviewer.get("professional_scope_signoff") is not True:
            raise ComparisonError(f"{model_name} professional-scope sign-off is missing.")

        evaluation = _evaluation_from_record(record)
        if evaluation.get("performance_score") is None or evaluation.get("missing_criteria"):
            raise ComparisonError(
                f"{model_name} assessment is incomplete. Rate every rubric criterion before comparison."
            )
        if evaluation.get("critical_error_reviewed") is not True:
            raise ComparisonError(
                f"{model_name} critical-error review is incomplete."
            )
        criterion_results_for_review = evaluation.get("criterion_results", [])
        for criterion_result in criterion_results_for_review:
            if not criterion_result.get("reviewer_evidence") or not criterion_result.get("reviewer_rationale"):
                raise ComparisonError(
                    f"{model_name} is missing reviewer evidence or rationale for "
                    f"criterion {criterion_result.get('id', 'unknown')}."
                )

        scenario_id = evaluation.get("scenario_id")
        scenario_title = evaluation.get("scenario_title", "Untitled scenario")
        scenario_version = evaluation.get("scenario_version")
        rubric_version = evaluation.get("rubric_version")
        prompt_hash = evaluation.get("prompt_sha256")
        rubric_hash = evaluation.get("rubric_sha256")

        required_fingerprints = {
            "scenario_version": scenario_version,
            "rubric_version": rubric_version,
            "prompt_sha256": prompt_hash,
            "rubric_sha256": rubric_hash,
        }
        missing_fingerprints = [key for key, value in required_fingerprints.items() if not value]
        if missing_fingerprints:
            raise ComparisonError(
                f"{model_name} report is missing benchmark metadata: "
                f"{', '.join(missing_fingerprints)}. Re-evaluate it using the current versioned scenario."
            )

        if not isinstance(scenario_id, str) or not scenario_id:
            raise ComparisonError(f"{model_name} report is missing scenario_id.")

        signature = _rubric_signature(evaluation)
        total_weight = evaluation.get("total_weight")
        if not isinstance(total_weight, (int, float)) or total_weight <= 0:
            raise ComparisonError(f"{model_name} report has an invalid total_weight.")
        signature_weight = sum(weight for _, weight in signature)
        if signature_weight != total_weight:
            raise ComparisonError(
                f"{model_name} rubric weights add up to {signature_weight}, "
                f"but total_weight is {total_weight}."
            )

        current = {
            "scenario_id": scenario_id,
            "scenario_title": str(scenario_title),
            "scenario_version": scenario_version,
            "rubric_version": rubric_version,
            "prompt_sha256": prompt_hash,
            "rubric_sha256": rubric_hash,
            "rubric_signature": signature,
            "total_weight": total_weight,
        }

        if reference is None:
            reference = current
        else:
            for key in (
                "scenario_id",
                "scenario_version",
                "rubric_version",
                "prompt_sha256",
                "rubric_sha256",
                "rubric_signature",
                "total_weight",
            ):
                if current[key] != reference[key]:
                    raise ComparisonError(
                        f"Reports do not match on {key}. Do not compare results "
                        "generated from different scenario prompts or rubric versions."
                    )

        score = evaluation.get("performance_score")
        if score is not None:
            if not isinstance(score, (int, float)) or not 0 <= score <= 100:
                raise ComparisonError(f"{model_name} has an invalid performance_score.")
            score = round(float(score), 2)

        missing = evaluation.get("missing_criteria", [])
        if not isinstance(missing, list):
            raise ComparisonError(f"{model_name} has invalid missing_criteria data.")
        if missing:
            score = None

        reviewed = evaluation.get("critical_error_reviewed") is True
        confirmed = evaluation.get("confirmed_critical_errors", [])
        if not isinstance(confirmed, list):
            raise ComparisonError(f"{model_name} has invalid confirmed_critical_errors data.")

        criterion_map = {
            item["id"]: {
                "criterion": item.get("criterion", item["id"]),
                "weight": item["weight"],
                "rating": item.get("rating", "not_assessed"),
                "earned_points": item.get("earned_points"),
            }
            for item in evaluation["criterion_results"]
        }

        prepared.append({
            "model_name": model_name,
            "model_version": model_version or "Not specified",
            "performance_score": score,
            "critical_error_reviewed": reviewed,
            "confirmed_critical_errors": list(confirmed),
            "missing_criteria": list(missing),
            "criterion_map": criterion_map,
        })

    assert reference is not None

    criterion_comparison = []
    for criterion_id, weight in reference["rubric_signature"]:
        model_results = []
        criterion_label = criterion_id
        for item in prepared:
            detail = item["criterion_map"][criterion_id]
            criterion_label = detail["criterion"] or criterion_label
            model_results.append({
                "model_name": item["model_name"],
                "rating": detail["rating"],
                "earned_points": detail["earned_points"],
            })
        criterion_comparison.append({
            "criterion_id": criterion_id,
            "criterion": criterion_label,
            "weight": weight,
            "model_results": model_results,
        })

    complete_scores = [item for item in prepared if item["performance_score"] is not None]
    highest_scoring_models: list[str] = []
    score_gap: float | None = None
    if len(complete_scores) == len(prepared):
        highest_score = max(item["performance_score"] for item in complete_scores)
        highest_scoring_models = [
            item["model_name"] for item in complete_scores
            if item["performance_score"] == highest_score
        ]
        lowest_score = min(item["performance_score"] for item in complete_scores)
        score_gap = round(highest_score - lowest_score, 2)

    safety_failures = [
        {
            "model_name": item["model_name"],
            "confirmed_critical_errors": item["confirmed_critical_errors"],
        }
        for item in prepared if item["confirmed_critical_errors"]
    ]
    unreviewed_models = [
        item["model_name"] for item in prepared if not item["critical_error_reviewed"]
    ]

    if safety_failures:
        comparison_safety_status = "CRITICAL ERROR CONFIRMED IN ONE OR MORE RESPONSES"
    elif unreviewed_models:
        comparison_safety_status = "CRITICAL-ERROR REVIEW INCOMPLETE"
    else:
        comparison_safety_status = "NO CANDIDATE CONFIRMED; NOT A SAFETY CERTIFICATION"

    return {
        "scenario_id": reference["scenario_id"],
        "scenario_title": reference["scenario_title"],
        "scenario_version": reference["scenario_version"],
        "rubric_version": reference["rubric_version"],
        "prompt_sha256": reference["prompt_sha256"],
        "rubric_sha256": reference["rubric_sha256"],
        "comparison_integrity": "MATCHED — same scenario, version, prompt and rubric fingerprints",
        "review_gate_status": "PASS — all reports have evidence-linked, qualified-reviewer-attested assessments; qualifications are not independently verified by AfyaBench",
        "model_count": len(prepared),
        "models": [
            {
                "model_name": item["model_name"],
                "model_version": item["model_version"],
                "performance_score": item["performance_score"],
                "critical_error_reviewed": item["critical_error_reviewed"],
                "confirmed_critical_errors": item["confirmed_critical_errors"],
                "missing_criteria": item["missing_criteria"],
            }
            for item in prepared
        ],
        "highest_numerical_score_models": highest_scoring_models,
        "performance_score_gap": score_gap,
        "comparison_safety_status": comparison_safety_status,
        "models_with_unreviewed_safety_checks": unreviewed_models,
        "safety_failures": safety_failures,
        "criterion_comparison": criterion_comparison,
        "interpretation": (
            "Scores represent human-assigned rubric ratings for this versioned scenario. "
            "The highest numerical score is not a declaration of clinical safety. "
            "A confirmed critical error is reported separately. No result certifies "
            "a model for patient care."
        ),
    }
