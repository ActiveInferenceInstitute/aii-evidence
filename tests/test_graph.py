import copy
import json
from pathlib import Path

import pytest

from aii_evidence.cli import main
from aii_evidence.compose import compose
from aii_evidence.graph import MAX_INPUT_BYTES, build, diff, read
from aii_evidence.overlap import overlap
from aii_evidence.sources import audit

ROOT = Path(__file__).resolve().parents[1] / "examples"
DOC = ROOT / "homeward.json"
TARGET = "weak/evidence@1"
AFFECTED = {TARGET, "comparison/surprisal@1", "edition/figure@1"}


@pytest.fixture
def doc():
    return read(DOC)


def event(name):
    return read(ROOT / (name + ".json"))


def test_deterministic(doc):
    before = build(doc)
    doc["claims"].reverse()
    for c in doc["claims"]:
        c["requires"].reverse()
    assert before == build(doc)
    assert len(before["claims"]) == 9
    assert all(v["status"] == "unflagged" for v in before["impact"].values())


def test_scope_and_recovery(doc):
    for phase, status in [("report", "review"), ("confirm", "suspended"), ("restore", "unflagged")]:
        result = build(doc, event(phase))
        assert result["history"][-1]["event"] == phase
        for name, out in result["impact"].items():
            assert out["status"] == (status if name in AFFECTED else "unflagged")
    assert build(doc, event("restore"))["index_sha256"] != build(doc)["index_sha256"]
    report = event("report")
    report[0]["event"] = "report"
    dismiss = dict(report[0], event="dismiss", actor="another", evidence="domain-check")
    assert build(doc, report + [dismiss])["impact"][TARGET]["status"] == "unflagged"


def test_parallel_challenges(doc):
    events = event("restore")
    second = [dict(e, case="new-case") for e in events[:2]]
    out = build(doc, events + second, changed=[TARGET])["impact"]
    assert out[TARGET]["status"] == "suspended"
    assert out[TARGET]["review"] == [TARGET]
    assert out["edition/figure@1"]["suspended"] == ["new-case"]
    assert out["guide/definition@1"]["status"] == "unflagged"


@pytest.mark.parametrize(
    "restore_premise_first", [False, True], ids=["producer-first", "premise-first"]
)
def test_homeward_concurrent_challenges(doc, restore_premise_first):
    premise = "gnn/observation@1"
    figure = "edition/figure@1"
    edition = "edition/homeward-exercise@1"
    guide = "guide/definition@1"
    doc = compose([("producer", doc), ("edition", event("homeward-edition"))])["document"]
    partial = event("homeward-concurrent-partial")
    restored = event("homeward-concurrent-restored")
    producer_report, premise_report, _, _, producer_restore = partial
    premise_restore = restored[-1]
    producer_case, premise_case = producer_report["case"], premise_report["case"]
    producer_scope = AFFECTED | {edition}
    premise_scope = producer_scope | {
        premise,
        "reference/evidence@1",
        "reference/posterior@1",
        "weak/posterior@1",
        "comparison/location@1",
    }
    scopes = {producer_case: producer_scope, premise_case: premise_scope}

    mixed = partial[:3]
    confirmed = partial[:4]
    last = premise_restore
    if restore_premise_first:
        partial = [*confirmed, premise_restore]
        restored = [*partial, producer_restore]
        last = producer_restore
    for history, reviewing, suspended in [
        (mixed, [premise_case], [producer_case]),
        (confirmed, [], sorted([premise_case, producer_case])),
        (partial, [], [last["case"]]),
        (restored, [], []),
    ]:
        impact = build(doc, history)["impact"]
        assert impact.keys() == premise_scope | {guide}
        for claim, actual in impact.items():
            review = [case for case in reviewing if claim in scopes[case]]
            suspension = [case for case in suspended if claim in scopes[case]]
            assert actual == {
                "status": "suspended" if suspension else "review" if review else "unflagged",
                "review": review,
                "suspended": suspension,
                "missing": [],
            }, claim

    report = overlap(doc, edition, guide, events=partial)
    assert report["status"] == "incomplete"
    assert report["left"]["impact"]["suspended"] == [last["case"]]
    assert report["left"]["paths"][TARGET] == [edition, figure, "comparison/surprisal@1", TARGET]
    assert report["left"]["paths"][premise] == [
        edition,
        figure,
        "comparison/location@1",
        "reference/posterior@1",
        premise,
    ]
    assert report["right"]["paths"] == {guide: [guide]}
    replay = copy.deepcopy(doc)
    replay["claims"].reverse()
    for row in replay["claims"]:
        row["requires"].reverse()
    assert overlap(replay, edition, guide, events=copy.deepcopy(partial)) == report

    # Neither restoration supplies an independent source observation.
    unchecked = audit(doc, events=restored, prior=partial)
    assert not unchecked["complete"]
    assert unchecked["sources"][TARGET]["status"] == "unchecked"
    assert unchecked["index"]["impact"][edition]["status"] == "review"


