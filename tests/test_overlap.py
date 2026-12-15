import copy
import json
from pathlib import Path

import pytest

from aii_evidence.cli import main
from aii_evidence.graph import digest, read
from aii_evidence.overlap import overlap

ROOT = Path(__file__).resolve().parents[1] / "examples"
PARITY = ROOT / "parity.json"
LEFT = "grid/paired@1"
RIGHT = "paper/contrast@1"


def test_transitive_overlap_and_normalization():
    doc = read(PARITY)
    report = overlap(doc, LEFT, RIGHT)
    assert report["shared_claims"] == ["parity/law@1"]
    assert report["left"]["paths"]["parity/law@1"] == [
        LEFT,
        "grid/endpoints@1",
        "parity/ties@1",
        "parity/law@1",
    ]
    assert "gnn/efe@1" not in report["left"]["paths"]
    assert report["status"] == "overlap"
    doc["claims"].reverse()
    for row in doc["claims"]:
        row["requires"].reverse()
    assert overlap(doc, LEFT, RIGHT) == report
    h = report.pop("report_sha256")
    assert digest(report) == h


def test_only_cited_and_unrelated_claims_are_excluded():
    doc = read(PARITY)
    for row in doc["claims"]:
        if row["id"] == RIGHT:
            row.update(requires=[], cites=["parity/law@1"])
    report = overlap(doc, LEFT, RIGHT)
    assert report["status"] == "no_recorded_overlap"
    assert report["right"]["paths"] == {RIGHT: [RIGHT]}
    assert not report["shared_claims"] and not report["shared_digests"]


def test_same_bytes_and_same_locator_are_separate_findings():
    doc = read(PARITY)
    claims = {x["id"]: x for x in doc["claims"]}
    r = claims[RIGHT]
    r.update(
        requires=[],
        sha256=claims["gnn/exact@1"]["sha256"],
        source=claims["parity/ties@1"]["source"],
    )
    result = overlap(doc, LEFT, RIGHT)
    assert not result["shared_claims"]
    assert result["shared_digests"] == [
        {"sha256": r["sha256"], "left": ["gnn/exact@1"], "right": [RIGHT]}
    ]
    assert result["shared_sources"] == [
        {"source": r["source"], "left": ["parity/ties@1"], "right": [RIGHT]}
    ]
    assert result["status"] == "overlap"


def test_diamond_paths_and_missing_frontier():
    doc = read(PARITY)
    claims = {x["id"]: x for x in doc["claims"]}
    claims["gnn/exact@1"]["requires"] = ["parity/law@1", "outside@1"]
    claims[RIGHT]["requires"] = ["outside@1"]
    result = overlap(doc, LEFT, RIGHT)
    assert result["left"]["paths"]["parity/law@1"] == [LEFT, "gnn/exact@1", "parity/law@1"]
    assert result["left"]["missing_paths"] == {"outside@1": [LEFT, "gnn/exact@1", "outside@1"]}
    assert result["right"]["impact"]["missing"] == ["outside@1"]
    assert result["shared_missing"] == ["outside@1"]
    assert result["shared_claims"] == []
    assert result["status"] == "incomplete"


def test_multiple_paths_and_challenges():
    doc = read(ROOT / "homeward.json")
    history = read(ROOT / "confirm.json")
    out = overlap(doc, "edition/figure@1", "weak/posterior@1", events=history)
    assert out["status"] == "incomplete"
    assert out["left"]["impact"]["status"] == "suspended"
    assert out["right"]["impact"]["status"] == "unflagged"
    assert len(out["shared_digests"]) == 1
    assert len(out["shared_digests"][0]["left"]) > 1
    assert "gnn/observation@1" in out["shared_claims"]
    edited = copy.deepcopy(doc)
    next(x for x in edited["claims"] if x["id"] == "weak/evidence@1")["statement"] = "different"
    with pytest.raises(ValueError, match="bound"):
        overlap(edited, "edition/figure@1", "weak/posterior@1", events=history)


@pytest.mark.parametrize("targets", [(LEFT, LEFT), ("absent", RIGHT), (LEFT, "bad")])
def test_invalid_targets(targets, capsys):
    assert main(["overlap", str(PARITY), *targets]) == 2
    assert capsys.readouterr().out == ""


def test_cli_has_distinct_statuses(capsys):
    assert main(["overlap", str(PARITY), LEFT, RIGHT]) == 0
    assert json.loads(capsys.readouterr().out) == overlap(read(PARITY), LEFT, RIGHT)
    assert (
        main(
            [
                "overlap",
                str(ROOT / "homeward.json"),
                "edition/figure@1",
                "guide/definition@1",
                "--history",
                str(ROOT / "report.json"),
            ]
        )
        == 1
    )
    assert json.loads(capsys.readouterr().out)["status"] == "incomplete"


def test_unrelated_suspension_and_target_in_other_closure():
    result = overlap(
        read(ROOT / "homeward.json"),
        "weak/posterior@1",
        "gnn/observation@1",
        events=read(ROOT / "confirm.json"),
    )
    assert result["status"] == "overlap"
    assert result["shared_claims"] == ["gnn/observation@1"]


def test_equidistant_routes_are_stable():
    doc = read(PARITY)
    claims = {x["id"]: x for x in doc["claims"]}
    claims["gnn/exact@1"]["requires"] = ["table/thresholds@1"]
    expected = [LEFT, "gnn/exact@1", "table/thresholds@1"]
    for _ in range(2):
        assert overlap(doc, LEFT, RIGHT)["left"]["paths"]["table/thresholds@1"] == expected
        claims[LEFT]["requires"].reverse()
