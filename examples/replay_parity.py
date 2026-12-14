"""Replay one pinned table. The index never runs this standalone producer."""

import argparse
import csv
import hashlib
import inspect
import json
from fractions import Fraction as F
from itertools import product
from math import prod
from pathlib import Path

GNN_SHA256 = "c86691747fc37c3bd8fc2e248e268a0093b141d66a4c75ea8e8d9b76dcb655cb"
TABLE_SHA256 = "55323d9dac1c55cd29efd3d4e0082a6ecfdd9a07c36d90a9e1c8a85fbb43b05d"


def vertex(u: F, mode: str):
    """Minimize the product, including degenerate faces at u=1."""
    if u < 1:
        raise ValueError("the ratio box must contain one")
    low = 1 / u
    if mode == "fixed":
        # Both row and column sums are 2. Endpoints exchange the diagonal.
        return (low, 2 - low, 2 - low, low)
    if mode != "free":
        raise ValueError("expected free or fixed margins")
    # At most one coordinate can be interior at a vertex. Symmetry
    # permits placing it last, including when all coordinates are bound.
    corners = ((*xyz, 4 - sum(xyz)) for xyz in product((low, u), repeat=3))
    return min((r for r in corners if low <= r[-1] <= u), key=prod)


def decision(e: F, u: F, mode: str, compare=None) -> int:
    """Sign of minimum separate-minus-pair cost under fair single preferences."""
    if not 0 <= e <= 1:
        raise ValueError("flip probability outside the unit interval")
    ratios = vertex(u, mode)
    # Exponentiate four times the denominator times the gap. At e=0
    # or 1, a zero exponent contributes one by continuity.
    a, b = e.numerator, e.denominator
    q = (16 * prod(ratios)) ** b * e ** (4 * a) * (1 - e) ** (4 * (b - a))
    sign = int(q > 1) - int(q < 1)
    if compare is not None:
        terms = [(1, 2), (e, e), (1 - e, 1 - e), *((F(1, 4), r) for r in ratios)]
        if compare(terms) != sign:
            raise ValueError(f"decision procedures disagree for {mode}, e={e}, U={u}")
    return sign


def replay(data: bytes, compare=None) -> dict:
    if hashlib.sha256(data).hexdigest() != TABLE_SHA256:
        raise ValueError("unexpected threshold table digest")
    cases = []
    separators = {}
    keys = set()
    for row in csv.DictReader(data.decode("utf-8").splitlines()):
        e, mode = F(row["flip"]), row["margins"]
        if (e, mode) in keys:
            raise ValueError("duplicate row")
        keys.add((e, mode))
        for case in ("lower", "upper", "reversal_witness"):
            if case == "reversal_witness":
                if e == F(1, 2):
                    continue
                expected = -1 if mode == "free" else 1
                if separators.setdefault(e, row[case]) != row[case]:
                    raise ValueError("different witness ratios")
            else:
                expected = int(row[case + "_sign"])
            sign = decision(e, F(row[case]), mode, compare)
            if sign != expected or (sign == 0) != (e == F(1, 2)):
                raise ValueError(f"wrong sign at {e}, {mode}, {case}")
            cases.append([str(e), mode, case, row[case], sign])
    grid = {(F(n, 128), m) for n in range(129) for m in ("free", "fixed")}
    if keys != grid or len(cases) != 772 or len(separators) != 128:
        raise ValueError("incomplete grid")
    return {
        "table_sha256": TABLE_SHA256,
        "trace_sha256": hashlib.sha256(
            json.dumps(cases, separators=(",", ":")).encode()
        ).hexdigest(),
        "rows": len(keys),
        "comparisons": len(cases),
        "zero_endpoints": sum(r[-1] == 0 for r in cases),
        "shared_witnesses": len(separators),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument(
        "--gnn", action="store_true", help="also compare an installed GNN sign operator"
    )
    args = parser.parse_args()
    comparator = None
    if args.gnn:
        from gnn.analysis import exact_log_sign

        comparator = exact_log_sign
        source = inspect.getsourcefile(comparator)
        if source is None or hashlib.sha256(Path(source).read_bytes()).hexdigest() != GNN_SHA256:
            raise ValueError("unexpected sign operator source digest")
    result = replay(args.table.read_bytes(), comparator)
    result["gnn_source_sha256"] = GNN_SHA256 if args.gnn else None
    print(json.dumps(result, indent=2))
