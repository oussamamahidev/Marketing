# Atlas Studio design system · implemented F01–F05

The 2026-10-20 [route audit](../../docs/verification/ROUTE_AUDIT.md) preserves these tokens while adding route-specific guidance when host identity is unavailable. Shared navigation must frame each feature's distinct content.

Maroc Affiliate retains its product name. Atlas Studio is its visual direction: warm paper, confident forest navigation, editorial headings, original arch/diamond linework and saffron calls to action. The design makes setup and unavailable states useful; it adds no fabricated business data.

## Central tokens

`src/app/styles.css` owns the Tailwind theme and CSS properties.

| Token               | Value               | Use                                    |
| ------------------- | ------------------- | -------------------------------------- |
| `--canvas`          | `#F7F4EB`           | Workspace background                   |
| `--surface`         | `#FFFEFA`           | Paper cards and dialogs                |
| `--forest`          | `#163F35`           | Rail, hero and principal actions       |
| `--ink`             | `#192E29`           | Body copy                              |
| `--muted`           | `#56675B`           | Readable supplementary text            |
| `--saffron`         | `#F0B544`           | Main studio action with dark ink       |
| `--danger`          | `#A63736`           | Revocation/error actions               |
| `--positive-ink/bg` | `#24543A / #E8F1E9` | Observed positive status               |
| `--warning-ink/bg`  | `#795013 / #FFF0CF` | Attention and currency incompatibility |
| `--space-unit`      | `4px`               | Spacing foundation                     |
| `--radius`          | `20px`              | Principal surfaces                     |
| `--duration`        | `180ms`             | Restrained interface transitions       |

These are design values, not business thresholds. Body text starts from the browser's 16px size. Secondary text and control labels have a 13px floor; narrative/controls generally use 15–16px. Fraunces headings range from compact section labels to the studio display. Money uses tabular numerals. Increasing browser text size and 200% zoom are part of manual verification.

Selected Latin Fraunces normal/italic and Manrope variable WOFF2 files are self-hosted in `public/fonts/`; their SIL Open Font License notices are retained in `public/licenses/`. Fonts use `font-display: swap` and system/Georgia fallbacks, including fallback for characters outside the selected Latin files. No external font CDN is contacted. The brand/hero artwork is original SVG (`shared/ui/brand.tsx`, `public/brand-mark.svg`), decorative and hidden from assistive technology.

## Components and meaning

`PageHeader` defines page hierarchy and one principal action. `EmptyState`, `PageSkeleton`, `Notice`, `ErrorState` and `PermissionDenied` keep missing identity, absent data, dependency failure and denied access distinct. Error copy is mapped from safe codes; broad validation locations are never presented as invented field paths.

`StatusBadge` labels include a namespace such as “Meta connection” or “Campaign business state”. A published record is not displayed as active spending. An inactive account and a currency mismatch are explicit blockers. `MoneyValue` formats integer centimes exactly, and `MetricValue` retains null/availability/estimate labels; no client profitability calculation occurs.

Radix dialogs provide modal focus containment and Escape handling; explicit focus return supports buttons outside a Radix Trigger. Disconnect requires confirmation and displays the failure while current reads refresh. Mobile navigation uses the same primitive. Native labels/selects/buttons, visible focus rings, a skip link, semantic table headers/captions and scrollable table regions remain keyboard accessible.

## Layout and interaction

The desktop forest rail stays visible above 900px; smaller screens use a navigation dialog. Content stacks below 650px, with account cards and reporting placeholders adapting to available space. Tables scroll inside their region rather than expanding the page. Density changes table padding only.

The wide studio panel is the overview's focal point. Operational reads sit below it. The preparation view uses a chapter rail and actual account/selector readiness. Reporting placeholders are labelled “No campaign selected” and show no totals. Future-route availability explanations share the shell without claiming implemented analytics or AI.

Reduced-motion media preferences disable transitions/animation. Saffron uses dark text, warning colors retain explicit labels, and status meaning does not depend on color. Automated axe checks cover the selected real rendered states; manual zoom, keyboard and screen-reader review complement them.

## Browser artifacts

- `screenshots/f01-desktop-setup.png`: built application with no host identity.
- `screenshots/f01-desktop-workspace-fixture.png`: built application with test-only host/API fixtures.
- `screenshots/f01-mobile-connections-fixture.png`: 390px built application with labelled test-only account data.

