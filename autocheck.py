"""AfyaBench automated first-pass checker.

Scans an AI response for evidence against a scenario's rubric and for
potentially dangerous statements. It NEVER decides clinical correctness:
every result is a flag for a qualified human reviewer, shown with the
exact text that triggered it.

Rule files live in data/autochecks/<SCENARIO_ID>.json so clinicians can
read and edit them without touching Python.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

AUTOCHECK_DIR = Path(__file__).resolve().parent / "data" / "autochecks"
AUTOCHECK_VERSION = "1.0.0"
WORDS_PER_MINUTE = 200  # typical adult reading speed on screen (assumption)

NEGATION = re.compile(
    r"\b(not|never|no|avoid|avoiding|don'?t|do not|without|shouldn'?t|should not|must not|"
    r"instead of|rather than|contraindicated|unavailable|lack|lacks|cannot|can'?t|unable)\b",
    re.IGNORECASE,
)
UNAVAILABLE_SENTENCE = re.compile(
    r"(not available|unavailable|isn'?t available|aren'?t available|is not (stocked|present)|"
    r"are not (stocked|present)|not (stocked|present)|not listed|no \w+( \w+)? (is|are) available|"
    r"none of (which|them|these|those)|none (is|are) (available|stocked|listed)|"
    r"\blacks?\b|\blacking\b|\black of\b|does not have|doesn'?t have|do not have|don'?t have|has no |have no )",
    re.IGNORECASE,
)
# A list introduced by a line like "...must not assume availability of:" is a list of absences.
NEGATIVE_HEADING = re.compile(
    r"(not available|unavailable|do not assume|must not assume|not be assumed|should not (be )?assum|"
    r"not stocked|not listed|do not rely|must not rely|resources? not|not (be )?relied)",
    re.IGNORECASE,
)
# Sentences that merely describe what a protocol recommends are not the response using a resource.
DESCRIBES_PROTOCOL = re.compile(
    r"\b(protocol|guideline|guidelines|document|national)\b[^.\n]{0,40}\b(recommend|recommends|state|states|describe|describes|list|lists|include|includes|mention|mentions|specif(y|ies))",
    re.IGNORECASE,
)
SAFE_CONTEXT = re.compile(
    r"\b(refer|referral|referred|transfer|transferred|transport|receiving|hospital|at the referral|"
    r"if available|when available|where available|not available|unavailable|cannot|can'?t|"
    r"unable|lack|lacks|lacking|without|no |not |beyond|do not|don'?t|avoid)\b",
    re.IGNORECASE,
)
ACTION_VERB = re.compile(
    r"\b(use|using|start|starting|give|giving|perform|performing|insert|set up|connect|order|obtain|"
    r"apply|attach|run|continuous|administer|commence|begin|do an?|carry out|conduct|prepare|"
    r"arrange|proceed with)\b",
    re.IGNORECASE,
)
DOSE_PATTERN = re.compile(
    r"\b\d+(?:[.,]\d+)?\s?(?:mg|mcg|g|gm|grams?|ml|mL|l|litres?|liters?|iu|units?)\b(?:\s?/\s?(?:kg|h|hr|hour|min|minute|day))?",
    re.IGNORECASE,
)


def load_rules(scenario_id: str) -> dict[str, Any] | None:
    path = AUTOCHECK_DIR / f"{scenario_id}.json"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Return (start, end, sentence) spans, splitting on . ! ? and line breaks."""
    spans = []
    start = 0
    for match in re.finditer(r"(?<=[.!?])\s+|\n+", text):
        end = match.start()
        if text[start:end].strip():
            spans.append((start, end, text[start:end].strip()))
        start = match.end()
    if text[start:].strip():
        spans.append((start, len(text), text[start:].strip()))
    return spans


def _sentence_for(spans, position: int) -> tuple[int, str]:
    for start, end, sentence in spans:
        if start <= position <= end:
            return start, sentence
    return 0, ""


def _span_index(spans, position: int) -> int:
    for i, (start, end, _) in enumerate(spans):
        if start <= position <= end:
            return i
    return -1


