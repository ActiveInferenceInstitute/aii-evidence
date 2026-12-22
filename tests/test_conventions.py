import hashlib
import json
from copy import deepcopy

import pytest

from aii_evidence.cli import main
from aii_evidence.conventions import EFE, GFE, VFE, compare
from aii_evidence.graph import digest

RAW = b"observations"
SHA = hashlib.sha256(RAW).hexdigest()
RECORD = {
    "id": "model/result@1",
    "statement": "Coarse minus fine.",
    "source": "run.json",
    "sha256": SHA,
    "requires": [],
    "cites": [],
}
DOC = {"schema": "aii-evidence/v1", "claims": [RECORD]}


def profile(term=GFE):
    fields = {
        "term_id": term,
        "optimization": "minimize",
        "gap_order": ["coarse", "fine"],
        "measure": "counting",
        "units": "nats",
        "conditioning": "condition",
        "support": "finite",
        "horizon": 0 if term == VFE else 1,
        "selection": "fixed",
        "branch_visibility": "hidden",
    }
    names = []
    if term != EFE:
        names.extend(["joint", "recognition"])
    if term != VFE:
        names.extend(["prediction", "preference", "channel"])
    if term == GFE:
        names.extend(["candidate", "policy_prior", "policy_weights"])
        fields["divergence"] = "candidate_to_prediction"
    for k in names:
        fields[k] = [digest([k, x]) for x in fields["gap_order"]]
    return {
        "schema": "aii-evidence/conventions-v1",
        "claim": RECORD["id"],
        "claim_sha256": digest(RECORD),
        "producer_sha256": SHA,
        "parser_label": None,
        "fields": fields,
    }


@pytest.mark.parametrize("term", [VFE, EFE, GFE])
def test_match_is_only_a_profile_comparison(term):
    a = profile(term)
    b = deepcopy(a)
    b["fields"] = dict(reversed(b["fields"].items()))
    answer = compare(DOC, a, b, RAW, RAW)
    assert answer["status"] == "matched"
    assert answer["left"]["parser_label"] is None
    assert answer["matched"] == sorted(a["fields"])
    assert answer == compare(DOC, b, a, RAW, RAW)
    assert "certified" not in answer
    if term in (VFE, GFE):
        b["fields"]["recognition"].reverse()
        assert compare(DOC, a, b, RAW, RAW)["conflicts"] == ["recognition"]


@pytest.mark.parametrize(
    ("key", "v"),
    [
        ("gap_order", ["fine", "coarse"]),
        ("optimization", "maximize"),
        ("units", "bits"),
        ("measure", "density"),
        ("conditioning", "intervention"),
        ("branch_visibility", "revealed"),
        ("divergence", "prediction_to_candidate"),
        ("horizon", 2),
        ("policy_prior", [digest(1), digest(1)]),
        ("candidate", [digest(1), digest(1)]),
    ],
)
def test_conflicts_need_review(key, v):
    a = profile()
    a["fields"][key] = v
    result = compare(DOC, a, profile(), RAW, RAW)
    assert result["conflicts"] == [key]
    assert result["status"] == "review"
    assert result["unit_witness_required"] == (key == "units")


def test_unavailable_assumptions():
    a = profile()
    del a["fields"]["candidate"]
    a["fields"]["policy_weights"] = None
    r = compare(DOC, a, a, RAW, RAW)
    assert r["status"] == "incomplete"
    assert r["missing"] == ["candidate", "policy_weights"]


@pytest.mark.parametrize(
    ("k", "v"),
    [
        ("horizon", True),
        ("horizon", 0),
        ("units", "unknown"),
        ("recognition", ["invalid"]),
        ("term_id", 3),
        ("gap_order", ["same", "same"]),
        ("forged", True),
    ],
)
def test_invalid(k, v):
    a = profile()
    a["fields"][k] = v
    with pytest.raises(ValueError):
        compare(DOC, a, profile(), RAW, RAW)


def test_no_role_leak_or_stale_digest():
    a = profile(EFE)
    a["fields"]["candidate"] = [SHA, SHA]
    with pytest.raises(ValueError, match="role"):
        compare(DOC, a, a, RAW, RAW)
    with pytest.raises(ValueError, match="producer"):
        compare(DOC, profile(), profile(), RAW, b"new")
    edited = deepcopy(DOC)
    edited["claims"][0]["statement"] = "Reversed."
    with pytest.raises(ValueError, match="claim"):
        compare(edited, profile(), profile(), RAW, RAW)


def test_command(tmp_path, capsys):
    for k, x in (("doc", DOC), ("a", profile()), ("b", profile())):
        (tmp_path / k).write_text(json.dumps(x))
    (tmp_path / "producer").write_bytes(RAW)
    args = [
        "conventions",
        str(tmp_path / "doc"),
        str(tmp_path / "a"),
        str(tmp_path / "b"),
        "--left-source",
        str(tmp_path / "producer"),
        "--right-source",
        str(tmp_path / "producer"),
    ]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "matched"
    mismatch = profile()
    mismatch["fields"]["units"] = "bits"
    (tmp_path / "b").write_text(json.dumps(mismatch))
    assert main(args) == 1
    (tmp_path / "producer").write_bytes(b"new")
    assert main(args) == 2


def test_ordered_pairs_and_challenged_claims():
    a = profile()
    a["fields"]["candidate"] = [SHA]
    with pytest.raises(ValueError, match="law"):
        compare(DOC, a, a, RAW, RAW)
    event = {
        "claim": RECORD["id"],
        "claim_sha256": digest(RECORD),
        "case": "comparison",
        "event": "report",
        "actor": "example",
        "reason": "hypothesis disputed",
        "evidence": "example",
    }
    result = compare(DOC, profile(), profile(), RAW, RAW, events=[event])
    assert result["status"] == "review"
    assert result["left"]["impact"]["review"] == ["comparison"]


def test_compare_refuses_profiles_for_different_claims():
    other = {**RECORD, "id": "model/other@1"}
    doc = {"schema": "aii-evidence/v1", "claims": [RECORD, other]}
    left = profile()
    right = {**profile(), "claim": other["id"], "claim_sha256": digest(other)}
    with pytest.raises(ValueError, match="same claim"):
        compare(doc, left, right, RAW, RAW)
