"""Join named observations of claims, preserving producer attribution."""

import re

from .graph import build, digest, require, text


def compose(parts):
    """Return a portable claim document and provenance for its normalized inputs."""
    claims: dict[str, dict] = {}
    providers: dict[str, list[str]] = {}
    inputs: dict[str, str] = {}
    for name, document in parts:
        require(
            text(name) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name),
            "expected a portable part name",
        )
        require(name not in inputs, f"duplicate part {name}")
        part = build(document)
        inputs[name] = part["index_sha256"]
        for key, claim in part["claims"].items():
            if key in claims:
                require(claims[key] == claim, f"conflicting claim {key}")
            else:
                claims[key] = claim
            providers.setdefault(key, []).append(name)
    require(len(inputs) >= 2, "compose requires at least two parts")
    merged = {"schema": "aii-evidence/v1", "claims": [claims[k] for k in sorted(claims)]}
    # A cycle can appear only after the two halves are in the same graph.
    index = build(merged)
    result = {
        "schema": "aii-evidence/composition-v1",
        "document": merged,
        "parts": dict(sorted(inputs.items())),
        "providers": {key: sorted(names) for key, names in sorted(providers.items())},
        "index_sha256": index["index_sha256"],
        "missing": sorted({key for v in index["impact"].values() for key in v["missing"]}),
    }
    return {**result, "composition_sha256": digest(result)}
