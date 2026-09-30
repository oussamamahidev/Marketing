# P10: Bounded AI campaign proposals

P10 adds one bounded LangGraph workflow: it loads seller-authorized context, asks a structured-output provider for strategy JSON, validates the JSON and deterministic constraints, screens ad copy, then stores an unpublished `DRAFT`. It cannot publish, approve, change a Meta account, call a write-capable tool, or expose an OAuth token.

The graph has four fixed stages: `load_context → strategy → validate → end`. Invalid JSON can retry only `MAX_STRUCTURED_OUTPUT_RETRIES` times, and LangGraph receives `MAX_GRAPH_STEPS` as its recursion limit. Provider unavailable, timeout, and rate-limit failures become controlled errors without persistence. The immutable tool registry contains only `authorized_campaign_context` with `read` access.

The prompt separates `AUTHORITATIVE_CONSTRAINTS` from a JSON-encoded `UNTRUSTED_CONTEXT`. Product and creative text plus seller instructions are data in that untrusted JSON; they cannot change the chosen objective, daily budget, location, creative ID, authorization, or tool list. The validator requires the output to repeat those deterministic values exactly.

`CampaignStrategy` is strict Pydantic JSON with an objective, MAD centime budget, targeting locations, creative ID, headline, primary text, CTA, explanation, and evidence. `CampaignProposal` adds the internally assigned prompt/model version. Policy screening rejects prohibited or restricted categories, personal attributes, unsupported health or financial claims, and absolute superlatives before a row is written.

The database stores the validated proposal JSON, prompt/model version, token counts, estimated centime cost, and generation time. It never stores a provider credential, OAuth token, raw prompt, or raw internal-service payload. Daily proposal-count and estimated-cost limits are checked per seller. Cost exhaustion returns `AI_BUDGET_EXCEEDED`; it does not disable manual proposal endpoints. `POST /api/v1/campaign-proposals/generate` accepts `Idempotency-Key`: an identical seller-scoped repeat returns the original draft without another LLM call, while a changed payload using that key returns `STATE_CONFLICT`.

The generation route is `POST /api/v1/campaign-proposals/generate` and requires `ads.manage`. A deployment provides `app.state.llm_provider` and `app.state.ai_context_loader`; without both, the endpoint returns safe `DEPENDENCY_UNAVAILABLE` rather than generating from an unauthorised or incomplete context.

Run P10 checks with `uv run --locked pytest -q tests/unit/ai tests/ai_evals tests/security/ai`, followed by the normal Ruff, mypy, default, database, security/API, and container suites.
