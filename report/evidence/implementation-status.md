# Implementation and evidence matrix

The phase title identifies the scope examined. Verified applies to the stated local slice. External acceptance remains separate. Tests are locators and their execution is recorded in test-results.md.

| Requirement | Feature | Source files | Implementation status | Tests | Runtime verification |
|---|---|---|---|---|---|
| P00 | Documentation baseline | `docs/adr/ADR-001-modular-monolith.md` | Implemented and verified | tests/test_p00_documentation.py | documentation assertions |
| P01 | Locked project | `pyproject.toml` | Implemented and verified | tests/unit/test_foundation.py | lint and tests |
| P02 | Startup and errors | `src/marketing_ai/core/config.py` | Implemented and verified | tests/api/test_health.py | readiness |
| P03 | PostgreSQL | `src/marketing_ai/infrastructure/database/session.py` | Implemented and verified | tests/integration/database/test_migrations.py | migrations and durable read |
| P04 | Identity and tenancy | `src/marketing_ai/api/dependencies.py` | Partially implemented | tests/security/test_tenant_isolation.py | local role enforcement, host pending |
| P05 | Domain rules | `src/marketing_ai/domain/advertising/policies.py` | Implemented and verified | tests/unit/domain/test_policies.py | policy cases |
| P06 | Commerce adapters | `src/marketing_ai/application/context/product_context.py` | Partially implemented | tests/contract/internal/test_catalog_contract.py | synthetic HTTP only |
| P07 | OAuth and vault | `src/marketing_ai/application/meta/connect.py` | Partially implemented | tests/api/test_meta_connection_api.py | simulated connection, external exchange missing |
| P08 | Meta reads | `src/marketing_ai/infrastructure/integrations/meta/graph_reads.py` | Partially implemented | tests/contract/meta/test_graph_reads.py | HTTP doubles, no live account |
| P09 | Base draft | `src/marketing_ai/application/proposals/create_draft.py` | Implemented and verified | tests/api/test_campaign_proposals.py | API fixtures |
| P10 | Generation | `src/marketing_ai/ai/graphs/campaign_creation.py` | Partially implemented | tests/ai_evals/test_campaign_proposal_eval.py | template model, cost race |
| P11 | Exact review | `src/marketing_ai/application/proposals/request_approval.py` | Partially implemented | tests/security/test_approval_tampering.py | SQL decisions, no native interrupt |
| P12 | Publication | `src/marketing_ai/application/campaigns/publish.py` | Partially implemented | tests/api/test_publish_campaign.py | simulated provider |
| P13 | Recovery | `src/marketing_ai/application/campaigns/reconcile.py` | Partially implemented | tests/integration/campaigns/test_reconciliation.py | helper and fixtures, schedule gap |
| P14 | Campaign actions | `src/marketing_ai/api/v1/campaigns.py` | Partially implemented | tests/api/test_campaigns.py | list and detail, action controls incomplete |
| P15 | Background synchronization | `src/marketing_ai/workers/campaign_sync.py` | Partially implemented | tests/integration/workers/test_campaign_sync.py | local worker health, fixture sync |
| P16 | Profitability | `src/marketing_ai/domain/advertising/analytics.py` | Implemented and verified | tests/unit/analytics/test_profitability.py | fixture cohort |
| P17 | Diagnosis | `src/marketing_ai/ai/graphs/campaign_analysis.py` | Partially implemented | tests/ai_evals/test_campaign_analysis_eval.py | fixture grounding |
| P18 | Assistant and SSE | `src/marketing_ai/application/assistant/send_message.py` | Implemented and verified | tests/api/test_assistant_sse.py | local operation |
| P19 | Audit, control, feed | `src/marketing_ai/application/admin/controls.py` | Implemented and verified | tests/api/test_admin_controls.py | isolated checks only |
| P20 | Security | `src/marketing_ai/security/rate_limit.py` | Partially implemented | tests/security/test_rate_limits.py | local checks, external hardening pending |
| P21 | Telemetry | `src/marketing_ai/core/telemetry.py` | Partially implemented | tests/integration/observability/test_trace_propagation.py | test exporters only |
| P22 | Delivery | `.github/workflows/ci.yml` | Partially implemented | tests/integration/deployment/test_release_gates.py | no staging promotion |
| P23 | Recovery objectives | `src/marketing_ai/operations/recovery.py` | Partially implemented | tests/dr/test_restore_procedure.py | local tests, managed restore pending |
| P24 | Documentation | `docs/architecture/overview.md` | Implemented and verified | tests/test_p24_documentation.py | link and contract assertions |
| P25 | Conversion events | `PROJECT_CONTEXT.md` | Planned | — | roadmap only |
| P26 | Recommendation rule engine | `PROJECT_CONTEXT.md` | Planned | — | roadmap only |
| P27 | Temporal workflows | `PROJECT_CONTEXT.md` | Planned | — | roadmap only |
| P28 | Additional ad networks | `PROJECT_CONTEXT.md` | Planned | — | roadmap only |
| Host exchange | Production OAuth callback | src/marketing_ai/api/v1/meta_connections.py | Not implemented | — | External handoff required |
