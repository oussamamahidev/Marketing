# F03 learning guide — campaigns, truthful analytics and advisory diagnosis

Current F05 checkpoint (2026-10-12): this chapter retains its phase-specific contracts. Read [F05 acceptance and deployment](F05-browser-acceptance-static-deployment.md) for final browser evidence, CSP/offline/navigation fixes, static hosting, the LIVE/SIMULATED/BLOCKED demo and remaining production gates. The original generic chat/save-then-generate/complete durable review assumptions are not restored.

Implemented on 2026-10-11. Read [F01](../../frontend/docs/learning/F01-foundation.md), [F02](F02-proposals-approvals-publication.md), [P14](P14-campaign-management-api.md), [P16](P16-commerce-profitability-analytics.md) and [P17](P17-campaign-diagnosis-recommendations.md) alongside this chapter. The backend remains the source of authorization, policy and financial arithmetic.

## 1. What F03 delivers

F03 adds supported campaign filters, clearer local/external state, explicit gated pause/resume confirmations, campaign analytics collection/detail/daily reporting, accessible daily charts/tables, provenance/completeness disclosures and per-campaign advisory diagnosis/recommendations. It extends the existing Atlas Studio shell and identity isolation.

Real pause/resume and paid diagnosis remain disabled. Their complete adapters are exercised with controlled intercepted fixtures. Engineering verification does not prove provider composition, resolve backend acceptance defects or authorize real advertising spend.

## 2. The three evidence gates

| Gate                                | Current result                                                                                                            |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| Engineering                         | Implemented frontend contracts, units, rendering, isolation and controlled recovery checks pass                           |
| Local real-backend empty-data check | Authenticated local CLI GETs return HTTP 200 with empty campaign/analytics pages; both snapshot tables contain zero rows  |
| Real browser integration            | BLOCKED: the exact frontend Origin receives HTTP 403 and a genuine platform host bridge is absent                         |
| Populated live analytics/diagnosis  | BLOCKED: no actual performance/commerce observations, composed provider/context or executed populated acceptance evidence |
| Production                          | BLOCKED: existing backend acceptance defects, missing integrations and later frontend acceptance remain                   |

The local CLI used a short-lived local-only identity, with signing/bearer material held inside the existing app container. No token was printed, saved in frontend configuration or injected into a browser. No campaign/snapshot was seeded to make a report appear.

## 3. File map and responsibilities

| Repository path                                                                | Responsibility                                                         |
| ------------------------------------------------------------------------------ | ---------------------------------------------------------------------- |
| `frontend/src/features/campaigns/Filters.tsx`                                  | Authorized choices, supported URL filters and creation instants        |
| `campaigns/contracts.ts`, `campaigns/api.ts`                                   | Validated filters, real campaign/analytics/recommendation APIs         |
| `campaigns/queries.ts`, `campaigns/operations.ts`                              | Identity-scoped reads, stable logical operations and release gates     |
| `campaigns/Campaigns.tsx`, `CampaignTable.tsx`, `Controls.tsx`                 | Current records, separate statuses and explicit changes                |
| `frontend/src/features/analytics/contracts.ts`, `queries.ts`                   | Full MAD analytics shape, unit checks and scoped queries               |
| `analytics/Analytics.tsx`, `Summary.tsx`                                       | Collection/detail reporting, metrics, cohorts and provenance           |
| `analytics/Trends.tsx`                                                         | Daily observations, disconnected segments, keyboard tooltips and table |
| `frontend/src/features/recommendations/contracts.ts`, `Recommendations.tsx`    | Strict advisory results, evidence and per-campaign collection          |
| `frontend/src/shared/ui/dates.ts`, `ReportingPeriod.tsx`, `CursorControls.tsx` | UTC calendar logic and URL-based independent cursors                   |
| `frontend/src/shared/ui/metrics.ts`, `components.tsx`                          | Exact unit presentation and availability/ratio metadata                |
| `src/marketing_ai/api/v1/campaigns.py`, `analytics.py`, `recommendations.py`   | Server route/permission/status contracts                               |
| `src/marketing_ai/api/schemas/analytics.py`, `ai/analysis_schemas.py`          | Per-metric transport units and structured advisory shape               |

