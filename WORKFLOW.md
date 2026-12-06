# Codex workflow

Open this folder as the project root in a fresh Codex session. The project requests GPT-6.1 Sol as lead, with GPT-6.1 Terra high for bounded implementation and review, and GPT-6 Luna high for focused research. Availability and configuration precedence vary by client and account. Check the selected lead in the model picker and confirm the custom roles appear before relying on them. If they do not, report the limitation and use a supported alternative.

Use one lead to plan, integrate, and validate. Delegate research or independent implementation only when beneficial, specify file ownership, and request independent review after meaningful changes. Three subagent slots are configured; the active session may impose a lower limit. Agents share the workspace and the parent's permissions. A review-only instruction is behavioral, not an independently enforced read-only sandbox.

Example task:

> Read PROJECT.md and AGENTS.md. Plan and build the first HR policy workflow. Delegate focused research and independent implementation where useful, use synthetic data and no paid services, and have a reviewer inspect meaningful code changes. Run appropriate tests, address actionable findings, and report the evidence and limitations.

Commit at meaningful verified milestones when requested or appropriate; do not run live actions or spend money without authorization. The four project skills are tailored to the initial brief, not rigid technology mandates. Use installed general skills and official documentation where applicable.

These files configure the coding workflow, not the runtime agents that the application may eventually contain. Setting a Codex model does not configure a model provider or credentials for the application.
