# Reading a claim and its dependencies

The [sample records](../examples/homeward.json) show the complete input format. Use a JSON object with `schema` set to `aii-evidence/v1` and a nonempty `claims` array. Each record contains exactly six fields.

| Field | Meaning |
| --- | --- |
| id | A unique, versioned identifier such as project/result@1 |
| statement | The precise statement in its domain |
| source | A public, stable locator for its inputs |
| sha256 | The lowercase SHA-256 digest identifying the source or comparison record, using its producer's documented encoding |
| requires | IDs of necessary premises or results |
| cites | Other references that provide context |

The index reads data without calling a network service or running a supplied command. Each JSON input is capped at 16 MiB (16,777,216 bytes); the reader refuses a larger file before parsing it and exits 2. Validate source digests with the producer. The index checks their shape and builds a new digest of its own contents. It cannot authenticate a writer or a file from its name.

The [energy example](energy.md) shows why the same implementation file
can support several claims. A source mismatch affects every claim sharing
the binding. A scientific challenge can address one named claim instead.

## Compare two editions

Run `aii-evidence diff original.json candidate.json`. The command compares the normalized records and traces the consequences in **both** graphs. Removing a record can matter to readers of the previous edition. Give revised statements new versions, keep prior records and publish any correspondence as a separate reviewed claim.

A missing premise propagates to dependent conclusions. An unknown citation stays visible as a reference. A circular derivation, a duplicate key or an ambiguous relation stops the build. The index sorts records and dependencies. It keeps the order of events. The digest covers the compact UTF-8 JSON output with sorted object keys before the digest field is added.

## Follow a challenge

Bind each event to its exact normalized claim with `aii_evidence.graph.digest`. Use the keys in the [exercise history](../examples/restore.json). Each case begins with a report. A different reviewer can dismiss an out-of-scope example or confirm a reproducible contradiction. Restoration after confirmation needs a separate review and fresh evidence. A new case has a new identifier. Preserve earlier histories with their corresponding claim versions.

Supply the complete ordered event history each time. Store the source records and history in version control. Actor strings and evidence identifiers provide an audit trail. Maintainers must verify the actual identity, independence, conflict disclosures and adequacy of evidence before accepting events. A replacement input could omit a prior event. Compare changes with the earlier stored history.

Suspension takes priority over missing premises and review flags. Every reason remains visible. A separate unresolved case still applies after restoration. The index never approves a release. Incomplete dependencies call for wider checks by the owner.

## Check the inputs behind an index

Use `aii-evidence audit claims.json` when comparing observed inputs with the identities recorded by their producers. The default audit treats every source as unchecked. Supply one observation per distinct pair of source locator and expected digest. A representative claim ID identifies that pair. Two locators with identical expected bytes still need separate observations. Two versions at the same locator with different digests also need separate observations. Providing two bindings for the same pair is an error.

| Input | What the tool verifies |
| --- | --- |
| `--file ID PATH` | Compute SHA-256 over the local file's raw bytes. Use for a record whose producer hashes the whole file. |
| `--digest ID HEX` | Compare a reported SHA-256 obtained from a separate producer check. Keep the report and check its scope. |
| `--history EVENTS` | Replay the complete event array against the exact normalized claims. |
| `--prior-history PRIOR` | Check that the new history preserves the complete ordered prefix supplied from an earlier trusted edition. |

Repeat the first two options as needed. Only explicit command-line paths are opened. A source URL, path or fragment inside a claim is an identifier. It never triggers a download, file read or program execution. The tool never infers that a fragment represents a file digest. Keep file names local and retain their correspondence to the public source.

For example, a direct challenge to one [Homeward result](../examples/homeward.json) affects three records. The nine records share the same conditioning record. A mismatch in that shared record places all nine under review, including the guide that only cites the comparison. Here the guide has a separate problem with its own input. A citation alone still causes no propagation.

### Audit the Homeward exercise decision

The [exercise edition](../examples/homeward-edition.json) requires the figure
claim but records a different decision: include the figure to teach how the
same posterior can accompany different probabilities of observing the first
cue. It binds to the raw bytes of the
[illustrative decision file](../examples/homeward-edition-decision.json), not
to the producer's conditioning digest. The decision is limited to the
first-cue exercise; it does not approve publication.