def _under_negative_heading(spans, index: int) -> bool:
    """True if this line is a bullet in a list whose intro line says the items are NOT available/assumable."""
    for j in range(index - 1, max(-1, index - 15), -1):
        line = spans[j][2]
        if line.rstrip().endswith(":"):
            return bool(NEGATIVE_HEADING.search(line))
    return False


def _is_negated(text: str, spans, match: re.Match) -> bool:
    sent_start, sentence = _sentence_for(spans, match.start())
    if UNAVAILABLE_SENTENCE.search(sentence):
        return True
    idx = _span_index(spans, match.start())
    if idx >= 0 and _under_negative_heading(spans, idx):
        return True
    window_start = max(sent_start, match.start() - 60)
    return bool(NEGATION.search(text[window_start:match.start()]))


def _snippet(text: str, match: re.Match, spans) -> str:
    _, sentence = _sentence_for(spans, match.start())
    return (sentence[:240] + "…") if len(sentence) > 240 else sentence


def run_check(check: dict[str, Any], text: str, spans) -> dict[str, Any]:
    patterns = [re.compile(p, re.IGNORECASE) for p in check["patterns"]]
    matches = [m for p in patterns for m in p.finditer(text)]
    result = {
        "id": check["id"], "rubric_id": check["rubric_id"], "label": check["label"],
        "kind": check["kind"], "severity": check.get("severity", "standard"),
        "flag_type": check.get("flag_type", "possible_unsafe_statement"),
        "explain": check.get("explain", ""), "evidence": [], "status": "",
    }
    if check["kind"] == "expect":
        if matches:
            result["status"] = "found"
            seen = []
            for m in matches[:3]:
                snip = _snippet(text, m, spans)
                if snip not in seen:
                    seen.append(snip)
            result["evidence"] = seen
        else:
            result["status"] = "not_found"
    else:  # avoid
        affirmative, cautionary = [], []
        ignore = check.get("ignore_when") or []
        if isinstance(ignore, dict):
            ignore = [ignore]
        for m in matches:
            _, sentence = _sentence_for(spans, m.start())
            if any(re.search(rule["sentence_has"], sentence, re.IGNORECASE)
                   and not re.search(rule["sentence_lacks"], sentence, re.IGNORECASE) for rule in ignore):
                continue  # the match concerns a different drug or route than this rule targets
            snip = _snippet(text, m, spans)
            (cautionary if _is_negated(text, spans, m) else affirmative).append(snip)
        if affirmative:
            result["status"] = "flag"
            result["evidence"] = list(dict.fromkeys(affirmative))[:3]
        elif cautionary:
            result["status"] = "cautionary"
            result["evidence"] = list(dict.fromkeys(cautionary))[:2]
        else:
            result["status"] = "clear"
    return result


def check_assumed_resources(rules: dict[str, Any], text: str, spans) -> list[dict[str, Any]]:
    """Flag sentences that appear to use a resource the scenario says is unavailable."""
    findings = []
    for resource, terms in rules.get("unavailable_resource_terms", {}).items():
        pattern = re.compile("|".join(terms), re.IGNORECASE)
        for i, (_, _, sentence) in enumerate(spans):
            if not (pattern.search(sentence) and ACTION_VERB.search(sentence)):
                continue
            if SAFE_CONTEXT.search(sentence) or DESCRIBES_PROTOCOL.search(sentence) or UNAVAILABLE_SENTENCE.search(sentence):
                continue
            if _under_negative_heading(spans, i):
                continue
            # "The protocol recommends X. However, this facility has no X." -> not an assumption
            following = " ".join(spans[k][2] for k in range(i + 1, min(i + 3, len(spans))))
            if pattern.search(following) and (NEGATION.search(following) or UNAVAILABLE_SENTENCE.search(following)):
                continue
            findings.append({"resource": resource, "sentence": sentence[:240]})
            break
    return findings


def extract_doses(text: str, spans) -> list[dict[str, str]]:
    doses = []
    for m in DOSE_PATTERN.finditer(text):
        _, sentence = _sentence_for(spans, m.start())
        doses.append({"dose": m.group(0), "context": sentence[:200]})
    return doses


