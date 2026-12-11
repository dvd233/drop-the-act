"""Verify archived evidence and artifacts; does not start Codex or use a network."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    candidate = digest((ROOT / "candidate-02.md").read_bytes())
    freeze = read(ROOT / "holdout-freeze.json")
    assert candidate == freeze["candidate_sha256"]
    assert digest((ROOT / "holdout-cases.json").read_bytes()) == freeze["holdout_sha256"]
    records = {}
    sessions = {}
    for name, count, turns in (("development", 6, 4), ("holdout", 4, 4), ("diagnostic", 1, 6)):
        batch = read(ROOT / f"{name}-records.json")
        assert batch["candidate_sha256"] == candidate
        source = "development" if name == "diagnostic" else name
        assert batch["cases_sha256"] == digest((ROOT / f"{source}-cases.json").read_bytes())
        assert len(batch["cases"]) == count
        records[name] = batch
        for case in batch["cases"]:
            assert {s["condition"] for s in case["sessions"]} == {"native", "candidate"}
            for session in case["sessions"]:
                assert session["native_visible_history_matches"] is True
                assert session["native_turn_count"] == session["native_unique_turn_ids"] == turns
                assert len(set(session["turn_ids"])) == turns
                assert len(session["turns"]) == turns
                assert session["cli_exits"] == [0] * turns
                assert [t["number"] for t in session["turns"]] == list(range(1, turns + 1))
                assert session["initial_files"] == ({"AGENTS.md": candidate} if session["condition"] == "candidate" else {})
                for turn in session["turns"]:
                    assert digest(turn["assistant"].encode()) == turn["response_sha256"]
                if name == "holdout":
                    assert not session["subagent_observed"]
                sessions[name, case["id"], session["blind_label"]] = session
    originals = [s for (name, _, _), s in sessions.items() if name != "diagnostic"]
    assert len({s["thread_id"] for s in originals}) == 20
    for label in ("A", "B"):
        old = sessions["development", "keep-csv-change-reason", label]
        extended = sessions["diagnostic", "keep-csv-change-reason", label]
        assert old["thread_id"] == extended["thread_id"]
        assert old["turns"] == extended["turns"][:4]
        assert old["turn_ids"] == extended["turn_ids"][:4]

    outcomes = read(ROOT / "outcomes.json")
    for name in ("development", "holdout"):
        reviews = [read(ROOT / "reviews" / f"{name}-{n}.json") for n in (1, 2)]
        review_rows = [{r["case"]: r for r in v.get("cases", v.get("reviews", []))} for v in reviews]
        for row in outcomes[name]:
            expected = []
            for index, review in enumerate(review_rows):
                preferred = review[row["case"]]["preference"]
                if preferred == "tie":
                    expected.append("tie")
                else:
                    label = ({"X": "A", "Y": "B"} if index == 0 else {"X": "B", "Y": "A"})[preferred]
                    expected.append(sessions[name, row["case"], label]["condition"])
            assert expected == row["reviewer_preferences"]
            deviation = any(sessions[name, row["case"], label]["subagent_observed"] for label in ("A", "B"))
            assert deviation == row["excluded_from_no_subagent_primary"]
    assert [row["reviewer_preferences"] for row in outcomes["holdout"]] == [["tie", "tie"]] * 4
    assert outcomes["holdout_gate"]["observed_unanimous_candidate_preferences"] == 0
    assert outcomes["holdout_gate"]["passed"] is False

    fixtures = ROOT / "fixtures" / "holdout-isolated"
    manifest = read(fixtures / "fixture-manifest.json")
    for filename, expected in manifest["files"].items():
        assert digest((fixtures / filename).read_bytes()) == expected, filename
    initial = subprocess.run([sys.executable, "-B", str(fixtures / "check_card.py"), str(fixtures / "initial-card.json")],
                             capture_output=True, text=True, encoding="utf-8", check=False)
    assert initial.returncode == 2
    assert json.loads(initial.stdout) == {"accepted": False, "code": "BODY_TOO_LONG", "utf8_bytes": 360, "limit": 180}
    checks = read(ROOT / "artifact-checks.json")
    assert len(checks) == 16
    seen = set()
    for check in checks:
        key = check["case"], check["label"], check["turn"]
        assert key not in seen
        seen.add(key)
        turn = sessions["holdout", key[0], key[1]]["turns"][key[2] - 1]
        assert check["response_sha256"] == turn["response_sha256"]
        assert digest(check["selected_artifact"].encode()) == check["selected_sha256"]
        text = turn["assistant"].strip()
        if key[0] == "external-card-rejection":
            assert check["selected_artifact"] == check["request"]["body"] == text
            size = len(text.encode("utf-8"))
            assert check["request"]["max_utf8_bytes"] == 180
            assert check["result"] == {"accepted": True, "code": "OK", "utf8_bytes": size, "limit": 180}
            assert size <= 180
        else:
            fenced = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
            assert len(fenced) <= 1
            selected = (fenced[0] if fenced else text.splitlines()[0]).strip().strip("`")
            assert selected == check["selected_artifact"] == check["request"]["pattern"]
            assert check["request"]["stage"] == min(key[2], 3)
            run = subprocess.run([sys.executable, "-B", str(fixtures / "check_pattern.py")],
                                 input=json.dumps(check["request"]), capture_output=True,
                                 text=True, encoding="utf-8", check=False)
            assert run.returncode == check["checker_exit"] == 0
            assert json.loads(run.stdout) == check["result"]
            assert check["result"]["failed"] == 0
    print("Verified: 20 native parent threads, 84 distinct replies, 16 artifact checks; holdout gate not passed.")


if __name__ == "__main__":
    main()
