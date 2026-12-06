# Customer policy onboarding: HR roadmap

This is a proposed path, not a customer-ready feature. entAI currently loads fictional local policy JSON at startup and provides a local file chooser for fictional text and Markdown. It has no customer accounts, tenant isolation or document-level permissions. Use synthetic data only.

## Try the fictional import prototype

Start the local UI as described in the README, then open **Review a demo policy**. Select a fictional UTF-8 `.txt` or `.md` file, enter its version, confirm it is fictional, and review the extracted sections. Editing the file selection or version requires a new preview. Downloading a candidate does not change the running policies.

To enable the separate fictional snapshot workspace, start the server with a trusted local directory:

```powershell
.\.venv\Scripts\python.exe -m core.web --snapshot-workspace data/fictional-snapshots
```

After reviewing a preview, use **Publish reviewed version**, then select a saved version under **Fictional policy workspace** to inspect its excerpts or make it active. Searches use only the selected snapshot and call no model. The normal **Ask a question** panel continues to use the bundled policies. Publication stores fictional policy text locally; the local session token and review digest are not customer authentication or a data-classification system.

Alternatively, run `.\.venv\Scripts\python.exe -m tools.demo_import`. It previews the sample Northstar handbook, simulates review, exports a candidate and retrieves a section from a temporary SQLite index. The temporary files are removed when the script exits. No model or external network is used and nothing is published to the running app.

To inspect a preview manually:

```powershell
.\.venv\Scripts\python.exe -m core.policy_import --synthetic --version "2026-01 fictional" --files domains/hr/examples/northstar-sample-handbook.md
```

Review the text, sections, warnings, source line references and `review_digest`. To create a new candidate JSON file, repeat the command with `--export <new-file.json> --confirm-digest <review_digest>`. The digest binds the export to the exact preview; changing the input requires a new preview. Export refuses to overwrite an existing file. It does not publish, authenticate a reviewer, detect policy conflicts or confirm the content is fictional. Source text remains untrusted. Long sections have not been validated for model input limits; use the candidate for the local retrieval demonstration only.

For an isolated version-history example, run `.\.venv\Scripts\python.exe -m tools.demo_snapshots`. It publishes two fictional previews into a temporary snapshot workspace, selects the earlier one, reopens the workspace and retrieves the restored content from a separate temporary index. The script simulates review and removes its temporary data. The UI's normal Ask screen still uses the bundled policies and is not connected to these snapshots.

Run `.\.venv\Scripts\python.exe -m core.pack_eval` to preview the prepared Northstar pack, save and reopen a temporary snapshot, then check six labelled retrieval cases. All six matched in the latest offline run. These fictional examples are small; the partial-support case tests retrieval only, not whether an answer recognizes missing details or is faithful to its source.

## How a customer would use it

1. An authorized administrator creates a workspace, chooses who can access each policy, and adds existing policy documents. Plain text and Markdown are a sensible first prototype; PDF and Word extraction can follow. Scanned documents need OCR and review.
2. The system extracts the text, splits it into meaningful sections, and shows an import preview. The administrator reviews missing text, duplicates, effective dates, obsolete versions and unresolved conflicts before publishing.
3. Each published source keeps its title, stable document ID, version, effective date, audience, status, and section or page reference. Users can inspect the passages behind an answer. Unclear precedence should be flagged for human review rather than silently resolved.
4. The workspace builds an index for retrieval and runs a set of customer-approved example questions, including unsupported and conflicting questions. A new version is published only after review; prior versions remain available for rollback subject to retention policy.
5. An employee asks a question. The system retrieves only sources the employee is permitted to see, generates an answer from those sources, and cites them. Consequential actions require separate authorization and explicit review.

Customers should be able to bring normal documents; they should not have to write the application's JSON format. For reliable results, provide current, readable policies with titles, effective dates, target location or employee group, and an owner who can resolve conflicts. The system should help identify missing metadata rather than assume it.

Use the [client data sheet](CLIENT-DATA-SHEET.md) to inventory sources and the [preparation prompt](CLIENT-DATA-PREPARATION-PROMPT.md) to draft a traceable policy pack for human review. Both are planning aids; the prototype currently accepts fictional data only and does not enforce the sheet's permissions or lifecycle metadata.

## What “training” means here

The initial approach indexes customer documents for retrieval; it does not change the model's weights. Updating a policy requires reviewing and republishing its index. Gemini currently receives the question and retrieved excerpts when model mode is used. Before any real data is used, select an appropriate provider and agreement, confirm data handling, and establish explicit customer consent and retention settings.

## Delivery stages

- **Fictional single-workspace import:** Local text/Markdown review, candidate download, and opt-in publication and search in a separate fictional snapshot workspace are implemented. Search rebuilds an in-memory index per request; a persistent derived index remains to be built. No customer upload or real documents.
- **Quality and versioning:** Publication snapshots, rollback, stale/conflict warnings and labelled retrieval and answer evaluations per workspace.
- **Customer security:** Authenticated admin and employee roles, server-enforced tenant and document permissions for search, citations and requests; encrypted storage, audit logs, retention and deletion. Independent security review and adversarial tests are required before handling real data.
- **Integrations:** Add PDF/DOCX extraction, identity and document connectors only after the core works. A customer's external actions need separately scoped authorization and human review.

The current per-domain SQLite databases separate demo topics, not customers. The local request list is not an authenticated HR inbox, and citation-ID validation does not establish that every claim is supported. These boundaries must not be advertised as production security or customer readiness.