def test_homeward_edition_requires_its_own_source_observation(doc, tmp_path):
    edition = "edition/homeward-exercise@1"
    decision = ROOT / "homeward-edition-decision.json"
    combined = compose([("producer", doc), ("edition", event("homeward-edition"))])["document"]
    producer_ids = {row["id"] for row in doc["claims"]}
    history = {
        "events": event("homeward-concurrent-restored"),
        "prior": event("homeward-concurrent-partial"),
    }
    # The pinned Homeward verifier reports this conditioning record identity.
    conditioning_sha256 = "a962d6a8440ab3dfcf252063898d3d4e2e08a59833d4f41750adb11209258b0f"
    producer_binding = [(TARGET, conditioning_sha256)]
    edition_binding = [(edition, decision)]

    producer_only = audit(combined, reported=producer_binding, **history)
    assert not producer_only["complete"]
    assert all(producer_only["sources"][key]["status"] == "matched" for key in producer_ids)
    assert producer_only["sources"][edition]["status"] == "unchecked"
    assert producer_only["index"]["impact"][edition]["review"] == [edition]
    claims = producer_only["index"]["claims"]
    assert claims[edition]["source"] == decision.relative_to(ROOT.parent).as_posix()
    for field in ("source", "sha256"):
        assert claims[edition][field] != claims[TARGET][field]

    edition_only = audit(combined, files=edition_binding, **history)
    assert not edition_only["complete"]
    assert all(edition_only["sources"][key]["status"] == "unchecked" for key in producer_ids)
    assert edition_only["sources"][edition]["status"] == "matched"
    assert edition_only["index"]["impact"][edition]["status"] == "review"

    both = audit(combined, reported=producer_binding, files=edition_binding, **history)
    assert both["complete"]

    compared = audit(
        combined, reported=producer_binding, files=edition_binding, baseline=doc, **history
    )
    assert not compared["complete"]
    assert all(source["status"] == "matched" for source in compared["sources"].values())
    assert compared["comparison"]["edited"] == [edition]
    assert compared["comparison"]["before"] == []
    assert compared["comparison"]["after"] == [edition]
    assert compared["index"]["changed"] == [edition]

    drifted = tmp_path / decision.name
    drifted.write_bytes(decision.read_bytes() + b"\n")
    drift = audit(combined, reported=producer_binding, files=[(edition, drifted)], **history)
    assert not drift["complete"]
    assert drift["sources"][edition]["status"] == "mismatch"
    impact = drift["index"]["impact"]
    assert {key for key, row in impact.items() if row["status"] != "unflagged"} == {edition}


def test_missing_propagates(doc):
    doc["claims"] = [c for c in doc["claims"] if c["id"] != TARGET]
    out = build(doc)["impact"]
    assert out["edition/figure@1"]["missing"] == [TARGET]
    assert out["comparison/location@1"]["status"] == "unflagged"
    assert out["guide/definition@1"]["status"] == "unflagged"


@pytest.mark.parametrize(
    "bad",
    ["cycle", "repeat", "claim", "digest", "relation", "version", "statement", "schema", "changed"],
)
def test_invalid_document(doc, bad):
    row = doc["claims"][0]
    match bad:
        case "cycle":
            row["requires"] = ["edition/figure@1"]
        case "repeat":
            row["cites"] = ["a", "a"]
        case "claim":
            doc["claims"].append(row)
        case "digest":
            row["sha256"] = "xyz"
        case "relation":
            row.update(cites=["x"], requires=["x"])
        case "version":
            row["id"] = "no-version"
        case "statement":
            row["statement"] = " "
        case "schema":
            doc["schema"] = "unknown"
    with pytest.raises(ValueError):
        build(doc, changed=["unknown"] if bad == "changed" else [])


@pytest.mark.parametrize(
    "bad",
    ["missing", "different", "again", "reviewer", "evidence", "fields", "digest", "transition"],
)
def test_invalid_history(doc, bad):
    events = event("confirm")
    a, b = events
    match bad:
        case "missing":
            events.pop(0)
        case "different":
            b["claim"] = "unknown@1"
        case "again":
            events.append(a)
        case "reviewer":
            b["actor"] = a["actor"]
        case "evidence":
            b["evidence"] = a["evidence"]
        case "fields":
            del b["reason"]
        case "digest":
            b["claim_sha256"] = "0" * 64
        case "transition":
            b["event"] = "restore"
    with pytest.raises(ValueError):
        build(doc, events)


def test_compare_editions(doc):
    new = copy.deepcopy(doc)
    row = next(c for c in new["claims"] if c["id"] == TARGET)
    row["source"] = "newer"
    result = diff(doc, new)
    assert result == {"edited": [TARGET], "before": sorted(AFFECTED), "after": sorted(AFFECTED)}
    new["claims"].remove(row)
    assert diff(doc, new)["before"] == sorted(AFFECTED)
    assert build(new)["impact"]["edition/figure@1"]["status"] == "missing"


def test_deeply_nested_input_is_a_reader_error(tmp_path, capsys):
    path = tmp_path / "deep.json"
    path.write_text("[" * 100_000 + "]" * 100_000)
    assert main(["index", str(path)]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert captured.err.startswith("aii-evidence: ")


def test_oversized_input_is_a_reader_error(tmp_path, capsys):
    path = tmp_path / "large.json"
    path.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
    assert main(["index", str(path)]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    assert str(MAX_INPUT_BYTES) in captured.err


def test_command(capsys, tmp_path):
    assert main(["index", str(DOC), "--changed", TARGET]) == 0
    data = json.loads(capsys.readouterr().out)
    assert {k for k, v in data["impact"].items() if v["review"]} == AFFECTED
    assert main(["diff", str(DOC), str(DOC)]) == 0
    assert json.loads(capsys.readouterr().out)["edited"] == []
    for bad in ['{"schema":"1","schema":"2"}', "[NaN]", "null", "[]"]:
        file = tmp_path / "broken.json"
        file.write_text(bad)
        assert main(["index", str(file)]) == 2
        assert not capsys.readouterr().out
