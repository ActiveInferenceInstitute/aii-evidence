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
