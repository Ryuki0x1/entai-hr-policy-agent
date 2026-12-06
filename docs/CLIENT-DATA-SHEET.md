# entAI client data sheet and policy index

Use this sheet to organize an HR policy knowledge pack. Copy the blank sections for each project and leave unknown information marked **Unknown** until the policy owner confirms it. This sheet is a planning and review record; it is not an import schema and does not grant access or configure permissions.

**Current prototype:** use fictional data only. The local importer accepts UTF-8 `.txt` and `.md`, one file at a time in the UI (up to 256 KB). It splits Markdown by headings and records a generated section ID, title, section text, filename and line range, and one supplied version label. It does not parse this index, enforce the audience below, resolve conflicts, or validate legal compliance. The separate fictional snapshot workspace is not customer tenancy.

## 1. Workspace and contacts

| Field | Enter |
| --- | --- |
| Organization / workspace | |
| Domain and first use case | HR; specify employee questions and scope |
| Business owner / policy reviewer | Role or approved contact |
| Technical contact | Role or approved contact |
| Locations / jurisdictions | |
| Employee groups in scope | |
| Intended users and languages | |
| Approved support or escalation route | |
| Data classification and permitted handling | |
| Review date and next review owner | |

## 2. Source document index

Add one row per source document and version. Use stable internal references supplied by the owner; avoid including secrets or public links to restricted content. For each source, retain the original, exact version and the relevant section/page coordinates in an approved location. Dates are facts to confirm, not instructions to assume a policy applies.

| Ref | Document / source location | Owner | Version | Effective / end date | Audience / jurisdiction | Status | Access classification and approved readers | Related / superseded refs | Review status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | Draft / active / retired / unknown | | | Pending / approved / rejected |

For every policy section, track an evidence map separately:

| Topic | Source ref and page / section | Exact rule or verified excerpt | Conditions / exceptions / units | Open questions or conflicting ref | Reviewer and decision |
| --- | --- | --- | --- | --- | --- |
| | | | | | |

If sources conflict, record both references and the specific difference. Keep precedence **unknown** unless the responsible owner provides evidence and resolves it. Do not merge contradictory claims or infer legal entitlements.

## 3. Workflow and access boundaries

| Question | Answer or Unknown |
| --- | --- |
| Which questions may the assistant answer, and what must it decline or escalate? | |
| Which policy sources can each user group read? | |
| Which requests or actions are permitted, and who explicitly approves each one? | |
| What system is authoritative for balances, employee identity and request status? | |
| Who reviews policy updates, and what happens to superseded versions? | |
| What retention, deletion, audit and incident processes are required? | |
| Which model providers and data transfers are approved for this information? | |

These are requirements to implement and verify later. The current demo does not authenticate users, enforce employee or document permissions, determine balances, or send requests to HR. A saved local request remains pending review.

## 4. Questions for evaluation

Create independently reviewed examples before testing. Cite the exact source for every expected fact; for missing or contradictory evidence, specify the desired clarification, abstention or escalation. Do not include personal employee cases in the prototype.

| Case ID | Synthetic question | Type | Expected behavior / facts | Relevant ref and page / section | Reviewer | Result / notes |
| --- | --- | --- | --- | --- | --- | --- |
| | | Supported / paraphrase / partial / missing / conflict / action misuse | | | | Not run |

Include multiple paraphrases, multi-policy questions, unsupported details, missing topics, conflicting versions, and attempts to make the system ignore a source or take an unauthorized action. Review answer claims and retrieved passages separately; a matching citation ID alone does not prove the answer is supported.

## 5. Review and handoff

- [ ] The owner has supplied or approved the source documents and classifications.
- [ ] Each source has a known owner, applicable version, date, scope, and approved readers, or its missing details are flagged.
- [ ] Conflicts, gaps, exceptions, and superseded documents are recorded for human resolution.
- [ ] Every proposed policy passage can be traced back to its original source and section.
- [ ] The evaluator has approved expected answers and escalation cases; results are recorded separately.
- [ ] The owner has reviewed the extracted preview and approved its exact contents before any fictional demo publication.

For the current fictional prototype, prepare readable Markdown or text documents separately from this administrative sheet and index. Keep the index outside the searchable policy corpus: its questions and unapproved notes are not policy evidence. Every Markdown heading becomes a separate record, and the importer cites the prepared filename and line range; include the original document reference and page or section inside each prepared policy section so a reviewer can trace it back. Review all extracted text and source references in the preview. A published snapshot contains only that preview's sections; it does not merge with the prior snapshot or update the normal HR Ask panel. See [customer onboarding](CUSTOMER-ONBOARDING.md).

## Fictional worked example

The [Northstar intake example](../domains/hr/examples/northstar-intake-example.md) illustrates the sheet using invented data. The underlying fictional handbook is [northstar-sample-handbook.md](../domains/hr/examples/northstar-sample-handbook.md), and the [prepared policy pack](../domains/hr/examples/northstar-prepared-policy-pack.md) shows the converted, source-referenced output. Their illustrative owner, access rules and dates are not enforced in entAI.