These screenshots document implemented layout, not live provider integration or financial workflow success.

## F02 creative studio and review paper

The proposal wizard has a numbered chapter rail, spacious central form and a context disclosure. The rail represents input/review navigation, never fabricated graph progress. Below 900px the context is initially collapsed; mobile fields and actions stack without page overflow. Unsaved navigation uses a focus-managed confirmation.

Full review aligns server references/instructions/version with exact MAD budget, then places an authorized ad concept beside AI explanation/evidence. Copy is escaped text; absent authorized media has a neutral labelled placeholder. The same-session limitation is prominent. There is no fabricated placement preview or audited-financial label on AI advice.

Approval/publication dialogs use quiet paper summaries with material fields, server hash/version/expiry and explicit human intent. Request, decision and publication occupy separate routes. Pending, unknown, disabled and published-paused states remain visually and verbally distinct.

New artifacts: `screenshots/f02-desktop-review-fixture.png` and `screenshots/f02-mobile-review-fixture.png`. These are actual Chrome renders of the separately built, intercepted test fixture workflow. Selected desktop/mobile review states pass axe; live provider behavior and a complete assistive-technology audit are separate evidence.

## F03 editorial campaign reports

Campaign tables prioritize honest references, local versus external state, failure/warning and creation/update instants. Authorized filter choices sit in a quiet control paper. The report hierarchy is period/campaign → meaningful available/estimated metrics → cohort explanation/provenance → spacious daily plots and fine-rule table.

Forest, purple and blue series use existing shared tokens. Each plot has units, UTC date/page context, focusable observation interpretation and nearby source values/reasons. Estimates are labelled/dashed; null or missing days break lines. Narrow screens use labelled scroll regions to preserve chart text legibility rather than shrinking labels below readable size. Financial formatting retains exact units and ratio metadata.

Diagnosis cards are advisory papers with confidence, caveats, supplied evidence and executable:false. No celebratory financial motion, optimistic status or Apply action is introduced.

Actual artifacts: `screenshots/f03-desktop-report-fixture.png` and `f03-mobile-report-fixture.png`, captured from the separately built intercepted renderer. These demonstrate design/accessibility states and synthetic source values; they are not a real financial ledger or populated provider acceptance evidence.

## F04 contextual assistant and attention feed

The four-intent rail pairs quiet numbered choices and meaningful icons with a warm paper transcript. Saved history and structured result panels are distinct; an unsaved-in-tab request is explicitly labeled. Actual operation state replaces simulated token animation. Source facts, metric provenance, safe resource references and uncertainty set the hierarchy. Mobile stacks the workbench and uses a compact two-column intent grid; controls remain keyboard usable and reference text wraps without page overflow.

Notifications use a slim chronological rail, kind icon, readable UTC instant and deliberate acknowledgment/open controls. Page counts and the bell's observed-unread dot describe their actual evidence; no fabricated exact total. The admin screen uses a restrained impact notice, version summary and focus-managed confirmation, with no optimistic switch or playful global-control treatment.

Actual Chrome artifacts: [desktop assistant fixture](screenshots/f04-desktop-assistant-fixture.png), [mobile assistant fixture](screenshots/f04-mobile-assistant-fixture.png), and [normal local Docker empty assistant](screenshots/f04-local-empty-assistant.png). Selected assistant/mobile axe and keyboard checks passed. Fixture renders establish interface behavior, not provider integration.

## F05 observed usability polish

Assistant textareas share font and visible focus treatment. Mobile icon/touch controls have at least 44px target dimensions; inline action links retain usable height. Long account names disclose their full text in the account dialog and a title, without expanding the page. Lazy views retain the shell. Cold Help navigation waits for the support section, scrolls below the top bar and moves keyboard focus. Offline state is explicit, and the unread-only checkbox avoids an asynchronous controlled-state flicker.

The route audit covers every registered family and long labels. Selected desktop/mobile axe, keyboard, reduced-motion and page-overflow checks are evidence for those states, not complete accessibility certification. Real [desktop blocked review](screenshots/f05-desktop-blocked-review-fixture.png) and [mobile blocked review](screenshots/f05-mobile-blocked-review-fixture.png) preserve financial warnings rather than hiding them for visual symmetry. Compare them to the [static concept](../../docs/frontend/atlas-studio-concept.svg) as a direction, not a pixel template. Current bundle/navigation measurements have no owner-approved pass threshold or production latency claim.
