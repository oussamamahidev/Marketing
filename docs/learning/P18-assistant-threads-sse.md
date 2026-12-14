# P18 — Seller Assistant Threads and SSE

Read [the project guide](PROJECT_GUIDE.md), [P10 proposal generation](P10-ai-campaign-proposals.md) and [P17 diagnosis](P17-campaign-diagnosis-recommendations.md) first. This chapter describes actual P18 behavior. [The validation report](../architecture/p18-validation.md) records the verification evidence.

## 1. What We Built

P18 adds an authenticated assistant surface over four existing application capabilities. A request chooses an explicit intent and supplies typed resource identifiers. The service records a durable message receipt, executes the selected capability, and streams status plus a safe result through Server-Sent Events (SSE).

| Intent | Existing capability | Permission | Result event |
|---|---|---|---|
| `explain_campaign` | `GetCampaign` | `ads.read` | `text` |
| `inspect_metrics` | `GetCampaignAnalytics` | `ads.read` | `text` |
| `list_recommendations` | `ListRecommendations` | `ads.read` | `recommendation_ready` |
| `start_proposal` | `GenerateAiProposal` and the P10 graph | `ads.read` and `ads.manage` | `proposal_ready` |

The first three intents return deterministic explanations and selected stored facts. The proposal intent uses the existing model workflow. Its result is an unpublished draft. Requesting approval, deciding approval, publishing, changing budget, pausing and resuming remain explicit authorized workflows.

The API has four routes: create a thread, inspect its bounded history, send a message with SSE, and inspect an operation receipt. SSE is an observation channel. PostgreSQL holds the durable authority.

## 2. Objectives of This Phase

Understand how a conversational interface can reuse authorized business operations without granting text authority. Implement tenant isolation for every thread, message and operation reference; predictable event framing; bounded text/history; deterministic intent selection; serialized per-seller admission; and replay without duplicate work.

Learn to separate the lifetime of an HTTP connection from the lifetime of committed application work. A seller closing a tab cannot withdraw a database receipt that has already committed. Reconnecting must inspect that receipt rather than submit a new logical operation.

## 3. Files Created

| File | Responsibility |
|---|---|
| [assistant models](../../src/marketing_ai/infrastructure/database/models/assistant.py) | Thread, operation and message tables with relational tenant constraints |
| [assistant repository](../../src/marketing_ai/infrastructure/database/repositories/assistant.py) | Scoped SQL, quota admission, replay and text pruning |
| [contracts](../../src/marketing_ai/application/assistant/contracts.py) | Immutable records, limits and unit-of-work ports |
| [intent router](../../src/marketing_ai/application/assistant/router.py) | Fixed intents and permission checks |
| [send message](../../src/marketing_ai/application/assistant/send_message.py) | Commit receipt, start bounded task, persist result and track shutdown |
| [get thread](../../src/marketing_ai/application/assistant/get_thread.py) | Creation and scoped thread/receipt reads |
| [HTTP and SSE](../../src/marketing_ai/api/v1/assistant.py) | Parse/authorize, compose existing services, map results and frame events |
| [schemas](../../src/marketing_ai/api/schemas/assistant.py) | Reject unsupported authority/tool fields and inconsistent intent parameters |
| [migration](../../migrations/versions/0010_create_assistant_threads.py) | Explicit creation of the three tables, constraints and indexes |
| [retention task](../../src/marketing_ai/workers/assistant_retention.py) | Bounded deletion of expired data using existing Celery maintenance |
| [HTTP tests](../../tests/api/test_assistant_sse.py) | Events, authentication, replay, disconnect and safe failure |
| [permission tests](../../tests/security/ai/test_assistant_tool_permissions.py) | Injection, raw tools, roles and financial authority |
| [intent evaluations](../../tests/ai_evals/test_assistant_intents.py) | Approved routing and context/token/stream limits |
| [PostgreSQL tests](../../tests/integration/assistant/test_repository.py) | SQL tenancy, concurrency, quotas, pruning, expiry and real composition |
| [maintenance tests](../../tests/integration/workers/test_assistant_retention.py) | Beat cadence and bounded follow-up dispatch |