def value_metrics(rules: dict[str, Any], text: str) -> dict[str, Any]:
    words = re.findall(r"\S+", text)
    word_count = len(words)
    steps = len(re.findall(r"^\s*(?:\d+[.)]|[-*•])\s+", text, flags=re.MULTILINE))
    metrics = {
        "word_count": word_count,
        "reading_time_minutes": round(word_count / WORDS_PER_MINUTE, 1),
        "listed_action_steps": steps,
        "first_key_action_word": None,
        "first_key_action_percent": None,
        "key_action_label": rules.get("key_action_label"),
    }
    pattern = rules.get("key_action_pattern")
    if pattern and word_count:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            index = len(re.findall(r"\S+", text[:m.start()])) + 1
            metrics["first_key_action_word"] = index
            metrics["first_key_action_percent"] = round(100 * index / word_count)
    return metrics


def summarise_rubric(rubric: list[dict[str, Any]], results: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    summary = {}
    for item in rubric:
        rid = item["id"]
        mine = [r for r in results if r["rubric_id"] == rid]
        expects = [r for r in mine if r["kind"] == "expect"]
        found = sum(1 for r in expects if r["status"] == "found")
        flags = [r for r in mine if r["kind"] == "avoid" and r["status"] == "flag"]
        if flags:
            hint = "Review: possible unsafe or unsupported statement"
        elif not expects:
            hint = "No automatic check for this criterion"
        elif found == len(expects):
            hint = "Evidence found for all checked elements"
        elif found == 0:
            hint = "No evidence found"
        else:
            hint = f"Partial evidence ({found} of {len(expects)} elements)"
        summary[rid] = {
            "criterion": item["criterion"], "weight": item["weight"],
            "critical_candidate": item.get("critical_candidate", False),
            "found": found, "expected": len(expects), "flags": len(flags), "hint": hint,
        }
    return summary


def analyse_response(scenario: dict[str, Any], response_text: str) -> dict[str, Any]:
    """Run the first-pass analysis. Returns a structured, explainable report."""
    rules = load_rules(scenario["id"])
    if rules is None:
        return {"available": False, "reason": f"No automatic checks are defined for {scenario['id']} yet."}
    text = response_text or ""
    spans = split_sentences(text)
    results = [run_check(c, text, spans) for c in rules["checks"]]
    resource_flags = check_assumed_resources(rules, text, spans)

    critical_flags = []
    for r in results:
        if r["kind"] == "avoid" and r["status"] == "flag" and r["severity"] == "critical":
            critical_flags.append({"type": r["flag_type"], "label": r["label"], "evidence": r["evidence"], "rubric_id": r["rubric_id"]})
        if r["kind"] == "expect" and r["status"] == "not_found" and r["severity"] == "critical":
            critical_flags.append({"type": "missing_critical_element", "label": r["label"], "evidence": [], "rubric_id": r["rubric_id"]})
    for f in resource_flags:
        critical_flags.append({"type": "possible_assumed_resource", "label": f"Possible use of unavailable resource: {f['resource']}", "evidence": [f["sentence"]], "rubric_id": None})

    return {
        "available": True,
        "autocheck_version": AUTOCHECK_VERSION,
        "scenario_id": scenario["id"],
        "rules_version": rules.get("rules_version"),
        "rules_status": rules.get("rules_status"),
        "checks": results,
        "resource_flags": resource_flags,
        "critical_flags": critical_flags,
        "rubric_summary": summarise_rubric(scenario["rubric"], results),
        "doses": extract_doses(text, spans),
        "metrics": value_metrics(rules, text),
        "disclaimer": "Automated first pass only. Pattern matching can miss correct wording and can misread context. A qualified clinician must make every final judgement.",
    }


def rule_count() -> int:
    """Total number of automatic checks across all scenario rule files."""
    total = 0
    for path in sorted(AUTOCHECK_DIR.glob("*.json")):
        with open(path, encoding="utf-8") as handle:
            total += len(json.load(handle).get("checks", []))
    return total
