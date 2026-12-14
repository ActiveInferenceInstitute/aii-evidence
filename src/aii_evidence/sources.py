"""Bind operator-supplied observations to the exact sources of versioned claims."""

import hashlib
import re
from pathlib import Path

from .graph import build, digest, require


def file_digest(path: Path) -> str:
    """Hash a regular file selected by the caller. Never interpret a record's source."""
    require(path.is_file(), "expected an existing regular file")
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def audit(doc, *, files=(), reported=(), events=None, prior=None):
    """Review every shared source when one of its observations differs or is absent."""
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
    index = build(doc, events, pending)
    result = {
        "schema": "aii-evidence/source-audit-v1",
        "sources": checks,
        "prior_history_sha256": None if prior is None else digest(prior),
        "index": index,
        "complete": all(row["status"] == "unflagged" for row in index["impact"].values()),
    }
    return {**result, "audit_sha256": digest(result)}
