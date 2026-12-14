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

## Compare two editions

Run `aii-evidence diff original.json candidate.json`. The command compares the normalized records and traces the consequences in **both** graphs. Removing a record can matter to readers of the previous edition. Give revised statements new versions, keep prior records and publish any correspondence as a separate reviewed claim.

A missing premise propagates to dependent conclusions. An unknown citation stays visible as a reference. A circular derivation, a duplicate key or an ambiguous relation stops the build. The index sorts records and dependencies. It keeps the order of events. The digest covers the compact UTF-8 JSON output with sorted object keys before the digest field is added.

## Follow a challenge

Bind each event to its exact normalized claim with `aii_evidence.graph.digest`. Use the keys in the [exercise history](../examples/restore.json). Each case begins with a report. A different reviewer can dismiss an out-of-scope example or confirm a reproducible contradiction. Restoration after confirmation needs a separate review and fresh evidence. A new case has a new identifier. Preserve earlier histories with their corresponding claim versions.

Supply the complete ordered event history each time. Store the source records and history in version control. Actor strings and evidence identifiers provide an audit trail. Maintainers must verify the actual identity, independence, conflict disclosures and adequacy of evidence before accepting events. A replacement input could omit a prior event. Compare changes with the earlier stored history.

Suspension takes priority over missing premises and review flags. Every reason remains visible. A separate unresolved case still applies after restoration. The index never approves a release. Incomplete dependencies call for wider checks by the owner.
