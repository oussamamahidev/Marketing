# Atlas Studio — creative direction for Maroc Affiliate

Design brief updated on 2026-10-11. “Atlas Studio” names this visual direction; the application remains **Maroc Affiliate**. Apply it to the five reviewed frontend prompts and their real API contracts.

![Static desktop and mobile design concept](atlas-studio-concept.png)

This is an original static visual concept, not a screenshot of an implemented application. Its empty states contain no fabricated campaign or profitability data. The illustration is decorative; it reports no campaign state.

## The identity

Build an editorial workspace where sellers develop campaign ideas and review evidence. Combine warm paper surfaces, a deep forest navigation rail, generous display typography, fine dividers, restrained saffron highlights and original geometric linework inspired by Moroccan craft. The interface should feel authored and recognizable across campaign creation, reporting and the assistant.

Keep the product name visible. Use a small original geometric brand mark when the existing platform has no supplied logo; do not replace an official brand asset without authorization. Treat Moroccan influence as a visual vocabulary of rhythm, arches and geometry. Decorations carry no claim about the seller, product or advertising results.

## Visual tokens

These are design values, **not business configuration or policy limits**. Put them in one frontend theme/token module and map component-library tokens to them.

| Token | Value | Use |
|---|---|---|
| `canvas` | `#F7F4EB` | Warm ivory page background. |
| `surface` | `#FFFEFA` | Main forms, tables and report surfaces. |
| `ink` | `#192E29` | Headlines, body text and numerical values. |
| `forest` | `#163F35` | Navigation rail, main buttons and selected controls. |
| `leaf` | `#295C49` | Supporting brand illustrations and hover surfaces. |
| `saffron` | `#F0B544` | Featured creation action and restrained emphasis; use ink text. |
| `muted` | `#56675B` | Secondary readable text. |
| `divider` | `#DEDCCE` | Decorative dividers and surface separation, not the only control boundary. |
| `control-border` | `#778176` | Visible input boundaries against light surfaces. |
| `danger` | `#A63736` | Financial/destructive warnings and error text. |
| `warning-ink` | `#795013` | Estimated/attention labels on `#FFF0CF`. |
| `positive-ink` | `#24543A` | Confirmed positive state on `#E8F1E9`. |
| `chart-purple` | `#5B52A5` | A labeled, distinct chart series. |
| `chart-blue` | `#256585` | A second labeled chart series. |

Colors identify semantic meaning consistently: brand saffron is not a success state. Add icons and explicit words for estimated, unavailable, uncertain and confirmed states. Never use green to imply campaign activation without the backend-confirmed state.

### Typography

Use **Fraunces** for the hero and selected major titles, paired with **Manrope** for navigation, forms, tables and body copy. Verify the chosen font source/license and self-host a small required subset during implementation; provide resilient system fallbacks. The concept export uses available fallback fonts, not a claim that the final font assets were installed.

- Display: 48–64px on spacious desktop headers, 32–40px on mobile; tight readable line height. Reserve this for one important heading per screen.
- Page titles: 28–36px. Section titles: 18–24px. Operational body: 15–16px; supporting labels: 13–14px.
- Money and operational tables use the body family with tabular numerals, sufficient width and aligned currency labels.
- Keep long assistant explanations and review copy comfortably readable. Important financial terms and confirmation details do not become tiny caption text.

### Shape, spacing and artwork

Use a consistent spacing scale and a 12-column desktop composition. Comfortable surfaces have 18–24px corner radii; inputs and tabular controls use a tighter radius. Use fine borders and a subtle shadow only where hierarchy needs it. Maintain clear whitespace between sections instead of wrapping every label in its own card.

Commission or draw a small original SVG vocabulary: concentric arch lines, interlocking diamond outlines and one abstract geometric brand mark. Use them on the studio hero and empty states at restrained contrast. Position illustrations away from text and focus rings; mark them decorative. Essential copy belongs in HTML, not a raster image. Financial tables, approval dialogs and analytics plotting areas stay visually quiet.

## Screen-by-screen composition

