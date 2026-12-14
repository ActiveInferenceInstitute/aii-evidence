"""Separate a scientific challenge from a file replacement and a citation."""

import math
from pathlib import Path

from aii_evidence.graph import build, read
from aii_evidence.sources import audit

DATA = Path(__file__).resolve().parents[1] / "examples/energy.json"


def test_grid_revision_does_not_invalidate_independent_meter():
    index = build(read(DATA), changed=["grid/efe@1"])
    assert {key for key, entry in index["impact"].items() if entry["review"]} == {
        "grid/efe@1",
        "grid/flat@1",
        "comparison/identity@1",
    }


def test_a_citation_alone_is_not_a_required_scientific_premise():
    index = build(read(DATA), changed=["policy/cost@1"])
    assert {key for key, entry in index["impact"].items() if entry["review"]} == {
        "policy/cost@1",
        "comparison/identity@1",
    }


def test_replacing_one_gnn_file_flags_all_its_functions():
    data = read(DATA)
    # Synthetic observations exercise dependency propagation only.
    sources = {}
    for row in data["claims"]:
        sources.setdefault(row["source"], (row["id"], row["sha256"]))
    assert len(sources) == 8
    key = next(url for url in sources if url.endswith("/finite_energy.py"))
    sources[key] = (sources[key][0], "0" * 64)
    result = audit(data, reported=sources.values())
    assert not result["complete"]
    assert result["index"]["changed"] == ["gnn/efe@1", "gnn/gfe@1", "gnn/vfe@1"]
    impact = result["index"]["impact"]
    assert {k for k, v in impact.items() if v["review"]} == {
        "gnn/efe@1",
        "gnn/gfe@1",
        "gnn/vfe@1",
        "meter/action@1",
        "meter/generalized@1",
        "comparison/identity@1",
    }


def test_perfect_observation_is_a_necessary_restriction():
    # Fair binary state, fair preference. Observation copies the state with
    # probability r. The observation is fair for every r, so risk is zero.
    for r in (1.0, 0.875, 0.5):
        joint = (r / 2, (1 - r) / 2, (1 - r) / 2, r / 2)
        information = sum(m * math.log(4 * m) for m in joint if m)
        cost = math.log(2)
        ambiguity = -sum(p * math.log2(p) for p in (r, 1 - r) if p)
        assert abs(cost - information - math.log(2) * ambiguity) < 1e-14
        assert (cost - information > 0) == (r < 1)
