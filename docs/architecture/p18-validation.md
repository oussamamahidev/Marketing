Validation: P18 — Seller assistant threads and constrained SSE

Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS

Reviewed on 2026-10-05 against the supplied P18 implementation/testing/validation prompts, PROJECT_CONTEXT.md and BUSINESS_CONSTANTS.md. Results below are a local implementation gate; deployment-specific model billing and proxy acceptance are separate prerequisites.

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| SSE disconnect preserves admitted work | Real ASGI disconnect after status, blocked capability, same-key pending replay, then single durable completion. Shielded task and lifespan tracking use fresh units of work. |
| No direct Meta mutation capability | Fixed four-method action port; proposal calls P10 generation only; raw tool/authority fields fail; financial text cannot approve or publish. |
| Thread IDOR | Scoped thread/operation/message SQL, composite tenant foreign keys, foreign/admin tests and default HTTP composition against PostgreSQL. |
| Bounded context | Configured text/byte/token ceilings; current typed command only; old text is display history, never system authority; bounded message pruning and fixed thread expiry. |

## Architecture and reliability

SQL admission commits before task dispatch. Seller advisory locks serialize minute/day/cost admission. Seller/key uniqueness and a canonical input digest govern replay/conflict. Running receipts are observed without redispatch across separate senders/processes. Provider work and application capability execution hold no assistant SQL lock.

SSE emits controlled event names, stable operation/frame IDs and request IDs. Pre-stream failures use canonical HTTP errors; dispatched failures use canonical error events and durable failed receipts. Results are explicitly non-executable. Total transport lifetime includes slow socket sends. Centralized settings reject a stream deadline that cannot fit within thread retention before serving requests. Closing the observer preserves its shielded task.

Three tables separate expiring thread ownership, compact operation receipts and bounded display messages. Text pruning does not destroy replay identity. Bounded skip-locked maintenance deletes expired threads and cascades their dependents. Existing Celery maintenance cadence and retry settings are reused; no invented business values or new packages were added.

The application uses narrow ports. HTTP composition reuses P14/P16/P17 reads and P10 generation. No financial decision or arbitrary provider tool is added. Logs omit seller text, credentials and seller/actor IDs; assistant metrics use fixed intent/outcome labels. SQL indexes cover quota/history/expiry access.

## Edge cases and applicability

| Case | Outcome / applicability |
|---|---|
| Missing, foreign or expired references | Scoped not-found; no foreign facts returned. |
| Duplicate/concurrent request | One new receipt/dispatch; identical retry observes state/result; changed input conflicts. |
| Stale thread | Refuse new work whose deadline cannot fit before expiry; expired lookups fail. |
| Timeout, dependency failure, malformed result | Controlled failed receipt/error; no unsafe output; uncertain model allowance retained. |
| Admission commit failure | No task dispatched; SQL remains authoritative on retry. |
| Completion SQL failure or hard process death | Receipt may remain running. Never automatically redispatched; inspect the operation and P10 key before recovery. |
| Financial budget/stock boundaries | P10 deterministic generation policy remains authoritative; P18 performs no Meta financial mutation. Existing policy suites are regression evidence. |
| Expired provider credentials | P18 reads persisted facts and adds no Meta token path; P10 commerce/provider failure remains a safe dependency error. |
| Redis failure | Live assistant admission/history/results use PostgreSQL. Redis affects retention scheduling only. Existing worker/Redis suites remain regression evidence. |
| Admin capability | No admin assistant route; platform-admin flag alone does not grant advertising permissions or foreign ownership. |

## Deployment prerequisites and limits

Default read capabilities work with PostgreSQL without an LLM. AI proposals require a trusted provider/context loader and authorized commerce service composition; the default app does not select a production provider. Tests use controlled provider/internal service ports, including the real P10 graph and SQL persistence.

Physical cleanup of inactive expired data requires the retention worker/Beat; request activity also performs scoped cleanup. P18 does not add automatic crash recovery or redispatch of unresolved receipts. Its seller-wide assistant quota ledger uses the approved limits; existing P10/P17 accounting remains in place. A unified cross-endpoint provider invoice cap and provider-specific billing/timeout acceptance are not claimed.

## Verification results

| Check | Result |
|---|---|
| Ruff lint/format and strict mypy | PASS |
| P18 focused API/security/intent cases | 52 passed |
| P18 disposable PostgreSQL cases | 9 passed |
| Full default regression | PASS: 737 passed, 74 deselected |
| Full PostgreSQL regression | PASS: 69 passed, 742 deselected |
| Container regression | PASS: 5 passed, 806 deselected |
| Documentation links and format | PASS: 53 document contracts; 24 learning sections, 12 answered questions, 6 Bash blocks syntax checked |
