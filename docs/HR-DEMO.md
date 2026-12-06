# Repeatable Northstar HR walkthrough

This scripted walkthrough uses the real local HTTP handlers and LangGraph answer service with an isolated temporary SQLite database. It uses only fictional company, employee, and policy fixtures. It makes no model API call, reads no API key, sends no HR message, and deletes the temporary database when it finishes. It does not exercise the browser or verify generated model answers.

After installing the dependencies from `requirements.txt`, run from the project root:

```powershell
.\.venv\Scripts\python.exe -m tools.demo_hr
```

The script exits with an error if a check fails. It runs these steps:

1. Load Northstar Fieldworks and the fictional Mira Vale (`SYN001`) through the demo-company endpoint.
2. Ask about annual leave in baseline mode and display the source text. The sample policy states 15 days per year; this is extractive evidence, not a generated answer or an employment entitlement.
3. Ask about adoption leave in model mode. The standard sample corpus intentionally has no adoption policy, so the service returns insufficient evidence without calling a model. This is a missing-information scenario; maternity leave is separately present as a fictional policy.
4. Prepare Mira's request and verify it has not been recorded as a request yet. A confirmation with a mismatched review digest is rejected. The script then **simulates** a reviewer confirming the exact proposal, repeats confirmation, and checks there is only one `pending_review` record.
5. Look up the fictional domestic hotel cap for Elias Rowan (`SYN002`), prepare his workshop hotel request, simulate confirmation twice, and verify that the database contains two distinct pending-review requests in total. The fictional cap is USD 225 per night before taxes; this does not book a room or approve travel.
6. Retrieve the fictional maternity policy and verify that its text states eligibility is not determined. This is an evidence lookup, not an eligibility decision or a model-backed abstention test.

The script does not simulate a real employee login, manager approval, balance update, or notification. To explore the actual interface and deliberately review a request yourself, follow [HR workflow and limitations](HR-WORKFLOW.md). The UI uses its own local database; this walkthrough never resets or touches it.