From the repository root, use `out` and `observed` from the
[pinned producer replay](replay.md#compare-the-producer-observation):

```sh
uv run --frozen aii-evidence compose --part producer examples/homeward.json \
  --part edition examples/homeward-edition.json > "$out/homeward-exercise.json"
uv run --frozen aii-evidence audit "$out/homeward-exercise.json" \
  --prior-history examples/homeward-concurrent-partial.json \
  --history examples/homeward-concurrent-restored.json \
  --digest weak/evidence@1 "$observed"
uv run --frozen aii-evidence audit "$out/homeward-exercise.json" \
  --prior-history examples/homeward-concurrent-partial.json \
  --history examples/homeward-concurrent-restored.json \
  --digest weak/evidence@1 "$observed" \
  --file edition/homeward-exercise@1 examples/homeward-edition-decision.json
```

The first audit exits 1: the producer's nine records match, but
`edition/homeward-exercise@1` is still unchecked, even with both challenges
restored. The second exits 0 because both sources match and the restored
history leaves no open cases. Supplying only the decision file matches the
decision but leaves the required producer inputs unchecked. Even a whitespace
change in the decision file makes that source a mismatch and the audit
incomplete; it does not change the producer observations.

To compare editions, use the producer-only records as the baseline and
supply both observations:

```sh
uv run --frozen aii-evidence audit "$out/homeward-exercise.json" \
  --baseline examples/homeward.json \
  --prior-history examples/homeward-concurrent-partial.json \
  --history examples/homeward-concurrent-restored.json \
  --digest weak/evidence@1 "$observed" \
  --file edition/homeward-exercise@1 examples/homeward-edition-decision.json
```

Every source matches, and the producer records are unchanged. The audit
still exits 1: `edited` and `after` contain only the added
`edition/homeward-exercise@1` decision, and `before` is empty. A new decision
requires review even when its source matches.

## Interpret the audit

The output includes a source observation for each claim and a separate dependency index. A mismatch or an unchecked input flags every member of that source group and their dependents. An input can match and still depend on a suspended or missing premise. The audit digest covers the observations, index and prior history digest using the index encoding. File paths and CLI argument order do not enter the digest.

| Exit | Meaning |
| --- | --- |
| 0 | Every observation matches, every claim is unflagged and any supplied baseline agrees. |
| 1 | The report is valid and incomplete. Inspect source status, the dependency index and any edition comparison. |
| 2 | The document, review history, binding or file is invalid, including malformed, deeply nested or oversized JSON. There is no audit report. |

A reported digest is an assertion by the caller. Copying a digest from the claim provides no independent evidence. A passing audit cannot certify a proof, reviewer identity, source authority or release. Without an earlier trusted history the tool cannot detect removal of earlier decisions. With one, it rejects changes to previously recorded events, including a rewritten explanation. For revised claims preserve the earlier edition and record the relationship separately.

## Compare editions

Choose a retained claim document separately from the candidate. Use `audit candidate.json --baseline previous.json` with the same input observations as a source audit, or pass a decoded document as `baseline=` to `aii_evidence.sources.audit`. See the [pinned replay](replay.md#compare-the-producer-observation). Both documents must satisfy the claim schema. A malformed baseline, including JSON null, exits 2.

Without a baseline, `aii-evidence/source-audit-v1` checks sources and review history. With a baseline, `aii-evidence/edition-audit-v1` also includes a `comparison` covered by the audit digest.

| Field | Interpretation |
| --- | --- |
| `baseline_index_sha256` | Hash returned by indexing the previous document without history or change flags |
| `edited` | Added, removed or altered claim IDs, including changes in statement, source and relations |
| `before`, `after` | Edited IDs still present on each side and their transitive dependents through `requires` |

Record order and relation order have no effect. A citation edit changes the record containing it. Editing the cited claim alone leaves that record unaffected. The comparison isolates edits from source observations and challenges. The candidate index combines all three. A removed leaf still makes the audit incomplete, even when the candidate has no flagged records.

An edit requests review and cannot establish a contradiction. Retain both editions and the comparison. Choose a new baseline only after independent review. Use `--prior-history` separately to require continuity of decisions. A challenge bound to an earlier version cannot be silently applied to a rewritten claim.

## Trace a paired calculation

The [noisy parity example](parity.md) separates two upstream mathematical sources, a numerical table, GNN software, a paper and two replay records. Local source names describe files relative to the example checkout. Supply their paths explicitly when auditing.

## Combine independent inputs

Use [compose](composition.md) with at least two `--part NAME FILE` pairs.
A label starts with an ASCII letter or digit and continues with those
characters, dots, underscores or hyphens. Labels must be distinct. They
identify inputs chosen by the operator and do not authenticate authors.

The ordinary result is a claim document suitable for `index`, `audit` and
`diff`. An identical ID in different inputs must agree on every normalized
field, including its source, digest, statement and both kinds of relation.
The program sorts relation lists and claim IDs. Each input still enforces
its own unique IDs. Neither provider order nor a repeated claim confers
priority. Cycles are checked again after composition.

With `--report`, the result has schema `aii-evidence/composition-v1`.
`document` contains the ordinary result, `parts` maps each label to its
normalized index digest, and `providers` lists every contributing label
for each ID. `index_sha256` describes the merged index with no events or
changes. `missing` lists absent required premises. `composition_sha256`
covers these fields and the schema using the index digest convention.
A renamed part changes attribution while preserving the merged claims.

Exit 0 means the graph has no missing premises. An incomplete graph exits
1 and is still printed. An unresolved citation alone is permitted. Invalid
inputs, conflicts and cycles exit 2 without a result. Supply observations
and review history to the combined audit explicitly. Compare the composed
editions with `diff` and compare attribution separately in their reports.

## Find shared premises across two results

Two successful calculations may share the one assumption under review.
Compare their recorded dependencies before counting them as separate evidence.

```sh
uv run --frozen aii-evidence overlap examples/parity.json grid/paired@1 paper/contrast@1
```

Both paths reach `parity/law@1`. The calculation uses the endpoint grid and
the tie result to get there. The paper uses the law directly. A correction
to the law therefore puts both results in scope. A correction to the sign
operator alone reaches the grid through `gnn/exact@1`.

Each side includes the target itself and one shortest path to each required
ancestor, with ties resolved by sorted claim IDs. A cited paper alone adds no
dependency. The report separates the following observations.

| Report field | What to review |
| --- | --- |
| `shared_claims` | Known claims on both routes, including one target if the other requires it |
| `shared_sources` | Equal literal source identifiers, even if the digests differ |
| `shared_digests` | Equal recorded SHA-256 values, even under distinct names |
| `missing_paths` | Paths on that side ending at absent premises |
| `shared_missing` | Unresolved identifiers required on both routes |

A common file can contain independent arguments. Different files can copy
the same argument. Use the paths to inspect the underlying work. A result of
`no_recorded_overlap` establishes only a property of the supplied graph.
Check actual source bytes with [audit](#check-the-inputs-behind-an-index).
The overlap command reads the claim document and optional history only.

Supply `--history examples/confirm.json` with `examples/homeward.json`
to see how a suspension of `weak/evidence@1` affects `edition/figure@1`
while `weak/posterior@1` remains unflagged. The recorded source digest
still appears on both routes. A suspended, missing or challenged premise
under either target returns `incomplete` and exit 1, retaining all findings.
Unrelated challenges leave the target statuses alone. Exit 0 covers both
`overlap` and `no_recorded_overlap`. Invalid graphs, identical targets
or unknown IDs exit 2. The report digest covers both routes, findings and
the index digest, using the same encoding as the index.

## Compare free energy conventions

Run `aii-evidence conventions claims.json left.json right.json --left-source first.json --right-source second.json`. Pass `--history` to include known review events. The two source paths are explicit local inputs. The reader never executes a producer. For each profile it checks the normalized claim digest and the supplied file's SHA-256 against the v1 claim. A byte match authenticates the input to this comparison only. The asserted conventions still need scientific review.

Each optional `aii-evidence/conventions-v1` profile contains `schema`, `claim`, `claim_sha256`, `producer_sha256`, `parser_label` and `fields`. The label may be null. This version handles two-sided contrasts. Use the following fields.

- Specify `term_id`, `optimization` (minimize or maximize), `gap_order` (minuend then subtrahend), `units` (nats or bits), `measure`, `support`, `conditioning`, `horizon`, `selection` and `branch_visibility`. Use null for an unspecified convention. This profile compares finite observed costs at horizon zero and forecasts at positive horizons.
- The observed term `term-variational-free-energy` requires ordered `recognition` and `joint` law identities. The predictive term `term-expected-free-energy` requires `prediction`, `channel` and `preference`. Each identity is a pair of SHA-256 digests in gap order, including repeats if both sides use the same law.
- The combined term `term-generalized-free-energy` needs both sets of fields and `candidate`, `policy_weights`, `policy_prior` and `divergence` (candidate_to_prediction or prediction_to_candidate). The law digests use the normalized JSON encoding of their producer's ordered arrays. Preserve axes and event meaning. A future candidate equal to prediction removes its state divergence. The observed cost and policy divergence still enter the complete objective.

A matching report exits 0. Conflicts, missing assumptions and reviews exit 1. Invalid records and stale inputs exit 2. Opposite cost signs, hidden versus revealed transitions and conditioning versus intervention require review. This version never converts units. A nats/bits discrepancy produces `unit_witness_required`. Reconciliation requires a separate reviewed conversion witness bound to both inputs. A profile match cannot certify equivalence or authorize adoption.

### Reproduce a change of recognition law

Use a clean checkout of [the ontology projection](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/tree/8e6e29c0d3d3d8edae9d59058535f39492d86d49) as a sibling. The adapter pins the actual producer output bytes, including the null generalized parser label. Run the producer explicitly before invoking the data-only reader.

```sh
out=$(mktemp -d)
(cd ../Active_Inference_Ontology && python3 -m scripts.functional_projection) > "$out/functional_projection.json"
uv run --frozen python examples/compare_projection.py "$out/functional_projection.json" "$out/profiles"
uv run --frozen aii-evidence conventions "$out/profiles/EFE.json" \
  "$out/profiles/EFE-posterior.json" "$out/profiles/EFE-uniform.json" \
  --left-source "$out/functional_projection.json" --right-source "$out/functional_projection.json"
```

Only the observed recognition law changes. The expected free energy contrast remains +0.04316844 nats. The variational contrast moves from zero to −0.07896324 nats and the generalized contrast changes sign, from +0.04316844 to −0.03579479 nats. The latter two profiles flag the recognition role. In this example a single policy has unit weight and unit prior mass.
