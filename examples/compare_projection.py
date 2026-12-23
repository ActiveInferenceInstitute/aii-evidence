"""Build six bound profiles for the pinned ontology projection, entirely offline."""

import hashlib
import json
import sys
from pathlib import Path

from aii_evidence.conventions import EFE, GFE, VFE, compare
from aii_evidence.graph import digest, read, require

SOURCE = "0d08e2d7745e348551c0cb3e4d349c2b6472aeb126addabf2f8941fcb0913901"


def profile(term, producer, variant, record):
    trial = producer[variant]
    obj = producer["objectives"][term]
    fields = {
        "term_id": obj["term_id"],
        "optimization": "minimize",
        "gap_order": ["coarse", "fine"],
        "measure": "counting",
        "units": "nats",
        "support": "positive on each finite alphabet",
        "conditioning": "observed success",
        "selection": "fixed hold",
        "branch_visibility": "single branch",
        "horizon": 0 if term == "VFE" else 1,
    }
    names = []
    if term != "EFE":
        names.extend(["recognition", "joint"])
    if term != "VFE":
        names.extend(["prediction", "channel"])
        fields["preference"] = [digest(trial["preference"])] * 2
    if term == "GFE":
        names.extend(["candidate", "policy_weights", "policy_prior"])
        fields["divergence"] = "candidate_to_prediction"
    for name in names:
        fields[name] = [digest(trial[side][name]) for side in fields["gap_order"]]
    return {
        "schema": "aii-evidence/conventions-v1",
        "claim": record["id"],
        "claim_sha256": digest(record),
        "producer_sha256": SOURCE,
        "parser_label": obj["pinned_label"],
        "fields": fields,
    }


def write(directory, name, data):
    (directory / f"{name}.json").write_text(
        json.dumps(data, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )


def main(path, directory):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == SOURCE, "unexpected projection bytes")
    producer = read(path)
    directory.mkdir(parents=True, exist_ok=True)
    for term, identifier in (("VFE", VFE), ("EFE", EFE), ("GFE", GFE)):
        require(producer["objectives"][term]["term_id"] == identifier, "unexpected term")
        record = {
            "id": f"projection/{term}@1",
            "statement": f"Compare coarse minus fine {term} in nats for the two recognition laws.",
            "source": "functional_projection.json",
            "sha256": SOURCE,
            "requires": [],
            "cites": [],
        }
        doc = {"schema": "aii-evidence/v1", "claims": [record]}
        write(directory, term, doc)
        left, right = (
            profile(term, producer, variant, record) for variant in ("posterior", "uniform")
        )
        write(directory, f"{term}-posterior", left)
        write(directory, f"{term}-uniform", right)
        result = compare(doc, left, right, raw, raw)
        expected = [] if term == "EFE" else ["recognition"]
        require(result["conflicts"] == expected and not result["missing"], "unexpected conventions")
        write(directory, f"{term}-comparison", result)
        print(
            term,
            result["status"],
            *[producer[k]["coarse_minus_fine"][term] for k in ("posterior", "uniform")],
        )


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: compare_projection.py PROJECTION_JSON OUTPUT_DIR")
    main(Path(sys.argv[1]), Path(sys.argv[2]))
