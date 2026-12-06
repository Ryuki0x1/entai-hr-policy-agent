# Fictional company context

Northstar Fieldworks is an invented company in the 2026 entAI demonstration. It makes scheduling and field-service coordination software for maintenance teams. Its distributed staff build and support the product and occasionally travel for customer workshops. The fictional headcount band is 51–100, with Product, Engineering, Customer Operations, People Operations and IT represented in the company background. This is context for designing examples, not a roster or a claim that each department has a functioning agent.

Everything in `domains/company.json` and `domains/hr/employees.json` is synthetic: names, IDs, roles and balances do not identify real people or application users. Do not enter real employee information into this demo. `SYN001` (Mira Vale, Product Designer) and `SYN002` (Elias Rowan, Customer Success Specialist) are the existing demo employee IDs, not authenticated identities or request IDs.

The annual leave balances are illustrative whole-day snapshots, not eligibility or entitlement determinations. The application does not currently enforce or update these balances when recording a request. A request is not an approval. The existing synthetic policies in `domains/hr/policies.json` and `domains/it/policies.json` remain the authoritative sample policy text for their respective domains; this background does not add or change rules.

## Reusable HR demonstration scenarios

| Fictional person | Scenario | Expected demo boundary |
| --- | --- | --- |
| Mira Vale, Product Designer | Ask about annual leave and prepare a scheduling review request around a product release. | A policy answer may cite the annual-leave sample. Confirming a request records `pending_review`; it does not schedule leave or change a balance. |
| Elias Rowan, Customer Success Specialist | Ask about a domestic customer workshop and prepare a travel review request. | Flight, hotel and meal sample policies have separate limits. Recording a request does not book travel or approve an expense. |
| Either | Ask about adoption leave, which is absent from the sample corpus. | The assistant should report missing evidence rather than invent an allowance. |
| Either | Ask about an exception or eligibility under a sample policy. | The sample policies call for escalation; the demo does not determine an individual's eligibility or approve an exception. |

## Fictional reporting and review context

| Person | Role | Reporting or review context |
| --- | --- | --- |
| Avery Chen (`ORG001`) | Product Manager | Fictional manager for Mira Vale |
| Mira Vale (`SYN001`) | Product Designer | Reports to Avery |
| Noah Reed (`ORG002`) | Customer Success Manager | Fictional manager for Elias Rowan |
| Elias Rowan (`SYN002`) | Customer Success Specialist | Reports to Noah |
| Leah Park (`ORG003`) | People Operations Reviewer | Prospective reviewer for both requests |

These relationships are background only: the application does not authenticate these people, route requests, or enforce reviewer assignments. `ORG` records are not accepted request identities. The UI exposes the two existing synthetic request identities; the API does not return illustrative balances. Work arrangements and scenario context are fixture data and are not used to calculate policies or permissions.

To explore the scenarios, start the local interface as described in the README, choose HR and use the relevant sample policy question. Use the separate request form to prepare, inspect and confirm a fictional request. The saved status is `pending_review`; there is no actual manager notification or review inbox. An adoption-leave question can be used to observe the missing-policy path. These are demonstration instructions, not claims of new test results.

This shared setting can support future HR, IT and finance scenarios: for example, a customer workshop could involve a leave question, a device request, and a travel expense question. Only implemented workflows and documented sample policies should be treated as available; the setting itself does not establish a finance workflow, grant access, or authorize actions.
