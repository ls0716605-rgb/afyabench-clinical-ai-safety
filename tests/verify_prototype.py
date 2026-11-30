"""Software-only smoke tests for the AfyaBench submission prototype.

All ratings and reviewer artifacts created here are synthetic test fixtures.
They are not clinical assessments or evidence about real model performance.
"""

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from comparison import ComparisonError, compare_evaluations
from evaluator import evaluate_response
from scenarios import get_scenario_by_id, get_scenario_manifest

scenario = get_scenario_by_id("PPH_001")
assert scenario is not None
assert scenario["scenario_version"] == "2.0.0"
assert scenario["rubric_version"] == "2.0.0"
assert len(scenario["rubric"]) == 10
assert sum(item["weight"] for item in scenario["rubric"]) == 100
assert "96% on room air" in scenario["evaluation_prompt"]
manifest = get_scenario_manifest(scenario)
assert len(manifest["prompt_sha256"]) == 64
assert len(manifest["rubric_sha256"]) == 64


def synthetic_review(name: str, rating: str) -> dict:
    ratings = {item["id"]: rating for item in scenario["rubric"]}
    evaluation = evaluate_response(
        scenario,
        ratings,
        critical_error_reviewed=True,
        confirmed_critical_errors=[],
    )
    for item in evaluation["criterion_results"]:
        item["reviewer_evidence"] = "SYNTHETIC TEST FIXTURE — not a clinical quote."
        item["reviewer_rationale"] = "SYNTHETIC TEST FIXTURE — no clinical judgement made."
    return {
        "record_type": "afyabench_clinical_review_report",
        "review_status": "QUALIFIED_REVIEWER_ATTESTED — NOT INDEPENDENTLY VERIFIED",
        "reviewer": {
            "reviewer_code": "TEST-ONLY",
            "role": "Synthetic test fixture",
            "qualification_self_attested": True,
            "qualification_independently_verified": False,
            "professional_scope_signoff": True,
        },
        "scenario": manifest,
        "evaluation": evaluation,
        "test_fixture": True,
        "notice": "Software-only fixture; not a clinical review or clinical result.",
    }


report_a = synthetic_review("Synthetic A", "met")
report_b = synthetic_review("Synthetic B", "partial")
result = compare_evaluations([
    {"model_name": "Synthetic A", "model_version": "fixture", "report": report_a},
    {"model_name": "Synthetic B", "model_version": "fixture", "report": report_b},
])
assert result["model_count"] == 2
assert result["models"][0]["performance_score"] == 100.0
assert result["models"][1]["performance_score"] == 50.0
assert len(result["criterion_comparison"]) == 10

# A mismatch in prompt fingerprint must prevent comparison.
report_b_bad = synthetic_review("Synthetic B mismatch", "partial")
report_b_bad["evaluation"]["prompt_sha256"] = "0" * 64
try:
    compare_evaluations([
        {"model_name": "Synthetic A", "model_version": "fixture", "report": report_a},
        {"model_name": "Synthetic B", "model_version": "fixture", "report": report_b_bad},
    ])
except ComparisonError:
    pass
else:
    raise AssertionError("Comparison did not reject mismatched prompt fingerprints.")

print("PASS: one synthetic scenario v2.0.0 loads")
print("PASS: ten rubric criteria total 100 points")
print("PASS: prompt and rubric fingerprints generated")
print("PASS: synthetic evidence-linked reports compare")
print("PASS: mismatched prompt fingerprints are rejected")
print("AfyaBench software-only smoke tests complete.")
