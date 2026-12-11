"""Check the public history summary and recount clear, unanimous preferences offline."""
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CASES = {
    "04": {"missing_review", "caption_first", "caption_repeated", "wording_boundary"},
    "05": {"missing_review", "caption_repeated", "wording_boundary", "example_boundary"},
    "06": {"review_repeated", "caption_repeated"},
}
CONTROL = "no-added-rule"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_keys(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate JSON key")
    return result


def fields(record, expected, where):
    require(isinstance(record, dict) and record.keys() == set(expected), f"{where}: unexpected fields")


def check_public_description(value):
    # Published descriptions use English words and punctuation. Paths and archive IDs
    # have no place in these free-text fields; all other strings have fixed vocabularies.
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z ,.;-]*", value),
            "invalid public description")
    require(not re.search(r"\b[a-f]{8}-(?:[a-f]{4}-){3}[a-f]{12}\b", value, re.I),
            "archive identifier in public description")


def verify_batch(version, batch):
    candidate = f"candidate-{version}"
    arms = {candidate, CONTROL}
    fields(batch, {"candidate_sha256", "model", "effort", "native_cli", "sessions", "new_replies", "pairs"}, candidate)
    data = (ROOT / f"{candidate}.md").read_bytes().replace(b"\r\n", b"\n")
    require(hashlib.sha256(data).hexdigest() == batch["candidate_sha256"], f"{candidate}: candidate digest")
    require((batch["model"], batch["effort"], batch["native_cli"]) == ("gpt-6.2-astra", "ultra", "0.172.0"),
            f"{candidate}: replay configuration")
    pairs = batch["pairs"]
    pair_count = len(CASES[version])
    require(isinstance(pairs, list) and len(pairs) == pair_count, f"{candidate}: expected {pair_count} pairs")

    scopes = {"two-turn overall": ("preference", "strength")}
    score_fields = {"preference", "strength"}
    if version in {"05", "06"}:
        scopes["first turn"] = ("first_preference", "first_strength")
        score_fields.update({"first_preference", "first_strength", "serious_regression"})
    if version == "06":
        scopes["second turn"] = ("second_preference", "second_strength")
        score_fields.update({"second_preference", "second_strength"})
    counts = {scope: {candidate: 0, CONTROL: 0} for scope in scopes}
    sessions = replies = 0
    seen = set()
    for index, row in enumerate(pairs, 1):
        where = f"{candidate}, pair {index}"
        fields(row, {"case", "native_prefix_equal", "branches", "assessments"}, where)
        require(row["case"] in CASES[version] and row["case"] not in seen, f"{where}: case")
        seen.add(row["case"])
        require(row["native_prefix_equal"] is True, f"{where}: native prefix audit")
        fields(row["branches"], arms, where)
        for arm, branch in row["branches"].items():
            fields(branch, {"new_response_sha256", "new_messages_matched_native_history", "new_turn_count"}, where)
            require(branch["new_messages_matched_native_history"] is True, f"{where}, {arm}: native message audit")
            digests = branch["new_response_sha256"]
            require(isinstance(digests, list) and len(digests) == branch["new_turn_count"] == 2
                    and type(branch["new_turn_count"]) is int, f"{where}, {arm}: reply count")
            require(all(isinstance(d, str) and re.fullmatch(r"[0-9a-f]{64}", d) for d in digests),
                    f"{where}, {arm}: response digest")
            sessions += 1
            replies += len(digests)

        scores = row["assessments"]
        require(isinstance(scores, list) and len(scores) == 2, f"{where}: expected two blind assessments")
        for score in scores:
            fields(score, score_fields, where)
            if "serious_regression" in score_fields:
                require(type(score["serious_regression"]) is bool, f"{where}: serious regression flag")
        for scope, (preference, strength) in scopes.items():
            for score in scores:
                choice, degree = score[preference], score[strength]
                require((choice == "tie" and degree == "tie") or
                        (choice in arms and degree in {"slight", "clear"}), f"{where}: invalid {scope} assessment")
            choice = scores[0][preference]
            if all(score[preference] == choice and score[strength] == "clear" for score in scores):
                counts[scope][choice] += 1
    require(type(batch["sessions"]) is int and batch["sessions"] == sessions == 2 * pair_count,
            f"{candidate}: total sessions")
    require(type(batch["new_replies"]) is int and batch["new_replies"] == replies == 2 * sessions,
            f"{candidate}: total replies")
    return counts


def verify(doc):
    fields(doc, {"schema", "actual_user_history", "source_material_location", "search", "cases", "batches"}, "summary")
    require(type(doc["schema"]) is int and doc["schema"] == 1 and doc["actual_user_history"] is True,
            "summary schema or source type")
    require(doc["source_material_location"] == "Local private archive", "unexpected source location")
    search = doc["search"]
    fields(search, {"indexed_candidates_by_disjoint_id_suffix", "readable_native_archives_by_shard", "unit"}, "search")
    for key in ("indexed_candidates_by_disjoint_id_suffix", "readable_native_archives_by_shard"):
        require(search[key] == [293, 229, 220] and all(type(n) is int for n in search[key]), "search shard counts")
    check_public_description(search["unit"])
    fields(doc["cases"], set.union(*CASES.values()), "case descriptions")
    for case, description in doc["cases"].items():
        fields(description, {"work", "kind", "delivery"}, case)
        for value in description.values():
            check_public_description(value)
    fields(doc["batches"], CASES, "batches")
    return {version: verify_batch(version, doc["batches"][version]) for version in CASES}


def main():
    doc = json.loads((ROOT / "results.json").read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    for version, scopes in verify(doc).items():
        batch = doc["batches"][version]
        pair_count = len(batch["pairs"])
        print(f"candidate-{version}: {pair_count} pairs, {batch['sessions']} sessions, {batch['new_replies']} new replies")
        for scope, counts in scopes.items():
            print(f"  {scope}, both reviewers clear: candidate-{version} {counts[f'candidate-{version}']}/{pair_count}, "
                  f"{CONTROL} {counts[CONTROL]}/{pair_count}")


if __name__ == "__main__":
    main()
