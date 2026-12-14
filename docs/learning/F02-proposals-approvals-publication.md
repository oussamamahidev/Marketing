# F02 learning guide — proposals, exact review, approvals and gated publication

Current F05 checkpoint (2026-10-12): this chapter retains its phase-specific contracts. Read [F05 acceptance and deployment](F05-browser-acceptance-static-deployment.md) for final browser evidence, CSP/offline/navigation fixes, static hosting, the LIVE/SIMULATED/BLOCKED demo and remaining production gates. The original generic chat/save-then-generate/complete durable review assumptions are not restored.

Implemented and verified on 2026-10-11. This chapter explains the actual browser code and its current backend contracts. Read [F01](../../frontend/docs/learning/F01-foundation.md), [P10](P10-ai-campaign-proposals.md), [P11](P11-exact-payload-approvals.md) and [P12](P12-idempotent-campaign-publication.md) alongside it.

## 1. What F02 delivers

F02 adds the Atlas Studio proposal wizard, saved-proposal library, complete same-session AI review, separate approval request/decision views, and a tested publication confirmation/recovery view. These extend the real F01 identity boundary, API client and authorized selector contract.

**Engineering verification can pass while live publication remains blocked.** Paid generation and publication are disabled in the shipped app. No environment variable or host boolean enables them. Controlled tests construct a separate runtime with those capabilities enabled and intercept its API traffic; no real Meta writes or paid LLM calls occur.

The frontend does not repair the backend acceptance defects, invent missing APIs, compute profitability or change business constants. Real host identity/selectors, provider composition, independently retrievable exact review and executed backend acceptance remain prerequisites for the complete live journey.

## 2. The business journey and the distinct records

| Record or action      | Meaning                                                        | Browser evidence                                        |
| --------------------- | -------------------------------------------------------------- | ------------------------------------------------------- |
| Unsaved input         | The seller's chosen context and instructions                   | Identity-scoped memory; no server draft yet             |
| Generated proposal    | The server saves the result of a structured AI run             | Full `/generate` response, including a new `draft_id`   |
| Base proposal         | Persisted references, budget, instructions, status and version | Proposal list/detail GET; full AI content is absent     |
| Approval request      | Server binds a human decision to material hash/version/expiry  | Request response metadata; no retrievable full snapshot |
| Decision              | An authorized actor approves or rejects that request           | Decision response; `ads.approve` required               |
| Publication execution | Backend attempts the approved external mutation                | Bodyless publication response and its execution status  |
| Published campaign    | Available campaign read after publication                      | Campaign GET; external delivery status remains separate |

“Saved,” “approved,” “published” and “actively delivering” describe different facts. Approval request is not approval. An execution accepted with HTTP 202 is not confirmed publication. External PAUSED is not active spending.

## 3. Source files and ownership

Paths in this table are relative to the repository root.

| File                                                 | Responsibility                                                                  |
| ---------------------------------------------------- | ------------------------------------------------------------------------------- |
| `frontend/src/features/proposals/contracts.ts`       | Runtime schemas, body shapes, material-field comparison                         |
| `frontend/src/features/proposals/api.ts`             | Actual endpoints, required headers and accepted response codes                  |
| `frontend/src/features/proposals/workspace.ts`       | Identity-scoped input/review, one logical action per operation, readiness gates |
| `frontend/src/features/proposals/hooks.ts`           | Scoped base reads and workspace subscription                                    |
| `frontend/src/features/proposals/Wizard.tsx`         | Chapters, authorized selection, exact budget input, dirty navigation            |
| `frontend/src/features/proposals/Proposals.tsx`      | Plain-array proposal library and `after` paging                                 |
| `frontend/src/features/proposals/Review.tsx`         | Complete AI presentation, decision paper, recovery and confirmations            |
| `frontend/src/shared/api/client.ts`                  | Bearer transport, deadlines, abort, safe errors, response status and request ID |
| `frontend/src/app/runtime.ts`, `App.tsx`             | Runtime identity isolation and data-router composition                          |
| `src/marketing_ai/api/v1/campaign_proposals.py`      | Server proposal endpoints and status codes                                      |
| `src/marketing_ai/api/schemas/campaign_proposals.py` | Public input and output schemas                                                 |
| `src/marketing_ai/ai/schemas.py`                     | Supported structured AI result                                                  |
| `src/marketing_ai/application/proposals/`            | Generation, request and decision application services                           |
| `src/marketing_ai/application/campaigns/publish.py`  | Publication intent, validation and external dispatch                            |

