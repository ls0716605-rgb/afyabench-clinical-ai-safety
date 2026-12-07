"""Clinician review status for each scenario.

A scenario only counts as clinician-reviewed when its review file records a
real sign-off: status, credential, date, scope and written confirmation.
Review files are kept separate from the scenario files, so recording a review
never changes a scenario's prompt or rubric fingerprint.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REVIEW_DIR = Path(__file__).resolve().parent / "data" / "reviews"
STATUSES = ["pending", "in_review", "approved", "approved_with_changes", "not_approved"]
REVIEWED = {"approved", "approved_with_changes"}
STATUS_TEXT = {
    "pending": "Pending clinician review",
    "in_review": "Clinician review in progress",
    "approved": "Reviewed and approved",
    "approved_with_changes": "Reviewed, approved with changes",
    "not_approved": "Reviewed, not approved",
}


def load_review(scenario_id: str) -> dict[str, Any]:
    path = REVIEW_DIR / f"{scenario_id}.json"
    if not path.exists():
        return {"scenario_id": scenario_id, "status": "pending", "reviewer_credential": None,
                "review_date": None, "scope": [], "changes_required": [], "notes": None,
                "reviewer_confirmed_in_writing": False}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def validate_review(review: dict[str, Any]) -> list[str]:
    """Return problems. A review claiming approval must carry real sign-off details."""
    problems = []
    sid = review.get("scenario_id", "<no id>")
    status = review.get("status")
    if status not in STATUSES:
        problems.append(f"{sid}: unknown status '{status}'")
        return problems
    if status in REVIEWED or status == "not_approved":
        if not review.get("reviewer_credential"):
            problems.append(f"{sid}: a completed review needs the reviewer's credential")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(review.get("review_date") or "")):
            problems.append(f"{sid}: a completed review needs a review_date as YYYY-MM-DD")
        if not review.get("scope"):
            problems.append(f"{sid}: a completed review needs a scope (what was reviewed)")
        if review.get("reviewer_confirmed_in_writing") is not True:
            problems.append(f"{sid}: reviewer_confirmed_in_writing must be true")
    if status == "approved_with_changes" and not review.get("changes_required"):
        problems.append(f"{sid}: approved_with_changes should list changes_required")
    return problems


def is_reviewed(review: dict[str, Any]) -> bool:
    return review.get("status") in REVIEWED and not validate_review(review)


def count_reviewed(scenario_ids: list[str]) -> int:
    return sum(1 for sid in scenario_ids if is_reviewed(load_review(sid)))


def banner(review: dict[str, Any]) -> tuple[str, str]:
    """Return (level, text) where level is 'success' or 'warning'."""
    if is_reviewed(review):
        who = review.get("reviewer_credential")
        if review.get("reviewer_name"):
            who = f"{review['reviewer_name']}, {who}"
        text = f"{STATUS_TEXT[review['status']]} by {who} on {review['review_date']}. Scope: {', '.join(review['scope'])}."
        if review.get("changes_required"):
            text += " Changes required: " + "; ".join(review["changes_required"])
        return "success", text
    if review.get("status") == "not_approved":
        return "warning", "A clinician reviewed this scenario and did not approve it. Do not rely on it until it is revised."
    return "warning", f"{STATUS_TEXT.get(review.get('status'), 'Pending clinician review')}. Synthetic draft; do not treat it as clinically validated."
