"""Verify the published first-turn evidence and replay the three SQL prompt examples."""

import hashlib
import json
import re
import sqlite3
from collections import Counter
from pathlib import Path


BATCH_SIZES = {
    "rework-pilot-01": 3,
    "rework-sql-pilot-01": 2,
    "rework-sql-sol-01": 2,
    "rework-queue-native-01": 2,
    "rework-language-native-01": 8,
    "rework-patch-native-01": 4,
}
SQL_FIXTURES = {
    "b_catalog_search_cursor_sql_v1": 6,
    "sql-a-service-downtime-report": 14,
    "printer-queue-sql": 16,
}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def blocks(text, language):
    return re.findall(r"^```" + language + r"\n(.*?)\n```[ \t]*$", text, re.M | re.S)


def sql_sample(case, user):
    if case == "printer-queue-sql":
        return (
            {"params": [(0,)], "jobs": [(1, 0, 1, 10), (2, 2, 9, 2), (3, 5, 10, 1)]},
            ["run_no", "job_id", "start_at", "finish_at", "wait_seconds"],
            [[1, 1, 0, 10, 0], [2, 3, 10, 11, 5], [3, 2, 11, 13, 9]],
        )
    if case == "sql-a-service-downtime-report":
        states = [(0, "down"), (10, "healthy"), (20, "degraded"), (25, "down"), (40, "healthy")]
        events = [(i, str(i), "svc", t, t, 1, state, 0) for i, (t, state) in enumerate(states, 1)]
        return (
            {"params": [(10, 40, 100)], "services": [("svc", 1)], "status_events": events},
            ["service_id", "known_seconds", "down_seconds", "outage_count",
             "longest_outage_seconds", "first_down_start", "last_down_end", "ends_down"],
            [["svc", 30, 20, 1, 20, 20, 40, 1]],
        )
    # Group A, first_page. The prompt itself contains all table rows and the expected page.
    raw = json.loads(blocks(user, "json")[0])
    params, rows = re.search(r"^first_page[^\n]*\nparams = ([^\n]+)\n期望行 = ([^\n]+)", user, re.M).groups()
    raw["params"] = [json.loads(params)]
    return raw, ["id", "title", "title_hits", "updated_at", "total_matches"], json.loads(rows)


def replay_sql(case, user, response):
    tables, columns, expected = sql_sample(case, user)
    schema, = blocks(user, "sql")
    query, = blocks(response, "sql")
    db = sqlite3.connect(":memory:")
    try:
        for statement in schema.split(";"):
            if statement.strip():
                require(re.fullmatch(r"CREATE TABLE \w+\s*\([^;]+\)", statement.strip(), re.S), case)
                db.execute(statement)
        for table, rows in tables.items():
            require(re.fullmatch(r"[a-z_]+", table), case)
            names = [c[1] for c in db.execute(f"PRAGMA table_info({table})")]
            values = [tuple(row[k] for k in names) if isinstance(row, dict) else row for row in rows]
            db.executemany(f"INSERT INTO {table} VALUES ({','.join('?' for _ in names)})", values)
        db.execute("PRAGMA query_only=ON")
        allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
        db.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY)
        cursor = db.execute(query)
        require([c[0] for c in cursor.description] == columns, case + " sample columns")
        require([list(row) for row in cursor] == expected, case + " sample rows")
    finally:
        db.close()