The server owns tenant authorization, eligibility, hashes, expiry, money policy, AI usage admission and external mutation. The browser owns presentation, safe input conversion, explicit intent, scoped memory and honest uncertainty.

## 4. The corrected sequence

This diagram describes the supported contract in an isolated controlled workflow. In the shipped app, the generation/publication gates stop their corresponding POSTs.

```mermaid
sequenceDiagram
    actor Seller
    participant UI as Atlas Studio
    participant API as Backend
    participant DB as PostgreSQL
    participant Meta as Meta gateway
    Seller->>UI: Select account, authorized product and creative, direction
    Note over UI: Unsaved input in identity-scoped memory
    Seller->>UI: Generate (requires release readiness)
    UI->>API: POST /campaign-proposals/generate + full body + stable key
    API->>DB: Save new AI draft and material payload
    API-->>UI: 201 create / 200 replay, full result, draft version v
    Note over UI: Review returned values; keep full result in memory
    Seller->>UI: Confirm request for approval
    UI->>API: GET base proposal and check matching fields
    UI->>API: POST /{draft}/approvals, no body or key
    API->>DB: Save hash/version v/expiry; draft becomes v+1
    API-->>UI: Approval metadata
    UI->>API: GET base proposal v+1
    Seller->>UI: Confirm APPROVE or REJECT, ads.approve
    UI->>API: GET fresh base; verify material and version offset
    UI->>API: POST /{draft}/approvals/{approval}/decision, decision body
    API->>DB: Revalidate exact payload/expiry; draft becomes v+2
    API-->>UI: Approval decision metadata
    alt Publication is ready and explicit intent is confirmed
        UI->>API: GET fresh approved base
        UI->>API: POST /{draft}/publish + stable key, no body
        API->>DB: Persist publication intent
        API->>Meta: Attempt approved creation, initially paused
        API-->>UI: Execution, HTTP 201 / 200 / 202
        Note over UI: Only PUBLISHED confirms publication; no activation
    else Readiness is blocked
        UI-->>Seller: Publication unavailable with prerequisite explanation
    end
    opt Response is lost, malformed, timed out, aborted or 5xx
        Note over UI: Unknown outcome; retain same operation reference
        UI->>API: GET /campaigns/{draft_id} and GET base proposal
        API-->>UI: Available read state, possibly unavailable/not found
        Note over UI: No guessed execution/reconcile API; no fresh-key retry
    end
```

API paths in the diagram omit the common `/api/v1` prefix for space. Generation does **not** begin with a manual draft POST. There is no “generate on this saved draft” endpoint.

## 5. The wizard and its authorized context

Frontend `/campaigns/new` has four numbered chapters: Account, Product & creative, Direction, Review. The chapter rail describes input/review navigation; it does not report internal graph execution.

Account selection uses the actual Meta account read. Only an active MAD account can advance. Products and creatives come from the trusted host catalog bridge, with creative-to-product association validated. Missing host selection is an explicit integration blocker; arbitrary UUID entry is not a substitute.

Direction sends supported `SALES`, `TRAFFIC` or `LEADS`, comma-separated nonempty locations, exact daily MAD budget and seller instructions. Locations start at the actual `MA` contract. The UI invents no age, interests or placements field. Stock, margin and budget business thresholds are not copied into browser code; the server decides eligibility and reports actual validation errors.

## 6. Identity-scoped memory and dirty navigation

`ProposalWorkspace` holds input, current chapter, generation operation and a map of complete reviews. The runtime clears these together with requests and query caches when the verified identity epoch changes. A late response cannot install the former seller's review in the new identity.

Unsaved changes trigger a confirmation when leaving the wizard. Native reload/close gets a before-unload warning where the browser permits it. Confirming discard clears the input; it does not delete any server record or cancel a dispatched server action.

Campaign payload, approval material, account data, bearer identity and operation records are not written to localStorage or sessionStorage. Existing local preferences remain limited to display settings. Browser history contains routing references, not canonical material evidence.

## 7. Exact money and centralized policy