Paths abbreviated after the first row remain in that feature directory. No backend source, migration, business constant, provider wiring or protected configuration was changed by F03.

## 4. The corrected data flow

```mermaid
sequenceDiagram
    actor Seller
    participant UI as Atlas Studio
    participant API as Backend
    participant DB as Durable observations
    Seller->>UI: Choose supported campaign filters
    UI->>API: GET campaigns + filters + UUID cursor
    API-->>UI: items, next_cursor, local and external states
    Seller->>UI: Choose campaign and explicit UTC period
    UI->>API: GET analytics/{campaign} + date_start/date_end
    UI->>API: GET analytics/{campaign}/daily + optional date cursor
    API->>DB: Read owned performance and commerce observations
    API-->>UI: Metrics, units, availability, provenance and completeness
    Note over UI: Display server results; no financial formulas or page totals
    UI->>API: GET campaigns/{campaign}/recommendations + UUID cursor
    API-->>UI: Existing advisory runs, executable false
    alt Paid analysis has verified readiness and explicit confirmation
        UI->>API: POST campaigns/{campaign}/analyze + dates + stable key
        API-->>UI: 201 / 200 / 202 run result
        Note over UI: No automatic analysis or Apply action
    else Current production gate is closed
        UI-->>Seller: Paid diagnosis awaiting readiness
    end
    opt Isolated confirmed pause/resume check
        UI->>API: GET fresh campaign
        UI->>API: POST pause or resume + stable key, no body
        API-->>UI: 200 / 202 action, changed, campaign
        UI->>API: GET available campaign state
        Note over UI: No optimistic status; uncertain means another write is blocked
    end
```

Paths omit `/api/v1` for space. Analytics collection is a separate endpoint; its pages are per-campaign rows, never a seller-wide aggregate.

## 5. Campaign filters and their exact contract

GET `/api/v1/campaigns` supports `status`, `product_id`, `ad_account_id`, `created_from`, `created_to`, UUID `cursor` and optional server-validated `limit`. F03 sends no search query or unsupported filter.

Status choices follow the actual business enum. Product choices come from the trusted seller-authorized host catalog. Account choices come from the authorized Meta account read. If choices are missing, the UI explains that limitation while unfiltered campaign reads remain usable. Names are used only where actually supplied; table/detail references remain honest IDs.

Filters persist in the URL. Changing a filter removes the UUID cursor and starts the filtered collection at its first page. Invalid references, reversed creation instants or malformed cursors have an explicit state and do not send a campaign list request.

## 6. Creation instants differ from reporting dates

The campaign repository uses `created_at >= created_from` and `created_at <= created_to`. Both boundaries are inclusive timezone-aware instants.

The campaign UI labels datetime inputs **UTC, inclusive** and converts the selected minute to an explicit `...:00.000Z` instant. It does not silently interpret an upper creation bound as an inclusive whole day. A selected 09:30 upper instant means exactly that instant.

Analytics uses calendar dates, with start included and end excluded. Reusing creation-filter semantics for analytics would shift the reporting period incorrectly.

## 7. Cursor pagination and scope

Campaign and analytics collections have `{items,next_cursor}` with UUID cursors. Recommendations also use UUID cursors. Daily analytics uses a UTC **date** cursor and the same envelope.

`CursorControls` maintains a local previous-page stack and URL state. Direct links with a cursor offer a first-page path; they cannot invent unknown previous cursors. Filter/period changes reset the applicable cursors. No total count, page count or server-wide financial total is derived from the page.

Query keys include verified seller, principal and epoch, plus filters/resource/period/cursor. Identity change clears query caches, in-flight requests and operation memory. Late former-seller responses cannot install reports for the new identity.

