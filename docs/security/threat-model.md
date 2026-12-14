# P20 threat model

This model describes the implemented service boundary. It is not a claim that a
configured local Docker stack is ready for production. The binding context and
business constants remain authoritative.

## Assets and boundaries

Protected assets include seller commerce data, OAuth credentials, advertising
budgets, exact approvals, external execution intent, AI spending reservations,
conversation history, immutable audit evidence and global write control.

```mermaid
flowchart LR
  Browser[Untrusted browser or API client] --> HTTP[Origin and body admission]
  HTTP --> Identity[Trusted signed identity]
  Identity --> Redis[Ephemeral seller and principal quotas]
  Redis --> UseCase[Authorized application use case]
  UseCase --> SQL[Authoritative tenant scoped PostgreSQL]
  UseCase --> Reads[Configured commerce and Meta read ports]
  Reads --> Model[Untrusted model output]
  Model --> Validation[Deterministic policies and exact approval]
  Validation --> Gate[Durable audit and SQL write control]
  Gate --> Meta[Fixed Meta mutation gateway]
```

Clients, seller text, provider bodies and model output are untrusted. Identity
verification trusts only the configured issuer, audience and fixed signature
algorithm. Repository queries derive seller scope from the verified principal.
Redis admits requests but cannot approve money or establish ownership. PostgreSQL
owns durable business state. Trusted deployment composition supplies integrations;
request payloads cannot select gateway factories, credentials or arbitrary tools.

## Threats, controls and residual exposure

| Threat | Concrete attempt | Implemented boundary | Evidence / remaining responsibility |
|---|---|---|---|
| IDOR | Seller A supplies B's campaign/thread/approval UUID | Principal-derived scope on queries and use cases; scoped 404 | Tenant, campaign, approval and assistant security suites plus real SQL tests; new routes must preserve this boundary |
| Identity confusion | Alter seller claim, duplicate Authorization, downgrade JWT algorithm | Fixed HS256 verifier, issuer/audience/expiry checks, strict UUID principal; duplicate auth rejected | P04 and P20 auth regressions; production key distribution/rotation belongs to the platform |
| OAuth forgery/replay | Modify state signature or use expired/different-session state | Canonical signature verification, bounded state lifetime and session/seller binding | P07 vault/state tests; actual Meta app review, TLS callbacks and credential vault still need deployment composition |
| CSRF | Cross-site form or cookie-only write | No cookie auth; explicit bearer required; Origin allowlist denies foreign requests before execution; CORS credentials disabled | P20 browser/cookie tests; introducing cookie auth requires a new CSRF design |
| Browser data exfiltration | Malicious frontend reads sensitive JSON | Exact CORS origins, no wildcards, no-store, no-referrer and nosniff | Success/error/preflight/header tests; frontend owns safe token storage, DOM escaping and document CSP |
| SQL/command injection | Put SQL or shell syntax in seller instruction | Typed schemas and parameterized SQLAlchemy queries; no seller-supplied shell/process execution | Existing repository/validation tests; deployment tooling is trusted developer input |
| Prompt injection | Instruction asks AI to reveal credentials or publish directly | Limited context, typed intents, fixed graph/tool ports, strict output parsing and deterministic policies | AI eval and assistant-tool tests; new tools require explicit permission and data review |
| Tool abuse / excessive agency | Model invokes pause/publish/budget change without approval | Advisory results cannot execute; mutation requires authorization, policies, approval, idempotency and audited SQL write admission | P11–P19 workflow/security tests; HTTP rate admission adds no financial authority |
| Model cost abuse | Spam generation/diagnosis/messages, rotate users | Shared seller AI-minute quota plus seller/principal quota; persistent SQL daily reservations, token/cost/graph bounds | Real Redis concurrency/isolation and P10/P17/P18 reservation tests; fixed-minute boundaries can burst |
| Meta write abuse | Flood create/approve/publish/pause/resume | All verified HTTP requests consume authenticated seller/principal quota; existing exact approval/idempotency/kill gate remains | P20 sensitive route denial and P12–P19 regressions; workers retain their own typed limits/control guards |
| SSRF | Supply loopback, metadata IP, userinfo, encoded host or suffix match as media | Central exact HTTPS DNS-host reference policy; standard TLS port; ambiguous authorities/literals/local names rejected | P20 SSRF/configuration and P06 contract tests; **no server media downloader exists** |
| DNS rebinding / redirect SSRF | Approved name resolves privately or redirects to metadata service | Current media references are never fetched by this service | Future retrieval must revalidate DNS and each redirect, pin public addresses while preserving TLS/SNI, prevent environment proxy bypass and apply explicit read/body/redirect bounds; hostname validation alone is insufficient |
| Token/PII leakage | Exception, provider URL, headers or prompt enters logs | Allowlisted events/fields; raw messages, args, exceptions and unknown extras omitted; protected settings excluded | P20 canary logging, HTTP safe-error and P07 vault tests; review external gateway/provider logging separately |
| Body/JSON exhaustion | Chunked huge body, false length or compressed payload | Required byte ceiling before parsing; actual chunks counted; false/duplicate lengths and nonidentity encoding rejected | Below/at/above and raw ASGI tests; ingress must bound slow-client time, header size and connection concurrency |
| Supply chain | Vulnerable lock entry or secret in new source/doc/test | Locked scanner group; hash-required all-group audit and new-candidate secret gate | Executed scan evidence in P20 validation; advisory coverage is time-bound and scans do not prove package provenance or Git history safety |
| Dependency failure | Redis outage, poisoned counter, timeout, SQL outage | All authenticated admission fails closed with safe 503; existing critical SQL write/audit gates remain closed | Redis corruption/timeout and persistence regression tests; health liveness remains available |
| Ambiguous external mutation | Meta succeeds but response is lost | Durable execution intent and reconciliation; never blindly retry unknown writes | P12/P13 tests; Redis admission cancellation may consume quota, never authorizes retry of external work |

## Production assumptions and open responsibilities

Choose the required HTTP body byte ceiling through centralized configuration; it
has no invented default. Supply Redis URL/socket deadlines for authenticated API
use. Shared Redis requires verified TLS and ACL credentials. Protect counters from
eviction and unauthorized modification; restart resets their ephemeral allowance.

Keep PostgreSQL runtime credentials restricted; owner/DBA authority can change
DDL and lies outside ordinary append-only application guarantees. Terminate TLS
at a controlled ingress, configure HSTS there, trust forwarded headers only from
known proxies and restrict egress/network reachability. The API's header policy
does not configure a browser document or infrastructure firewall.

No live advertising action, real provider/identity acceptance, container OS audit,
penetration-test certification or disaster-recovery exercise is claimed by P20.
Future observability and deployment prompts consume these boundaries rather than
relaxing them.