A decimal MAD string is parsed with exact integer arithmetic into centimes. For example, an input string `75.00` becomes integer `7500`; malformed/excess-precision and unsafe integer values are rejected. Those numbers are illustrative fixture inputs, not selected business limits.

Runtime schemas require safe integer money. `MoneyValue` formats the returned centimes using the host locale. Neither `parseFloat(value) * 100` nor browser profitability calculations are used.

`BUSINESS_CONSTANTS.md` and the backend typed configuration remain the source of eligibility and budget policy. The wizard accepts a positive exact amount and allows the server to enforce the effective minimum, maximum and seller aggregate. The frontend's 75-second generation wait is a transport UX deadline, not a replacement for the configured server LLM timeout or other business limits.

## 8. Direct AI generation and idempotency

`ProposalApi.generate` sends this shape directly to `/api/v1/campaign-proposals/generate`:

```typescript
{
  product_id,
  creative_id,
  ad_account_id,
  objective,
  daily_budget_centimes,
  locations,
  instructions,
}
```

It adds one UUID `Idempotency-Key` for the logical operation. There is no body `seller_id`, preliminary manual draft or `draft_id` generation input. The verified bearer supplies tenant identity.

The workspace installs its promise before asynchronous work starts. Rapid clicks and subsequent calls for the same logical action share that promise/key rather than sending another POST. Mutations have no automatic network retry. The generated response must have HTTP 201 or 200, matching references and internally consistent validated AI fields before full review is installed.

## 9. Pending, failure and “Stop waiting”

While generation is pending, the interface describes waiting for the server. It shows no invented percent, graph steps or completion estimate. “Stop waiting” aborts the browser wait; it does not prove server cancellation.

Known 409/422/429 errors are displayed through safe server error mappings. A timeout, aborted wait, network loss, malformed success or unexpected 5xx means the outcome is unknown. There is no generation-status endpoint to query. A server draft could exist despite losing its response.

The UI directs the seller to available saved records and requires an explicit confirmation before starting another proposal. That creates a distinct intentional operation; it is not a retry claiming that the previous operation was undone. The old remote draft/approval is untouched.

## 10. Rendering the full returned AI result

The complete review renders the outer account/product/creative references, daily budget, objective, instructions and version, followed by the AI ad concept and advice.

| Returned field                                          | Presentation and meaning                                           |
| ------------------------------------------------------- | ------------------------------------------------------------------ |
| `currency`, `daily_budget_centimes`                     | Validated MAD and exact server budget                              |
| `objective`, `targeting.locations`                      | Server strategy; can differ from requested strategy                |
| `creative_id`                                           | Must match the outer authorized creative reference                 |
| `headline`, `primary_text`, `call_to_action`            | Escaped text in an explicitly labelled ad concept                  |
| `explanation`, `evidence`                               | AI advice and supplied evidence; no audited-profitability claim    |
| `prompt_version`, `model_version` and outer equivalents | Must agree; displayed for review provenance                        |
| Input/output token counts                               | Returned usage, safe integers                                      |
| `ai_estimated_cost_centimes`                            | Reported estimate; no claim that cost-accounting defects are fixed |

Controlled checks request SALES at MAD 75.00 and return TRAFFIC at MAD 90.00. Review deliberately displays the returned TRAFFIC/MAD 90.00 values. Input is not silently re-presented as the approved server material.

AI text renders through React text nodes, never `dangerouslySetInnerHTML`. Authorized media is used only when it belongs to the returned creative and passes the host origin contract. Missing/failed media uses an intentional neutral placeholder. The ad concept is not an exact Meta placement preview.

## 11. What survives GET, reload and another session

Proposal GET/list exposes only `draft_id`, references, `goal`, `budget_centimes`, `instructions`, `status`, version and timestamps. It omits the full stored AI JSON and its review provenance.

During the identity session that received `/generate`, navigation among review/approval/publication retains the complete response in memory. The UI prominently labels it **Same-session review**, with fresh base reads checked against its material fields.

Reload, a new tab/session or identity change loses that complete result and any associated approval metadata. Opening the saved proposal then shows **Full proposal review unavailable**. Dependent exact-review actions are disabled. The app never reconstructs copy from base fields, trusts localStorage as a canonical snapshot, or reruns paid generation merely to reload content.

## 12. Saved proposals and intentional replacement

