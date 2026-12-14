"""Inspect offline documents. Inputs never specify an executable."""

import argparse
import json
import sys
from pathlib import Path

from .graph import build, diff, read


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(required=True, dest="command")
    idx = subs.add_parser("index", help="rebuild a versioned dependency index")
    idx.add_argument("input", type=Path)
    idx.add_argument("--history", type=Path)
    idx.add_argument("--changed", action="append", default=[])
    delta = subs.add_parser("diff", help="trace edits through both dependency graphs")
    delta.add_argument("input", type=Path)
    delta.add_argument("candidate", type=Path)
    args = parser.parse_args(argv)
    try:
        doc = read(args.input)
        if args.command == "diff":
            result = diff(doc, read(args.candidate))
        else:
            result = build(doc, read(args.history) if args.history else [], args.changed)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        return 0
    except (ValueError, OSError, TypeError) as exc:
        print(f"aii-evidence: {exc}", file=sys.stderr)
        return 2
