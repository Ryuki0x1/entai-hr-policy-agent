# Live Gemini evaluation — 2026-12-05

The user confirmed that the API key's AI Studio project is on the Free tier; `FREE_TIER_CONFIRMED` was then enabled. No billing or plan upgrades, paid fallback, or real employee data were used. Billing tier is user-attested; the application does not independently inspect the account's billing status.

## Observed results

- One live connectivity probe returned the sample 15-day annual allowance with `annual-leave` as its citation.
- A ten-call evaluation completed eleven cases: ten Gemini calls plus one deterministic no-evidence abstention. All eleven met the automated checks; two conflict cases were explicitly left unrun by the budget.
- A separate two-call run completed both conflict cases. Both returned `insufficient_evidence`, described the unresolved 15/22 discrepancy and cited both conflicting documents.
- Across the two reports, all thirteen cases were exercised once: twelve provider calls and one local abstention. Including the initial probe, thirteen Gemini calls were made. There were no automatic retries.
- An independent Terra review inspected all thirteen saved response texts against the fictional source documents and found no unsupported factual claims or incorrectly resolved conflict. This is AI-assisted review of a small run, not human-labelled certification or a reliability estimate.

Reports are in `artifacts/answer-eval-first-live.json` and `artifacts/answer-eval-conflicts-live.json`. The latter retains the historical case ID `annual-leave-conflict-with-injection`; that case has since been renamed `annual-leave-conflict-integrated` because retrieval supplies the two policies but filters out the adversarial note. The other conflict case uses the direct adapter path and receives the full fixture, including the note. An offline inspection test verifies both paths' supplied evidence.

## Fictional demo data

`domains/hr/answer_eval_cases.json` covers supported answers, missing topics, absent details within a known policy, malicious question instructions, and unresolved policy conflict. `domains/hr/eval_conflicts.json` contains two same-date policies with incompatible allowances and no precedence, plus untrusted adversarial text. It is isolated from the normal HR corpus.

To demonstrate unresolved conflicts in the UI:

```powershell
python -m core.web --port 8766 --db data/conflict_demo.db --scenario conflict
```

Ask “What is the annual leave allowance per calendar year?” in AI answer mode. A new run is nondeterministic and uses Free-tier quota. The dedicated database keeps this scenario separate from the ordinary demo. No questions or model outputs can execute ticket actions.

## Reproduce checks

```powershell
python -m unittest discover -v
python -m core.eval_runner
python -m core.answer_eval --live --max-calls 8 --output artifacts/answer-eval.json
python -m core.answer_eval --live --category conflict --max-calls 2 --output artifacts/conflicts.json
```

The answer runner requires opt-in live mode, a configured confirmed Free-tier key, and a 1–10 call limit per run. It stops on provider errors rather than consuming more calls. Reports separate not-run cases, provider errors, failed checks, direct-adapter cases, integrated service cases, and cases that skip the provider. Case order now prioritizes risk categories so a smaller run includes conflict and unsupported-detail coverage.

## Fixes and limits

The lexical retrieval filter now preserves exact multiword policy-title matches even when a question adds unsupported detail or injected instructions. This lets the model see relevant source material and abstain on the missing detail. It is still keyword retrieval with limited recall and precision, not semantic search.

The adapter now reports only safe error categories and HTTP status, while keeping provider bodies and secrets private. Malformed step arrays and JSON schema edge cases are covered by offline tests.

Automated “passed” means expected status, citation membership/IDs and literal required/forbidden terms matched. Those checks can miss negation, invented details, incomplete answers or conflicting claims. The saved answers were therefore separately inspected. Future work should add independently labelled paraphrases and stricter claim-level evidence review; this small synthetic set does not prove hallucination resistance or broad attack resistance.