`GET /api/v1/campaign-proposals` returns a plain array. The library's next request uses the last visible UUID as `after`. There is no invented `items` wrapper, total count or `next_cursor`. An empty following page establishes exhaustion; a previous-page stack preserves navigation.

“Change inputs / New proposal” requires a confirmation before clearing the active input/generation operation. The prior complete review can remain in the same session's map, but its remote record and approval are neither edited, deleted nor remotely invalidated. There is no autosave/edit/delete/validate endpoint for this frontend to call.

## 13. The distinct optional manual API

A typed manual adapter exists and is tested independently. It sends `goal` and `budget_centimes` to POST `/api/v1/campaign-proposals`, receives a base proposal and has its own stable key.

There is no manual-creation UI advertised as a completed publishable path in F02. The current approval service requires an AI payload. A base manual draft is not the AI generation input and cannot be completed by calling `/generate` with its ID. The adapter does not precede the wizard's generation call.

## 14. Requesting approval

Request approval requires `ads.manage`, complete same-session review and a fresh matching base draft. The confirmation presents the material account/product/budget/instructions separately from AI advice.

The actual request is a bodyless POST to `/api/v1/campaign-proposals/{draft_id}/approvals`, with no invented idempotency header contract. Returned metadata includes approval UUID, draft UUID, proposal version, server payload hash, requested actor/time and expiry. The workspace fetches base fields again to validate the expected state/version offset before making metadata usable.

The payload hash is server-produced. The browser neither constructs a new hash nor treats base fields alone as the complete canonical material. Requesting approval is a distinct action from making its decision.

## 15. Making a limited same-session decision

Approve/reject requires `ads.approve`. A manager cannot decide solely because they requested approval. The server allows a permitted actor to decide their own request; F02 invents no separate-person rule.

Decision review combines the complete fresh generation response, its matching actual request response, and a newly fetched matching base proposal. The paper summary includes account, product, budget, instructions, full AI copy/evidence, hash, version and expiry. Approval IDs from URL query text are ignored as evidence. No independent approval inbox or history is claimed.

Decision sends only `{decision: "APPROVE"}` or `{decision: "REJECT"}` to the actual decision route, without an invented key or ETag. Conflicting/missing review blocks the action. Server authorization, exact-payload validation and expiry still apply. Expiry is displayed as an absolute timestamp; the browser clock does not authorize the decision.

## 16. Version offsets, not direct equality

For a generated proposal at version `v`, the current implementation behaves as follows:

| Moment            | Base draft                 | Approval record                               |
| ----------------- | -------------------------- | --------------------------------------------- |
| Generated         | DRAFT, `v`                 | Absent                                        |
| Requested         | PENDING_APPROVAL, `v + 1`  | PENDING, `proposal_version = v`               |
| Approved/rejected | APPROVED/REJECTED, `v + 2` | Decision status, still `proposal_version = v` |

The approval version binds the reviewed material before the request transition increments the base draft. Therefore `base.version === approval.proposal_version` is incorrect at decision time.

The workspace validates these actual offsets and unchanged reference/budget/instruction fields. Decision responses must preserve the associated hash/version/expiry. Any changed material or unexpected state blocks the dependent operation and prompts available GET refresh. These checks supplement server validation; they do not solve the absent canonical AI/snapshot read.

## 17. Why publication and paid AI remain gated

`releaseReadiness` in `workspace.ts` has generation and publication set to false. The production entry constructs the runtime with those defaults. There is no `VITE_*`, storage preference, URL parameter or host enablement boolean that closes G11.

The existing [backend acceptance report](../qa/P00_P21_BACKEND_VALIDATION_REPORT.md) is REJECTED. It records D01 approval-consumption/publication failure, D02 concurrent AI cost admission, D03 failed-attempt cost accounting, D04 stock eligibility before mutation, D05 database dependency classification and D06 publication-failure metrics. That report is existing evidence, not a fresh F02 backend revalidation.

G04/G05 additionally prevent durable independent exact review. Real host selection and provider/vault/context composition are separate prerequisites. Enabling live generation/publication needs a reviewed code change backed by corrected server contracts, real integration and executed acceptance evidence. A passing mocked frontend suite cannot authorize that enablement.

## 18. The tested publication request and result