| Screen | Creative treatment | Contract constraint |
|---|---|---|
| Overview | Editorial heading; wide forest campaign-studio panel with saffron action; quieter operational readouts and recent campaign list below. | No invented seller-wide KPIs. Use setup/empty states when live data is absent. |
| Connections | Clear account rows on paper surfaces; connection status and currency badges; one helpful onboarding panel. | Start is not a complete OAuth redirect. Unsupported onboarding has an actionable unavailable state. |
| Campaign studio | Vertical numbered chapter rail, generous form workspace, focused selection panels and a concise context column. | Generate creates a new draft. No persisted autosave/edit or made-up progress stages. |
| Proposal review | Actual creative/copy preview with an editorial explanation panel; separate authoritative fields and approval metadata. | Preview is labeled an ad concept, not an exact Meta placement. Missing full review data blocks dependent decisions. |
| Approval/publication | A sober, paper-like summary with prominent account, amount, version, expiry and explicit confirmation. | No decorative success animation before confirmed state; publication and activation are separate. |
| Campaign list/detail | Fine-rule operational table, clear status chips and a product/media accent only when authorized metadata exists. | No assumed budget, sync timestamp, creative or history fields in the campaign response. |
| Analytics | Report-style sections with readable metrics, a clear Meta-versus-delivered distinction and sparse, labeled charts. | Per-metric estimate/unavailable handling; no fabricated chart series, totals or ratios. |
| Assistant | Contextual workbench with four intent choices; structured answers/evidence on a paper-like transcript. | Completed-result POST SSE, not fictional token streaming or a free-form tool agent. |
| Notifications | Chronological feed with a slim visual rail, meaningful icons and readable timestamps. | Bell dot or loaded-item count, never an invented total unread badge. |
| Admin | Restrained control panel with visible impact statement and strong confirmation hierarchy. | Platform admin plus permission; no invented audit/alert pages. |

### The overview in detail

The hero says something useful such as **“Your next campaign starts with a clear idea.”** It introduces campaign creation and provides a real authorized action or explains what setup is needed. Its abstract art is original geometry, never a fake growth chart. Place connection/account readiness nearby only when supported by the real responses.

Below the hero, show the selected campaign's delivered-order ROAS, estimated contribution and informational Meta ROAS only if that selected campaign is known and the corresponding summary was fetched. Label the campaign and reporting period. Otherwise use an honest “Choose a campaign” or “Awaiting synced data” state; do not imply a seller-level aggregate.

Use a recent campaign table and a connection/setup panel to support the next step. A missing approval inbox is not a reason to draw fake approval counts. The empty state is deliberately designed and remains useful.

### The campaign studio in detail

Give the wizard a distinctive studio composition rather than a row of indistinguishable forms. Chapter labels remain short: Account, Product & creative, Direction, Review. The first three chapters collect authorized inputs; generation produces the new proposal for review. Permissions, missing integrations and absent canonical data can block a chapter with a visible explanation.

Desktop can use a central form and side context summary. On mobile the chapter indicator compresses, context becomes a disclosure and the principal action remains reachable without hiding focused inputs behind a sticky footer. A context summary is read-only when no edit endpoint exists.

The generated ad-concept preview uses the actual approved media metadata and generated text, safely rendered. If media is unavailable, show a neutral creative placeholder with a clear label. No stock photo or invented product can stand in for the seller's selected creative.

### The assistant in detail

Use a compact intent selector with clear verbs: Explain campaign, Inspect metrics, View recommendations, Draft a proposal. Campaign/period context appears above the transcript and the composer adapts to the chosen intent. Structure results into text, evidence and safe navigation actions when those fields actually exist.

Show “Working on your request” while the backend operation is running. Do not animate a typing simulation that suggests model tokens are arriving. “Stop listening” describes transport cancellation. Only actual confirmed results get a success indicator.

## Motion and responsive behavior

Use short 140–220ms transitions for focus, hover, disclosures and route content; centralize duration tokens. Reserve a gentle one-time reveal for the decorative hero. Honor reduced motion and do not animate financial numbers, fake graph progress, waiting charts or indefinite decorative loops.

Desktop navigation can use a 224–248px rail. At narrower widths, use a compact rail/drawer and one clear mobile header. Mobile layouts stack in reading order, retain full labels and use an accessible card alternative or labeled horizontal scroll for dense tables. Design for 360px-wide phones through wide desktop layouts; do not let a preview-only desktop layout dictate the actual application.

## Empty, blocked and uncertain states

- Empty: a restrained illustration, useful title and one real next action. Example: “No campaigns yet” with creation available only when authorized prerequisites exist.
- Missing integration: short product language and a useful contact/setup instruction. Keep implementation identifiers such as `G04`, stack traces and module names in developer documentation.
- Missing metric: em dash plus **Unavailable** and a concise reason, not a blank card or default zero.
- Estimated metric: visible **Estimated** label and explanation of the backend's captured assumptions.
- Unknown mutation outcome: a calm warning panel saying the result is not confirmed; explain that the user should check status before another action. Do not display a red failure toast that claims no external object exists.

## Deliverable quality bar

A creative visual direction must be implemented throughout the real interface, including empty/error/blocked states. Create actual reusable tokens and original vector details. Adjust component-library defaults to this design. Keep operational density and accessibility while giving each workflow an appropriate composition.

During F01 create a design-system note and a representative shell/empty overview. During F02–F04 apply the screen compositions above. During F05 inspect real desktop/mobile screenshots, contrast, text overflow, focus, loading/blocked states and the intended restrained motion. A static concept is design evidence only; it is not an implementation or live integration PASS.

Theme verification: the specified normal text/background pairs were checked at a minimum 4.5:1 contrast, and the specified light-surface control boundary at a minimum 3:1. This checks the listed token pairs only; implemented focus, charts, responsive layouts and actual component combinations still need F05 verification.
