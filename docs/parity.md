# Can a numerical tie survive an exact comparison?

Two sensors can tell us nothing separately and reveal a state together.
Let the state $X$ and first reading $Y$ be independent fair bits.
The second reading is $Z=X\\oplus Y\\oplus N$, where an independent noise
bit $N$ is one with probability $e$. The reading pair is uniform.
Its parity recovers $X$ up to a flip with probability $e$.

For this example the one-step expected cost is outcome KL plus conditional
observation entropy, in nats. Both single-report preferences are fair.
Write $r_i=4C_i$ for each of the four positive joint preferences. Subtract
the pair cost from the sum of the two separate costs to get

$$
D=\\log 2 + e\\log e + (1-e)\\log(1-e) + \\tfrac14\\log\\prod_i r_i .
$$

A positive sign favors the pair. A negative sign favors the two separate
scores. Zero is a tie. This is one fixed prediction with unit weights.
[Observed variational and generalized free energies](energy.md) answer
different questions.

## Which constraint changes the ranking?

Take $1/U\\le r_i\\le U$, with $U\\ge 1$ and $\\sum_i r_i=4$.
For a quarter flip and $U=1.9$, the least gap is negative if the joint
preference can change the margins. It stays positive if both margins must
be fair. The observation law is identical in the two calculations.

A concave sum of logarithms reaches a minimum at a vertex of the ratio
box intersected with the sum constraint. If two entries were interior,
we could move a small amount from one to the other in either direction.
So in the free case we set three entries to bounds and solve for the
fourth, retaining feasible vectors. Symmetry lets the fourth coordinate
represent any remaining entry. For fixed margins, every row and column
sums to two. The two endpoints exchange the two diagonals, so we need
only $(1/U,2-1/U,2-1/U,1/U)$.

If $e=a/b$, exponentiate $4bD$. The sign of $D$ is the sign of

$$
(16\\prod_i r_i)^b e^{4a}(1-e)^{4(b-a)} - 1 .
$$

A zero exponent contributes one, including at deterministic flips.
The standalone calculation uses rational arithmetic throughout.
GNN instead collects weighted log terms and reduces them to integer
products. If its work limit is exceeded, the comparison remains undecided.
A rounded subtraction of expected costs can lose or reverse a sign near zero.

## Reproduce the sampled comparisons

Use the [recorded source files](../examples/parity.json) and an existing
local FEP Formal checkout containing the recorded revision. The ordinary
index reads only the supplied records. This separate example reads one
explicit table and checks its digest before parsing it.

```sh
out=$(mktemp -d)
git -C ../fep_formal show 1e4514ee4c3319269f52f9764df3c23f25732f97:specs/mathematical-foundations/variable-noise/thresholds.csv > "$out/table.csv"
python3 -I examples/replay_parity.py "$out/table.csv" > "$out/plain.json"
uv run --frozen aii-evidence index examples/parity.json --changed table/thresholds@1
```

The first calculation needs only Python 3.11 or newer. Its GNN source
field is null. The second command below checks the complete paired result.
Run it with a trusted GNN environment containing the
[reviewed operator](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/9349e50317ad8dfeb3e199d42a58fcfd5474efb9/src/gnn/analysis/log_contrast.py).
The example imports the installed GNN package before checking the
operator's file digest. A matching file does not authenticate an entire
environment.

```sh
../Generalized_Notation_Notation/.venv/bin/python -I examples/replay_parity.py --gnn "$out/table.csv" > "$out/paired.json"
cmp examples/parity-result.json "$out/paired.json"
```

There are 129 noise levels and two families. The 516 endpoint comparisons
include four zeros, both bounds for both families at the fair flip.
For each of the other 128 noise levels a common ratio gives opposite signs
in the two families, adding 256 checks. The trace digest binds the ordered
flip, family, endpoint or witness, ratio and sign tuples. Agreement on this
grid does not establish the real-parameter theorem. Its [Lean
derivation](https://github.com/ActiveInferenceInstitute/fep_formal/blob/1e4514ee4c3319269f52f9764df3c23f25732f97/specs/mathematical-foundations/variable-noise/README.md)
has its own hypotheses and proof audit.

## What should be checked again?

| Challenged record | Additional records to review |
| --- | --- |
| `parity/law@1` | Threshold theorem, manuscript contrast, endpoint replay and paired result |
| `table/thresholds@1` | Endpoint replay and paired result |
| `gnn/exact@1` | Paired result only |
| `gnn/efe@1` | None in this graph. The integer comparison does not call the floating-point kernel. |

The graph distinguishes a historical input from the statement it illustrates.
The table cites the theorem. Its numeric cells can be transcribed even if
the interpretation is challenged. The replay depends on both. The
[review tests](../tests/test_parity.py) also challenge a table digest and
supply a deliberately incorrect sign operator.
