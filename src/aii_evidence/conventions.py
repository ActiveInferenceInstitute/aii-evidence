"""Compare declared assumptions for two exact claims without certifying equivalence."""

import hashlib
import re

from .graph import build, digest, require, text

VFE = "term-variational-free-energy"
EFE = "term-expected-free-energy"
GFE = "term-generalized-free-energy"
OBSERVED = {"recognition", "joint"}
PREDICTIVE = {"prediction", "channel", "preference"}
COMMON = {
    "term_id",
    "optimization",
    "gap_order",
    "units",
    "measure",
    "support",
    "conditioning",
    "horizon",
    "selection",
    "branch_visibility",
}
ROLES = {
    VFE: OBSERVED,
    EFE: PREDICTIVE,
    GFE: OBSERVED | PREDICTIVE | {"candidate", "policy_weights", "policy_prior"},
}
LAWS = ROLES[GFE]
GFE_KL = "candidate_to_prediction"


def _validated(index, profile, source: bytes):
    require(
        isinstance(profile, dict)
        and set(profile)
        == {"schema", "claim", "claim_sha256", "producer_sha256", "parser_label", "fields"}
        and profile["schema"] == "aii-evidence/conventions-v1",
        "invalid convention record",
    )
    key = profile["claim"]
    require(text(key) and key in index["claims"], "unknown profile claim")
    record = index["claims"][key]
    require(profile["claim_sha256"] == digest(record), "stale claim")
    require(
        profile["producer_sha256"] == record["sha256"] == hashlib.sha256(source).hexdigest(),
        "stale producer",
    )
    require(
        profile["parser_label"] is None or text(profile["parser_label"]), "invalid parser label"
    )
    fields = profile["fields"]
    require(isinstance(fields, dict), "expected fields")
    term = fields.get("term_id")
    require(text(term) and term in ROLES, "unknown functional")
    keys = COMMON | ROLES[term]
    if term == GFE:
        keys = keys | {"divergence"}
    require(fields.keys() <= keys, "unexpected role or field")
    for name, value in fields.items():
        if value is None:
            continue
        if name in LAWS:
            require(
                isinstance(value, list)
                and len(value) == 2
                and all(text(x) and re.fullmatch("[a-f0-9]{64}", x) for x in value),
                "expected ordered law digests",
            )
        elif name == "gap_order":
            require(
                isinstance(value, list)
                and len(value) == 2
                and all(map(text, value))
                and value[0] != value[1],
                "expected distinct gap sides",
            )
        elif name == "horizon":
            require(
                type(value) is int and value >= 0 and (value == 0 if term == VFE else value > 0),
                "invalid horizon",
            )
        else:
            require(text(value) and value == value.strip(), "expected nonempty convention")
    for k, options in (
        ("optimization", {"minimize", "maximize"}),
        ("units", {"nats", "bits"}),
        ("divergence", {GFE_KL, "prediction_to_candidate"}),
    ):
        if fields.get(k) is not None:
            require(fields[k] in options, f"invalid {k}")
    return keys, fields


def compare(doc, left, right, left_source: bytes, right_source: bytes, *, events=None):
    """Read two ordered profiles. A match conveys no adoption or conversion authority."""
    index = build(doc, events)
    left_keys, a = _validated(index, left, left_source)
    right_keys, b = _validated(index, right, right_source)
    require(left["claim"] == right["claim"], "expected profiles for the same claim")
    matched, conflicts, missing = [], [], []
    for k in sorted(left_keys | right_keys):
        if a.get(k) is None or b.get(k) is None:
            missing.append(k)
        elif a[k] != b[k]:
            conflicts.append(k)
        else:
            matched.append(k)
    status = "review" if conflicts else "incomplete" if missing else "matched"
    sides = []
    for profile in (left, right):
        key = profile["claim"]
        impact = index["impact"][key]
        if impact["status"] != "unflagged":
            status = "review"
        sides.append(
            {
                "claim": key,
                "profile_sha256": digest(profile),
                "parser_label": profile["parser_label"],
                "impact": impact,
            }
        )
    report = {
        "schema": "aii-evidence/convention-comparison-v1",
        "index_sha256": index["index_sha256"],
        "status": status,
        "left": sides[0],
        "right": sides[1],
        "matched": matched,
        "conflicts": conflicts,
        "missing": missing,
        "unit_witness_required": "units" in conflicts,
    }
    return {**report, "report_sha256": digest(report)}
