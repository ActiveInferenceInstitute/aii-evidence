"""Independent cases for the decision replay and review graph."""

import runpy
from fractions import Fraction as F
from pathlib import Path

import pytest

from aii_evidence.graph import build, read
from aii_evidence.sources import audit

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_ratio_constraints_at_quarter_noise_and_endpoints():
    fn = runpy.run_path(str(EXAMPLES / "replay_parity.py"))["decision"]
    for e in (F(1, 4), F(3, 4)):
        assert fn(e, F(19, 10), "free") == -1
        assert fn(e, F(19, 10), "fixed") == 1
    for mode in ("free", "fixed"):
        assert fn(F(1, 2), F(1), mode) == 0
        for e in (F(0), F(1)):
            assert fn(e, F(1), mode) == 1
            assert fn(e, F(8), mode) == -1
    with pytest.raises(ValueError, match="disagree"):
        fn(F(1, 4), F(19, 10), "fixed", lambda terms: -1)


def test_digest_is_checked_before_the_table_is_parsed():
    replay = runpy.run_path(str(EXAMPLES / "replay_parity.py"))["replay"]
    with pytest.raises(ValueError, match="digest"):
        replay(b"\\xff stale table")


def test_table_and_program_changes_are_separate():
    doc = read(EXAMPLES / "parity.json")

    def flagged(key):
        idx = build(doc, changed=[key])
        return {k for k, v in idx["impact"].items() if v["review"]}

    assert flagged("table/thresholds@1") == {
        "table/thresholds@1",
        "grid/endpoints@1",
        "grid/paired@1",
    }
    assert flagged("gnn/exact@1") == {"gnn/exact@1", "grid/paired@1"}
    assert flagged("parity/law@1") == {
        "parity/law@1",
        "parity/ties@1",
        "paper/contrast@1",
        "grid/endpoints@1",
        "grid/paired@1",
    }
    assert flagged("gnn/efe@1") == {"gnn/efe@1"}


def test_source_audit_flags_wrong_table_and_retains_theorem():
    doc = read(EXAMPLES / "parity.json")
    reported = [
        (r["id"], "0" * 64 if r["id"] == "table/thresholds@1" else r["sha256"])
        for r in doc["claims"]
    ]
    result = audit(doc, reported=reported)
    assert not result["complete"]
    assert result["index"]["changed"] == ["table/thresholds@1"]
    assert result["index"]["impact"]["grid/paired@1"]["review"]
    assert not result["index"]["impact"]["parity/ties@1"]["review"]
    assert not result["index"]["impact"]["paper/contrast@1"]["review"]


def test_local_producer_and_record_keep_the_reviewed_digests():
    from aii_evidence.sources import file_digest

    claims = {r["id"]: r for r in read(EXAMPLES / "parity.json")["claims"]}
    for key, name in [
        ("grid/endpoints@1", "replay_parity.py"),
        ("grid/paired@1", "parity-result.json"),
    ]:
        assert file_digest(EXAMPLES / name) == claims[key]["sha256"]
    result = read(EXAMPLES / "parity-result.json")
    assert result["table_sha256"] == claims["table/thresholds@1"]["sha256"]
    assert result["gnn_source_sha256"] == claims["gnn/exact@1"]["sha256"]
    assert (result["comparisons"], result["shared_witnesses"], result["zero_endpoints"]) == (
        772,
        128,
        4,
    )


def test_impossible_bounds_and_unknown_families_rejected():
    fn = runpy.run_path(str(EXAMPLES / "replay_parity.py"))["decision"]
    for flip, limit, mode in [
        (F(-1), F(1), "free"),
        (F(1), F(1, 2), "fixed"),
        (F(1), F(1), "other"),
    ]:
        with pytest.raises(ValueError):
            fn(flip, limit, mode)