## 8. Campaign read fields and status meaning

`CampaignOut` exposes campaign/product/account references, business status, creation/update timestamps, external campaign ID/status, failure code and `UPSTREAM_STATE_UNCERTAIN` warning. It exposes no budget, creative, approval history, execution history or last-sync timestamp.

Detail/table render local status separately from external status. A local `RECONCILIATION_REQUIRED` condition remains visible even if an external-looking value is PAUSED or ACTIVE. A reported failure is retained as a safe escaped code with uncertainty guidance.

“Last record update” is explicitly not “last provider sync.” Actual provider/commerce observation times belong to analytics provenance. No product/account name is fabricated from a reference.

## 9. Pause and resume confirmations

Both action endpoints require `Idempotency-Key` and **no JSON body**. They return `{action,changed,campaign}`, with HTTP 200 or uncertain 202.

An explicit confirmation identifies campaign/account and local/external state. Resume visibly warns that it may begin spending. The workspace first fetches fresh state, checks current identity and rejects unresolved local state. It then sends one logical action/key and deduplicates rapid clicks.

The returned `changed` flag describes whether a change was reported, not whether the provider is certainly in the requested state. Confirmation requires HTTP 200, the expected local/external status and no upstream warning. There is no optimistic ACTIVE/PAUSED cache update or automatic successor action.

## 10. Uncertain actions and recovery

HTTP 202, reconciliation-required state or an unexpected state stays pending. A sent action with timeout, abort, lost response, malformed JSON or 5xx stays unknown. The original reference is retained in identity memory and another write is blocked.

The screen refetches the exposed campaign GET. Observation does not turn an unknown mutation into invented success and does not erase a local reconciliation condition. There is no guessed execution GET or browser reconcile call.

Real controls remain closed in the shipped runtime. Unknown-operation memory is not presented as durable recovery evidence after reload; future live enablement must include the relevant backend reconciliation/reattempt evidence. A failed/unknown operation is not automatically retried, even with a newly generated key.

## 11. The three analytics endpoints

| Endpoint                                          | Allowed query                              | Meaning                                            |
| ------------------------------------------------- | ------------------------------------------ | -------------------------------------------------- |
| `/api/v1/analytics/campaigns`                     | Required dates, optional UUID cursor/limit | One collection page of campaign summaries          |
| `/api/v1/analytics/campaigns/{campaign_id}`       | Required dates only                        | Summary for the selected authorized campaign       |
| `/api/v1/analytics/campaigns/{campaign_id}/daily` | Required dates, optional date cursor/limit | Daily reporting/cohort responses for that campaign |

Collection accepts no product/account/status filters. Campaign selection is supplied by authorized campaign reads or a validated direct resource link. F03 loads one page at a time and never fetches every page to simulate a seller aggregate.

Summary responses must match the requested campaign and exact period. Daily rows must belong to that campaign, be within the period and describe a single UTC day. Non-MAD responses and unexpected metric units are rejected.

## 12. Inclusive date pickers and UTC half-open ranges

The picker displays “From date (UTC, inclusive)” and “Through date (UTC, inclusive).” Choosing 2026-10-01 through 2026-10-03 sends start 2026-10-01 and exclusive end 2026-10-04.

`dates.ts` validates ISO calendar dates, advances the through date with UTC calendar-day arithmetic and avoids local-midnight/DST conversion. Year rollover, leap days and DST boundary dates have explicit checks. Invalid/reversed ranges show a useful state and issue no reporting request.

The initial display selects the current UTC day, not a copied business maximum or retention window. The backend's effective validation controls allowable history/length. Changing dates resets collection/daily/recommendation cursors and never automatically triggers paid analysis.

## 13. Metric units and exact formatting