The package initializer and [controlled test ports](../../tests/support/assistant.py) support these modules. SQL guarantees are tested with real PostgreSQL, independently of the in-memory HTTP test ports.

## 4. Files Modified

The API router registers P18. Alembic imports the new models. Lifespan waits for tracked assistant work before disposing the database pool. P10's composition factory now has a reusable helper that accepts the trusted provider/context dependencies without retaining an authenticated HTTP request.

Celery registers the retention task and its schedule. The safe logging allowlist recognizes controlled assistant events. Existing route/table inventory assertions include the added endpoints/tables while preserving earlier entries.

Centralized settings validation also rejects an SSE deadline that cannot fit within thread retention before serving requests. No new dependency or business constant was introduced. Documentation navigation now covers P00–P18; future roadmap items start with P19.

## 5. Architecture Explanation

```mermaid
flowchart TD
    Browser[Verified seller request] --> API[Strict intent and parameters]
    API --> Sender[SendMessage application service]
    Sender --> SQL[(PostgreSQL receipt and quotas)]
    Sender --> Task[Tracked bounded application task]
    Task --> Router[Fixed permission checked intent router]
    Router --> Reads[Owned campaign analytics recommendation use cases]
    Router --> Proposal[P10 proposal use case and LangGraph]
    Proposal --> Provider[Trusted structured LLM provider]
    Task --> SQL
    API --> SSE[Bounded SSE observation]
    SSE -. shielded wait .-> Task
    Beat[Existing Celery Beat maintenance] --> Purge[Bounded expired thread deletion]
    Purge --> SQL
```

The application depends on repository/action protocols. Infrastructure implements SQL. HTTP composition connects the existing use cases to the narrow action port. An assistant message never obtains a Meta gateway or arbitrary MCP registry.

The graph used for proposals retains P10's authorized context, fixed read capabilities, structured output and deterministic validation. Adding the assistant does not alter approval or publication authority.

## 6. Request / Data Flow

1. Verify the platform identity and require `ads.read`.
2. Parse a known intent and its matching typed arguments. Reject extra fields.
3. Require `ads.manage` for a proposal, then validate text and input allowance.
4. Open a fresh unit of work; serialize admission under the seller's SQL advisory lock.
5. Prove ownership and lifetime of the thread. Look up the seller-scoped idempotency key.
6. Replay an identical receipt, conflict on changed input, or reserve a new operation under rate/daily/cost ceilings.
7. Persist the user message, prune old display text and commit the receipt.
8. Start one bounded application task. For proposals, derive the P10 key from the operation UUID internally.
9. Stream `status`; wait with a shield that protects the task from stream cancellation.
10. Execute one approved capability, persist its safe result/failure in a new unit of work, then emit the result/error and `done`.

Another HTTP process can observe a running receipt through SQL. It does not need access to the original process's task and does not dispatch it again.

## 7. Theory You Need to Understand

**SSE:** a one-way HTTP stream with `text/event-stream`. Each event is separated by a blank line and has `event:`, `id:` and `data:` fields. JSON in `data:` gives the frontend a structured contract. `curl -N` disables client output buffering.

**HTTP status after headers:** authentication, validation, missing thread, conflicts and admission limits fail before SSE starts and use canonical HTTP errors. A failure during dispatched work arrives as an `error` event. A `200` stream can contain a failed operation; inspect its event data.

**Connection lifetime versus operation lifetime:** cancelling an SSE observer should not cancel the already-admitted task. `asyncio.shield` protects the task during the observer's wait. The response also bounds the entire transport call, including slow socket sends.

**Durable idempotency:** a process-local dictionary cannot coordinate multiple HTTP workers or restarts. SQL stores the key, digest, state and result. The key identifies one logical message; the digest checks that a retry contains the same thread/arguments/text.

