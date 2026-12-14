# Which result depends on a definition from another project?

[The existing energy examples](energy.md) describe the GNN, Start and Policy
Entanglement calculations. [Six further records](../examples/functional-roles.json)
connect their interpretation to the [ontology](https://github.com/ActiveInferenceInstitute/Active_Inference_Ontology/blob/87a6ad3f0f0213b3702c7e01f51fac92e1601f39/ontology.source.json)
and [Lean statements](https://github.com/ActiveInferenceInstitute/fep_formal/blob/f62dd3fb88a0f1497375e5eedb5d36af0057d91a/specs/mathematical-foundations/EnergyFunctionals.lean).
Keep each input separately reviewable. Join them only for a specified analysis.

## Three questions about the same finite model

| Question | Fixed inputs | Quantity |
| --- | --- | --- |
| How well does a recognition law explain a measured outcome? | Observation and generative model | Variational free energy. With the positive posterior assumed by `observed_attainment`, equality with surprisal characterizes the posterior. |
| What does the agent expect before measuring an outcome? | Policy, forecast, channel and preferences | Expected free energy. With natural logarithms, add outcome risk to expected likelihood entropy. |
| How does a proposed future belief change the objective? | Policy prior, past contributions, forecasts, channel and preferences | Generalized free energy. Include the policy divergence and the policy average of the past and candidate-dependent future contributions. |

For one policy let $r$ be the predictive state law, $b$ the candidate,
$A$ the observation channel and $c$ normalized outcome preferences. In the
full-support setting of the reduction, the one-step future contribution is

$$
T(b)=D_{\mathrm{KL}}(b\Vert r)+D_{\mathrm{KL}}(bA\Vert c)
       +\sum_s b_s H(A_s).
$$

At $b=r$, the first term vanishes. The remaining two give EFE for that
policy. The policy divergence and observed terms still enter the full
objective. For example, take a single policy, a fair binary forecast,
a channel whose rows are fair and uniform preferences. Then EFE is
$\log 2$. With one observed contribution of $\log 2$ and $b=r$, the
generalized objective is $2\log 2$. Confusing the whole objective with its
future term would lose one bit even when the candidate is the prediction.

## Combine inputs and challenge a premise

Run from the checkout root with a fresh output directory. No source URL
is opened. Output paths are selected by the caller.

```sh
set -eu
out=$(mktemp -d)
set -- --part models examples/energy.json --part roles examples/functional-roles.json
uv run --frozen aii-evidence compose "$@" > "$out/combined.json"
uv run --frozen aii-evidence compose "$@" --report > "$out/providers.json"
uv run --frozen aii-evidence index "$out/combined.json" --changed formal/reduction@1
```

The two records under review are `formal/reduction@1` and
`alignment/reduction@1`. The GNN implementation remains independently
testable. A change to the ontology label alone does not suspend the theorem.
The formal records cite the vocabulary for interpretation. Their proofs
do not depend on a particular spelling.

## Verify the exact source material

Run the [energy source replay](energy.md#replay-from-reviewed-local-sources)
in the same shell. Keep that replay's output directory in `out`, then add
the two sibling repositories below. This explicitly selects 11 Git objects
for 17 claims across five repositories.

```sh
set -eu
f=f62dd3fb88a0f1497375e5eedb5d36af0057d91a
o=87a6ad3f0f0213b3702c7e01f51fac92e1601f39
git -C ../Active_Inference_Ontology show "$o:ontology.source.json" > "$out/terms"
for file in EnergyFunctionals.lean energy-functionals.md; do
  git -C ../fep_formal show "$f:specs/mathematical-foundations/$file" > "$out/$file"
done
uv run --frozen aii-evidence compose --part models examples/energy.json \
  --part roles examples/functional-roles.json > "$out/combined.json"
uv run --frozen aii-evidence audit "$out/combined.json" \
  --file policy/cost@1 "$out/policy" --file gnn/efe@1 "$out/kernel" \
  --file meter/action@1 "$out/meter" --file comparison/identity@1 "$out/grid" \
  --file grid/efe@1 "$out/efe-model.js" --file grid/flat@1 "$out/efe-model.test.js" \
  --file gaussian/vfe@1 "$out/vfe-model.js" --file gaussian/gap@1 "$out/vfe-model.test.js" \
  --file ontology/efe@1 "$out/terms" --file formal/reduction@1 "$out/EnergyFunctionals.lean" \
  --file alignment/reduction@1 "$out/energy-functionals.md"
```

Expect 17 matched sources. The result identifies the bytes used in this
comparison. The formal statement holds under its own assumptions. Checking
a GNN implementation for all admissible inputs requires additional work.
