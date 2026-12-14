Validation: P17 — AI campaign diagnosis and evidence-based recommendations

Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS

Reviewed on 2026-10-05 against the supplied P17 implementation, testing and validation prompts, PROJECT_CONTEXT.md, and BUSINESS_CONSTANTS.md. This is a local implementation gate, not approval of a live model provider or production launch.

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| No recommendation can execute an action | The graph supplies no tools; API returns executable=false; only analysis and list routes exist; sensitive suggestions require approval; tool/targeting/false-approval attacks produce no advice. |
| Insufficient evidence stays explicit | Young, unpublished, incomplete, low-confidence or attribution-missing cases persist INSUFFICIENT_DATA with LOW confidence, no recommendations and no provider call. |
| Advice cites machine facts | The validator requires each evidence ID/value/unit/status/reason and exact ratio components to match the source context. |
| Required evaluation cases exist | Good and losing campaigns, stock risk, high returns, mixed Meta/delivered results, prompt injection, fake benchmarks, fabricated values and targeting are covered. |

## Architecture, persistence and performance

The application builds an allowlisted numeric DiagnosisContext from seller-scoped P16 analytics and optionally verified stock/margin reads. It sends no product free text, customer/order rows, instructions, credentials or seller identity to the model. A deterministic classifier runs first; LangGraph has an empty tool registry, configured bounds, strict parsing and post-validation.

Migration 0009 uses a composite seller/campaign foreign key, a unique seller/idempotency key, state/usage checks and scoped indexes. Disposable PostgreSQL tests verify migration state, durable evidence/result, same-key concurrency, daily quota serialization, tenant scope and provider-failure accounting. Routes require ads.read; POST also requires ads.manage. There is no advertising mutation endpoint.

The PostgreSQL advisory transaction lock covers the short daily reservation. The application commits before calling the provider, then finalizes the row under its own transaction. This avoids holding SQL locks during model latency while preserving the daily allowance. Evidence snapshots and model/prompt versions explain the result. The current campaign fingerprint is checked again before storing advice.

Provider request success/failure and latency use bounded outcome labels. Lifecycle logs omit prompt/output text, seller/actor IDs and raw provider exceptions. No raw external payload is returned. No per-campaign queries are performed by the diagnosis graph.

## Conditional test cases

| Case | Applicability and evidence |
|---|---|
| Budget/stock boundaries | Applicable to suggestions: configured limits, cooldown, seller total, increase step, stock, margin and active state are checked. No route mutates these values. |
| Seller instruction and injection | No instruction field is accepted. Extra input keys fail. Malicious product text is discarded before graph input and exercised by the contract test. |
| Expired Meta credentials | Relevant only to the existing P08/P15 read path; prior suites remain regression evidence. P17 adds no token path. |
| Admin capability | No admin route is added; explicit seller read/manage permissions are tested. |
| Redis availability | P17 budgets and results are PostgreSQL-authoritative; Redis is not used. Existing real-Redis regression remains separately exercised. |
| Stale/concurrent state | Seller-owned campaign facts are re-read after model work; fingerprint change conflicts without advice. Real SQL tests verify idempotency and reservation concurrency. |
| Abrupt process termination | Synchronous P17 has no worker; cancellation is recorded, but hard process death can leave RUNNING. There is no stale-run recovery task in this phase. |

## Deployment limit

The code defines a StructuredLlmProvider port but create_app does not configure a production implementation. Without an injected trusted provider, complete-data diagnosis fails safely. A live rollout also needs provider-specific timeout/billing validation and real source-data privacy/quality acceptance. The controlled AI evaluations test local policy behavior; they do not claim broad live-model quality.

## Command results

| Command | Result |
|---|---|
| uv run --locked ruff check . | PASS |
| uv run --locked ruff format --check . | PASS |
| uv run --locked mypy src tests | PASS |
| P17 unit, semantic evaluation and API tests | 64 passed |
| P17 recommendation repository integration | 6 passed on disposable PostgreSQL |
| Full default regression | PASS: 684 passed, 65 deselected |
| Full container regression | PASS: 5 passed, 744 deselected |