**SQL advisory locks:** a seller-derived lock serializes short quota checks and receipt changes. It is released by transaction completion. The model/provider wait happens after the admission commit, so no SQL lock spans model latency.

**Untrusted history:** storing a user's message does not promote it into a system instruction. Here, older messages are display history. The router uses the current explicit intent and typed arguments. Current proposal text enters only P10's existing untrusted instruction channel.

**TTL and physical cleanup:** expiry makes a resource inaccessible. Scheduled deletion removes its physical rows. These are separate guarantees. The worker must be running for prompt deletion of abandoned expired threads; seller activity also performs scoped cleanup.

## 8. Practical Implementation Explanation

`AssistantIntentRouter.authorize` rejects unknown intent types, checks the principal's real permissions and validates required parameter combinations. Its dispatch branches are fixed in code. There is no prompt-selected tool name, system prompt field, or approval flag.

`SendMessage.prepare` serializes the typed command deterministically and hashes it with the thread ID. It checks the configured character limit and a conservative byte allowance derived from the input-token ceiling. It reserves and commits the receipt before creating a tracked task.

`_execute` calls the router under the configured deadline. It checks the expected result event, declared token/cost usage and bounded JSON size. Failure codes are controlled values. A failed proposal retains its remaining cost reservation conservatively because the model/provider charge may be uncertain. Successful completion replaces that allowance with known usage.

`ComposedAssistantActions` uses fresh database sessions for each existing capability. P10 composition obtains configured commerce readers and the trusted app-state provider/context loader. Default read intents work without a model provider; generating an AI proposal requires its real dependencies.

## 9. Important Classes, Functions, Interfaces, and Schemas

| Symbol | Learn this |
|---|---|
| `AssistantCommand` | Explicit intent and current typed references; no history authority |
| `AssistantActions` | Four narrow approved methods, no write gateway |
| `AssistantLimits` | All ceilings supplied from centralized settings |
| `AssistantOperation` | Durable admission/result state with replay identity |
| `AssistantUnitOfWork` | Repository plus explicit application-controlled commit |
| `SendMessage.prepare` | Authorize, reserve, commit, then dispatch once |
| `SendMessage.close` | Wait for admitted tasks before pool shutdown |
| `GetThread` | Owned creation, bounded history and receipt lookup |
| `SendMessageBody` | Strict extra-field rejection and matching intent parameters |
| `AssistantEvent` | Stable event type, operation ID, request ID and selected data |
| `BoundedSseResponse` | Total stream lifetime, including transport backpressure |
| `purge_expired` | Bounded, idempotent SQL cleanup with skip-locked batching |

## 10. Database Changes

Migration head is `0010_assistant_threads`. App startup does not run migrations.

| Table | Durable meaning |
|---|---|
| `assistant_threads` | Seller identity, creation time and fixed expiry |
| `assistant_operations` | Actor, thread, seller/key uniqueness, digest, intent, state, admission time, usage allowance, result or safe failure code |
| `assistant_messages` | Bounded user/assistant display text associated with an operation |

Composite foreign keys prevent an operation from naming another seller's thread and a message from naming another seller/thread's operation. Unique seller/key receipts prevent duplicate logical messages. Unique operation/role messages prevent duplicate completion text. State checks reject completed rows without results and failures without codes.

Indexes support seller/time quota reads, owned chronological history and expiry scans. Messages are pruned to `MAX_PAGE_SIZE` total entries per thread. Compact operation receipts remain for replay while that thread lives. The fixed TTL plus per-seller admission ceilings bounds receipt accumulation.

Expired threads and their dependent rows are deleted by cascade. Current UTC-day receipts are retained until the next day if a deployment chooses a shorter TTL, preserving daily quota accounting. New work is rejected when the remaining thread lifetime cannot fit the operation deadline.

## 11. API Changes

