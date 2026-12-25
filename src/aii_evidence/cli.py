"""Inspect offline documents. Inputs never specify an executable."""

import argparse
import json
import sys
from pathlib import Path

from .compose import compose
from .conventions import compare
from .graph import build, diff, read, require
from .overlap import overlap
from .sources import audit


def review_events(path):
    value = read(path)
    require(isinstance(value, list), "expected a review history array")
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(required=True, dest="command")
    join = subs.add_parser("compose", help="combine two or more named claim documents")
    join.add_argument("--part", nargs=2, action="append", required=True, metavar=("NAME", "FILE"))
    join.add_argument(
        "--report", action="store_true", help="include provenance and missing premises"
    )
    assumptions = subs.add_parser("conventions", help="compare two source-bound profiles")
    assumptions.add_argument("input", type=Path)
    assumptions.add_argument("left", type=Path)
    assumptions.add_argument("right", type=Path)
    assumptions.add_argument("--left-source", type=Path, required=True)
    assumptions.add_argument("--right-source", type=Path, required=True)
    assumptions.add_argument("--history", type=Path)
    pair = subs.add_parser("overlap", help="compare required premises and recorded sources")
    pair.add_argument("input", type=Path)
    pair.add_argument("left")
    pair.add_argument("right")
    pair.add_argument("--history", type=Path)
    idx = subs.add_parser("index", help="rebuild a versioned dependency index")
    idx.add_argument("input", type=Path)
    idx.add_argument("--history", type=Path)
    idx.add_argument("--changed", action="append", default=[])
    delta = subs.add_parser("diff", help="trace edits through both dependency graphs")
    delta.add_argument("input", type=Path)
    delta.add_argument("candidate", type=Path)
    check = subs.add_parser("audit", help="compare observed inputs and review affected claims")
    check.add_argument("input", type=Path)
    check.add_argument("--history", type=Path)
    check.add_argument("--baseline", type=Path, help="compare with an earlier claim document")
    check.add_argument("--prior-history", type=Path, help="require this exact event prefix")
    check.add_argument(
        "--file",
        action="append",
        nargs=2,
        metavar=("CLAIM", "PATH"),
        default=[],
        help="compute SHA-256 over the exact bytes of a local file",
    )
    check.add_argument(
        "--digest",
        action="append",
        nargs=2,
        metavar=("CLAIM", "SHA256"),
        default=[],
        help="use an independently supplied producer digest",
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "compose":
            receipt = compose((label, read(Path(path))) for label, path in args.part)
            result = receipt if args.report else receipt["document"]
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
            return int(bool(receipt["missing"]))
        doc = read(args.input)
        if args.command == "diff":
            result = diff(doc, read(args.candidate))
        elif args.command == "conventions":
            result = compare(
                doc,
                read(args.left),
                read(args.right),
                args.left_source.read_bytes(),
                args.right_source.read_bytes(),
                events=review_events(args.history) if args.history else [],
            )
        elif args.command == "overlap":
            result = overlap(
                doc,
                args.left,
                args.right,
                events=review_events(args.history) if args.history else [],
            )
        elif args.command == "audit":
            result = audit(
                doc,
                files=args.file,
                reported=args.digest,
                events=review_events(args.history) if args.history else [],
                prior=review_events(args.prior_history) if args.prior_history else None,
                **({"baseline": read(args.baseline)} if args.baseline else {}),
            )
        else:
            result = build(doc, review_events(args.history) if args.history else [], args.changed)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        if args.command == "conventions":
            return int(result["status"] != "matched")
        if args.command == "overlap":
            return int(result["status"] == "incomplete")
        return 1 if args.command == "audit" and not result["complete"] else 0
    except (ValueError, OSError, TypeError, RecursionError, MemoryError) as exc:
        print(f"aii-evidence: {exc or type(exc).__name__}", file=sys.stderr)
        return 2
