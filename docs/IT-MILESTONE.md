# entAI: second-domain proof

The IT package adds five fictional policies: password reset, lost-device reporting, software installation review, VPN access, and hardware requests. None performs real resets, installations, wipes or access grants.

Domain packages contain `manifest.json`, `policies.json`, and optional evaluation fixtures. The shared loader discovers validated data-only manifests without importing Python plugins. Startup creates an isolated database for each domain; for the default HR database `data/hr_demo.db`, IT uses `data/hr_demo_it.db`. The same AnswerService, PolicyAssistant, model adapter and citation checks serve both. A single lock and call counter bound model usage across both areas. Domains are explicit user selections, not autonomous routing or authorization boundaries for real customer data.

The browser now uses daisyUI with the entAI name, an original flame SVG and ember accents. The name is the user's chosen identity; no Pokémon art or characters are included. The Japanese etymology supplied by the user is inspiration, not a verified public brand claim.

Verified 2026-12-05: 35 tests pass, including seven IT retrieval cases, HR/IT evidence isolation, unknown-domain rejection, shared model budget, HTTP discovery/routing, and an OS-held database lease preventing concurrent demo servers from replacing the same index. Browser checks verified HR-to-IT switching, password-reset retrieval with an IT citation, and abstention for annual leave within IT. JavaScript syntax checks pass. Existing HR live results remain as recorded separately; no new paid services or model API requests were needed for this milestone. IT model integration was exercised with a fake adapter, not a fresh live Gemini evaluation.

Startup binds the port and acquires database leases before changing indexes. These leases coordinate entAI web servers; other scripts or direct database tools do not participate, so use separate databases for concurrent CLI experiments. Policy-only domain addition now needs data files; specialized tools, identity and permissions will still require implementation. The earlier HR-only CLI remains a compatibility interface.

Next improvements: add held-out IT paraphrases and conflicting-version fixtures, run a small bounded live IT evaluation, and move UI sample questions into each domain manifest so a third domain needs no UI-specific example code. Keep consequential actions behind an authenticated, payload-bound review flow before making them available through the UI.
