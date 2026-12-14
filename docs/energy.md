# Which energy calculation needs another check?

The [energy records](../examples/energy.json) connect eleven statements
to eight source files across three projects. The projects use different
models. Their common result is a conditional identity. The file digests
identify the exact inputs for review. They cannot establish that a result
is correct.

## The role of information gain

Let a fixed action induce a finite predictive joint distribution over
state S and observation O. Use the Bayes conditional from that joint and
a normalized preference C positive on the predicted support. Then

```text
G = E[−log C(O)] − I(S;O)
  = KL(q(O) || C) + H(O | S).
```

To check the second line, expand mutual information as outcome entropy
minus conditional entropy. Expected negative log preference already
contains outcome entropy in addition to the KL term. Subtracting information
from KL directly would count the outcome entropy twice.

[Policy Entanglement, equation 3.2](https://github.com/ActiveInferenceInstitute/policy_entanglement/blob/91290b961c7fe2cd15c6de0ed84de06365cbfa06/docs/manuscript/refs/labels.yaml)
uses the first line. The [GNN kernel](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/8e3661a828e4dd221698e500e0f5221cbe1493a3/src/gnn/analysis/finite_energy.py)
uses the second in nats. In the [Start gridworld](https://github.com/ActiveInferenceInstitute/Start/blob/f3391eb71773b4c97f6de0985a01916da4f904c5/examples/efe/README.md),
observation is perfect and the two attributes are independent. Build the
joint prediction and preference as products, use identity observation in
GNN and multiply the grid score by ln(2) to convert bits to nats.

**A check on the assumption.** A fair binary state observed by a fair
independent sensor still has a fair outcome law. With uniform preferences,
outcome KL is zero but conditional entropy is one bit. The expected cost
is therefore one bit. The perfect-observation shortcut fails here.

## Two other questions

**Variational free energy** concerns an observation already made. Both the
Gaussian teaching model and the discrete meter decompose the bound into
negative log evidence plus posterior divergence. They have different
sample spaces. A change to the gridworld leaves the Gaussian calculation
independent.

**Generalized free energy** in this finite GNN profile adds policy
divergence and a weighted future contribution to observed variational
free energy. The future term depends on candidate beliefs as well as
predictions. See [the meter test](https://github.com/ActiveInferenceInstitute/Generalized_Notation_Notation/blob/8e3661a828e4dd221698e500e0f5221cbe1493a3/tests/analysis/test_finite_energy.py)
for the candidate and policy assumptions. A one-step action ordering alone
cannot validate that functional.

## Replay from reviewed local sources

From this repository, set the three paths to local clones containing the
commits listed below. Run the block in a shell with uv. It reads exact
Git objects and writes copies to a fresh temporary directory. No record
selects a command or path.

```sh
set -eu
out=$(mktemp -d)
s=f3391eb71773b4c97f6de0985a01916da4f904c5
g=8e3661a828e4dd221698e500e0f5221cbe1493a3
p=91290b961c7fe2cd15c6de0ed84de06365cbfa06
git -C ../policy_entanglement show "$p:docs/manuscript/refs/labels.yaml" > "$out/policy"
git -C ../Generalized_Notation_Notation show "$g:src/gnn/analysis/finite_energy.py" > "$out/kernel"
git -C ../Generalized_Notation_Notation show "$g:tests/analysis/test_finite_energy.py" > "$out/meter"
for model in efe vfe; do
  for file in model.js model.test.js; do
    git -C ../Start show "$s:examples/$model/$file" > "$out/$model-$file"
  done
done
git -C ../Start show "$s:examples/efe/README.md" > "$out/grid"
uv run --frozen aii-evidence audit examples/energy.json \
  --file policy/cost@1 "$out/policy" --file gnn/efe@1 "$out/kernel" \
  --file meter/action@1 "$out/meter" --file comparison/identity@1 "$out/grid" \
  --file grid/efe@1 "$out/efe-model.js" --file grid/flat@1 "$out/efe-model.test.js" \
  --file gaussian/vfe@1 "$out/vfe-model.js" --file gaussian/gap@1 "$out/vfe-model.test.js"
uv run --frozen aii-evidence index examples/energy.json --changed grid/efe@1
```

The audit should report eleven matches. The second command should flag
exactly the grid formula, its flat-preference check and the cross-project
comparison. A change to the bytes of the GNN kernel flags six results
because three records share that source. The [regressions](../tests/test_energy.py)
exercise both cases and check a noisy sensor. Run the producers' numerical
tests separately before using the result. Source agreement confers no
certification.
