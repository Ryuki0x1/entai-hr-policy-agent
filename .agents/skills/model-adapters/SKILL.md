---
name: model-adapters
description: Implement or assess model provider configuration, switching, and capability differences for the platform.
---

# Model adapters

Read `PROJECT.md` and verify current provider documentation and installed library APIs. Keep model configuration and credentials outside domain logic. Local models and hosted providers may have different authentication, endpoint, context, structured-output, and tool-calling requirements; represent and test the capabilities actually used instead of assuming a single key or model string makes them interchangeable.

Use fake adapters for deterministic tests and explicitly report which real providers were exercised. Handle unavailable models, timeouts, and quota errors with bounded retries and clear errors; avoid retrying non-idempotent side effects. Do not log secrets. Verify free-tier terms and quotas before use and obtain authorization before paid usage. Codex model selection does not supply application API credentials.
