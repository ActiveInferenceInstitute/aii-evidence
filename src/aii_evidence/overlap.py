"""Compare the hard premises of two claims without assigning scientific authority."""

from collections import deque

from .graph import build, digest, require


def _trace(index, target):
    """Breadth first over sorted premises gives one reproducible shortest path per ID."""
    claims = index["claims"]
    require(isinstance(target, str) and target in claims, "unknown comparison target")
    queue = deque([target])
    seen = {target}
    paths = {target: [target]}
    missing: dict[str, list[str]] = {}
    while queue:
        node = queue.popleft()
        for premise in claims[node]["requires"]:
            if premise in seen:
                continue
            seen.add(premise)
            route = [*paths[node], premise]
            if premise in claims:
                paths[premise] = route
                queue.append(premise)
            else:
                missing[premise] = route
    return {
        "target": target,
        "impact": index["impact"][target],
        "paths": paths,
        "missing_paths": missing,
    }


def _shared(claims, left, right, field):
    def group(side):
        groups: dict[str, list[str]] = {}
        for key in sorted(side["paths"]):
            groups.setdefault(claims[key][field], []).append(key)
        return groups

    a, b = group(left), group(right)
    return [
        {field: value, "left": a[value], "right": b[value]} for value in sorted(a.keys() & b.keys())
    ]


def overlap(doc, left, right, *, events=None):
    """Report recorded dependencies, even for incomplete or suspended derivations."""
    require(left != right, "expected two distinct comparison targets")
    index = build(doc, events)
    a, b = _trace(index, left), _trace(index, right)
    common = sorted(a["paths"].keys() & b["paths"].keys())
    hashes = _shared(index["claims"], a, b, "sha256")
    locations = _shared(index["claims"], a, b, "source")
    status = "overlap" if common or hashes or locations else "no_recorded_overlap"
    if any(side["impact"]["status"] != "unflagged" for side in (a, b)):
        status = "incomplete"
    report = {
        "schema": "aii-evidence/overlap-v1",
        "index_sha256": index["index_sha256"],
        "status": status,
        "left": a,
        "right": b,
        "shared_claims": common,
        "shared_missing": sorted(a["missing_paths"].keys() & b["missing_paths"].keys()),
        "shared_sources": locations,
        "shared_digests": hashes,
    }
    return {**report, "report_sha256": digest(report)}
