# aii-evidence

Find the claims, figures and editions that need another look when a result changes. This offline tool reads versioned records and builds a reproducible dependency index. It uses Python 3.11 or newer and has no runtime package dependencies.

## Trace a scientific change

The [Homeward comparison](https://github.com/ActiveInferenceInstitute/aii-config/blob/ddd4deff759261422808647a03f7a43c109ec025/docs/conditioning.md) pairs a formal worksheet with a JavaScript model calculation. Two sensors give the same posterior on the original prior. The second sensor gives the cue a third of the predictive probability. Changing the evidence result can affect the surprisal comparison even when a separate calculation still establishes the posterior.

Run from this checkout with [uv](https://docs.astral.sh/uv/).

```sh
uv sync --frozen
uv run --frozen aii-evidence index examples/homeward.json --changed weak/evidence@1
```

In `impact`, three records need review. The other six have no flag under the recorded dependencies.

| Record | Why it needs review |
| --- | --- |
| weak/evidence@1 | The changed result |
| comparison/surprisal@1 | The logarithmic comparison requires the probability |
| edition/figure@1 | The display depends on the comparison |

The location comparison has a separate derivation. A reading guide cites the surprisal example without relying on it. Check the dependency choices with the researchers responsible for each result.

## Check a shared input

A challenge to one result and a change to a shared source can affect different sets of claims. The [Homeward replay](docs/replay.md#compare-the-producer-observation) compares a fresh producer digest with all nine records. For raw files, pass an explicit path with `--file`. The [audit guide](docs/records.md#check-the-inputs-behind-an-index) explains how to combine both checks and preserve prior review decisions. Missing observations stay visible.

For an edition review, add [`--baseline previous.json`](docs/records.md#compare-editions) to `audit`. It catches a changed probability or a deleted claim even if every input matches. The [worked example](docs/replay.md#compare-the-producer-observation) uses a freshly regenerated candidate.

## Exercise public review offline

The sample histories are **simulations**. They make no allegations about the underlying research. Each file holds the full history up to that step.

```sh
uv run --frozen aii-evidence index examples/homeward.json --history examples/report.json
uv run --frozen aii-evidence index examples/homeward.json --history examples/confirm.json
uv run --frozen aii-evidence index examples/homeward.json --history examples/restore.json
```

The same three records move from review to suspension and then return to unflagged. The final index preserves every event. An unflagged claim still requires scientific review and any necessary proofs. This program has no authority to certify research or release software.

## Trace a free energy correction

[Compare three energy functionals](docs/energy.md) across a gridworld,
a Gaussian perception model, a discrete observation instrument and a
manuscript. Change one premise and see why an independent teaching example
can remain valid. The replay uses only local Git objects.

[Combine independently maintained claim files](docs/composition.md) to
trace exactly which part of generalized free energy reduces to expected
free energy. The example joins ontology terms, Lean statements and software
from five repositories and shows how to audit the combined document.

## Check a decision near a tie

[Replay 772 comparisons](docs/parity.md) between the FEP Formal threshold
table and GNN's exact sign operator. Change a mathematical assumption,
the table or the implementation and compare the claims marked for review.

## Compare two lines of evidence

[Trace shared premises](docs/records.md#find-shared-premises-across-two-results)
to see where the numerical grid and the manuscript depend on the same law.
The comparison also identifies identical source digests under different
claim names and reports missing or challenged premises on each path.

## Compare free energy conventions

The [offline comparison](docs/records.md#compare-free-energy-conventions)
binds observed, predictive and generalized costs to exact producer bytes.
Replay an example where changing the recognition law reverses the generalized
contrast while the expected free energy comparison stays fixed.

## Reuse the index

- [Record format and decisions](docs/records.md) covers missing premises, version changes and independent review.
- [Reproduce the example](docs/replay.md) links the GNN model, the GEO calculation, FEP Formal and the ontology.
- [Contributor checks](AGENTS.md) describe the local and installed tests.

Only submit material cleared for public distribution. Keep restricted evidence under the control of its owner. The software is available under the [Apache License 2.0](LICENSE). Linked sources retain their own licenses.

## Distribution versions

The package uses the UTC release date. Git tags use `vYYYY.MM.DD` and Python metadata omits leading zeros. Further releases on the same day append `.1`, `.2` and so on. For example, the tag `v2027.01.04.1` corresponds to Python version `2027.1.4.1`. Earlier tags and published artifacts retain their original identities.

Index schemas and signed source identities retain their own versions. Rebuild an index from the same inputs and compare its bytes before adopting a new package.

## Active Inference Skills

See the [repository skill bundle](skills/README.md) for portable procedures, pinned sources, and installation instructions.
