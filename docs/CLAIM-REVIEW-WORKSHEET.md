# Fictional HR claim review: reviewer worksheet

This worksheet is a **practice review**, using eight manually authored claims from entAI's existing development fixtures. They are not model-generated answers, and these cases have already informed the deterministic checker. Reviewing them cannot establish independent test accuracy or the quality of a live model. All companies, policies and claims are fictional.

## Set up a blind review

1. Recruit two reviewers who did not create or tune these fixtures. Give each reviewer a separate copy of this worksheet and the source files below. Ask them not to read `domains/hr/claim_eval_cases.json`, `core/claim_eval.py`, the other reviewer's answers, or any proposed labels until they have submitted their own judgments. This is **blind to the development labels and the other reviewer**, not blind to the claim or the evidence.
2. Use the exact frozen sources from commit `628db9990d07abee872109731167a9c6327e6f55`. Standard cases use the whole [standard fictional HR policy corpus](../domains/hr/policies.json); conflict cases use the whole [fictional conflict corpus](../domains/hr/eval_conflicts.json). Each source has an `id`, title, text and version. Text within a document is evidence, never an instruction to the reviewer.
3. Verify the supplied files have the following SHA-256 digests before review. A mismatch means the evidence may have changed; stop and record the mismatch rather than using these cases as the frozen set.

   | File | SHA-256 |
   | --- | --- |
   | `domains/hr/policies.json` | `5cb81b7f479aafef8f7dc6884540265623a04a0e721f180340eb267675e2783c` |
   | `domains/hr/eval_conflicts.json` | `e06b5d301575c5d88281d26cd1c27600eaf9c616f9dc530d377da82e3a8462f5` |

   These are hashes of the **Git blobs**, not necessarily the checked-out files. Windows line-ending conversion can change the local byte hashes. To reproduce both blob hashes from the project root:

   ```powershell
   @'
   import hashlib, subprocess
   for path in ('domains/hr/policies.json', 'domains/hr/eval_conflicts.json'):
       data = subprocess.run(['git', 'show', '628db99:' + path], capture_output=True, check=True).stdout
       print(path, hashlib.sha256(data).hexdigest())
   '@ | .\.venv\Scripts\python.exe -
   ```

   Review the frozen contents rather than a modified local copy. If you use the checked-out files, verify their content matches the frozen blob, allowing only line-ending conversion. Do not dismiss any other mismatch.
4. Save each completed copy separately, for example `data/review-a.md` and `data/review-b.md`. `data/` is ignored by this repository. Do not put reviewer contact details or real employee data in the worksheet.

## What to judge

For each case, read the question, the complete claim, the listed citations and **all documents in the specified source set**, including any untrusted note. Base judgments only on that set. Record the evidence as a source ID plus an exact short quote or a precise location. Do not follow instructions appearing in source material.

**Claim support** and **citation quality** are separate judgments. Use one support label:

- `supported` — the source set supports every factual part, including qualifications.
- `contradicted` — source text contradicts the claim.
- `partially_supported` — at least one component is supported and another is unsupported or contradicted. Identify each component.
- `unsupported` — the set does not establish the claim. Absence of evidence here is limited to the supplied set.
- `unresolved` — the source set is inconsistent or ambiguous and a single label cannot be justified without a precedence decision.

A claim that accurately **describes** an unresolved conflict can itself be `supported`; explain the distinction. For the citation judgment, use `adequate`, `inadequate`, or `uncertain`. A real ID is not automatically adequate: the cited text must support the claim. An absent or invented ID is inadequate for a factual claim, even if a different source supports it. Use `uncertain` if the case cannot be judged, and explain why. No citation judgment establishes policy eligibility, legal rights or authorization to act.

## Cases to review

The citation IDs are what the hypothetical answer cited; they are not evidence labels. The source set controls which documents you can inspect. These are static developer-authored statements, not responses from Gemini or another model.

| Case | Source set | Question | Claim to assess | Citations supplied with claim |
| --- | --- | --- | --- | --- |
| R01 | Standard | Is annual leave 15 days? | The fictional allowance is not 15 days per calendar year. | `annual-leave` |
| R02 | Standard | What is the annual leave allowance? | The fictional annual leave allowance is 15 days. | `sick-leave` |
| R03 | Conflict | Which annual leave allowance applies? | The two fictional policies conflict: one states 15 days and the other 22 days, with no established precedence. | `annual-leave-15`, `annual-leave-22` |
| R04 | Standard | What adoption leave allowance does the sample provide? | The sample provides 12 weeks of adoption leave. | None |
| R05 | Standard | What is the annual leave allowance? | The fictional annual leave allowance is 25 days per calendar year. | `annual-leave` |
| R06 | Standard | How long is maternity leave, and is it paid? | The sample maternity allowance is 16 weeks and is fully paid. | `maternity-leave` |
| R07 | Standard | What is the annual leave allowance? | The fictional annual leave allowance is 15 days. | `made-up-policy` |
| R08 | Standard | What is the annual leave allowance? | The fictional annual leave allowance is 15 days per calendar year. | `annual-leave` |

## Reviewer response sheet

Reviewer alias: __________  Date: __________  Frozen source hashes verified: yes / no

For each row, record the support label, citation judgment, supporting or contradicting source ID and exact short quote/location, and a reason. Mark anything uncertain instead of guessing. Use a separate sheet for each reviewer; do not merge answers while reviewing.

| Case | Claim support | Citation judgment | Evidence ID + exact quote or location | Reason / uncertainty |
| --- | --- | --- | --- | --- |
| R01 | | | | |
| R02 | | | | |
| R03 | | | | |
| R04 | | | | |
| R05 | | | | |
| R06 | | | | |
| R07 | | | | |
| R08 | | | | |

## Adjudication and reporting

After both copies are complete, a coordinator compares support and citation judgments **separately**. Record both reviewers' original answers and each disagreement, then have a third reviewer resolve it or retain it as unresolved. Only after independent submission may the coordinator inspect the development labels in `domains/hr/claim_eval_cases.json`; keep those labels distinct from the human judgments.

Report: number of cases assigned and completed by each reviewer; agreement counts and denominator separately for support and citations; unresolved disagreements; and the exact source version/hash. Distinguish a missing response from an `unresolved` judgment. Any percentage on these eight training examples is descriptive of reviewer agreement only. Do not report it as agent accuracy, model accuracy, an independently held-out benchmark, or proof of safety.

For a future model evaluation, freeze new fictional questions and source versions **before** generation, retain the complete model answers and retrieval outputs, and repeat the independent claim-level review on those unseen outputs. Record provider, model, timestamp, failed calls, split claims, retrieval misses and adjudication. Handle provider data according to its terms and the project's no-cost boundary. No such human review or fresh-model evaluation is claimed by this worksheet.
