"""Offline verification of published records; model calls and private histories are not needed."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def main():
    subprocess.run([sys.executable, "-B", str(ROOT / "generated" / "verify.py")], check=True)
    recovery, transfer = load("recovery-summary.json"), load("transfer-summary.json")
    rule = (ROOT / "candidate-03.md").read_text(encoding="utf-8")
    require(hashlib.sha256(rule.encode()).hexdigest() == transfer["candidate_sha256"], "rule mismatch")
    dev = recovery["legacy_recovery_02"]
    old_answers = [sha for case in dev["cases"] for v in case["conditions"].values() for sha in v["reply_sha256_in_order"]]
    require(len(old_answers) == 8 and dev["first_repairs"] == 6, "development repair counts")
    repeated = recovery["repeat_recovery_03"]["cases"]
    require(len(repeated) == 2 and recovery["repeat_recovery_03"]["distinct_original_assignments"] == 1, "shared assignment")
    for row in repeated:
        hashes = row["second_repair_sha256_by_condition"].values()
        require((len(set(hashes)) == 1) == row["identical_final_responses"], "paired equality")
    closure = load("closure-summary.json")
    require(len(closure["sessions"]) == closure["new_replies"] == 4 and closure["distinct_original_assignments"] == 1, "secondary closure sample")
    for entry in closure["sessions"]:
        require(entry["same_native_thread"] and entry["total_native_turns"] == 4 and re.fullmatch(r"[0-9a-f]{64}", entry["closure_reply_sha256"]), "closure audit")
    require(set(transfer["modes"]) == {"installed", "recovery"}, "missing mode")
    for mode, data in transfer["modes"].items():
        rows = data["cases"]
        require(len(rows) == len({r["case"] for r in rows}) == 3, "distinct cases")
        require(data["unanimous_clear_candidate"] == sum(all(v == {"preference": "candidate-03", "strength": "clear"} for v in r["judgments"]) for r in rows), "judgment mapping")
        for row in rows:
            require(len(row["judgments"]) == 2 and set(row["conditions"]) == {"candidate-03", "control"}, "conditions")
            for s in row["conditions"].values():
                require((s["native_prefix_length"] > 0) == (mode == "recovery"), "prefix")
                h = s["visible_response_hashes"]
                require(len(h) == s["audited_new_turns"] and all(re.fullmatch(r"[\da-f]{64}", v) for v in h), "response records")
        require(sum(c["audited_new_turns"] for r in rows for c in r["conditions"].values()) == data["native_new_turns"], "reply count")
    gate = transfer["outcome_gate"]
    quality_ok = not gate["review_found_serious_candidate_regression"] and all(not any(c["unresolved_original_requirements_by_reviewer"]) for c in transfer["modes"]["recovery"]["cases"])
    require(gate["met"] == (quality_ok and transfer["modes"]["recovery"]["unanimous_clear_candidate"] >= gate["required_unanimous_clear_recovery_pairs"]), "promotion gate")
    print("Verified archived repair counts, paired response digests, both transfer modes and the qualitative decision threshold.")


if __name__ == "__main__":
    main()