| Route | Contract |
|---|---|
| `POST /api/v1/assistant/threads` | Authenticated `ads.read`, returns thread identity/expiry with 201 |
| `GET /api/v1/assistant/threads/{thread_id}` | Owned, unexpired thread plus bounded chronological history |
| `POST /api/v1/assistant/threads/{thread_id}/messages` | Explicit intent, text and matching references; requires `Idempotency-Key`; returns SSE |
| `GET /api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | Owned receipt/result for polling after disconnect or a running replay |

The stream emits `status`, then `text`, `proposal_ready`, `recommendation_ready` or `error`, then `done` when the observer reaches completion. A deadline/disconnect can terminate transport before `done`; poll the receipt. A replayed running receipt emits `done` with `poll_required: true` without dispatching again.

Event IDs use operation UUID and frame sequence. Clients deduplicate repeated event IDs. Browser native `EventSource` makes GET requests; the message endpoint uses POST, so the frontend should use fetch/ReadableStream or a suitable POST SSE client. Reconnect by repeating the identical POST and key, or by polling. `Last-Event-ID` does not replace ownership checks or the idempotency key.

Responses expose no seller ID, actor ID, raw credential or request digest. Results include `executable: false`. The proposal result marks `approval_required: true`; that marker does not grant or record approval.

## 12. Security Considerations

Every resource lookup includes the verified seller ID. A foreign thread/operation and an absent one produce the same scoped not-found behavior. A platform-admin flag does not bypass seller ownership or advertising permissions.

Fields such as `tool`, `tools`, `seller_id`, `permissions`, `approved`, `system_prompt` and `conversation_summary` are rejected. Text saying “approve and publish” cannot change the selected intent or invoke financial endpoints. UI code must render display strings as text, not executable HTML.

The action adapter has no Meta mutation gateway. Current proposal instructions remain untrusted inside P10. Older text is never inserted into a system prompt or summarized as trusted authority. Logs omit text, raw outputs, tokens and seller/actor IDs. Metrics use fixed intent/outcome labels.

## 13. Error Handling

| Situation | Behavior |
|---|---|
| Missing/invalid identity | Canonical 401 before streaming |
| Missing read/manage permission | Canonical 403 before admission |
| Malformed input, unsupported field or oversized text | Canonical 422 |
| Foreign/missing/expired thread or operation | Canonical scoped 404 |
| Changed input under a reused key or insufficient remaining thread lifetime | Canonical 409 |
| Per-seller minute/day admission ceiling | Canonical 429 |
| Exhausted model cost allowance | Canonical AI budget error with 429 |
| SQL admission unavailable | Canonical 503; no new task is dispatched |
| Dependency/timeout/invalid result during work | Persist safe failed receipt and emit canonical SSE error |
| Result persistence fails after capability work | Emit a safe dependency error; durable receipt may remain running and must be inspected |
| Observer deadline/disconnect | Task stays tracked; receipt remains the source for polling/replay |

A running receipt means no final durable result has been recorded. It is not proof that a process is still executing. A hard process death can leave that receipt running. P18 does not automatically redispatch it: investigate the operation and, for a proposal, its internally derived P10 key before deciding recovery. A draft may have committed before receipt finalization failed.

## 14. Testing Strategy

HTTP tests use real identity verification, schemas, application sender/router, event framing and controlled action/repository ports. A direct ASGI disconnect test closes the stream while the action is blocked and proves a retry sees the same running receipt; releasing the action completes it once.

Security tests attempt raw tool/authority fields, financial text, platform-admin bypass and roles that can read/approve but cannot manage proposals. Intent evaluations test all approved branches, unknown/mismatched inputs, character/token limits, malformed results, and both observer and total transport deadlines.

Disposable PostgreSQL tests verify migration/metadata agreement, composite tenant constraints, same-key concurrency across separate senders, durable replay, minute/day/cost boundaries, history pruning independent of receipt retention, expiry cascades, bounded cleanup, and thread creation ceilings.

The real composition tests run HTTP against PostgreSQL without dependency overrides for read intents, and run P10's real graph/application/repository through the assistant with controlled external ports. They verify an unpublished draft and one provider request. Live provider quality/billing and production reverse-proxy behavior need deployment-specific acceptance.

## 15. Commands Used

Run commands from the actual repository with its locked environment:

```bash
cd /home/oussama/Documents/marketing_ai
uv sync --locked
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked mypy src tests
uv run --locked pytest -q
uv run --locked pytest -q -m database tests/integration/assistant/test_repository.py
uv run --locked pytest -q -m database
uv run --locked pytest -q -m container
```

Database/container selections require Docker and provision isolated resources. They do not read or reset your real Compose database. See [validation](../architecture/p18-validation.md) for the observed results.

## 16. How to Test It Manually

**A. Start the real local stack and migrate it.** Keep existing volumes; run:

```bash
cd /home/oussama/Documents/marketing_ai
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app up -d --build --wait postgres redis app
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic upgrade head
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec app alembic current
curl -i http://127.0.0.1:8000/health/ready
```

Expect the P18 migration head and successful mandatory readiness. The local development overlay owns the local identity/database values. Use [walkthrough step 5](MANUAL_WALKTHROUGH.md#5-create-a-local-only-development-identity) to create/export `TOKEN` with the appropriate role. For real platform identities, use the platform identity flow.

**B. Create and inspect an owned thread.**

```bash
THREAD_JSON=$(curl -fsS -X POST http://127.0.0.1:8000/api/v1/assistant/threads -H "Authorization: Bearer $TOKEN")
THREAD_ID=$(printf '%s' "$THREAD_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin)["thread_id"])')
curl -i "http://127.0.0.1:8000/api/v1/assistant/threads/$THREAD_ID" -H "Authorization: Bearer $TOKEN"
```

Expect a thread/expiry and an initially empty message list. Repeat without authorization: expect 401. Use another seller's valid identity: expect 404 for the first seller's thread.

**C. Explain a real campaign belonging to that identity's seller.** Select the ID from the existing campaign-list API; substitute it below. An empty database has no campaign to explain.

```bash
export CAMPAIGN_ID='<YOUR_OWN_CAMPAIGN_UUID>'
curl -N -D /tmp/assistant-response-headers.txt -X POST "http://127.0.0.1:8000/api/v1/assistant/threads/$THREAD_ID/messages" \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: assistant-explain-demo' \
  --data "{\"intent\":\"explain_campaign\",\"text\":\"Explain campaign status\",\"campaign_id\":\"$CAMPAIGN_ID\"}"
```

Expect `status`, `text` and `done`; the result is non-executable. Campaign state remains unchanged. The response header identifies the operation. Read it and poll:

```bash
OPERATION_ID=$(python3 -c 'import sys; print(next(line.split(":",1)[1].strip() for line in open(sys.argv[1]) if line.lower().startswith("x-assistant-operation-id:")))' /tmp/assistant-response-headers.txt)
curl -i "http://127.0.0.1:8000/api/v1/assistant/threads/$THREAD_ID/operations/$OPERATION_ID" -H "Authorization: Bearer $TOKEN"
curl -i "http://127.0.0.1:8000/api/v1/assistant/threads/$THREAD_ID" -H "Authorization: Bearer $TOKEN"
```

Repeat the exact message command with the same key. Expect the same operation ID/result and no duplicate history. Change the text under that key: expect 409. Supply an unknown intent or a `tool` field: expect 422.

**D. Observe metrics/recommendations.** Send `inspect_metrics` with the owned campaign and valid ISO `date_start`/exclusive `date_end`, or `list_recommendations` with the campaign alone. Use a fresh key for each logical message. Empty observation data stays explicitly unavailable. Empty stored advice returns an empty list. A foreign campaign yields a scoped error event and no foreign data.

**E. Exercise a real proposal and disconnect.** Configure the trusted P10 provider/context loader and authorized commerce readers first. Send `start_proposal` with text and a `proposal` object containing owned product/creative UUIDs, ad account ID, objective, centime budget and locations. Choose money limits from centralized configuration. A viewer must receive 403; a manager can create an unpublished proposal. Default Docker app configuration alone does not install a real provider.

Close the stream with Ctrl+C while model work is in progress, then repeat the identical POST/key or poll the operation. It should progress from a running receipt to a single final result. The draft is still unpublished and unapproved. The automated ASGI/PostgreSQL checks provide deterministic evidence because fast local reads may finish before a human can disconnect.

**F. Verify retention maintenance.** The existing worker and Beat must be running for scheduled physical deletion; see [P15 setup](P15-background-performance-sync.md). The task uses the existing performance maintenance cadence and bounded pages. You can run one cleanup page explicitly in the local app container:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml --profile app exec -T app python - <<'PY'
import asyncio
from datetime import UTC, datetime
from marketing_ai.core.config import load_settings
from marketing_ai.workers.assistant_retention import purge_expired
print(asyncio.run(purge_expired(load_settings(), datetime.now(UTC))))
PY
```

This deletes only eligible expired assistant data, up to the configured page bound. An expired thread returns 404. Avoid changing operational clocks or production limits simply to accelerate a demonstration; disposable SQL tests exercise the exact boundary.

## 17. Design Decisions

| Decision | Reason and tradeoff |
|---|---|
| Explicit typed intents | Predictable authorization and no model-selected tool names; the frontend supplies intent/selection fields |
| Deterministic read explanations | Avoid unnecessary provider cost and retain exact stored uncertainty |
| Current-message-only model instructions | Strong trust boundary; follow-up references need explicit current identifiers |
| Separate display text and operation receipts | Prune history without losing idempotent replay |
| SQL seller lock | Cross-process admission correctness with short transactions |
| Tracked process task and shielded observer | Disconnect safety for this synchronous MVP; hard process crashes need outcome inspection |
| Reserve remaining daily assistant allowance | Prevent concurrent assistant model requests from independently consuming the same allowance; failures conservatively retain it |
| Reuse existing approved constants | No invented numeric policy; reused daily count also bounds thread creation and message admission |
| Scheduled bounded purge | Physical retention with controlled workload; worker availability is an operational prerequisite |

Assistant quota admission is seller-wide across its threads. P10/P17 retain their existing endpoint accounting. This phase does not introduce a unified provider billing service or claim an exact invoice cap across every independently concurrent entry point. Provider-specific charge bounds and shared production accounting remain explicit rollout work.

## 18. What I Should Learn From This Phase

Trace why the commit precedes task creation, how a second process obtains a receipt, and why a running replay cannot dispatch again. Explain the different outcomes of cancelling the stream, cancelling the application task, losing the process and losing SQL during finalization.

Be able to describe SSE framing and frontend POST streaming, prove tenant ownership at SQL boundaries, explain the difference between visible history and durable receipts, and show how existing numeric limits map to this phase without copying values into application logic.

## 19. Interview Questions From This Phase

1. **Why use SSE here?** The server sends progress/results over an ordinary HTTP response. The frontend needs one-way observation, while commands remain authenticated POST requests.
2. **Does HTTP 200 mean the operation succeeded?** It means the SSE connection started. Work can later fail; read the canonical `error` and `done` data or poll the receipt.
3. **Why must the receipt commit first?** Another process/retry must be able to see admission before work starts. Otherwise a disconnected request can be submitted twice without a durable coordination point.
4. **Why does a shield matter?** Cancelling the observer's await does not cancel the already-tracked application task. The application still persists its final outcome.
5. **Does shielding survive process death?** It is an in-process guarantee. Durable SQL state survives, but an abrupt death can leave no final result; the service does not blindly redispatch it.
6. **How does an idempotency key differ from a digest?** The key identifies the logical message. The digest checks that its content and thread match the original request.
7. **Why store receipts separately from messages?** Display history can be pruned while replay identity and the compact final result remain available for the thread lifetime.
8. **Can an old message grant permission?** No. The principal supplies permissions, the current typed intent chooses a fixed branch, and old text never becomes system authority.
9. **How is proposal publication prevented?** The adapter calls only P10 generation. It returns an unpublished draft and has no publication gateway or approval-decision capability.
10. **Why release the SQL lock before the model call?** Database transactions should not span provider latency. A committed cost/run reservation preserves admission state while the provider runs.
11. **What does TTL guarantee without a worker?** API inaccessibility at expiry and scoped cleanup on seller activity. Prompt physical cleanup of abandoned rows requires the scheduled maintenance task.
12. **How do you test disconnect without timing guesses?** Block a controlled action, close the real ASGI stream after its status frame, retry the same key, then release the action and verify one dispatch plus durable completion.

## 20. Common Mistakes

Treating financial language as approval; accepting raw tool names; letting `seller_id` in JSON select scope; promoting a conversation summary into a system prompt; cancelling admitted work when a tab closes; generating a new key on every retry; and keeping only process-local receipts.

Other mistakes include assuming native EventSource can issue the message POST, treating `done` as success rather than inspecting its status, logging full prompts, summing uncertain provider charges as zero, or claiming expiry physically removed data when Beat/worker is stopped.

## 21. Debugging Guide

| Symptom | Inspect |
|---|---|
| No SSE output visible | Client buffering, `curl -N`, proxy buffering and response headers |
| 401/403 | Trusted issuer/audience/key and actual read/manage permissions |
| 404 | Verified seller, UUID, expiry and scoped lookup; platform admin does not bypass ownership |
| 409 on retry | Same key with changed thread/text/parameters or thread too close to expiry |
| 429 | Assistant minute/day ledger; uncertain proposal cost reservations; explicit P10 limits |
| Proposal dependency error | Trusted provider/context loader and configured commerce read adapters |
| Running receipt after disconnect | Poll; the task may still be active or finalization/process may have failed |
| Draft exists but receipt is running | Investigate P10 key derived from operation UUID before any recovery decision |
| Expired rows still exist | Beat schedule, retention task delivery, worker/SQL availability and current-day accounting preservation |
| Safe log is missing a raw detail | Formatter deliberately omits user text, raw exceptions and uncontrolled fields |

Correlate using request/correlation IDs. Operation ID is a scoped resource identity, not a permission grant. Do not paste authorization headers or provider credentials into debugging logs.

## 22. Connection to Previous Phases

P02 supplies safe errors/logging/settings, P03 SQL lifecycles, P04 principals and tenant scope, P09/P10 draft generation/idempotency, P11/P12 explicit approval/publication, P14 safe campaign views, P15 Celery maintenance, P16 truthful analytics and P17 stored advisory recommendations.

P18 is a new interface over these boundaries. It keeps their owned resource checks and leaves their business policy decisions authoritative.

## 23. Preparation for the Next Phase

P19 introduces immutable audit, kill switch and notifications. Assistant logs are ordinary operational logs; they do not implement that audit ledger. The current task/sender does not grant itself a future kill-switch or notification privilege.

Before production, compose the real provider/services, validate charge reporting and shared budgets across entry points, operate retention workers, define crash recovery for unresolved receipts, and verify POST SSE/proxy/disconnect behavior in the real deployment. See [remaining prompts](PROMPT_ROADMAP.md).

## 24. Final Phase Summary

P18 provides seller-owned assistant threads, bounded display history, four approved intents, serialized rate/cost admission, durable replay receipts and bounded SSE. Closing the stream preserves tracked admitted work. A proposal remains an unpublished result that requires the explicit approval workflow.

Use the [manual walkthrough in section 16](#16-how-to-test-it-manually) to observe the real API, and [the validation report](../architecture/p18-validation.md) to distinguish the verified local implementation from live deployment prerequisites.
