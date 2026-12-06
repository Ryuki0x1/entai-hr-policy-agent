# Synthetic claim-review fixtures

The offline claim fixture set separates **a claim** from the source spans a reviewer should inspect. It includes supported and contradicted annual-leave claims, a negation, partially supported maternity pay, unresolved conflicting policies, invalid and misattributed citations, and a missing adoption policy. The examples are fictional and were curated during development; they have **not** been independently labelled by a human reviewer.

Run from the project root after installing dependencies:

```powershell
.\.venv\Scripts\python.exe -m core.claim_eval
.\.venv\Scripts\python.exe -m unittest tests.test_claim_eval -v
```

The runner verifies that quoted spans appear literally in the named fixture and that citation IDs match the evidence IDs as expected for each case. An empty evidence list passes the structural quote check vacuously; it does not establish absence across all possible information. The output retains the curated support label for inspection, but **does not verify that label**. A valid citation and existing quote do not prove that the claim follows from that text. No provider, model-generated answer, live data, or action is evaluated.

For a defensible answer-quality evaluation, have independent reviewers label generated claims against a frozen evidence set, separately record citation coverage and unresolved disagreements, and include held-out examples and repeated model runs. Treat a model judge as a fallible measurement, record its provider and cost, and validate it against independent human labels. These fixtures offer a reproducible starting point, not a reliability score or proof of hallucination resistance.
