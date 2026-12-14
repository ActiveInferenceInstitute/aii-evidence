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

The index reads data without calling a network service or running a supplied command. Validate source digests with the producer. The index checks their shape and builds a new digest of its own contents. It cannot authenticate a writer or a file from its name.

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

## Interpret the audit

The output includes a source observation for each claim and a separate dependency index. A mismatch or an unchecked input flags every member of that source group and their dependents. An input can match and still depend on a suspended or missing premise. The audit digest covers the observations, index and prior history digest using the index encoding. File paths and CLI argument order do not enter the digest.

| Exit | Meaning |
| --- | --- |
| 0 | All source observations match and all claims are unflagged under the supplied records. |
| 1 | The report is valid and incomplete. Inspect both source status and the dependency index. |
| 2 | The document, review history, binding or file is invalid. There is no audit report. |

A reported digest is an assertion by the caller. Copying a digest from the claim provides no independent evidence. A passing audit cannot certify a proof, reviewer identity, source authority or release. Without an earlier trusted history the tool cannot detect removal of earlier decisions. With one, it rejects changes to previously recorded events, including a rewritten explanation. For revised claims preserve the earlier edition and record the relationship separately.
