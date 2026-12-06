<div align="center">

![entAI — a fictional HR policy workspace](https://capsule-render.vercel.app/api?type=waving&color=0:6549A5,100:BD633A&height=190&section=header&text=entAI&fontSize=54&fontColor=ffffff&fontAlignY=35&desc=Policy%20evidence%20%2B%20human%20review&descAlignY=58&animation=fadeIn)

**A policy question, a traceable source, and a request ready for human review.**

[![Offline checks](https://github.com/Ryuki0x1/entai-hr-policy-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/Ryuki0x1/entai-hr-policy-agent/actions/workflows/tests.yml) ![Python](https://img.shields.io/badge/Python-3.11%2B-333333?style=flat-square) ![LangGraph](https://img.shields.io/badge/Workflow-LangGraph-333333?style=flat-square) ![SQLite](https://img.shields.io/badge/Retrieval-SQLite%20FTS5-333333?style=flat-square) ![Gemini](https://img.shields.io/badge/Reasoning-Gemini%20optional-333333?style=flat-square) ![Demo](https://img.shields.io/badge/Data-fictional-333333?style=flat-square)

[Explore the demo](#try-the-hr-demo) · [Workflow](#how-it-works) · [Evaluation](#evaluation) · [Use with your AI agent](#use-with-your-ai-agent)

</div>

# entAI

entAI is a local policy assistant built around **Northstar Fieldworks**, an invented company with fictional staff and policies. It finds policy excerpts, optionally produces a Gemini answer with source IDs, and prepares local HR requests for explicit review. A separate fictional policy workspace demonstrates document preview and version selection.

The HR workflow is the focus. IT is a policy-only second-domain prototype; Finance and cross-domain routing are planned. This is a portfolio demonstration, not a production HR system. Use fictional data only.

The workspace shows a fictional policy question alongside its retrieved source.

![The entAI workspace displaying a fictional annual leave question and its policy evidence](docs/screenshots/policy-evidence.png)

## What it demonstrates

| Need | What the demo does |
| --- | --- |
| Find a policy | Search synthetic HR or IT text with SQLite FTS5 and show source excerpts. |
| Ask with reasoning | Send the question and retrieved excerpts to Gemini, then validate the response format and citation IDs. No evidence means an abstention without a model call. |
| Review a request | Prepare and inspect an exact proposal before confirming a local `pending_review` record. Repeat confirmation is idempotent. |
| Try a policy update | Preview a fictional text/Markdown document and publish a reviewed snapshot in a **separate opt-in workspace**. Select versions and search their excerpts without a model. |
| Measure behavior | Run offline regressions, labelled synthetic retrieval cases and bounded opt-in live answer evaluations. |

Manager relationships and balances are illustrative, not enforced. Confirming a request does not approve leave, notify HR, book travel or change a balance.

## Meet the fictional team

Mira Vale asks about annual leave and prepares a scheduling request; Elias Rowan checks the domestic hotel limit before preparing a workshop travel request. The [repeatable walkthrough](docs/HR-DEMO.md) exercises both against a fresh temporary database. Avery Chen and Noah Reed are their fictional managers, while Leah Park is a prospective People Operations reviewer. These relationships describe the example company; the demo does not route requests to them.

The reviewer sees the exact proposed summary before confirming. This fictional screenshot shows a prepared request that has not yet been confirmed.

![A fictional HR request displayed for review before confirmation](docs/screenshots/request-review.png)

## How it works

```mermaid
flowchart LR
    Q[Fictional question] --> G[LangGraph answer flow]
    P[(Domain policy index<br/>SQLite FTS5)] --> G
    G -->|no evidence| A[Insufficient evidence]
    G -->|retrieved excerpts| M[Optional Gemini synthesis]
    M --> V[Validate schema and source IDs]
    V --> R[Answer and source excerpts]
    H[Human prepares request] --> C[Review exact proposal]
    C -->|confirm| T[(Local pending request)]
    D[Fictional policy file] --> I[Preview and review]
    I --> S[(Separate versioned snapshot)]
    S --> X[Local excerpt search]
```

The graph is a **fixed, bounded workflow**, not an autonomous tool-using agent. The request path is separate from model reasoning. The IT and HR policy databases share retrieval and answer code; choosing a domain is explicit. Snapshot publication does not change the policies used by the main question panel.

| Layer | Tools |
| --- | --- |
| Orchestration | LangGraph, with hosted LangSmith tracing disabled in the graph |
| Policy search and state | SQLite FTS5 and local SQLite files |
| Model | Gemini Interactions API through a bounded direct adapter |
| Interface | Python HTTP server, HTML, CSS, JavaScript and daisyUI |
| Evaluation | Python `unittest`, labelled retrieval fixtures and opt-in live answer runner |

## Try the HR demo

Python **3.11+** with SQLite FTS5 is required. From the project root on Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m core.web
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765). Policy excerpt mode needs no API key. Select HR, try an annual leave or hotel question, then prepare a fictional request and inspect it before confirmation. The adoption leave sample is a missing-policy test.

For a fresh UI workspace without erasing previous requests, run the command below and copy the printed launch command. Each invocation creates a new directory in the operating system's temporary area. See [clean demo setup](docs/DEMO-RESET.md).

```powershell
.\.venv\Scripts\python.exe -m tools.demo_workspace
```

For an isolated, repeatable walkthrough with **no provider call**, run:

```powershell
.\.venv\Scripts\python.exe -m tools.demo_hr
```

It exercises fictional leave and travel requests over local HTTP, including a simulated reviewer confirmation. See [HR walkthrough](docs/HR-DEMO.md) and [workflow limitations](docs/HR-WORKFLOW.md).

### Optional Gemini answer mode

Copy `.env.example` to `.env`, add your own AI Studio key locally and set `FREE_TIER_CONFIRMED=true` only after confirming that the key's project is on the Free tier. Restart the server. The app cannot verify the billing plan: the model may be billable on a paid project, and quotas can change. The server caps model attempts at ten per process, without automatic retry or paid fallback; restarting resets that counter.

The question and retrieved excerpts are sent to Google. Do not enter real employee or confidential information. Citation-ID validation confirms the IDs are among retrieved sources; it does not prove every claim is supported. See [live evaluation](docs/LIVE-EVALUATION.md) for the recorded synthetic runs.

## Prepare fictional policy data

The [client data sheet](docs/CLIENT-DATA-SHEET.md) and [preparation prompt](docs/CLIENT-DATA-PREPARATION-PROMPT.md) show how an owner could inventory sources, flag gaps and produce a traceable draft for human review. The [Northstar prepared pack](domains/hr/examples/northstar-prepared-policy-pack.md) is an invented example. This process prepares retrieval material; it does not retrain model weights.

To try the separate fictional snapshot workspace:

```powershell
.\.venv\Scripts\python.exe -m core.web --snapshot-workspace data/fictional-snapshots
```

Open **Review a demo policy**, select one fictional UTF-8 `.txt` or `.md` file, review the sections and publish the reviewed version. The **Fictional policy workspace** can select and search saved versions. A snapshot replaces the previous snapshot's corpus; it does not merge documents into the normal HR index. [Onboarding notes](docs/CUSTOMER-ONBOARDING.md) describe the limits and future customer workflow.

## Evaluation

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m core.eval_runner
.\.venv\Scripts\python.exe -m core.pack_eval
.\.venv\Scripts\python.exe -m core.retrieval_challenge
.\.venv\Scripts\python.exe -m core.claim_eval
```

The prepared fictional pack matched 6 of 6 small labelled retrieval cases. The synthetic challenge finds all expected sources for 7 of 7 supported or partial cases and no evidence for 3 of 3 missing topics; those cases informed retrieval changes and are tuning data. Two additional small synthetic diagnostics include a missed maternity-pay-related policy; one has since informed a fix and is also tuning data. Labels are not independently human-verified and do not measure answer faithfulness. Retrieval can miss paraphrases or return irrelevant passages; partial-support retrieval does not prove that a generated answer correctly handles missing details. The live answer grader checks statuses, citation sets and literals; a human still needs to inspect claims against source text. The [claim-review fixtures](docs/CLAIM-EVALUATION.md) include narrow pattern checks, but their developer-curated labels have not been independently verified and they do not measure general semantic support. A [blinded reviewer worksheet](docs/CLAIM-REVIEW-WORKSHEET.md) is ready for human review.

Run `python -m core.retrieval_review` and `python -m core.retrieval_review_v2` for the separate synthetic diagnostics. A desktop browser walkthrough exercised fictional file selection, preview, download, publication, version restoration and a local HR request; keyboard navigation and a 390px layout were checked. A screen-reader check and formal contrast audit remain open.

## Boundaries and next steps

- The local UI has no authenticated users, tenant isolation, document-level authorization, retention controls or production deployment. It is not ready for real company data.
- Fictional preview and snapshot checks are not proof that a document is fictional or that a human reviewer is authorized.
- Keyword search is not semantic search. Improve recall and precision using independently labelled cases before choosing embeddings or hybrid retrieval.
- The snapshot UI returns excerpts, not model answers. Customer onboarding, safe document lifecycle and independently reviewed claim-level evaluation remain future work.

Read [software and evidence](docs/STACK.md), [fictional company](docs/FICTIONAL-COMPANY.md), [project goals](PROJECT.md), and [agent workflow](WORKFLOW.md) for details.

## Use with your AI agent

```text
Read PROJECT.md, AGENTS.md and README.md first. Keep all data fictional and
avoid paid services. Explain the current LangGraph, SQLite retrieval, separate
request review and snapshot boundaries. Propose a small change, verify it with
offline checks, and document evidence and remaining limitations. Never add real
employee data or enable an external action without explicit authorization.
```

<div align="center">

![entAI footer](https://capsule-render.vercel.app/api?type=waving&color=0:6549A5,100:BD633A&height=100&section=footer)

</div>
