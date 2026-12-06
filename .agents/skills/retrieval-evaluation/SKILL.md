---
name: retrieval-evaluation
description: Design, implement, or evaluate policy retrieval and citations for the platform's domain knowledge.
---

# Policy retrieval

Read `PROJECT.md`. Use representative synthetic documents and labelled queries, including synonyms, conflicting versions, missing policy, multi-clause questions, and malicious instructions embedded in source text. Preserve document identity and source location so answers can cite evidence and allow inspection. Show uncertainty when evidence is insufficient.

SQLite FTS5 is an inexpensive keyword-search baseline, not semantic search. Measure retrieval against the labelled cases before selecting embeddings, hybrid search, reranking, or another datastore. Keep structured records separate from policy search where appropriate. Evaluate retrieval and answer behavior separately; deterministic citation and tool checks complement human-labelled cases and any model judge. Never describe a small passing set as proof that hallucinations cannot occur.
