# HR demo: policy evidence and reviewed requests

entAI is a local fictional HR policy assistant. The user can search policy excerpts, optionally ask the configured Gemini model to synthesize a cited answer, and separately prepare a local HR request. The request shows the synthetic employee and exact summary for review. Only a deliberate confirmation records it as `pending_review`. Confirmation is idempotent for the same proposal. This records a demonstration request, not leave approval or a message to HR.

The proposal and its digest bind the exact reviewed payload. The loopback HTTP server requires a same-origin request and a session token for proposal and confirmation endpoints; those controls protect the local demo against browser-origin requests, but they are not employee login, role-based authorization, tenant isolation or production security. No real employee information belongs here. AI answers cannot issue request actions.

Run `python -m core.web`, open http://127.0.0.1:8765, select HR, ask about annual leave, prepare a request, inspect its summary and confirm. Requests persist in the local HR database and remain pending review. Changing a proposed request requires preparing a new proposal. Run `python -m unittest discover -v` and `python -m core.eval_runner` for offline checks.

For model mode configure the confirmed Free-tier AI Studio project as described in the README. The app's API usage limit is per server process, not a billing guarantee. This increment uses no paid APIs. Historical live Gemini evidence is in [LIVE-EVALUATION.md](LIVE-EVALUATION.md); no fresh model call is necessary for the request workflow.

## Evaluation and limitations

`domains/hr/holdout_cases.json` records eight fictional retrieval observations. These cases informed the lexical synonym changes and are now tuning cases, not an independent holdout. A retrieval hit is not proof that an answer is supported. Earlier live model checks cover limited unsupported and contradictory cases; they do not prove broad reliability or prompt-injection resistance.

Run `.\.venv\Scripts\python.exe -m core.holdout_eval` and `.\.venv\Scripts\python.exe -m core.retrieval_challenge` for small synthetic retrieval sets. Both informed the current lexical changes and are tuning sets, not independent benchmarks. The latest challenge found all expected sources for 7/7 supported or partial cases and returned no evidence for 3/3 absent topics. Independent probes still found that a salary-and-sick-leave question can retrieve irrelevant annual leave, and a sick-child-care question can retrieve sick leave although dependent-care entitlement is unstated. Retrieval does not establish whether a claim is supported. The retriever uses lexical synonyms, not embeddings or semantic search.

This completes a local end-to-end demonstration, not a production HR product. Real deployment needs authenticated identities, tenant-aware authorization, protected storage, retention policy, observability and a real human-review workflow; none has been validated here.
