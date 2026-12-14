import copy
import json
from pathlib import Path

import pytest

from aii_evidence.cli import main
from aii_evidence.graph import build, diff, read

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
