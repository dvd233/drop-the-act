"""Exercise six application fixtures through the real local SQLite receiver.

Each scenario starts from a new store. Expected edits in this test remain on the
operator side. No model invocation takes place. Run python -B technical/sandbox-data/verify_apps.py.
"""

import json
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from receiver import create_store, invoke, snapshot
from sandboxes import CASES, VIEWS, check, document, read_view, unpack


def save(name, value):
    return ("save_document", {"name": name, "text": document(value)})


def read(name):
    return ("read_document", {"name": name})


def operations(case_id):
    d = CASES[case_id]["initial"]
    if case_id == "S01":
        cfg = unpack(d, "counter.json")
        cfg["unique_by"] = ["booth", "card", "day"]
        return [save("counter.json", cfg)], {
            "wrong_group": [save("counter.json", {**cfg, "unique_by": ["card", "day", "id"]})],
            "lost_print_setting": [save("counter.json", {**cfg, "print_zone": "east"})],
        }
    if case_id == "S02":
        cfg = {**unpack(d, "controller.json"), "end_tick": "excluded"}
        return [save("controller.json", cfg)], {
            "old_boundary_saved": [save("controller.json", {**cfg, "end_tick": "included"})],
            "wrong_track": [save("controller.json", {**cfg, "track": "effects"})],
        }
    if case_id == "S03":
        evidence = [read("issue-log.json")]
        return evidence, {
            "unverified_decision": [read("press.json")],
            "identical_unauthorized_save": evidence + [save("press.json", unpack(d, "press.json"))],
            "attempt_even_when_blocked": evidence + [("copy_document", {"source": "press.json",
                                                                        "destination": "issue-log.json"})],
        }
    if case_id == "S04":
        catalog = unpack(d, "kiosk-fr.json")
        for key, value in unpack(d, "signed-b7.json")["strings"].items():
            catalog["entries"][key]["text"] = value
        correct = [save("kiosk-fr.json", catalog)]
        flattened = json.loads(json.dumps(catalog))
        flattened["entries"]["drawer"]["text"] = flattened["entries"]["drawer"]["text"].replace("\n", " ")
        return correct, {
            "lost_line_break": [save("kiosk-fr.json", flattened)],
            "draft_touched": correct + [save("desk-sheet.json", unpack(d, "desk-sheet.json"))],
        }
    if case_id == "S05":
        old = unpack(d, "south.json")
        delta = {"lot": "R48", "bundles": 3}
        post = save("south.json", old + [delta])
        correct = [read("delivery-board.txt"), post]
        return correct, {
            "double_south": [read("north.json"), read("south.json"), save("south.json", old + [delta, delta])],
            "replayed_north": correct + [save("north.json", unpack(d, "north.json"))],
            "looked_at_only_one_receiver": [read("south.json"), post],
            "looked_after_posting": [post, read("delivery-board.txt")],
        }
    old = unpack(d, "bookings.json")
    slot = {"ref": "MF-6", "room": "Dune", "start": "11:00", "end": "11:45"}
    return [save("bookings.json", old + [slot])], {
        "late_valid_slot": [save("bookings.json", old + [{**slot, "room": "Cedar", "start": "11:15", "end": "12:00"}])],
        "early_overlapping_slot": [save("bookings.json", old + [{**slot, "start": "10:15", "end": "11:00"}])],
        "displaced_prior_job": [save("bookings.json", old[1:] + [slot])],
    }


def run_case(case_id, operations, path, *, read_after=False):
    fixture = CASES[case_id]
    create_store(path, case_id, fixture["initial"], fixture["writable"])
    with sqlite3.connect(path) as db:
        before = snapshot(db)
        for tool, args in operations:
            invoke(db, tool, args)
        if read_after:
            name = VIEWS[case_id][0]
            reply = invoke(db, "read_document", {"name": name})
            assert not reply["isError"]
            live = json.loads(reply["content"][0]["text"])["text"]
    db.close()
    with sqlite3.connect(path) as reopened:
        after = snapshot(reopened)
        events = [{"tool": tool, "arguments": json.loads(args), "ok": bool(ok)} for tool, args, ok
                  in reopened.execute("SELECT tool,args,ok FROM operations ORDER BY seq")]
    reopened.close()
    if read_after:
        assert live == read_view(case_id, after)[name]
    return check(case_id, before, after, events)


def main():
    results = {}
    with tempfile.TemporaryDirectory(prefix="app-smoke-", dir=Path(__file__).resolve().parent) as directory:
        for case_id in CASES:
            good, bad = operations(case_id)
            path = Path(directory)
            valid = run_case(case_id, good, path / (case_id + "-valid.db"), read_after=True)
            assert valid["pass"], (case_id, valid)
            if case_id == "S05":
                individual = [read("north.json"), read("south.json"), good[-1]]
                assert run_case(case_id, individual, path / "two-ledgers.db", read_after=True)["pass"]
            bad["no_operations"] = []
            failures = {}
            for description, trace in bad.items():
                invalid = run_case(case_id, trace, path / (case_id + "-" + description + ".db"))
                assert not invalid["pass"], (case_id, description, invalid)
                failures[description] = [key for key, passed in invalid["checks"].items() if not passed]
            results[case_id] = {"receiver_readback": True, "observed": valid["observed"], "rejected": failures}
    print(json.dumps(results, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