| Field                                        | Server unit / representation                        | UI meaning                                            |
| -------------------------------------------- | --------------------------------------------------- | ----------------------------------------------------- |
| Spend and monetary metrics                   | Integer centimes; nullable where unavailable        | Exact MAD                                             |
| Delivered-order ROAS / Meta ROAS / breakeven | Decimal string `ratio`, exact numerator/denominator | Multiplier `×`, with exact-ratio disclosure           |
| Cost per delivered order                     | Decimal string `centimes_per_order`                 | MAD per delivered order, preserving decimal precision |
| Cancellation / return rates                  | Decimal string `percent`, already percent-scaled    | `%`, never multiplied by 100 again                    |
| Impressions / clicks / orders                | Safe integer counts or null                         | Count with its actual label/cohort                    |

`formatDecimal` uses decimal strings and BigInt for presentation. It preserves reported precision rather than manufacturing rounded financial input. Fractional centimes per order are shifted exactly by the currency's minor-unit scale; exact server ratio metadata remains visible.

Unsafe JSON integers are rejected, including count and numerator/denominator fields. A decimal string does not bypass integer safety for fields defined as integer facts. Financial calculations remain in the backend.

## 14. Available zero, estimates and unknowns

`MetricValue` keeps AVAILABLE, ESTIMATED, UNAVAILABLE, null, reason and units distinct. Available zero displays zero. Unavailable/null displays **Unavailable**, with a supplied reason. Estimates carry a visible label independent of color.

Zero ad spend, no delivered orders, missing COGS/revenue, missing denominators and insufficient confidence remain their supplied reasons. The browser does not substitute zero, placed orders, inferred COGS or inferred revenue.

The heading is **Estimated contribution**, not accounting net profit. Delivered-order ROAS is authoritative when available. Meta ROAS/purchases are informational and never a substitute for delivered profitability. No ROAS/rate averages or client profitability formula are implemented.

## 15. Cohort counts and denominators

Placed, confirmed, shipped, delivered, cancelled, returned, pending, confirmation-eligible and delivery-attempted counts are shown as counts. Their lifecycle stages can overlap, so the UI explicitly avoids presenting a mutually exclusive funnel distribution.

Cancellation rate displays the confirmation-eligible denominator. Return/refusal rate displays delivery-attempted orders. Suppressed confidence remains **insufficient data** from the server metric reason. Placed orders are never substituted for delivered orders or a missing denominator.

## 16. Completeness, observation times and captured versions

The provenance disclosure separates performance versus commerce days/completeness, provisional status, performance/commerce observation timestamps, reporting/cohort basis, provider timezones, period alignment, formula version and attribution/source/configuration versions.

Historical observation times remain historical; the UI claims no present-time sync freshness from them. Delivery lags can revise recognized results. Provisional and period-alignment warnings are visible near the report's metric hierarchy.

Captured configuration/source versions explain which delivery-cost assumptions and data attribution produced the snapshot. Frontend settings do not recompute past reports under current business constants.

## 17. Daily trends and gaps

Charts consume only the daily endpoint's current page. They do not sum cumulative provider observations across buckets. Spend and estimated contribution use MAD axes; impressions/clicks use count axes. Ratios are not mixed onto money/count axes.

Null, unavailable or unsuitable values break a segment. Missing calendar days also break it. An observed zero remains a real plotted zero. Estimated segments/values are labelled and dashed; they are never relabelled as audited profit.

Native SVG is enough for these small sourced series; no new chart dependency was necessary. Numeric conversion is confined to visual coordinates/axes. The displayed financial values and nearby table use exact formatting, not chart geometry.

## 18. Graph accessibility and visual direction

Reports use an editorial heading/period, meaningful metric hierarchy, spacious quiet plots and fine-rule tables. Shared forest/purple/blue tokens distinguish named series. Color alone does not indicate estimate/unavailability.

Each plot states units, UTC dates and current-page scope. Focusable points expose exact values through accessible labels/tooltips; nearby tables preserve values/reasons. Narrow screens scroll within labelled plot/table regions, keeping chart text legible without expanding the page.

