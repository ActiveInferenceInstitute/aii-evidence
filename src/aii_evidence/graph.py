"""Build a deterministic offline index with scoped, version-specific review history."""

import hashlib
import json
import re
from graphlib import TopologicalSorter
from pathlib import Path

MAX_INPUT_BYTES = 16 * 1024 * 1024


def distinct(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate key {k}")
        out[k] = v
    return out


def read(path: Path):
    def invalid(x):
        raise ValueError(f"invalid number {x}")

    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        return json.loads(raw, object_pairs_hook=distinct, parse_constant=invalid)
    except RecursionError as error:
        raise ValueError("input nesting is too deep") from error


def digest(data) -> str:
    raw = json.dumps(
        data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":")
    )
    return hashlib.sha256(raw.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def names(ids):
    require(isinstance(ids, list) and all(text(item) for item in ids), "expected named records")
    require(len(set(ids)) == len(ids), "repeated dependency")
    return sorted(ids)


def history(events, claims):
    """Apply the recorded decisions. Actor strings alone cannot prove independence."""
    require(isinstance(events, list), "expected event list")
    cases: dict[str, dict] = {}
    prior: dict[str, list[dict]] = {}
    for e in events:
        require(
            isinstance(e, dict)
            and set(e) == {"case", "claim", "event", "actor", "reason", "evidence", "claim_sha256"}
            and all(text(x) for x in e.values()),
            "invalid review event",
        )
        key, target, action = e["case"], e["claim"], e["event"]
        require(target in claims, "unknown challenge target")
        require(e["claim_sha256"] == digest(claims[target]), "event bound to different claim")
        if action == "report":
            require(key not in cases, "reused challenge id")
        else:
            require(key in cases, "missing report")
            prev = cases[key]
            require(target == prev["claim"], "changed target")
            allowed = {"report": {"dismiss", "confirm"}, "confirm": {"restore"}}
            require(action in allowed.get(prev["event"], set()), "invalid transition")
            require(prev["actor"] != e["actor"], "another reviewer required")
            require(
                all(x["evidence"] != e["evidence"] for x in prior[key]), "new evidence required"
            )
        prior.setdefault(key, []).append(e)
        cases[key] = e
    return cases


def build(doc, events=None, changed=()):
    """Resolve hard dependencies, retain citations and flag missing premises."""
    require(
        isinstance(doc, dict)
        and set(doc) == {"schema", "claims"}
        and doc["schema"] == "aii-evidence/v1"
        and isinstance(doc["claims"], list)
        and doc["claims"],
        "invalid document",
    )
    records = {}
    for item in doc["claims"]:
        require(
            isinstance(item, dict)
            and set(item) == {"id", "statement", "source", "sha256", "requires", "cites"},
            "invalid claim fields",
        )
        key = item["id"]
        require(
            text(key) and re.fullmatch(r"[A-Za-z0-9_.:/-]+@[A-Za-z0-9_.-]+", key),
            "expected versioned claim id",
        )
        require(key not in records, "duplicate claim")
        require(text(item["statement"]) and text(item["source"]), "missing statement or source")
        require(
            text(item["sha256"]) and re.fullmatch("[a-f0-9]{64}", item["sha256"]), "invalid digest"
        )
        deps, cites = names(item["requires"]), names(item["cites"])
        require(not set(deps).intersection(cites), "ambiguous relation")
        records[key] = {**item, "requires": deps, "cites": cites}
    records = dict(sorted(records.items()))
    events = [] if events is None else events
    cases = history(events, records)
    changes = set(changed)
    impacts = _impact(records, cases, changes)
    output = {
        "schema": "aii-evidence/index-v1",
        "claims": records,
        "history": events,
        "changed": sorted(changes),
        "impact": impacts,
    }
    return {**output, "index_sha256": digest(output)}


def _impact(records, cases, changes):
    """Propagate causes only along required premises in one normalized graph."""
    order = TopologicalSorter({k: v["requires"] for k, v in records.items()}).static_order()
    require(changes <= records.keys(), "unknown changed claim")
    impacts: dict[str, dict] = {}
    for key in order:
        if key not in records:
            continue
        reasons: dict[str, set[str]] = {"missing": set(), "suspended": set(), "review": set()}
        if key in changes:
            reasons["review"].add(key)
        for case, entry in cases.items():
            if entry["claim"] == key and entry["event"] in ("report", "confirm"):
                reasons["suspended" if entry["event"] == "confirm" else "review"].add(case)
        for dep in records[key]["requires"]:
            if dep not in records:
                reasons["missing"].add(dep)
            else:
                for kind, found in reasons.items():
                    found.update(impacts[dep][kind])
        status = next(
            (name for name in ("suspended", "missing", "review") if reasons[name]), "unflagged"
        )
        impacts[key] = {"status": status, **{a: sorted(b) for a, b in reasons.items()}}
    return impacts


def diff(previous, current):
    """Identify downstream effects in both graphs, including lost dependencies."""
    return compare_claims(build(previous)["claims"], build(current)["claims"])


def compare_claims(old, new):
    """Compare normalized claim maps without mixing in active review cases."""
    changed = {key for key in old.keys() | new.keys() if old.get(key) != new.get(key)}
    results = {}
    for name, rows in [("before", old), ("after", new)]:
        impacts = _impact(rows, {}, changed & rows.keys())
        results[name] = sorted(k for k, v in impacts.items() if v["review"])
    return {"edited": sorted(changed), **results}