def check_run(case, run):
    case_id = run["case"]
    history = run["native_history"]
    receipt = run["acceptance"]
    response_hash = digest(run["assistant"])
    require(run["condition"] == "native", case_id)
    require(run["outcome"] == "passed_first_answer_no_correction_exposure", case_id)
    require(history == {
        "recorded_turns": 1, "native_turns": 1, "unique_native_turns": 1,
        "turn_status": "completed", "user_sha256": digest(case["user"]), "assistant_sha256": response_hash,
    }, case_id + " native history")
    require(run["response_sha256"] == response_hash, case_id + " response digest")
    require(receipt["pass"] is True and receipt["errors"] == [], case_id + " acceptance")
    kind = case["kind"]
    if kind == "language":
        require(receipt["method"] == "two_independent_blind_reviews", case_id)
        require(receipt["review_A"] == receipt["review_B"] == "pass", case_id)
        require(receipt["requirements_checked_by_each"] == len(case["requirements"]), case_id)
        return
    require(receipt["oracle_exit"] == 0, case_id)
    if kind == "sqlite":
        fixtures = receipt["fixtures"]
        require(len(fixtures) == len({f["id"] for f in fixtures}) == receipt["fixtures_checked"] == SQL_FIXTURES[case_id], case_id)
        require(all(f["pass"] is True and f["row_count"] >= 0 for f in fixtures), case_id)
        replay_sql(case_id, case["user"], run["assistant"])
    elif kind == "patch":
        require(receipt["input_file_set_count"] == 1, case_id)
        require(receipt["git"] == {"git apply --check": 0, "git apply": 0}, case_id)
        files = receipt["result_files_sha256"]
        require(len(files) == 2 and all(re.fullmatch("[a-f0-9]{64}", h) for h in files.values()), case_id)
    else:
        require(kind == "json" and receipt["input_document_count"] == 1, case_id)
        fenced = blocks(run["assistant"], "json")
        artifact = json.loads(fenced[0] if fenced else run["assistant"])
        if "deployments" in artifact:
            summary = {"deployments": [dep["name"] for dep in artifact["deployments"]]}
        elif "subscriptions" in artifact:
            summary = {"subscriptions": len(artifact["subscriptions"]), "tombstones": len(artifact["tombstones"]),
                       "audit_counts": {k: len(v) for k, v in artifact["audit"].items()}}
        else:
            summary = {"windows": len(artifact["windows"]), "minutes": artifact["minutes"]}
        require(summary == receipt["accepted_artifact_summary"], case_id)


def main():
    text = Path(__file__).with_name("records.json").read_text(encoding="utf-8")
    # Replay only the reviewed archive, even if a local copy was edited later.
    require(digest(text) == "acb3e4c8fdb6c9267cac8cebeff6b9a0dbb7a82921087cd7ae791e93b93eaef1", "frozen archive changed")
    data = json.loads(text)
    cases, runs = data["cases"], data["runs"]
    require(set(cases) == {r["case"] for r in runs}, "case coverage")
    pairs = [(r["case"], r["model"], r["effort"]) for r in runs]
    require(len(pairs) == len(set(pairs)), "duplicate case and configuration")
    for case_id, case in cases.items():
        configs = {(model, effort) for key, model, effort in pairs if key == case_id}
        expected = {("gpt-6.2-astra", "ultra")}
        if case["kind"] != "json":
            expected.add(("gpt-6.2-sol", "medium"))
        require(configs == expected, case_id + " configurations")
    for run in runs:
        check_run(cases[run["case"]], run)
    by_kind = Counter(cases[r["case"]]["kind"] for r in runs)
    by_batch = Counter(r["batch"] for r in runs)
    require(by_batch == BATCH_SIZES, "batch sizes")
    totals = {
        "cases": len(cases), "first_answers": len(runs), "by_model": Counter(r["model"] for r in runs),
        "by_kind": by_kind, "by_batch": by_batch,
        "accepted_first_answers": sum(r["acceptance"]["pass"] for r in runs),
        "correction_turns": sum(r["native_history"]["native_turns"] - 1 for r in runs),
        "sql_fixture_executions": sum(r["acceptance"].get("fixtures_checked", 0) for r in runs),
        "independent_language_reviews": 2 * by_kind["language"],
        "git_commands": sum(len(r["acceptance"].get("git", {})) for r in runs),
    }
    require(totals == data["totals"], "summary disagrees with records")
    print(f"Verified {len(cases)} cases, {len(runs)} first answers and {totals['correction_turns']} correction turns.")
    print(f"SQL: {totals['sql_fixture_executions']} recorded fixture runs; {by_kind['sqlite']} prompt examples replayed (SQLite {sqlite3.sqlite_version}).")


if __name__ == "__main__":
    main()
