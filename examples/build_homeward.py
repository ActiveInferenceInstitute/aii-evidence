"""Bind an arithmetic report to the two retained native calculations."""

import json
import math
import sys
from fractions import Fraction
from pathlib import Path

from aii_evidence.graph import digest, read, require

PIN = "ddd4deff759261422808647a03f7a43c109ec025"
PROFILE = "a962d6a8440ab3dfcf252063898d3d4e2e08a59833d4f41750adb11209258b0f"
URL = (
    "https://github.com/ActiveInferenceInstitute/aii-config/blob/" + PIN + "/examples/homeward.json"
)


def fraction(x):
    return Fraction(x["numerator"], x["denominator"])


def materialize(report, replay):
    view = report["conditioning"]
    require(
        report["verified_blobs"] == replay["verified_blobs"] == 5, "expected five checked sources"
    )
    require(view["record_sha256"] == replay["record_sha256"] == PROFILE, "stale replay")
    require(report["revisions"] == replay["revisions"], "mixed revisions")
    require(
        set(view["cases"]) == set(replay["checks"]) == {"reference", "weak"}, "unexpected cases"
    )
    claims = []

    def claim(name, statement, requires=(), cites=()):
        claims.append(
            {
                "id": name + "@1",
                "statement": statement,
                "requires": [s + "@1" for s in requires],
                "cites": [s + "@1" for s in cites],
                "source": URL,
                "sha256": PROFILE,
            }
        )

    claim("gnn/observation", "Fix the first marine faint cue and the prior on sea and outlet.")
    for name, case in view["cases"].items():
        fep = replay["checks"][name]["worksheet"]
        geo = replay["checks"][name]["dashboard"]
        z = fraction(fep["agent_evidence"])
        posterior = [fraction(fep["agent_by_h3"][k]["posterior"]) for k in view["states"]]
        require(
            fep["cue"] == geo["cue"] == 1
            and fraction(fep["process_cue_given_start"]) == Fraction(9, 16),
            "cue or reference process changed",
        )
        require(
            list(map(str, posterior)) == case["posterior"] == ["18/19", "1/19"], "wrong posterior"
        )
        require(
            str(z) == case["evidence"] == {"reference": "57/128", "weak": "19/128"}[name],
            "wrong evidence",
        )
        require(
            len(geo["posterior"]) == 26
            and not any(geo["posterior"][2:])
            and all(
                abs(a - float(b)) <= 1e-12
                for a, b in zip(geo["posterior"][:2], posterior, strict=True)
            )
            and abs(geo["evidence"] - float(z)) <= 1e-12
            and abs(geo["freeEnergy"] + math.log(z)) <= 1e-12,
            "dashboard disagreement",
        )
        claim(
            name + "/evidence",
            f"The {name} sensor gives predictive probability {z}.",
            ["gnn/observation"],
        )
        claim(name + "/posterior", f"The {name} posterior is (18/19, 1/19).", ["gnn/observation"])
    claim(
        "comparison/surprisal",
        "The weak sensor adds ln 3 nats of surprisal.",
        ["reference/evidence", "weak/evidence"],
    )
    claim(
        "comparison/location",
        "The posterior agrees under both laws.",
        ["reference/posterior", "weak/posterior"],
    )
    claim(
        "edition/figure",
        "Show unchanged posterior alongside the changed cue probability.",
        ["comparison/location", "comparison/surprisal"],
    )
    claim(
        "guide/definition",
        "A conditional probability is defined for events of positive probability.",
        cites=["comparison/surprisal"],
    )
    return {"schema": "aii-evidence/v1", "claims": claims}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: build_homeward.py SOURCE_A_JSON SOURCE_B_JSON")
    a, b = map(Path, sys.argv[1:])
    doc = materialize(read(a), read(b))
    print(json.dumps(doc, indent=2, sort_keys=True))
    print("Graph content SHA-256", digest(doc), file=sys.stderr)