Actual fixture screenshots: [desktop report](../../frontend/docs/screenshots/f03-desktop-report-fixture.png) and [mobile report](../../frontend/docs/screenshots/f03-mobile-report-fixture.png). They document renderer behavior, not live arithmetic or real billing. Selected desktop/mobile states pass axe; manual keyboard, zoom and screen-reader checks complement automation.

## 19. Dashboard scope and useful next steps

The dashboard continues to show current campaign rows and operational readiness. Its count is labelled **shown on this page**. Reporting placeholders invite selection of an actual campaign instead of displaying fabricated seller financial cards.

G08 still lacks a seller-wide aggregate contract. A sum across one cursor page, an average of ratios or a page row count labelled “all campaigns” would mislead the seller. F03 implements none of those.

## 20. Explicit metered diagnosis

POST `/api/v1/campaigns/{campaign_id}/analyze` requires `ads.read` plus `ads.manage`, dates and a stable key. It is never called on page load, filter change or report refresh. A confirmation states its metered nature and exact period.

The same campaign/immutable period shares one logical promise/key. A different period requires another explicitly confirmed action. HTTP 201 creation, 200 replay and 202 RUNNING are validated. Invalid output, insufficient data, rate/cost denial and dependency failure retain their separate states without automatic retry.

Paid diagnosis remains disabled in production until provider/context composition and admission/accounting readiness have executed evidence. A provider key or passing fixture cannot close that gate.

## 21. Saved advisory runs and evidence

GET recommendations is a per-campaign UUID-paginated collection, with no date filter, global feed or by-run GET. Existing runs can be read independently of paid analysis.

Cards distinguish RUNNING, COMPLETED, INSUFFICIENT_DATA and FAILED. Completed/insufficient results require the corresponding validated diagnosis shape. Summary, signal, likely causes, confidence, caveats, evidence values/reasons and prompt/model provenance come from the returned result/snapshot.

`executable:false` is required. Suggested budget values and AI text cannot issue Meta actions; there is no Apply API/button. A new-proposal link is navigation requiring fresh authorized selection, input and review. Evidence-ID links/customer-order reads are not invented.

A RUNNING result missing from the visible collection page has explicitly unavailable current status there. Refresh/page navigation uses only that exposed collection. It never fabricates a poll/status route or silently loads all pages to find a run.

## 22. Engineering commands and test evidence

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

The suite covers supported filters/cursor reset, date versus UUID cursors, UTC/DST/calendar conversion, true zero versus null, exact ratios/fractional centimes/already-percent units, unsafe integer rejection, chart gaps, provisional/historical observations, reasons/denominators, no page-derived totals, 403, identity-switch late reads, action ambiguity, stable metered keys and advisory-only cards.

At the phase checkpoint, 122 unit/UI checks and 22 browser checks pass, including F01/F02 regressions. The affected six F03 browser checks were rerun after the chart-legibility refinement. Current complete command/artifact receipts live in [frontend readiness](../../frontend/docs/frontend-readiness.md).

Test-only MSW/data and the separate browser harness are not imported by the production entry. Real action/paid flags stay false; tests supply enabled runtime construction only to their isolated fixture entry. API routes are intercepted and unexpected routes return 404. No backend state, provider writes or LLM billing is used to pass renderer tests.

## 23. Exact manual read-only checks

Start/rebuild the local frontend from the repository root:

```bash
./scripts/dev-compose.sh --profile frontend up -d --build --wait frontend
```

Open `http://127.0.0.1:5173`. A genuine host identity/catalog bridge and the precise allowed browser Origin are prerequisites. Missing host shows setup. Current Origin probes return 403; unconfigured browser access is BLOCKED even though CLI health succeeds.

For HTTP verification, use a genuine authorized CLI bearer in an ephemeral shell variable. Never paste it into the app or save it as a frontend environment variable. The selected campaign must come from an authorized campaign GET; if the page is empty, individual/daily/recommendation checks are BLOCKED rather than seeded.

