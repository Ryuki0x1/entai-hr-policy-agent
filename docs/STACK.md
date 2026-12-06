# Software and evidence

## Implemented software

| Layer | Software | Purpose |
| --- | --- | --- |
| Backend | Python standard library | Local HTTP server, validation, configuration and REST requests |
| Orchestration | LangGraph 1.2.25 | Bounded retrieval, conditional abstention and model-answer graph |
| Storage and retrieval | SQLite with FTS5 | Persistent demo tickets and keyword policy retrieval |
| Model API | Gemini Interactions REST API | One grounded answer call, structured JSON and source IDs; key stays server-side |
| Frontend | HTML, CSS, JavaScript and daisyUI 5.8.3 | Responsive policy workspace, mode selection and expandable source evidence |
| Testing | Python unittest | Deterministic storage, adapter, orchestration, HTTP and CLI tests |
| Coding workflow | Codex lead and Terra/Luna workers | Bounded implementation and independent review |

LangGraph orchestrates the existing read-only answer path. It is a fixed graph, not an autonomous tool-using agent; the separate prepare, review and confirm request flow remains outside it. LangGraph installs LangChain Core and LangSmith as dependencies. The application explicitly disables hosted LangSmith tracing during graph invocation, including when tracing is enabled in the inherited environment. React, shadcn, Cult UI and Rare UI are not installed.

The implemented flow is question → validated keyword retrieval → optional model synthesis → strict schema and citation-ID validation → answer plus original sources. Model responses cannot execute ticket writes. The optional Ollama adapter is unit-tested but not wired into the default UI; no local model download was performed after the user chose an existing API account.

## Free-use configuration

The user's requested provider is an existing AI Studio account. Google lists Gemini 3.5 Flash-Lite input and output as free on the Free tier; the same model has paid rates on a paid project. Check billing tier and quota in AI Studio before enabling `.env`'s `FREE_TIER_CONFIRMED`. This flag is user attestation, not a billing API check. Ten model attempts per process, serial requests, a bounded response, a 90-second timeout, no retry and a 1,200-output-token setting reduce accidental usage but cannot guarantee a billable key costs nothing. Restart resets the limit. Free quotas can still reject calls. Google notes Free-tier content may be used to improve products; use only fictional data here.

The first UI build made no API calls. On 2026-12-05 the user supplied a key and confirmed its project was on the Free tier; subsequent live tests exercised the Gemini adapter and integrated service. See [the live evaluation evidence](LIVE-EVALUATION.md) for exact call counts, outputs and remaining limits. Other providers remain unverified.

## Checks and remaining work

91 tests and 12 retrieval regression cases passed locally, including fictional document preview/export, malformed answer evaluation, no-evidence handling, HTTP checks and reviewed HR request confirmation. The fictional file chooser, preview, download, publication, version restoration and request flow were checked in a browser, along with keyboard navigation and a 390px layout. A delayed-response simulation confirmed stale results stay hidden, and focus returned to the summary after a confirmed fictional request. Static color calculations covered the changed input border and placeholder pairs; screen-reader and comprehensive contrast checks remain open. See `HR-WORKFLOW.md` for tuning results and separate synthetic probes; the retriever can return irrelevant evidence.

Next improvements: exercise the live provider after configuration, add a labelled answer-quality dataset with incorrect-citation and contradictory-policy cases, measure retrieval precision and recall on paraphrases, then add a payload-bound review flow before model-proposed actions. The current citation check verifies source membership, not semantic support. Local HTTP serving is for development and has no account authentication or internet deployment hardening.

## Sources and third-party materials

- [LangGraph overview and documentation](https://docs.langchain.com/oss/python/langgraph/overview): the local graph runs without a hosted deployment.
- [Official Gemini skill repository](https://github.com/google-gemini/gemini-skills): `skills/gemini-api-dev` installed into `.agents/skills` from main on 2026-12-05 using the skill installer. This includes upstream references; project constraints override defaults. Available for discovery on the next turn.
- [Gemini pricing](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite), [structured output](https://aistudio.google.com/docs/structured-output), [Interactions API](https://aistudio.google.com/docs/interactions-overview), and [text generation](https://aistudio.google.com/docs/text-generation): checked 2026-12-05.
- [daisyUI 5.8.3](https://www.npmjs.com/package/daisyui/v/5.8.3): pinned CSS downloaded from jsDelivr into `ui/vendor/daisyui.css`, with MIT license in `ui/vendor/daisyui.LICENSE`. No runtime CDN or remote font dependency. Uses component classes alongside custom layout styles, without a Tailwind build step or browser script.
- The user also suggested [Rare UI](https://github.com/swamimalode07/rare-ui) and [Cult UI](https://github.com/nolly-studio/cult-ui). Those were reviewed as alternatives; neither is installed or included in the current implementation.