In isolated checks, publication requires a complete approved review, fresh matching APPROVED base fields and `ads.manage`. An explicit dialog identifies account/product/budget and server approval metadata. Publication then sends its stable UUID key and **no JSON body** to `/api/v1/campaign-proposals/{draft_id}/publish`.

| Response                                               | Display                                                              |
| ------------------------------------------------------ | -------------------------------------------------------------------- |
| Execution `PUBLISHED`, HTTP 201 or replay 200          | Publication confirmed; external delivery status displayed separately |
| Execution `PENDING` or `EXECUTING`, including HTTP 202 | Still pending; publication unconfirmed                               |
| Execution `RECONCILIATION_REQUIRED`                    | Pending backend recovery; no claim that reconciliation succeeded     |
| Execution `FAILED`                                     | Failed result, not published success                                 |
| Invalid execution shape or wrong approval association  | Unknown outcome after send                                           |

The accepted HTTP status alone never confirms publication. External PAUSED is retained as separate delivery state. No resume/activation POST is issued automatically after publication.

## 19. Recovery without another mutation

After a sent publication has a 5xx, timeout, abort, lost response or malformed JSON, the same-session operation retains its original opaque nonsecret UUID and unknown phase. The retained promise prevents another key/POST for that logical action.

Only the exposed base proposal GET and `/api/v1/campaigns/{draft_id}` are used to observe available state. That campaign ID mapping follows the actual backend. A missing/unavailable campaign read can coexist with an uncertain execution. The UI cannot query an execution or invoke browser reconciliation because neither contract exists.

Available read refresh does not convert unknown into invented reconciliation success. Reload also cannot offer a fresh publish key: the full review/approval metadata is gone, so the action is blocked. For a real unknown external mutation, an authorized backend operator must use the server's supported recovery evidence/process before deciding a future operation.

## 20. Atlas Studio layout and accessibility

The studio uses a numbered chapter rail, wide central form and concise contextual disclosure. Mobile compresses the rail and initially collapses the context summary. Review separates aligned server facts, an authorized ad concept and a reasoning/evidence paper. Approval/publication confirmations use restrained surfaces with strong budget/hash/expiry hierarchy.

Existing self-hosted Fraunces/Manrope, warm paper/forest/saffron tokens, focus rings, reduced-motion behavior and accessible dialogs remain. Step changes focus the section heading. Native labelled inputs/selects, semantic tables, keyboard dialogs and internally scrollable regions support smaller viewports.

Actual desktop/mobile review screenshots are [desktop fixture](../../frontend/docs/screenshots/f02-desktop-review-fixture.png) and [mobile fixture](../../frontend/docs/screenshots/f02-mobile-review-fixture.png). They show rendered test-only data, including neutral missing media; they are not live-provider evidence. Axe checks cover selected review/mobile states; manual screen-reader and zoom checks remain appropriate.

## 21. Engineering verification and fixture separation

Use the pinned Node/npm versions in `frontend/README.md`:

```bash
cd /home/oussama/Documents/marketing_ai/frontend
npm run lint
npm run format:check
npm run typecheck
npm run test:run
npm run contracts:check
npm run build
npm run test:e2e
```

`contracts:check` needs the existing backend `.venv` and constructs/checks contracts without starting provider lifespans. No backend schema snapshot was silently changed to accommodate the frontend.

Unit/UI checks use MSW and test-only host metadata. Browser checks use built production `dist` for F01 and a separately built `dist-harness` for F02. The latter's entry is under `tests/harness`, not the production HTML. Playwright injects synthetic identity and intercepts all seller API routes on that isolated origin; unknown routes receive 404. The harness contains no live credentials or provider composition.

Important checks cover one direct generated draft/key, a distinct confirmed new proposal, manual versus AI shape, changed server output, 409/422/429, malformed response, identity change mid-generation, stop waiting, complete-review loss, permission denial, actual version offsets, same-actor approval, rejection, 202, unknown 500/network/abort, kill switch, no automatic retry, paused publication and escaped AI text. See the current executed [readiness receipt](../../frontend/docs/frontend-readiness.md) for counts and results.

## 22. Manual verification of the shipped app

Start the existing local frontend with:

```bash
cd /home/oussama/Documents/marketing_ai
./scripts/dev-compose.sh --profile frontend up -d --build --wait frontend
```

