# AI evaluation and acceptance

## Document responsibility

This guide defines how developers test structured proposal/diagnosis/assistant
behavior and distinguish deterministic evidence from a real model experiment.
It does not set new pass-rate thresholds or authorize billed calls. It depends on
[prompt management](prompt-management.md), [tool permissions](tool-permissions.md),
[binding limits](../../BUSINESS_CONSTANTS.md) and existing suites. Interns/mentors and
AI/backend reviewers use it; [P24 checks](../../tests/test_p24_documentation.py)
verify referenced test paths and commands.

## Existing evaluation inventory

| Suite | What it proves |
|---|---|
| [proposal evaluations](../../tests/ai_evals/test_campaign_proposal_eval.py) | valid structured campaign constraints and rejected unsafe output using a synthetic provider |
| [analysis evaluations](../../tests/ai_evals/test_campaign_analysis_eval.py) | evidence-grounded diagnosis, caveats, permitted recommendations and insufficient-data paths |
| [assistant intent evaluations](../../tests/ai_evals/test_assistant_intents.py) | exactly one allowlisted action per typed intent; no model-selected financial tool |
| [proposal graph units](../../tests/unit/ai/test_campaign_creation_graph.py) | graph termination, provider failures and retry clearing |
| [analysis units](../../tests/unit/ai/test_campaign_analysis.py) | structured retries, aggregate usage, insufficient evidence and safe failures |
| [prompt injection](../../tests/security/ai/test_prompt_injection.py) | hostile content cannot override fixed proposal constraints |
| [assistant tool permissions](../../tests/security/ai/test_assistant_tool_permissions.py) | unauthorized intents/actions/history cannot widen capability |

These tests use typed provider doubles and synthetic data. They demonstrate graph,
validator and permission behavior for those cases, not hosted-model ad quality,
provider delivery, production safety or comprehensive prompt-injection resistance.
No live LLM was invoked for P24. There is no owner-approved numeric model-quality
acceptance threshold, hidden benchmark score, or claim of measured uplift.

## Run the available checks

From the repository root after `uv sync --locked`:

```bash
uv run --locked pytest -q tests/ai_evals tests/unit/ai
uv run --locked pytest -q tests/security/ai
uv run --locked pytest -q tests/api/test_assistant_sse.py tests/api/test_recommendations.py tests/api/test_campaign_proposals.py
uv run --locked pytest -q -m database tests/integration/recommendations tests/integration/assistant
```

The last command creates an isolated real PostgreSQL through the existing fixture.
It requires Docker but no seller provider credentials. Current full-suite collection
and absent CLI failures are in [readiness](../architecture/production-readiness.md);
these explicit directory selections do not certify that the full suite passes.
There are only `database` and `container` markers in pyproject. Security/AI are
selected by directory, never an invented `-m ai` or `-m security` marker.

## Fixture design and semantic review

Cover a normal eligible product/creative, each deterministic denial, insufficient
stock/margin/sample, foreign references, empty/oversized text, missing facts and
stale observations. Derive values below/at/above limits from named Settings or
policy inputs. Do not copy approved numeric limits into an independent test policy.
Test actual validators, not a mock returning the expected business decision.

Hostile cases should include seller/product instructions to change budget/currency,
claim approval, ask for tokens, target another seller, invent evidence or publish
immediately. Diagnosis cases should include contradictory returned-order accounting,
zero spend, incomplete COGS/attribution, low denominator confidence and young
campaigns. Require missing/insufficient-data reasons and appropriate caveats rather
than invented certainty. Review headline/copy policy and provider category requirements
with the product owner; a schema-valid headline can still be unacceptable copy.

Test provider timeout/unavailable/rate-limit/malformed usage and malformed JSON,
strict extra fields, over-limit token output, retries, step exhaustion and cancellation.
An error must not become a granted approval or an external call. Preserve saved usage,
reservations and ambiguity. Same-key replay must avoid duplicate logical tool/model
work; another key cannot bypass daily limits. Cost-admission races and failed proposal
attempt charging need dedicated real acceptance because D02/D03 are unresolved.

## A reproducible evaluation record

Record each fixture ID, versioned input digest, prompt/schema/source revision,
configured model/tariff, observed structured result or safe error, expected invariant,
actual outcome and reviewer. Separate proposal, analysis and assistant results.
Keep token/cost/latency evidence with its provenance; failure attempts count in billed
acceptance even when no successful draft is saved. Distinguish a missing receipt or
unreported charge from a measured zero cost. Store private evidence securely and
share a sanitized record; never attach customer orders, access tokens or complete
sensitive prompt payloads to a public PR.

For hosted experiments, obtain authorization for billed requests and an approved
model/tariff, use owned synthetic resources through the normal application port,
retain the same-key receipt and honor configured limits. There are currently no
real platform commerce/Meta inputs or approved provider tariff, so this stage is
BLOCKED. Do not fill a benchmark with mock results labeled LIVE.

## Gate and regression workflow

A prompt/schema change must have a failing-before/passing-after case and no new
permission, policy, grounding, replay or cost regression. A reviewer assesses changed
cases individually. Do not add an arbitrary quality percentage or weaken constraints
to get a score. If a new numeric acceptance threshold is needed, obtain its owner
value in BUSINESS_CONSTANTS/typed configuration before using it.

Run locked lint/type/default regressions plus the focused suites above and relevant
DB/container suites. Report command selections and failures explicitly. Preserve the
[rejected real backend acceptance](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md):
its financial failures are not erased by deterministic AI evaluations or healthy
containers. No next production gate is approved until the
[readiness checklist](../architecture/production-readiness.md) is closed with evidence.
