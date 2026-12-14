# Rebuild the Homeward records

The [configuration project](https://github.com/ActiveInferenceInstitute/aii-config/tree/ddd4deff759261422808647a03f7a43c109ec025) owns the profile and numerical checks. Use its indicated revision, Python, uv and Node.js. Place local clones of the four sources beside it with the objects named in its profile. Inspect the [replay driver](https://github.com/ActiveInferenceInstitute/aii-config/blob/ddd4deff759261422808647a03f7a43c109ec025/examples/replay_homeward.py) and the two kernels before running them. The index itself can be built without running them.

From the aii-evidence root with aii-config beside it, use a fresh directory.

```sh
out=$(mktemp -d)
(
  cd ../aii-config
  set -- ../GEO_INFER ../Generalized_Notation_Notation ../fep_formal ../Active_Inference_Ontology
  uv run --frozen aii-config verify examples/homeward.json "$@" > "$out/check.json"
  uv run --frozen python examples/replay_homeward.py "$@" > "$out/replay.json"
)
uv run --frozen python examples/build_homeward.py "$out/check.json" "$out/replay.json" > "$out/claims.json"
cmp examples/homeward.json "$out/claims.json"
uv run --frozen aii-evidence index "$out/claims.json" > "$out/index.json"
```

The generator checks the comparison identity and first-cue values in both producers. The graph stores the digest of the versioned conditioning record as defined in the [profile guide](https://github.com/ActiveInferenceInstitute/aii-config/blob/ddd4deff759261422808647a03f7a43c109ec025/docs/conditioning.md). A mismatch stops regeneration. Keep the original reports and their file digests when recording a new run.

A first-cue comparison alone cannot establish agreement at later times. The two calculations share an exported model. Treat them as complementary implementations with common inputs. A mathematical claim requires separate verification under explicit assumptions.

## Compare the producer observation

Use the fresh `check.json` from the preceding run. The comparison digest covers the versioned conditioning data and revision map. The SHA-256 of the entire profile file is a different quantity.

```sh
observed=$(uv run --frozen python -c 'import json,sys; print(json.load(open(sys.argv[1]))["conditioning"]["record_sha256"])' "$out/check.json")
uv run --frozen aii-evidence audit "$out/claims.json" --digest weak/evidence@1 "$observed" > "$out/audit.json"
uv run --frozen aii-evidence audit "$out/claims.json" --digest weak/evidence@1 "$observed" \
  --prior-history examples/confirm.json --history examples/restore.json > "$out/restored-audit.json"
```

Both commands should return zero. Retain the producer report with the audit. With the confirm history alone the audit exits 1 and three claims carry a suspension. Supplying that same history as the required prefix of the earlier one-event report exits 2. The examples simulate a challenge for training.

Compare the regenerated claims to the retained edition with the same observation.

```sh
uv run --frozen aii-evidence audit "$out/claims.json" --baseline examples/homeward.json \
  --digest weak/evidence@1 "$observed" > "$out/edition.json"
```

An exact replay yields empty `edited`, `before` and `after` lists. In a disposable copy, change only the weak sensor statement from 19/128 to 57/128. The source still matches. The edition check exits 1 and lists three affected claims, including the surprisal comparison and its figure. The location comparison is independent of this edit.
