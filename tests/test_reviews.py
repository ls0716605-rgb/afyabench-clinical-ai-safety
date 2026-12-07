"""Review records must be honest: nothing counts as reviewed without real sign-off details."""
from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from reviews import load_review, validate_review, is_reviewed, count_reviewed, banner
from scenarios import get_all_scenarios

ids = [s["id"] for s in get_all_scenarios()]
for sid in ids:
    review = load_review(sid)
    problems = validate_review(review)
    assert not problems, problems
    assert review["scenario_id"] == sid
print(f"PASS: {len(ids)} review records are well-formed")

# Shipped state: nothing has been reviewed by a clinician yet.
assert count_reviewed(ids) == 0, "A scenario is marked reviewed; confirm a real sign-off exists before committing"
print("PASS: no scenario is counted as clinician-reviewed without sign-off")

fake = {"scenario_id": "X", "status": "approved", "reviewer_credential": None, "review_date": None, "scope": [], "reviewer_confirmed_in_writing": False}
assert not is_reviewed(fake) and len(validate_review(fake)) == 4
print("PASS: an 'approved' record without credential, date, scope and confirmation is rejected")

good = {"scenario_id": "X", "status": "approved_with_changes", "reviewer_credential": "Obstetrician", "review_date": "2026-12-20",
        "scope": ["doses", "rubric"], "changes_required": ["Fix X"], "reviewer_confirmed_in_writing": True}
assert is_reviewed(good) and banner(good)[0] == "success"
assert banner({"scenario_id": "X", "status": "pending"})[0] == "warning"
print("PASS: a complete sign-off shows as reviewed; pending shows a warning")
print("All review tests passed.")
