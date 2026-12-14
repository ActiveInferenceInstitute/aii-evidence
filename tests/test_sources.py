"""Check input identity separately from the conclusions drawn from it."""

import hashlib
import json
from pathlib import Path

import pytest

from aii_evidence.cli import main
from aii_evidence.graph import digest, read

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
DOC = EXAMPLES / "homeward.json"
TARGET = "weak/evidence@1"
CLAIMS = read(DOC)["claims"]
SHA = CLAIMS[0]["sha256"]


def run(capsys, *args, code=0, doc=DOC):
    assert main(["audit", str(doc), *map(str, args)]) == code
    out = capsys.readouterr()
    if code == 2:
        assert not out.out
        return out.err
    assert not out.err
    report = json.loads(out.out)
    checksum = report.pop("audit_sha256")
    assert digest(report) == checksum
    return report


def test_one_producer_record_covers_all_nine(capsys):
    result = run(capsys, "--digest", TARGET, SHA)
    assert result["complete"] and len(result["sources"]) == 9
    assert all(
        r == {"kind": "reported", "observed_sha256": SHA, "status": "matched"}
        for r in result["sources"].values()
    )
    assert not result["index"]["changed"]


def test_shared_input_is_broader_than_single_claim(capsys):
    result = run(capsys, "--digest", TARGET, "0" * 64, code=1)
    assert not result["complete"]
    assert len(result["index"]["changed"]) == 9
    assert {v["status"] for v in result["sources"].values()} == {"mismatch"}
    assert len(result["index"]["impact"]["guide/definition@1"]["review"]) == 1


def test_empty_audit_does_not_verify_anything(capsys):
    result = run(capsys, code=1)
    assert not result["complete"]
    assert all(s["status"] == "unchecked" for s in result["sources"].values())


def test_equal_digest_does_not_bind_another_source_and_vice_versa(tmp_path, capsys):
    x = read(DOC)
    x["claims"][0]["source"] = "other-source"
    x["claims"][1]["sha256"] = "f" * 64
    candidate = tmp_path / "records.json"
    candidate.write_text(json.dumps(x))
    result = run(capsys, "--digest", TARGET, SHA, doc=candidate, code=1)
    unbound = {row["id"] for row in x["claims"][:2]}
    assert set(result["index"]["changed"]) == unbound
    assert all(result["sources"][k]["status"] == "unchecked" for k in unbound)


def test_binary_inputs_are_hashed_only_from_operator_paths(tmp_path, capsys):
    path = tmp_path / "actual.bin"
    path.write_bytes(b"one\x00\r\n")
    observed = hashlib.sha256(path.read_bytes()).hexdigest()
    claims = tmp_path / "manifest.json"
    claims.write_text(
        json.dumps(
            {
                "schema": "aii-evidence/v1",
                "claims": [
                    dict(
                        CLAIMS[0],
                        id="test@1",
                        source="not-a-path",
                        sha256=observed,
                        requires=[],
                        cites=[],
                    )
                ],
            }
        )
    )
    result = run(capsys, "--file", "test@1", path, doc=claims)
    assert result["sources"]["test@1"] == {
        "status": "matched",
        "kind": "file",
        "observed_sha256": observed,
    }
    assert str(path) not in json.dumps(result)
    path.write_bytes(b"one\x00\n")
    assert (
        run(capsys, "--file", "test@1", path, doc=claims, code=1)["sources"]["test@1"]["status"]
        == "mismatch"
    )


@pytest.mark.parametrize(
    "flags",
    [
        ["--digest", TARGET, "F" * 64],
        ["--digest", TARGET, "g" * 64],
        ["--digest", "missing@1", SHA],
        ["--digest", TARGET, SHA, "--digest", "comparison/location@1", SHA],
        ["--digest", TARGET, SHA, "--digest", TARGET, "0" * 64],
    ],
)
def test_invalid_or_ambiguous_bindings(capsys, flags):
    assert "aii-evidence" in run(capsys, *flags, code=2)


def test_reject_missing_file(capsys, tmp_path):
    assert "aii-evidence" in run(capsys, "--file", TARGET, tmp_path / "absent", code=2)


def test_matching_input_cannot_clear_a_review(capsys):
    result = run(capsys, "--digest", TARGET, SHA, "--history", EXAMPLES / "confirm.json", code=1)
    assert not result["complete"]
    assert result["sources"][TARGET]["status"] == "matched"
    assert result["index"]["impact"][TARGET]["status"] == "suspended"
    assert result["index"]["impact"]["guide/definition@1"]["status"] == "unflagged"


def test_missing_premise_is_still_a_blocker(capsys, tmp_path):
    x = read(DOC)
    x["claims"][0]["requires"].append("absent@1")
    path = tmp_path / "missing.json"
    path.write_text(json.dumps(x))
    result = run(capsys, "--digest", TARGET, SHA, doc=path, code=1)
    assert not result["complete"]
    assert "absent@1" in result["index"]["impact"][x["claims"][0]["id"]]["missing"]


def test_audit_requires_supplied_prior_decisions_to_survive(capsys, tmp_path):
    earlier = EXAMPLES / "confirm.json"
    flags = ["--digest", TARGET, SHA, "--prior-history", earlier]
    result = run(capsys, *flags, "--history", EXAMPLES / "restore.json")
    assert result["complete"] and result["prior_history_sha256"] == digest(read(earlier))
    assert "history" in run(capsys, *flags, code=2)
    assert "history" in run(capsys, *flags, "--history", EXAMPLES / "report.json", code=2)
    rewritten = read(earlier)
    rewritten[0]["reason"] = "substituted rationale"
    p = tmp_path / "overwritten.json"
    p.write_text(json.dumps(rewritten))
    assert "history" in run(capsys, *flags, "--history", p, code=2)


@pytest.mark.parametrize("option", ["--history", "--prior-history"])
def test_json_null_is_not_review_history(capsys, tmp_path, option):
    path = tmp_path / "null.json"
    path.write_text("null")
    assert "history" in run(capsys, "--digest", TARGET, SHA, option, path, code=2)


def test_output_is_invariant_to_binding_order_and_local_names(capsys, tmp_path):
    path = tmp_path / "binary"
    path.write_bytes(b"other")
    doc = read(DOC)
    first = doc["claims"][0]
    first["source"] = "different file"
    first["sha256"] = hashlib.sha256(b"other").hexdigest()
    manifest = tmp_path / "claims.json"
    manifest.write_text(json.dumps(doc))
    report = run(capsys, "--digest", TARGET, SHA, "--file", first["id"], path, doc=manifest)
    second = path.rename(tmp_path / "renamed")
    assert report == run(
        capsys, "--file", first["id"], second, "--digest", TARGET, SHA, doc=manifest
    )
    second.write_bytes(b"different")
    revised = run(
        capsys, "--file", first["id"], second, "--digest", TARGET, SHA, doc=manifest, code=1
    )
    assert revised["sources"][TARGET]["status"] == "matched"
    assert revised["index"]["impact"][TARGET]["review"] == [first["id"]]
