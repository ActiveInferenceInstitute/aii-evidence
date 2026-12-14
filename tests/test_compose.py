"""Composition must preserve the meaning of an edition and its premises."""

import json
from pathlib import Path

import pytest

from aii_evidence.cli import main
from aii_evidence.compose import compose
from aii_evidence.graph import build, digest, read
from aii_evidence.sources import audit

SAMPLES = Path(__file__).parents[1] / "examples"


def document(name="f@1", **changes):
    record = {
        "id": name,
        "statement": "A claim",
        "source": "data:never-fetch",
        "sha256": "a" * 64,
        "requires": [],
        "cites": [],
        **changes,
    }
    return {"schema": "aii-evidence/v1", "claims": [record]}


def test_shared_records_are_normalized_without_order_dependence():
    first = document(requires=["x@1", "y@1"])
    second = document(requires=["y@1", "x@1"])
    second["claims"].append(document("y@1")["claims"][0])
    parts = [("beta", second), ("alpha", first)]
    receipt = compose(parts)
    assert receipt == compose(reversed(parts))
    assert receipt["providers"] == {"f@1": ["alpha", "beta"], "y@1": ["beta"]}
    assert receipt["parts"]["beta"] == build(second)["index_sha256"]
    assert len(receipt["document"]["claims"]) == 2
    assert build(receipt["document"])["impact"]["f@1"]["missing"] == ["x@1"]
    assert receipt["missing"] == ["x@1"]
    assert receipt["composition_sha256"] == digest(
        {k: v for k, v in receipt.items() if k != "composition_sha256"}
    )
    assert first["claims"][0]["requires"] == ["x@1", "y@1"]


@pytest.mark.parametrize(
    "change",
    [
        {"requires": ["z@1"]},
        {"cites": ["z@1"]},
        {"statement": "new"},
        {"source": "new"},
        {"sha256": "f" * 64},
    ],
)
def test_collision_is_not_last_writer_wins(change):
    with pytest.raises(ValueError, match="conflicting claim f@1"):
        compose([("a", document()), ("b", document(**change))])


def test_only_merged_graph_exposes_cycle():
    with pytest.raises(ValueError, match="cycle"):
        compose([("a", document(requires=["g@1"])), ("b", document("g@1", requires=["f@1"]))])


@pytest.mark.parametrize("names", [[], ["one"], ["a", "a"], ["a", ""], ["a", "/private/example"]])
def test_providers_are_distinct_portable_labels(names):
    with pytest.raises(ValueError):
        compose([(k, document()) for k in names])


def test_observations_not_inherited_from_provider():
    parts = [("a", document()), ("b", document("g@1", requires=["f@1"], source="other"))]
    doc = compose(parts)["document"]
    assert not audit(doc)["complete"]
    assert audit(doc, reported=[("g@1", "a" * 64), ("f@1", "a" * 64)])["complete"]
    assert audit(doc, reported=[("g@1", "a" * 64)])["index"]["impact"]["g@1"]["review"] == ["f@1"]


def test_cli_examples_and_review_scope(capsys):
    args = [
        "compose",
        "--part",
        "models",
        str(SAMPLES / "energy.json"),
        "--part",
        "terms",
        str(SAMPLES / "functional-roles.json"),
    ]
    assert main(args) == 0
    doc = json.loads(capsys.readouterr().out)
    assert main([*args, "--report"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["document"] == doc and result["missing"] == []
    assert result["index_sha256"] == build(doc)["index_sha256"]
    impact = build(doc, changed=["gnn/efe@1"])["impact"]
    assert impact["alignment/reduction@1"]["review"] == ["gnn/efe@1"]
    assert impact["gnn/vfe@1"]["status"] == "unflagged"
    assert impact["gnn/gfe@1"]["status"] == "unflagged"
    assert (
        build(doc, changed=["ontology/gfe@1"])["impact"]["formal/reduction@1"]["status"]
        == "unflagged"
    )


def test_incomplete_output_is_reviewable_without_claiming_success(capsys, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_text(json.dumps(document(requires=["absent@1"])))
    b.write_text(json.dumps(document("b@1", cites=["reading@1"])))
    args = ["compose", "--part", "a", str(a), "--part", "b", str(b)]
    assert main(args) == 1
    assert build(json.loads(capsys.readouterr().out))["impact"]["f@1"]["status"] == "missing"
    b.write_text(json.dumps(document(source="conflict")))
    assert main(args) == 2
    out, err = capsys.readouterr()
    assert not out and "conflicting claim" in err
    b.write_text('{"claims":[],"claims":[]}')
    assert main(args) == 2
    assert "duplicate key" in capsys.readouterr().err


def test_two_distinct_objectives_even_at_predictive_reduction():
    from math import log

    # One fair, state-independent channel and uniform preferences in nats.
    forecast = (0.5, 0.5)
    channel = ((0.5, 0.5), (0.5, 0.5))
    out = [sum(q * row[i] for q, row in zip(forecast, channel)) for i in range(2)]
    risk = sum(p * log(p / 0.5) for p in out)
    ambiguity = -sum(q * sum(a * log(a) for a in row) for q, row in zip(forecast, channel))
    observed = sum(q * log(q / (q * row[0])) for q, row in zip(forecast, channel))
    expected = risk + ambiguity
    future = sum(q * log(q / r) for q, r in zip(forecast, forecast)) + expected
    assert future == pytest.approx(log(2))
    assert observed + future == pytest.approx(2 * log(2))


def test_cross_project_missing_premises_and_label_changes():
    models, roles = (read(SAMPLES / name) for name in ("energy.json", "functional-roles.json"))
    assert build(roles)["impact"]["alignment/reduction@1"]["missing"] == ["gnn/efe@1", "gnn/gfe@1"]
    a = compose([("models", models), ("roles", roles)])
    b = compose([("models", models), ("theorems", roles)])
    assert len(a["providers"]) == 17 and a["index_sha256"] == b["index_sha256"]
    assert a["composition_sha256"] != b["composition_sha256"]
    impacted = build(a["document"], changed=["formal/reduction@1"])["impact"]
    assert {k for k, v in impacted.items() if v["review"]} == {
        "formal/reduction@1",
        "alignment/reduction@1",
    }