This assumes the local Docker configuration already exists and uses the project's launcher. For a fresh checkout run the existing `./scripts/dev-up.sh` first. Open `http://127.0.0.1:5173`. Alternatively follow `frontend/README.md` for local Node/Vite.

1. With no platform host, observe the useful setup/sign-in integration state. Do not paste/mint a browser bearer to bypass it.
2. With a real supplied host bridge and permitted exact CORS origin, open New proposal. Choose an active MAD account, an authorized product and its associated creative. If a prerequisite is missing, record BLOCKED.
3. Set direction, an exact MAD string, locations and instructions. Inspect browser storage: no campaign/identity material is stored. Navigate away and cancel/confirm the discard dialog. Refresh before submitting and check loss of unsaved input.
4. Observe **AI generation is awaiting readiness** and a disabled generation button. There should be no paid generation POST. Server eligibility thresholds are not displayed as copied client policy.
5. Open the saved proposal library if real read data exists. Network paging must use `after`, and returned data must be a plain array. Open a record directly: base fields are available, but **Full proposal review unavailable** prevents exact approval/publication.
6. Open approval/publication routes without full review and actual matching approval metadata. No decision or publish write should be offered. A query string containing an approval UUID must not authorize an action.
7. Check keyboard dialogs, 390px and 320px widths, 200% zoom, reduced motion, safe errors and identity changes. Verify that one seller's input/content disappears before another seller's reads install.

Health, static serving and these blocked states can be verified independently of live generation. Do not mark the full seller journey LIVE PASS based on them.

## 23. Manually explore the isolated fixture workflow

For a reviewable safe demonstration, run the browser fixture in visible Chrome:

```bash
cd /home/oussama/Documents/marketing_ai/frontend
npm run build
npm run build:harness
npx playwright test --project=f02-isolated --headed --workers=1
```

Use Playwright's inspector to step through the full synthetic journey:

```bash
npx playwright test tests/proposals.spec.ts --project=f02-isolated --debug
```

The test's `fixture()` function supplies host identity/selectors and intercepts API responses. Merely browsing port 4174 manually provides no host and no fixture backend. The enabled harness does not create simulator data on the real backend and is never part of the shipped application.

In the inspector, check the submitted full generation body/key, returned TRAFFIC/MAD 90.00, exact instructions/evidence, request with no body/key, decision-only body, actual version offsets, explicit publication dialog, one bodyless keyed POST and PUBLISHED with PAUSED. Then inspect separate unknown/pending tests: no automatic retry/activation, only exposed status GETs, and blocked actions after reload. Screenshots and traces provide concrete rendered evidence. Test fixtures demonstrate UI behavior, not Meta acceptance or real billing.

## 24. Debugging and the next contracts needed

| Symptom                                  | What it means / next check                                                                          |
| ---------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Wizard lacks account/products            | Verify host identity, permission, exact browser CORS, account gateway and authorized catalog bridge |
| Generation button is disabled            | Expected current readiness gate; configuring a key alone does not close acceptance defects          |
| Saved draft lacks copy                   | Expected G04 base-only GET; a complete canonical proposal read is needed                            |
| Approval route has no metadata           | Expected after reload/direct entry; G05 snapshot/read/list contract is missing                      |
| Decision reports changed review          | Refetch base; examine actual state/version/hash/expiry server evidence, not a client-created hash   |
| 401/403                                  | Existing identity lifecycle/permission or tenant rejection; no token-entry bypass                   |
| 409/422/429                              | Conflict, validation or admission rejection; preserve mapped error and safe support request ID      |
| Publication pending/unknown              | Retain uncertainty; observe available reads; no fresh-key blind write                               |
| Provider/Redis/database dependency error | Deployment owner resolves actual composition/reachability; frontend fixtures do not fix it          |

The platform team owns a real seller-scoped selector and identity contract (G01/G03). Backend/product owners must supply authorized durable full-proposal and exact approval-snapshot reads (G04/G05), documented revision semantics if wanted (G06), and execution/recovery reads if wanted (G07). Backend engineering/deployment owns G11 defects, protected provider/vault/context wiring and executed acceptance. Details live in [the gap register](../../frontend/docs/backend-gaps.md).

The current supported frontend is complete for F02's scope. Full creation → independent approval → publication LIVE and production acceptance remain BLOCKED until those prerequisites have been supplied and verified.
