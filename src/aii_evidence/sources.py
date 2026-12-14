"""Bind operator-supplied observations to the exact sources of versioned claims."""

import hashlib
import re
from pathlib import Path

from .graph import build, compare_claims, digest, require

_NO_BASELINE = object()


def file_digest(path: Path) -> str:
    """Hash a regular file selected by the caller. Never interpret a record's source."""
    require(path.is_file(), "expected an existing regular file")
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def audit(doc, *, files=(), reported=(), events=None, prior=None, baseline=_NO_BASELINE):
    """Review source observations and optional edits from a trusted earlier claim set."""
    events = [] if events is None else events
    if prior is not None:
        require(
            isinstance(prior, list) and isinstance(events, list) and events[: len(prior)] == prior,
            "review history omits or changes prior events",
        )
    claims = build(doc, events)["claims"]
    groups = {k: (row["source"], row["sha256"]) for k, row in claims.items()}
    bindings: dict[tuple[str, str], tuple[str, str]] = {}
    for kind, pairs in (("file", files), ("reported", reported)):
        for key, value in pairs:
            require(key in groups, "unknown binding target")
            group = groups[key]
            require(group not in bindings, "multiple bindings for the same source and digest")
            observed = file_digest(Path(value)) if kind == "file" else value
            require(
                isinstance(observed, str) and re.fullmatch("[a-f0-9]{64}", observed),
                "expected a lowercase SHA-256 observation",
            )
            bindings[group] = (kind, observed)

    checks = {}
    pending = []
    for key, group in groups.items():
        method, actual = bindings.get(group, (None, None))
        status = "unchecked" if actual is None else "matched" if actual == group[1] else "mismatch"
        checks[key] = {"kind": method, "observed_sha256": actual, "status": status}
        if status != "matched":
            pending.append(key)
    comparison = None
    if baseline is not _NO_BASELINE:
        previous = build(baseline)
        comparison = {
            "baseline_index_sha256": previous["index_sha256"],
            **compare_claims(previous["claims"], claims),
        }
        pending.extend(key for key in comparison["edited"] if key in claims)
    index = build(doc, events, pending)
    result = {
        "schema": "aii-evidence/source-audit-v1",
        "sources": checks,
        "prior_history_sha256": None if prior is None else digest(prior),
        "index": index,
        "complete": all(row["status"] == "unflagged" for row in index["impact"].values()),
    }
    if comparison is not None:
        result["schema"] = "aii-evidence/edition-audit-v1"
        result["comparison"] = comparison
        # Removed claims have no candidate node on which to record a review.
        result["complete"] = result["complete"] and not comparison["edited"]
    return {**result, "audit_sha256": digest(result)}
