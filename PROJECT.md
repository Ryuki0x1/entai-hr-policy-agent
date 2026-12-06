# Enterprise AI agent platform

Build a credible, extensible demonstration of applied AI engineering: agents, retrieval, tool use, and evaluation for fictional HR, IT, and finance operations. The shared Google conversation proposes a reusable core with domain packages. Treat its architecture, package selections, time estimates, and generated code as proposals, not proof or restrictions on a better design.

## User goals and boundaries

- Demonstrate one coherent business workflow, cited policy answers, controlled actions, and measurable reliability. Use synthetic data and local development by default.
- No paid APIs, purchases, or upgrades without explicit user authorization. Verify current quotas, terms, and model capabilities before relying on a free service. Codex subscription access does not establish API access.
- Protect credentials and existing services. Treat documents and model outputs as untrusted. Enforce permissions, validate tool inputs, and require explicit approval for consequential actions.
- The software should be understandable to a beginner and useful as portfolio evidence. State what was implemented, tested, and not verified; no small eval suite proves the absence of hallucinations.

## Starting direction

Start with a complete HR policy and ticket workflow, including cited answers, missing-information handling, sample state, and meaningful evaluation. Add an IT or finance workflow to test the reuse boundary. Consider a supervisor for cross-domain questions only when its value and failure modes can be evaluated.

SQLite and FTS5 are reasonable local baselines for structured state and keyword retrieval; compare retrieval approaches using actual cases. Keep model integrations replaceable where useful, but validate each provider's tool and output support. Use deterministic checks for rules and side effects, plus labelled cases for model behavior. Build a usable interface and preserve traceability without exposing sensitive data.

Make architecture decisions from evidence. Domain packages need clear contracts, but the shared core may evolve. Prefer profiling and a measured bottleneck before pursuing Rust. Production readiness, provider interoperability, and fully autonomous operation require separate evidence.

## Milestone 1 acceptance targets

- Local setup and synthetic HR data can be reproduced.
- A user can ask a supported policy question and receive a source-linked answer, or an honest missing-information response.
- A demo action is validated and recorded locally with explicit approval where appropriate; failures do not silently create side effects.
- Tests cover retrieval, key policy boundaries, input validation, and state changes. Evaluation cases include missing or conflicting evidence, prompt injection, and tool misuse.
- Document actual checks, model/provider requirements, current limitations, and the next decision. Do not invent passing results.

Source: [user's shared project conversation](https://share.google/aimode/3Qrnym0i40kvDoBij). Further user context can refine this brief.
