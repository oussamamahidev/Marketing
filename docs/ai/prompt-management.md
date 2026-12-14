# AI prompt management

## Document responsibility

This guide owns the review/change process for the existing prompt assets and their
output contracts. It does not grant tools, choose a billed model, or change policy.
It depends on [business limits](../../BUSINESS_CONSTANTS.md),
[proposal strategy](../../src/marketing_ai/ai/nodes/strategy.py),
[analysis node](../../src/marketing_ai/ai/nodes/analyze_performance.py) and structured
schemas. Engineers and AI reviewers use it; [P24 checks](../../tests/test_p24_documentation.py)
compare versions to the code and [evaluation](evaluation.md) defines behavioral proof.

## Current prompt assets

| Asset | Version | Context/output boundary |
|---|---|---|
| [campaign_strategy.md](../../src/marketing_ai/ai/prompts/campaign_strategy.md) | `p10-campaign-strategy-v1` | minimized product/creative facts and explicit requested objective, centime budget, locations; strict CampaignProposal |
| [campaign_analysis.md](../../src/marketing_ai/ai/prompts/campaign_analysis.md) | `p17-campaign-analysis-v1` | authorized aggregate evidence, deterministic signal, permitted recommendations and output schema; strict grounded CampaignDiagnosis |

Versions are currently Python constants, not a remote prompt registry. Prompt text
is packaged with the application and read by nodes. There is no UI prompt editor,
RAG index, prompt deployment service or autonomous tool planner. The provider port
returns content, usage, estimated cost and model version. Proposal rows retain prompt/
model version and output usage; analysis rows retain prompt version, evidence digest,
model versions and usage/reservation. Neither ledger guarantees full failed-proposal
attempt accounting; D03 remains a [launch blocker](../architecture/production-readiness.md).

## Authorized context before generation

The application validates seller scope and references before calling the graph.
The context loader reads trusted commerce adapters; authorization does not make
product titles, creative names or seller instructions safe instructions. Proposal
strategy places selected facts/text inside `UNTRUSTED_CONTEXT_JSON_BEGIN` / end
delimiters and provides separate authoritative constraints. Delimiters aid separation;
they are not a security proof. Strict parsing, equality checks, reference validation,
policy and later human approval must still reject unsafe output.

The current proposal prompt receives a small projection of product/creative facts,
not all raw inventory/order objects. Context loading uses these broader facts for
eligibility. Do not claim the LLM sees or may change every inventory/customer field.
Analysis uses allowlisted aggregate evidence and deterministic caveats. Credentials,
OAuth state, customer PII, raw provider errors and arbitrary URLs never belong in
model messages. Treat user history as untrusted content, never a capability grant.

## Bounded graphs and provider contract

Proposal graph: `load_context -> strategy -> validate -> approval -> END`.
The `approval` node only returns `approval_required`; it is not a persisted approval
or a graph interrupt/resume checkpoint. The application saves a draft and the human
uses normal approval routes later. Invalid structured output may return to strategy
under `MAX_STRUCTURED_OUTPUT_RETRIES`; graph steps are capped by `MAX_GRAPH_STEPS`.
Authorization, provider timeout and other terminal failures are not arbitrary
structured-output retries.

Analysis graph: `load_campaign_metrics -> analyze_performance -> validate_grounding`.
Insufficient evidence can finish with deterministic insufficient-data advice before
a model call. Otherwise schema validation, evidence IDs, signal/cause/recommendation
allowlists, budgets and caveats constrain the result. Diagnosis is advisory only.
The [analysis graph](../../src/marketing_ai/ai/graphs/campaign_analysis.py) tracks
retry usage and uncertain cost; that does not repair proposal accounting findings.

All token/deadline/step/retry/instruction/cost bounds are named Settings values.
Do not hard-code a wider allowance in a prompt or make a prompt exception authoritative.
Proposal and analysis input bounding differ (minimized context and conservative byte
bounds versus a tokenizer); do not advertise perfect tokenizer-level truncation of
all context. Tokenizer/provider compatibility needs real integration acceptance.

## Changing a prompt safely

1. State the specific behavioral defect and capture a sanitized fixture that fails
   under the current version. Keep resource ownership and numeric values in typed
   fixture/context inputs, not copied business-limit literals.
2. Review the prompt, context projection, graph edges, schema and deterministic
   validator together. An extra output field is an API/storage change, not merely
   wording. An instruction asking for extra tools never creates permission.
3. Increment the affected `PROMPT_VERSION`; preserve historical rows and their
   original version/model/usage. Do not rewrite old output as if it came from the
   revised prompt. Update the version table here and recorded evaluation inventory.
4. Run the [evaluation suites](evaluation.md), prompt-injection/tool-permission,
   API/replay and cost-failure checks. Review each changed case semantically.
5. Have an engineer/mentor review the source and evidence, including failures and
   provider-model/tariff compatibility. Never publish raw private prompts as artifacts.
6. Package the prompt in the same immutable application candidate; run protected
   staging and promote the exact tested digest only when all release gates pass.

A useful prompt change record contains source SHA, prompt/schema version, model
identifier returned by the provider, configured tariff version, Settings policy
version/context digest where available, fixture IDs, case outcomes and reviewer.
This is review metadata; P24 introduces no new runtime registry or persistence fields.
Production security/financial defects remain blocking even if this record is complete.

## Model/tariff configuration and rollback

`OPENAI_ENABLED` remains disabled until the protected key, explicit `OPENAI_MODEL`,
MAD-centime input/output tariffs and `LLM_COST_TARIFF_VERSION` are owner-approved
and cost controls pass real concurrency/failure acceptance. Optional reasoning
effort must be compatible with that model. A model identifier does not supply an
exchange-rate assumption, price or entitlement. Missing required provider inputs
fail clearly; do not install a free/test fallback into a production composition.

Rollback uses the previous reviewed application digest and compatible schema,
not editing a running prompt or resetting SQL reservations. Disabling AI leaves
ordinary supported reads available, subject to DB/Redis health. Inspect saved
request/operation/version evidence privately; do not re-run a paid ambiguous request
with a new key just to obtain a nicer answer. [Incident response](../runbooks/incident-index.md)
records provider/cost containment and reopening proof.
