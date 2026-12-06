# Synthetic claim-review fixtures

The offline claim fixture set separates **a claim** from the source spans a reviewer should inspect. It includes supported and contradicted annual-leave claims, a negation, partially supported maternity pay, unresolved conflicting policies, invalid and misattributed citations, and a missing adoption policy. The examples are fictional and were curated during development; they have **not** been independently labelled by a human reviewer.

Run from the project root after installing dependencies:

```powershell
.\.venv\Scripts\python.exe -m core.claim_eval
.\.venv\Scripts\python.exe -m unittest tests.test_claim_eval -v
```

The runner verifies that quoted spans appear literally in the named fixture and that citation IDs match the evidence IDs as expected for each case. It also applies a **narrow, pattern-based check** to known fictional claim forms: annual allowance amounts and explicit negation, a maternity-duration-and-pay statement, a particular conflict statement, and a particular adoption assertion. It compares those outcomes with the development-curated labels. Unknown wording or compound claims receive `needs_manual_review`; they are not treated as passes. The report includes `manual_review_count` and `narrow_coverage` (`none`, `partial`, or `complete`). The command fails if no narrow claim is checked, if recognized patterns disagree with the curated label, or if structural checks fail. Partial coverage can still pass the command, so reviewers must inspect deferred cases. On the current eight cases, eight narrow outcomes matched the curated labels; these cases informed the rules, so this is a regression check rather than independent accuracy. An adoption marker in a source ID, title, or body defers the adoption-absence rule for manual review.

An empty evidence list passes the structural quote check vacuously; it does not establish absence across all possible information. Citation mapping is scored separately from claim support: an invented or wrong citation can fail even when the relevant source exists. The narrow matcher does not establish general semantic support, answer quality, model performance, or action safety. No provider, model-generated answer or live data is evaluated by this run.

## Independent review procedure

1. Freeze a versioned fictional evidence set and a separate set of questions before generating answers. Save each full answer, its citations, model/provider, timestamp and relevant retrieved passages; avoid changing the corpus mid-run.
2. Have two reviewers who did not author the examples independently split each answer into factual claims. For each claim record exact text, cited source IDs, evidence spans, and one label: supported, contradicted, partially supported, unsupported or unresolved conflict. Separately record whether citations identify supporting passages.
3. Include unknown or missing-policy questions, negation, exceptions, conflicting documents and multiple claims. Record cases where a relevant policy was not retrieved. Reviewers should mark uncertainty instead of filling gaps from outside knowledge.
4. Compare independent labels, document disagreements and resolve them with a third reviewer or mark them unresolved. Report supported-claim rate and citation coverage alongside counts, retrieval misses and adjudication decisions; do not silently exclude disagreements or failed calls.
5. Keep this review set separate from prompts and retrieval tuning. Repeat runs if estimating variable model behavior. Treat any model judge as fallible, record provider and cost, and validate it against these independent labels.

This procedure has not yet been performed. The fixtures provide a reproducible starting point, not independent review or a reliability score.

The [blinded reviewer worksheet](CLAIM-REVIEW-WORKSHEET.md) provides separate forms and frozen fictional source references for two independent reviewers. It uses development fixtures, not held-out model responses; completing it can assess agreement on those fixtures but cannot establish model accuracy.
