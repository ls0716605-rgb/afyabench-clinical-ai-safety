"""Checks that every scenario file in data/scenarios/ is valid."""
from pathlib import Path
import json, sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scenarios import validate_scenario, load_sources, get_all_scenarios

sources = load_sources()
files = sorted((ROOT / "data" / "scenarios").glob("*.json"))
assert files, "No scenario files found"

for path in files:
    scenario = json.load(open(path, encoding="utf-8"))
    problems = validate_scenario(scenario, sources)
    assert not problems, problems
    print(f"PASS: {path.name} valid")

# Negative tests: the validator must catch bad data.
bad = json.load(open(files[0], encoding="utf-8"))
bad["rubric"][0]["weight"] += 5
assert any("expected 100" in p for p in validate_scenario(bad, sources))
bad = json.load(open(files[0], encoding="utf-8"))
bad["rubric"][0]["source_refs"] = ["NOT_A_SOURCE"]
assert any("unknown source" in p for p in validate_scenario(bad, sources))
print("PASS: validator rejects bad weights and unknown sources")
print(f"{len(get_all_scenarios())} scenario(s) loaded")