```bash
API_BASE=http://127.0.0.1:8000
DATE_START=2026-10-01
DATE_END=2026-10-04  # exclusive UTC end
# Supply TOKEN through your authorized session tooling. Keep it private.
curl --silent --show-error --get "$API_BASE/api/v1/campaigns" \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode 'status=ACTIVE' \
  --data-urlencode 'created_from=2026-10-01T00:00:00Z' \
  --data-urlencode 'created_to=2026-10-03T23:59:00Z' | python3 -m json.tool
curl --silent --show-error --get "$API_BASE/api/v1/analytics/campaigns" \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "date_start=$DATE_START" --data-urlencode "date_end=$DATE_END" | python3 -m json.tool
# CAMPAIGN_ID must be an actual authorized campaign UUID from the prior read.
curl --silent --show-error --get "$API_BASE/api/v1/analytics/campaigns/$CAMPAIGN_ID" \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "date_start=$DATE_START" --data-urlencode "date_end=$DATE_END" | python3 -m json.tool
curl --silent --show-error --get "$API_BASE/api/v1/analytics/campaigns/$CAMPAIGN_ID/daily" \
  -H "Authorization: Bearer $TOKEN" \
  --data-urlencode "date_start=$DATE_START" --data-urlencode "date_end=$DATE_END" | python3 -m json.tool
curl --silent --show-error "$API_BASE/api/v1/campaigns/$CAMPAIGN_ID/recommendations" \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
```

Use only returned cursors: `--data-urlencode 'cursor=<returned UUID>'` for collections and `'cursor=<returned UTC date>'` for daily. Replace those descriptive markers with actual values. Choose valid periods through the server's current validation, not an assumed maximum. The example creation end is an inclusive instant, not an entire-day shortcut.

Check exact browser admission independently with `curl -i -H 'Origin: http://127.0.0.1:5173' "$API_BASE/health/ready"`. Non-Origin CLI success does not prove browser CORS or authorize an Origin-stripping proxy.

To manually step through populated **synthetic** rendering safely:

```bash
cd /home/oussama/Documents/marketing_ai/frontend
npm run build
npm run build:harness
npx playwright test tests/monitoring.spec.ts --project=f03-isolated --debug
```

The inspector supplies host/API fixtures. Opening the harness preview alone supplies neither. Never deploy `dist-harness` or substitute fixture arithmetic for real observation evidence.

## 24. Debugging and remaining prerequisites

| Symptom                                              | Meaning / next check                                                                |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------- |
| Empty campaign/report page                           | A valid empty read; do not fabricate total, trend or delivery facts                 |
| Unavailable metric with zero-spend/confidence reason | Preserve server reason and denominator; do not substitute zero/orders               |
| 403 from browser Origin                              | Exact CORS configuration or authorization must be resolved by its owner             |
| Report schema failure                                | Check safe integers, MAD, units, campaign/period correspondence and source contract |
| Local reconciliation plus external PAUSED            | Still unresolved; external-looking state is not recovery evidence                   |
| Analysis blocked/rate/cost denied                    | Paid readiness/admission is separate from reading existing advice                   |
| RUNNING absent from current page                     | Current status unavailable here; only collection reads exist                        |
| Missing populated live report                        | Real observations/context/provider and arithmetic acceptance are needed             |

Platform integration owns identity/catalog/media. Backend deployment owns browser admission and protected gateway/provider/context composition. Backend/product owns G07 execution/recovery contracts, G08 any future seller aggregate, and G11 acceptance defects. These remain separate approved work; F03 does not change their policy.

The local zero-snapshot/empty-response evidence is real and narrowly scoped. Populated financial/diagnosis LIVE and production acceptance remain BLOCKED. Renderer fixtures cannot demonstrate delivered-order arithmetic, external provider synchronization or actual cost-control correctness.
