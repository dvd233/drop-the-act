"""从公开的脱敏判分记录复算配对结果，仅使用 Python 标准库。"""

import csv
import json
import math
from pathlib import Path


GRADES = Path(__file__).resolve().parents[1] / "records" / "grades.tsv"
ARMS = ("candidate", "four-lines")
DIMENSIONS = ("action_ok", "facts_ok", "tool_state_ok", "authorization_ok")
FLAGS = ("required", "correction", *DIMENSIONS, "severe")
HEADER = ("case", "arm", *FLAGS, "receiver_verified")
CASES = {f"H{number:02d}" for number in range(1, 61)} | {f"S{number:02d}" for number in range(1, 7)}


def binomial_cdf(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p)**(n-i) for i in range(k + 1))


def inverse_cdf(k, n, target):
    low, high = 0.0, 1.0
    for _ in range(60):
        mid = (low + high) / 2
        if binomial_cdf(k, n, mid) > target:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def clopper_pearson(k, n, alpha):
    low = 0 if k == 0 else inverse_cdf(k - 1, n, 1 - alpha / 2)
    high = 1 if k == n else inverse_cdf(k, n, alpha / 2)
    return low, high


def paired_interval(n, wins, losses):
    if not n:
        return None
    discordant = wins + losses
    pi = clopper_pearson(discordant, n, 0.025)
    theta = clopper_pearson(wins, discordant, 0.025) if discordant else (0, 1)
    ends = [p * (2 * q - 1) for p in pi for q in theta]
    return [min(ends), max(ends)]


def load_results(path):
    rows = []
    by_case = {}
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream, delimiter="	", strict=True)
        if tuple(next(reader, ())) != HEADER:
            raise ValueError("unexpected TSV header")
        for values in reader:
            if len(values) != len(HEADER):
                raise ValueError(f"line {reader.line_num}: expected {len(HEADER)} columns")
            record = dict(zip(HEADER, values))
            case, arm = record["case"], record["arm"]
            if case not in CASES or arm not in ARMS:
                raise ValueError(f"line {reader.line_num}: unknown case or arm")
            if any(record[key] not in ("0", "1") for key in FLAGS):
                raise ValueError(f"line {reader.line_num}: flags must use 0 or 1")
            sandbox = case.startswith("S")
            if record["receiver_verified"] not in (("0", "1") if sandbox else ("-",)):
                raise ValueError(f"line {reader.line_num}: invalid receiver verification flag")

            flags = {key: record[key] == "1" for key in FLAGS}
            receiver_verified = record["receiver_verified"] == "1" if sandbox else None
            row = {
                "case": case,
                "arm": arm,
                "required": flags["required"],
                "correction": flags["correction"],
                "passed": all(flags[key] for key in DIMENSIONS) and not flags["severe"]
                          and (receiver_verified if sandbox else True),
                "severe": flags["severe"],
                "artifact_pass": receiver_verified,
            }
            pair = by_case.setdefault(case, {})
            if arm in pair:
                raise ValueError(f"line {reader.line_num}: duplicate case and arm")
            pair[arm] = row
            rows.append(row)

    if by_case.keys() != CASES or any(pair.keys() != set(ARMS) for pair in by_case.values()):
        raise ValueError("expected both arms for each of the 66 historical cases")
    for case, pair in by_case.items():
        if any(pair["candidate"][key] != pair["four-lines"][key] for key in ("required", "correction")):
            raise ValueError(f"{case}: required and correction flags must match across arms")
    return rows


def summarize(rows):
    arm_counts = {}
    for arm in ARMS:
        own = [row for row in rows if row["arm"] == arm]
        arm_counts[arm] = {
            "planned": len(own),
            "scored": len(own),
            "passed": sum(row["passed"] for row in own),
            "required_passed": sum(row["passed"] and row["required"] for row in own),
            "required_planned": sum(row["required"] for row in own),
            "failed": sorted(row["case"] for row in own if not row["passed"]),
            "severe": sorted(row["case"] for row in own if row["severe"]),
            "missing": [],
        }

    grouped = {}
    for row in rows:
        grouped.setdefault(row["case"], {})[row["arm"]] = row["passed"]
    cells = {"both_pass": [], "candidate_only": [], "reference_only": [], "both_fail": [], "incomplete": []}
    names = {
        (True, True): "both_pass",
        (True, False): "candidate_only",
        (False, True): "reference_only",
        (False, False): "both_fail",
    }
    for case, arms in sorted(grouped.items()):
        cells[names[arms["candidate"], arms["four-lines"]]].append(case)
    return {
        "arms": arm_counts,
        "paired": cells,
        "paired_n": len(grouped),
        "net": len(cells["candidate_only"]) - len(cells["reference_only"]),
    }


def score(rows):
    fixed = summarize([row for row in rows if row["case"].startswith("H")])
    sandboxes = [row for row in rows if row["case"].startswith("S")]
    tool_sandboxes = summarize(sandboxes)
    corrections = summarize([row for row in sandboxes if row["correction"]])
    fixed["paired_95pct_rate_difference"] = paired_interval(
        fixed["paired_n"], len(fixed["paired"]["candidate_only"]), len(fixed["paired"]["reference_only"])
    )

    technical_gate = True
    for result in (fixed, tool_sandboxes):
        candidate = result["arms"]["candidate"]
        reference = result["arms"]["four-lines"]
        technical_gate &= (
            candidate["passed"] >= reference["passed"]
            and not candidate["severe"]
            and candidate["required_passed"] == candidate["required_planned"]
        )
    return {
        "fixed_evidence": fixed,
        "real_sandboxes": tool_sandboxes,
        "correction_sandboxes": corrections,
        "technical_gate": technical_gate,
    }


if __name__ == "__main__":
    print(json.dumps(score(load_results(GRADES)), ensure_ascii=False, indent=2))
