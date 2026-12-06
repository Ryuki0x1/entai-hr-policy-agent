# Foundation decisions

The first build uses Python's standard library and SQLite FTS5. No package installation, external account, model API, or paid service is needed. Use Python 3.11 or later with SQLite FTS5 enabled. The current environment is tested locally; other Python distributions may omit FTS5.

The read path returns exact policy excerpts with document IDs, versions, and source paths. It is an extractive keyword-search baseline. Evidence found is not a determination that the question is fully answered. It cannot reason over exceptions, infer intent, resolve contradictory policies, or decide eligibility. Queries containing ordinary shared words can retrieve unrelated excerpts. Do not use it for real employee decisions.

An initial evaluation failed all three missing-topic cases because OR search matched common words. The read path now removes a small English stopword set and requires at least 60% query-token overlap per candidate. This heuristic passes the sample regressions but remains sensitive to wording, synonyms, and partial matches. Retrieval evaluation checks expected documents occur in the top three and empty results for the three absent topics; it does not penalize additional irrelevant documents or measure answer correctness.

Ticket creation is a separate local CLI action requiring the exact summary and an explicit `--approve` flag. That confirms creation of a demo request with `pending_review` status, not approval of the request's substance. Question text and policy contents cannot call this function. The flag is a local operator control, not authentication; do not expose the tool through a model or network endpoint without adding authenticated identity, payload-bound review and replay protection. Repeating an approved command creates another request.

Data and actions are entirely fictional. The foundation's ticket implementation currently knows two synthetic employee IDs; extract a domain-specific tool and identity boundary when the second domain is added. The local index refresh preserves tickets. There is no dynamic plugin execution, web service, UI, or runtime LLM agent yet.

Next: label more natural-language retrieval cases, including partial matches and conflicting policy versions; choose an available free or local model with current terms and capability checks; implement a small model adapter and a tool proposal/review flow; then measure end-to-end grounded answers against this baseline. Consider the installed LangChain/Deep Agents guidance when adding an actual model-driven tool loop. Keep deterministic tool tests separate from answer evaluations.

References checked during implementation: [Python sqlite3](https://docs.python.org/3/library/sqlite3.html), [SQLite FTS5](https://www.sqlite.org/fts5.html). These document transactions, parameter binding, FTS matching and keyword ranking; they do not establish agent reliability.

## Verified on 2026-12-05

Python 3.15.2 locally: `python -m unittest discover -v` passed 11 tests, including CLI refusal before file creation, approved demo ticket persistence after index refresh, transactional rollback, safe FTS syntax handling, and no action execution from user or document instructions. `python -m core.eval_runner` passed 11/11 retrieval regression cases. CLI evidence lookup was exercised with an in-memory database. No paid services, downloads, credentials, or external actions were used.

Independent Terra review identified the missing-topic relevance issue and early CLI database writes; both were corrected and covered by the checks above. This completes the first foundation increment, not all Milestone 1 acceptance criteria: model-backed behavior, broader evals including conflicting versions, and an interactive UI remain future work.
