# Maroc Affiliate AI Marketing Assistant — Repository Masterclass b Darija

L9raya b Darija clavier français, source-backed engineering w English interview practice. Evidence snapshot 6 Dec 2026.

## Table des matières

- [00. Kifach tsta3mel had masterclass](#chap-00)
- [01. Lmochkil business w COD](#chap-01)
- [02. Stack w choix dyal technologies](#chap-02)
- [03. Fundamentals dyal software engineering](#chap-03)
- [04. Architecture globale w boundaries](#chap-04)
- [05. Carte du repo w inventory](#chap-05)
- [06. Startup, lifecycle w composition](#chap-06)
- [07. Walkthrough P00–P24 w F01–F05](#chap-07)
- [08. Request lifecycle end to end](#chap-08)
- [09. PostgreSQL, SQLAlchemy w integrity](#chap-09)
- [10. HTTP contract w API design](#chap-10)
- [10A. Atlas Studio w backend integration](#chap-10a)
- [11. Identity, permissions w security](#chap-11)
- [12. Event loop, Celery w distributed reliability](#chap-12)
- [13. AI engineering, LangGraph w MCP](#chap-13)
- [14. Business state machines w profitability](#chap-14)
- [15. Failures, retry boundaries w recovery](#chap-15)
- [16. Tests, quality w accepted evidence](#chap-16)
- [17. Docker, delivery w restore](#chap-17)
- [18. Logs, metrics w distributed tracing](#chap-18)
- [19. Capacity, performance w scaling](#chap-19)
- [20. ADRs w alternative designs](#chap-20)
- [21. Incident reasoning](#chap-21)
- [22. Senior review and readiness](#chap-22)
- [23. Rebuild progressively with safe fixtures](#chap-23)
- [24. 150 sou2al d entretien w ajwiba Darija / English](#chap-24)
- [25. Soutenance, démonstration w jury](#chap-25)
- [26. Kifach tfker b7al senior](#chap-26)
- [27. Exercices pratiques avec solutions](#chap-27)
- [28. Revision, cheatsheets w self assessment](#chap-28)
- [Annexe A. Inventory source, imports, tests, versions](#chap-annexe-a)
- [Annexe B. HTTP matrix dérivée du source](#chap-annexe-b)
- [Annexe C. Code excerpts, claim ledger w validation](#chap-annexe-c)

<a id="chap-00"></a>

## 00. Kifach tsta3mel had masterclass

Qbel ma t7fed smiyat libraries, jawb 3la wa7d sou2al. Ila Meta jawb b timeout, wach t9der t3ref men PostgreSQL wach campaign tsaybat? Ila jawbk howa “non, khas observation dyal provider”, rak bditi katfker f boundaries. Ila la, chapitre 14 w 15 homa aham mn syntax dyal React.

**Diagnostic.** Chre7 far9 bin contraint unique w check dyal Python. Rsem deux seller IDs kayt9asmo nafs API. 7seb 65 MAD b centimes. 3ti example fin async task katw9ef 7it katsenna I/O. Qelleb 3la diff bin HTTP 200 w success métier f streaming.

**Parcours.** P00–P05 kay3ti domaine, setup, identity w SQL. P06–P08 kaydkhel l commerce w Meta men boundaries. P09–P14 kaybni mn draft 7ta write/recovery. P15–P18 kayjib data, profitability, diagnosis w assistant. P19–P24 kaybni governance, delivery, recovery w handoff. F01–F05 khassek tqrahom m3a routes li kayconsume.

**Technique dyal l9raya.** Qra schema dyal request, 7edded chkon kayverify seller, tbe3 l-call, tabe3 commit, w khrej condition wa7da dyal failure. F kol boucle kteb assertion 9bel ma tchof test. F entretien khdem b situation, choix, failure w evidence.

**Niveau d evidence.** IMPLEMENTED katsignifi l-code kayn. PARTIALLY IMPLEMENTED kat3ni l-mechanism kayn b gap. DOCUMENTED ONLY kat3ni intention/document. PROPOSED howa design jdid. UNVERIFIED kat3ni ma3ndnach preuve suffisante. Test simulated kayqder y2ekked invariant, w test réel local y2ekked SQL/Redis l-local. Acceptance dyal identité/provider/staging kat7taj evidence dyalha.

**Base d audit.** Git HEAD `caef04cf1e5594144823e13b5da6b9c429a76cce`, worktree fih modifications w fichiers untracked deja, 6 Dec 2026. Fingerprints dyal analyse d octobre [PROJECT_UNDERSTANDING](docs/report/PROJECT_UNDERSTANDING.md) t9arno m3a scan jdid. L-prompt f Downloads howa brief historique. L-source actuelle hiya lpreuve dyal comportement. L-historique “REJECTED” w “NO-GO” ma kaytw7doch b unit test focused.

**Recall.** Chno far9 bin code mawjoud w integration accepted?
**Navigation.** 7ell [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) w 7edded trust boundaries.
**Checkpoint.** Qyess wa7d claim b path source w wa7d claim b dated report.

<a id="chap-01"></a>

## 01. Lmochkil business w COD

Seller 3ndo produit, stock, creative, compte publicitaire w budget. Kay7taj yjma3 l-facts dyal platform, yprepare campaign, ytlob approval lmaterial exact, w ychof natija b ventes réellement livrées. Ila dar kolchi f spreadsheets w console Meta, stock w prix y9dro ytbdlo bin preparation w publication, w tracking Meta ma kaychoufch kol retournement dyal cash on delivery.

**Actor w assets.** Seller howa périmètre métier. Manager kayprepare, approver kaydecidi, viewer kayqra. Ad account howa lasset provider li fih currency w access; campaign hiya lobjectif, ad set kayhmel ciblage/delivery, ad kayrbet créatif. Creative katji men Content Hub w stock men Inventory; wa7d UUID howa reference, ownership khaso check.

**COD lifecycle.** Commande t9der ttsajel bla livraison, ttsed fel confirmation, tterfed f livraison, wla ttrje3 mor livraison. Order cohort hiya groupe d commandes lié b règle attribution w période. Recognized revenue katjma3 montant livré w katna9as reversals. Rbe7 li b9a mor advertising spend, livraison w COGS smiyto contribution.

**Hypothèse bach t7seb.** Spend 600 centimes. Delivered gross 4,000. Returned 400. Delivered count 2 b 350 centimes par livraison f had exemple synthétique. COGS 1,600. Net 3,600. Total cost 2,900. Contribution 700. Delivered ROAS 6. Delivered acquisition cost 300 centimes par commande. Ila Meta purchase value 6,000, provider ROAS 10, informatif. 350 f had exemple pedagogique ma hiyach l assumption officielle 35 MAD.

**Denominators.** `calculate_profitability` kayqsem net 3la spend li aligné m3a période; spend zero kay3ti raison `ZERO_AD_SPEND`, missing tayb9a missing. Rate dyal cancellation katsenna confirmation-eligible cohort, return katsenna attempted-delivery cohort. Tqsem 3la place-orders f kol ratio t9der tkhrej percentage ghalet. L-rules dyal provenance, revisions w attribution [profitability](docs/architecture/profitability.md) w source [analytics.py](src/marketing_ai/domain/advertising/analytics.py#L139).

**Scope.** L-assistant kayqra commerce, kaydir orchestration advertising w kaykhzen evidence. L-host kaymlek identité. Orders kaymlek fulfilment. Meta kaymlek remote delivery. SQL dyal app kaymlek décision locale, historique w projections.

- Lpersonne non-tech. Tsayeb proposition b facts men magasin, humain yconfirmi chno ghadi ytpost, w tsift report b flous li wslou.
- Junior. React kaycalli FastAPI. Use case kaychecki auth, scope w policy, kaypersisti snapshot, gateway kayhder m3a fournisseur.
- Senior. L-core howa durable intent + exact approval + external effect ambiguous. Projections katcoupli commerce cohort revisions b provider reporting dates.
- Recruiter. Full-stack advertising assistant b structured AI, SQL consistency, tenant access, async worker w governance.
- Jury. Mezyan nshowi test b zero spend w nfer9o simulation men actual tenant read w live provider acceptance.

**Recall.** 3lach provider ROAS 10 t9der tkhbi contribution négative?
**Navigation.** Tbe3 `CommerceEvidence` 7ta `calculate_profitability`.
**Checkpoint.** 3awd exemple b spend zero w 7edded chno yb9a displayable.

<a id="chap-02"></a>

## 02. Stack w choix dyal technologies

Version f manifest hiya range wla pin, lockfile hiya resolution, runtime image digest hiya artifact reference. Ila interview sowl 3la latest version, lpreuve hna hiya [pyproject](pyproject.toml), [uv.lock](uv.lock), [package-lock](frontend/package-lock.json) w Dockerfiles. Inventory m3a resolutions kayji f chapitre 05.

- **Python 3.14 + type hints.** Interpreter kayexecute coroutines w classes. `Protocol` kaymchi b structural typing. mypy kayverify contracts offline, w Pydantic kayvalidi incoming runtime data. Alternative Go/C# t9der t3ti compile-time discipline diff, walakin integration ecosystem w team cost kaytbddl. Bla hints adapter y9der yrje3 shape ma kathmlouch use case. Example `MetaAdsGateway`.
- **Dataclass w enum.** Dataclass kaygenere init/equality; frozen kay7mi rebinding. `replace` katsayeb objet jdid via init; fields `init=False` khasshom soin, D01 howa preuve. Enum kayclosed vocabulary, transition function hiya li kat7kem valid edges.
- **ASGI / Uvicorn / Starlette / FastAPI.** Uvicorn kaydispatch ASGI scope, receive w send. Starlette katsayer middleware/router/stream. FastAPI kayresolve dependency graph dyal auth/settings/session w kaygenerate OpenAPI. Async route b blocking I/O t9der t7bes loop; framework wa7do may7ellch had lmochkil. Alternative Django/DRF ila app kat7taj admin w integrated ORM, hna scope kayfavori typed contracts.
- **Pydantic + settings.** `Settings` katvalidi env w typed policy. Schema HTTP katreject malformed payload, domain katreject business invalid data. `SecretStr` kayreduce repr leakage w kayb9a accessibilité explicite f adapter. Valid shape bo7do maythbet authorization.
- **SQLAlchemy async + psycopg + PostgreSQL 17 (local).** Engine kaypool connections, session kat7mel unit of work, Core/ORM kayproduce parameterized SQL, transaction katcommit constraints durably. Pool y9der ytsaturer. Bla SQL unique/locking concurrent requests y9dro ydupliqui. SQLite local maymthelch PostgreSQL locks/advisory features.
- **Alembic.** Revision DAG kaymchi men schema known l known. Migration katseparé deploy startup w API lifecycle. `create_all` utile f sandbox, ma kayrepresentich upgrade history. Upgrade compatible m3a rolling deploy t9dr t7taj expand/contract.
- **Redis 7.4 local + Lua.** In-memory store b shared time window, counters, lock tokens w broker. Lua kaygroup check+increment f server step. Redelivery/expiration mumkin. PostgreSQL persistence t9der torganizi quotas b durabilité walakin contention w latency differ.
- **Celery 5 + Beat.** Beat producer dyal scheduling, worker consumer. JSON task identity kay7mel references, worker kayreload facts. Late ACK ykhelli retry possible, idempotent effect darori. Temporal alternative ila durable orchestration multi-step kbret, b complexity deployment jdida.
- **httpx2 + Requests.** `httpx2.AsyncClient` kaydir HTTP pooling I/O async f commerce, bridge w model. Requests kayn f dependency set; async transport dyal workflows yverify men integration source, machi men smiya package. Deadline dzida f retries t9der tkber budget total.
- **LangGraph + LLM provider.** Graph kayroute typed state bin nodes, provider kayreply text/usage. JSON schema w semantic screening katbound shape w authority. One call sahl ila pas de branching, graph yban fih retry/exit, autonome tool loop kayzid risque w coût.
- **MetaAdsGateway + MCP-named HTTP bridge.** Typed methods kayhide provider operation names, timeout/error translation w protected credential resolution. Direct Graph API adapter alternative derrière nafs port. Wire actual POST tool/arguments ma howach preuve standard MCP.
- **JWT + vault.** HMAC fixed algorithm kayverify authenticity dyal trusted issuer. Vault kay7fed access token w kayrje3 opaque reference. HMAC rotation/delivery operational owner. Hosted OIDC/JWKS alternative khasso contract w migration. Readable JWT payload kayb9a sensitive.
- **React 19 + TypeScript + Vite + Router.** React render w hooks kaytie state to UI. TypeScript kaycheck in build. Vite kaybundle static JS/assets. Router kaychoose fragment route inside shell. Proxy fallback khas yb9a séparé men API. Build ma y3tich match runtime JSON.
- **Zod + TanStack Query.** Zod kayparse object f runtime. Query kay7kem cache, invalidation, loading w abort. Cash data khas ytsed m3a identity epoch; optimistic financial state y9der yghlet. Alternative raw fetch + state y9ll dependencies w ykther concurrency bugs.
- **React Hook Form / Radix / Tailwind / Lucide.** Form field state w validation, accessible dialog primitive, CSS styling, icons. Fraunces/Manrope typography. Kola library kat7ell interface layer, ownership katb9a backend.
- **pytest / Ruff / mypy.** pytest fixtures w assertions; Ruff lint/format; mypy type checks. Test mabqach guarantee production. `uv run --locked` kaychoose correct env contra bare system commands.
- **Vitest / Testing Library / MSW / Playwright / axe.** Unit and component, HTTP fixtures, real browser automation, accessibility checks. MSW simulation kayprove consumer behavior. Real provider contract w deployed TLS kay7taj repro indépendant.
- **OpenTelemetry / Prometheus / Sentry.** Trace causal snapshots, metric aggregation, scrubbed exception reporting. Failure diagnosis b timestamp/request ID kayt7ssen, secrets w cardinality kat7taj control. SQL audit role mkhtalef.
- **Docker / Compose / Nginx / GitHub Actions / GHCR.** Image reference kaypin runtime, Compose kaycompose local services, Nginx kayserve target static artifact w proxy, CI declares quality/release workflows. Digest promotion kaypreserve tested bytes. Some release tools absent men current tree.
- **PostgreSQL CLI / GPG.** `pg_dump` snapshot consistent, `pg_restore` recreates DB, GPG protects signed encrypted package. Drill kayverify keys/restore/migrations w authority; service state at provider b9a separate.

**Recall.** Chno kaycatch mypy w chno kaycatch Zod?
**Navigation.** Qelleb 3la `create_async_engine` w `RedisRateLimiter`.
**Checkpoint.** Fer9 dependency runtime men build/test f frontend manifest.

<a id="chap-03"></a>

## 03. Fundamentals dyal software engineering

**Separation of concerns/SRP.** Khas sabab dyal changement yb9a concentré. HTTP 422 serialization katsali f Presentation. Stock eligibility f Domain. Objectif CTA f policy. SQL index f adapter. Ila route kat7seb stock w katexecute SQL b mix, policy y9der yt3awed f worker. Example pur [policies.py](src/marketing_ai/domain/advertising/policies.py#L163) kayreturni reason codes.

**Coupling/cohesion.** Coupling howa ch7al module khas y3ref 3la internals dyal module akhor. Cohesion howa 3lach les opérations jama3 f nafs dossier. `PublishCampaign` kayorchestrate business steps, w port `MetaAdsGateway` katsayeb l-contract. `campaign_proposals.py` katcompose concrete services, kayn coupling f composition. Controller kay3ref gateway implementation f wiring w ma kay7tajch details wire f domain.

**Abstraction, encapsulation w value object.** `Money` katseddi integer centimes + currency f objet. 100 centimes w 100 MAD valid int syntax b ma3na mkhtalef. Value Object howa value b equality dyal contenus, entity `CampaignDraft` 3ndo identity stable. `DailyBudget` kaywrap amount, `PayloadHash` kayvalidate representation. Khata2 shay3 howa tkhlli float budget f model w tround mlli bghiti approval; approve bytes b amount déterministe.

**Interfaces/Dependency Inversion/DI.** Use case kaydependi 3la behavior, example `await reader.get(...)`. Composition kat3ti implementation. FastAPI `Depends` kayresolve inputs HTTP, use case constructor kayaccept port. Inversion of Control hiya framework kaycall application handler, w application hiya li katcall gateway. DI framework ma kaybanich f pure domain.

**Repository w Service Layer.** Repository kayencapsuli persistence operations b `seller_id`. Use case kayorganizi steps, error policy w transaction. Ila repository katcommit kol save, approve w audit y9dro yfsslo f crash. F source hna commits explicit f route wla transaction port f async workflows. Query due constraints and I/O remains in infrastructure.

**Adapter/Strategy/Factory.** Adapter kaytransform normalized command l wire. Strategy alternative implementation behind same port, example fake vs HTTP provider. Factory `create_app` kayproduce configured object. Runtime trusted `module:callable` factory configuration katrequire vetted package, maykonch bras arbitraire dyal untrusted request.

**DTO / serialization.** Request JSON kaywli Pydantic object, command kayrbet seller verified m3a material typed. SQL record persistence property kaywli output schema. F GET draft schema sghira w generate schema kbira; DTO choice t9der t7mi metadata w t3tel review durable. Browser contract khas ydwi m3a DTO actual.

**SOLID practical.** Open/closed t9dr tbeddel adapter via port; Liskov katsenna fake gateway yrespect semantics dyal typed failure, machi ay exception; Interface Segregation kaykhelli readers narrow; Dependency Inversion kaygol domain policies independently callable. Hna kaynin imports men use case l infrastructure, so architecture inspired b hexagonal and layered; review dependency arrows f chapitre 05.

**Bounded context.** Orders facts shape kaytmapa l advertising. Anti-corruption layer hiya translation w validation bach names dyal external service maywliwch direct domain truth. Bounded context logical boundary, microservice physical ownership/deploy boundary; hna adapters f nafs repo.

**Wrong approach pedagogique.** `if request.role == "admin": meta.create(request.body)` kaytrust payload identity, kaykhelli arbitrary input w ma kaykhzench intent. Approach mratba hiya principal verified → scope → exact approval → durable claim → typed gateway → result/unknown. Source [publish.py](src/marketing_ai/application/campaigns/publish.py#L89).

**Recall.** 3lach abstraction tayb9a s3ib ila gateway fake kaykdeb 3la partial success?
**Navigation.** Qelleb `Protocol` f domain, application/context w infrastructure/llm.
**Checkpoint.** 3ti wa7d test pur stock w wa7d test DB concurrency kaytestiw haja diff.

<a id="chap-04"></a>

## 04. Architecture globale w boundaries

**Design baseline.** Domain f centre. Presentation katcall application, infrastructure katimplement ports. P00 ADRs kay9smo logical ownership. F ready readers hna setup contracts m3a upstream, maynassbouch claim prod.

~~~mermaid
flowchart LR
  U[Seller or approver] --> B[Atlas Studio browser]
  H[Trusted platform host] --> B
  B --> A[Advertising subsystem]
  A --> C[Catalog and Inventory]
  A --> O[Orders and Content Hub]
  A --> L[LLM provider]
  A --> M[Meta Ads]
~~~

User kayselecti assets w kayakhod decisions. Host kayprovisi signed session w scoped selectors. Browser kaytsift REST bearer/SSE HTTP. Commerce kayrje3 read-only product, inventory, outcomes w media metadata. Model kayrje3 v structured wording. Meta kaydir remote operations li typed and authorized. Connection failure f host setup, failure f reads typed error, timeout f mutation uncertainty.

**Containers actuels.** API, worker w Beat kayuse nafs codebase, kol wa7ed process/connection pool. Migration one-shot. UI Vite f local optional. SQL volume durable, Redis ephemeral.

~~~mermaid
flowchart TB
  V[Vite frontend] --> B[Browser]
  B --> API[FastAPI process]
  M[Alembic one shot] --> PG[(PostgreSQL)]
  API --> PG
  API --> R[(Redis)]
  S[Celery Beat] --> R
  R --> W[Celery worker]
  W --> PG
  W --> R
  API --> E[External adapters]
  W --> E
~~~

Build frontend kay3ti browser assets. API SQL async f transactions w Redis Lua f admission. Beat howa li kaypublish JSON job. Worker kayre-read SQL w ya5od Redis lease w kaycall provider read adapter. Meta writes sensitive khas decision durable. Compose health check w dependency order kay7ssno local startup, staging acceptance arrangement akhor.

**Logical modules current.**
~~~mermaid
flowchart LR
  HTTP[API routes and dependencies] --> UC[Application use cases]
  UC --> D[Domain policies and values]
  UC --> PORT[Protocols]
  REPO[SQL repositories] --> PORT
  META[Meta adapter] --> PORT
  HTTP --> REPO
  HTTP --> AI[LangGraph]
  AI --> LLM[Infrastructure provider contract]
  AI --> D
~~~

Routes katcompose SQL w AI concrete dependencies. Application kaydelegate business policy. Infrastructure katimplement adapters w raw I/O. Arrow graph → LLM contract actual import. Ideal dependency direction ma kayms7ch coupling hadchi. F lock test khas test use case/SQL separately.

**External interactions.**
~~~mermaid
flowchart LR
  U[Authorized use case] --> G[Typed MetaAdsGateway]
  G --> R[Credential resolver]
  G --> B[Fixed HTTP tools bridge]
  B --> M[Meta API]
  U --> C[Product context]
  C --> K[Catalog]
  C --> I[Inventory]
  C --> O[Orders]
  C --> H[Content Hub]
~~~

Resolver kaytransform opaque handle l credential f runtime. Bridge operations allowlisted. HTTPS + deadline/protected secret provisioning dyal deployment. Context 4 reads kaybind identifiers to seller and never propagate unauthorized facts. Invalid response schema, account currency mismatch, expired token w unknown remote outcome mkhtalfin.

**Request + database interaction.**
~~~mermaid
sequenceDiagram
  participant Browser
  participant API
  participant Redis
  participant Repo
  participant PG
  Browser->>API: Bearer and resource identifier
  API->>API: Verify principal and permission
  API->>Redis: Admit seller and principal
  API->>Repo: Query with verified seller scope
  Repo->>PG: Parameterized SQL
  PG-->>Repo: Rows or no match
  Repo-->>API: Typed result
  API-->>Browser: JSON or canonical error
~~~

Bearer cryptographic verification louwel; request quota shared. Repos kaycheck existence and ownership f nafs lookup. Browser kayvalidate response shape. SQL/Redis outage t9der t3ti unavailable, response 404 safeguards leak dyal foreign record. Metrics decorator kaycapture timings with bounded labels.

**Target d infrastructure and, séparément, proposed fixes.**
~~~mermaid
flowchart LR
  CI[CI quality and immutable build] --> I[Image digests]
  I --> ST[Staging Docker host]
  ST --> P[Reviewed manual promotion]
  P --> PR[Production Docker host target]
  PR --> DB[(Managed PostgreSQL)]
  PR --> R[(Managed Redis)]
  PR --> T[Protected telemetry collectors]
  DB --> AR[Signed encrypted backup]
  AR --> DR[Isolated restore verification]
~~~

CI declares pipeline, missing scripts w image acceptance kayb9aw blockers. Stage digest same bytes, approvals separat. Outbound telemetry optional. Backup/DR kayvalidate local evidence f isolated conditions; remote Meta state never rewound.

~~~mermaid
flowchart LR
  GW[Proposed shared metered entry points] --> RES[(SQL reservation ledger)]
  RES --> ATT[Durable attempt record]
  ATT --> MODEL[Bounded model request]
  MODEL --> SET[Settle or retain uncertainty]
  DRAFT[Persisted approved material] --> READ[Proposed canonical review read]
  REC[Durable uncertain executions] --> SCH[Proposed composed reconcile schedule]
  SCH --> LOOK[Scoped lookup before retry]
~~~

Hadi proposition dyal fixes, current implementation ledger par feature. Reservation atomic b idempotency on seller/day, durable events f ambiguous billing. Canonical review kayneed version/hash/full material contract. Schedule proposed kaylock/lookup; server permission checks w disable policy stay mandatory.

**Boundary ledger.**
- Browser/API: JSON and SSE, synchronous start + incremental observation; auth memory, abort/recovery. `ApiClient` configure timeout. Live app verify CORS separately.
- API/PostgreSQL: connection pool + driver timeout + readiness deadline named config. Transactions local. Commit after flushed data. Typed 503 connectivity mapping.
- API/Redis: command/Lua with bounded socket timeout; absence => fail closed f auth admission. Temporary quotas no financial source of truth.
- Beat/Worker: Celery task visibility, hard/soft timeout, owner lease. Worker can reprocess under redelivery. Snapshots need dedupe.
- Graph/Provider: request deadline, bounded retry count and tokens. Typed syntax + domain validations.
- Meta gateway: write timeout named setting. Unknown result durable reconciliation. HTTP success must return validated IDs compatible with expectation.
- Commerce: configured read deadline and bounded retry. Scope and provider authorized origins. Missing data raises/generates unavailable rather than fill zeros.

**Recall.** 3lach separate process ma kay3nich microservice?
**Navigation.** Jme3 service definitions f [local Compose](docker-compose.local.yml) w wiring f [integrations](src/marketing_ai/runtime/integrations.py).
**Checkpoint.** Rsem larrow li katkoun before commit, w larrow li external.

<a id="chap-05"></a>

## 05. Carte du repo w inventory

Dossiers lkbira kayserviw 7wayj mkhtalfin. `src/marketing_ai/core` typed config/errors/security/logging. `api` boundary HTTP. `application` workflows. `domain` pure policies/contracts. `infrastructure` adapters. `ai` graphs/prompts/schema/evals. `runtime` composition. `workers` process setup/tasks. `observability` metrics/alerts/trace. `operations` CLI/recovery/release.

`migrations` SQL version history. `tests` fixture/test modes. `frontend/src` App/router/runtime/features/shared API/UI. `frontend/tests` browser acceptance. `scripts` local CLI and diagnostic wrappers, untracked f snapshot. `.github/workflows`, `monitoring` and Docker deployment configure release surfaces. `docs` separates intent, learning, source-level lifecycle w dated evidence.

L-inventory ta7t f appendice A generated men AST/exports w git inventory. Kat3tik source locator b line w actual imports. First-party files mawjoudin f working tree, hna nfer9o structural open/parse men selected manual traces. Built artifacts, environment files, binary screenshots w historical raw traces excluded.

**Recall.** Fin tmchi ila bghiti tbeddel exception response w tb9i domain pure?
**Navigation.** Sir men schema output f api 7ta repository model w migration.
**Checkpoint.** Khtar directory w 7edded consumer/producer w test.

<a id="chap-06"></a>

## 06. Startup, lifecycle w composition

`create_app(settings=None)` kayresolve Settings 9bel app constructed. Missing required fields → configuration exception redacted. Constructor kayconfigure routes/middleware. Lifespan howa async context entry/exit: logging, telemetry, Redis client/rate limiter, database engine, readiness probes, integration composition. Pool lazy I/O; check ready actually kaycall dependency. On shutdown assistant tasks close, backlog cancelled, resources close.

~~~mermaid
sequenceDiagram
  participant U as Uvicorn
  participant F as create_app
  participant L as Lifespan
  participant DB as Database and Redis
  participant R as Runtime integrations
  U->>F: Factory call
  F->>F: Load typed settings and routes
  U->>L: ASGI startup
  L->>DB: Configure engines and probes
  L->>R: Compose available adapters
  L-->>U: Yield request handling
  U->>L: ASGI shutdown
  L->>R: Close assistant sender and clients
  L->>DB: Dispose and close
~~~

Alembic command uses config and migration files; API startup itself ma kaymigratech schema. `/health/live` small stable response. `/health/ready` probes configured DB/Redis; hna readiness ma katprovech provider, identity or worker consumption. `create_app` registers RequestContext then context wrappers through middleware order, security w CORS downstream; untrusted public requests reuse safe request/correlation contexts.

Frontend entry `frontend/src/main.tsx` kaycompose production runtime w React root. Host integration maybanch then identity setup screens; route-aware context remains visible. Worker process uses celery factory, broker/limits validated, Beat schedule separate. Worker probe historical missing in clean checkout, present untracked here; setup verification still scoped.

**Lcode vrai.** Excerpt [main.py](src/marketing_ai/main.py#L28) w more references end chapters. Test fixtures set `Settings(_env_file=None,...)` and manually enter ASGI lifespan because ASGITransport itself lacks lifecycle driving.

**Recall.** `/health/ready` 200 kifach compatible m3a provider 503?
**Navigation.** Tbe3 [health.py](src/marketing_ai/api/v1/health.py) w lifespan [main.py](src/marketing_ai/main.py).
**Checkpoint.** Khrej order d setup/cleanup w 7edded f ach commit migrations.

<a id="chap-07"></a>

## 07. Walkthrough P00–P24 w F01–F05

Hna stages source-backed. P00–P24 kaybni 3la decisions P00 w checks scopes; docs historical matbeddelch actual code. Lphase index appendice kaylinki code/examples/tests w navigation. Chof chapter 08 l traces HTTP, 13 l AI, 14 l mutations w 22 l acceptance gaps.

### P00–P24 w F01–F05 source cards

#### P00 — Freeze authority w financial limits

**Mochkil w solution.** Business constants bind named limits; architecture acceptance based on docs.
**Trace.** Bda f [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md). Qaren input/output m3a [p00-validation.md](docs/architecture/p00-validation.md).
**Verification.** Lire P00 w identify two invariants separately testable. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Design/acceptance evidence f docs.

#### P01 — Locked repo foundation

**Mochkil w solution.** uv sync locked, separate dev tools w Python pinned.
**Trace.** Bda f [pyproject.toml](pyproject.toml). Qaren input/output m3a [p01-validation.md](docs/architecture/p01-validation.md).
**Verification.** Run correct interpreter import offline. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P02 — Typed config w observability basics

**Mochkil w solution.** Settings validated before factory, middleware reconstruct context and canonical error.
**Trace.** Bda f [create_app](src/marketing_ai/main.py#L32), [lifespan](src/marketing_ai/main.py#L55), [check_redis](src/marketing_ai/main.py#L81). Qaren input/output m3a [conftest.py](tests/conftest.py).
**Verification.** Predict required field absence output. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P03 — PostgreSQL persistence

**Mochkil w solution.** Engine/pool and each request unit-of-work, Alembic separate from app.
**Trace.** Bda f [instrument_database](src/marketing_ai/infrastructure/database/session.py#L25), [Database](src/marketing_ai/infrastructure/database/session.py#L115), [before](src/marketing_ai/infrastructure/database/session.py#L46). Qaren input/output m3a [env.py](migrations/env.py).
**Verification.** Trace SQL checkout/rollback/close. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P04 — Verified identity and tenant authorization

**Mochkil w solution.** HMAC claims produce scoped principal, permission and data access separate.
**Trace.** Bda f [IdentityVerificationError](src/marketing_ai/core/security.py#L24), [IdentityVerifier](src/marketing_ai/core/security.py#L28), [HmacSha256IdentityVerifier](src/marketing_ai/core/security.py#L89). Qaren input/output m3a [dependencies.py](src/marketing_ai/api/dependencies.py).
**Verification.** Compare existent foreign resource to missing using fixtures. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P05 — Domain and deterministic rules

**Mochkil w solution.** Policies use named thresholds and typed results, no I/O in value checks.
**Trace.** Bda f [AdvertisingPolicyConfig](src/marketing_ai/domain/advertising/policies.py#L32), [ProductEligibilityInput](src/marketing_ai/domain/advertising/policies.py#L98), [PolicyDecision](src/marketing_ai/domain/advertising/policies.py#L133). Qaren input/output m3a [value_objects.py](src/marketing_ai/domain/advertising/value_objects.py).
**Verification.** Show three boundaries relative to settings. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P06 — Authorized commerce reads

**Mochkil w solution.** Protocols and typed readers combine facts with scope, bound calls and failures.
**Trace.** Bda f [ProductMetadata](src/marketing_ai/application/context/product_context.py#L21), [InventoryMetadata](src/marketing_ai/application/context/product_context.py#L38), [OrderOutcomeMetadata](src/marketing_ai/application/context/product_context.py#L52). Qaren input/output m3a [common.py](src/marketing_ai/infrastructure/integrations/common.py).
**Verification.** Error in one reader, predict returned context. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P07 — Connection plus vault reference

**Mochkil w solution.** Start records state challenge; protected complete path exists but browser callback gap.
**Trace.** Bda f [digest](src/marketing_ai/application/meta/connect.py#L18), [StartedConnection](src/marketing_ai/application/meta/connect.py#L23), [ConnectMeta](src/marketing_ai/application/meta/connect.py#L28). Qaren input/output m3a [meta_connections.py](src/marketing_ai/api/v1/meta_connections.py).
**Verification.** Trace replay expiry without real token. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P08 — Meta gateway reads

**Mochkil w solution.** Fixed operation names, origin/credential resolver, schema validation and typed errors.
**Trace.** Bda f [CredentialResolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L26), [MetaReadClientConfig](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L31), [MetaMcpClient](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L57). Qaren input/output m3a [gateway.py](src/marketing_ai/infrastructure/integrations/meta/gateway.py).
**Verification.** Sketch tool call shape then distinguish standard MCP. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P09 — Manual draft persistence

**Mochkil w solution.** Scope references and optional key/digest, base list/detail DTO.
**Trace.** Bda f [DraftReferenceValidator](src/marketing_ai/application/proposals/create_draft.py#L25), [DraftProposalLimits](src/marketing_ai/application/proposals/create_draft.py#L34), [CreateDraftCommand](src/marketing_ai/application/proposals/create_draft.py#L58). Qaren input/output m3a [0003_create_campaign_drafts.py](migrations/versions/0003_create_campaign_drafts.py).
**Verification.** Send changed synthetic intent under same key. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P10 — Structured AI draft

**Mochkil w solution.** Graph load/strategy/validate/approval then successful draft store; cost gap separate.
**Trace.** Bda f [GraphLimits](src/marketing_ai/ai/graphs/campaign_creation.py#L30), [CampaignCreationGraph](src/marketing_ai/ai/graphs/campaign_creation.py#L38), [run](src/marketing_ai/ai/graphs/campaign_creation.py#L116). Qaren input/output m3a [test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py).
**Verification.** Predict invalid structured output retry route. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P11 — Exact human decision

**Mochkil w solution.** Bind snapshot/hash/expiry/version and proven actor; separate request and explicit decision.
**Trace.** Bda f [ApprovalContextLoader](src/marketing_ai/application/proposals/request_approval.py#L36), [ApprovalProposalRepository](src/marketing_ai/application/proposals/request_approval.py#L40), [material_execution_payload](src/marketing_ai/application/proposals/request_approval.py#L65). Qaren input/output m3a [decide_approval.py](src/marketing_ai/application/proposals/decide_approval.py).
**Verification.** Which state field increments on each phase?. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P12 — Paused publication

**Mochkil w solution.** Prepare/claim/dispatch with commits and validated remote results, initial paused.
**Trace.** Bda f [PublicationDraft](src/marketing_ai/application/campaigns/publish.py#L37), [PublicationDraftRepository](src/marketing_ai/application/campaigns/publish.py#L51), [PublicationConnection](src/marketing_ai/application/campaigns/publish.py#L67). Qaren input/output m3a [test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py).
**Verification.** Inject failure after each local commit. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P13 — Recovery and stale detection

**Mochkil w solution.** Lookup before write; stale helpers, periodic runtime composition gap.
**Trace.** Bda f [ReconciliationDraft](src/marketing_ai/application/campaigns/reconcile.py#L40), [ReconciliationDraftRepository](src/marketing_ai/application/campaigns/reconcile.py#L54), [ReconciliationExecutionRepository](src/marketing_ai/application/campaigns/reconcile.py#L70). Qaren input/output m3a [reconciliation.py](src/marketing_ai/workers/reconciliation.py).
**Verification.** Distinguish observed present/absent/unknown. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P14 — Campaign views and actions

**Mochkil w solution.** Scoped views plus typed action/status, fresh budget/approval safety acceptance pending.
**Trace.** Bda f [CampaignActionRateLimitHook](src/marketing_ai/api/v1/campaigns.py#L66), [get_list_campaigns_service](src/marketing_ai/api/v1/campaigns.py#L116), [get_campaign_service](src/marketing_ai/api/v1/campaigns.py#L123). Qaren input/output m3a [pause.py](src/marketing_ai/application/campaigns/pause.py).
**Verification.** Describe uncertainty without optimistic activation. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P15 — Celery and sync

**Mochkil w solution.** Beat sends bounded JSON jobs; worker loads facts, usage quota, lease and durable snapshots.
**Trace.** Bda f [create_celery_app](src/marketing_ai/workers/celery_app.py#L25), [setup_safe_logging](src/marketing_ai/workers/celery_app.py#L121). Qaren input/output m3a [sync_performance.py](src/marketing_ai/application/campaigns/sync_performance.py).
**Verification.** Predict second delivery of same observation. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P16 — Analytics and commerce revisions

**Mochkil w solution.** Select compatible daily facts and calculate exact money; missing facts explicit.
**Trace.** Bda f [AnalyticsLimits](src/marketing_ai/application/analytics/metrics.py#L26), [AnalyticsWindow](src/marketing_ai/application/analytics/metrics.py#L45), [AnalyticsCampaign](src/marketing_ai/application/analytics/metrics.py#L74). Qaren input/output m3a [analytics.py](src/marketing_ai/domain/advertising/analytics.py).
**Verification.** Compute contribution after a same-cohort return. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P17 — Evidence-grounded diagnosis

**Mochkil w solution.** Reserve+commit, classify evidence, bounded explanation, finish, advisory only.
**Trace.** Bda f [AnalyzeCampaign](src/marketing_ai/application/recommendations/analyze_campaign.py#L31), [execute](src/marketing_ai/application/recommendations/analyze_campaign.py#L53), [replay](src/marketing_ai/application/recommendations/analyze_campaign.py#L175). Qaren input/output m3a [campaign_analysis.py](src/marketing_ai/ai/graphs/campaign_analysis.py).
**Verification.** Draw cost settlement after invalid output. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P18 — Assistant scopes and SSE

**Mochkil w solution.** Four intents, receipt commit before local asyncio task, replay without redispatch.
**Trace.** Bda f [SendMessage](src/marketing_ai/application/assistant/send_message.py#L37), [prepare](src/marketing_ai/application/assistant/send_message.py#L44), [close](src/marketing_ai/application/assistant/send_message.py#L182). Qaren input/output m3a [assistant.py](src/marketing_ai/api/v1/assistant.py).
**Verification.** Split byte stream and recover operation. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P19 — Audit and write controls

**Mochkil w solution.** Versioned global switch and dual permission, durable events and notification feed.
**Trace.** Bda f [ControlState](src/marketing_ai/application/admin/controls.py#L14), [WriteAuditContext](src/marketing_ai/application/admin/controls.py#L21), [WriteControl](src/marketing_ai/application/admin/controls.py#L30). Qaren input/output m3a [0011_create_audit_notifications.py](migrations/versions/0011_create_audit_notifications.py).
**Verification.** Test stale control version offline. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P20 — HTTP hardening

**Mochkil w solution.** Named two scopes admission Lua + exact origins/body cap + media validation.
**Trace.** Bda f [RateLimiter](src/marketing_ai/security/rate_limit.py#L25), [UnavailableRateLimiter](src/marketing_ai/security/rate_limit.py#L29), [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60). Qaren input/output m3a [headers.py](src/marketing_ai/security/headers.py).
**Verification.** Predict fail closed when Redis unavailable. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P21 — Tracing, metrics and alerts

**Mochkil w solution.** Sanitized exporter, finite labels and explicit owner settings; hosted evidence pending.
**Trace.** Bda f [ErrorTracker](src/marketing_ai/core/telemetry.py#L59), [canonical_uuid](src/marketing_ai/core/telemetry.py#L64), [scrub_event](src/marketing_ai/core/telemetry.py#L74). Qaren input/output m3a [alerts.py](src/marketing_ai/observability/alerts.py).
**Verification.** Trace HTTP failure without labels containing IDs. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P22 — Production delivery packaging

**Mochkil w solution.** Immutable digest workflow plus local deployment checks, required verifier/assets gap.
**Trace.** Bda f [DeploymentHost](src/marketing_ai/operations/deploy.py#L12), [deploy_release](src/marketing_ai/operations/deploy.py#L21), [migrate](src/marketing_ai/operations/deploy.py#L13). Qaren input/output m3a [ci.yml](.github/workflows/ci.yml).
**Verification.** Map stage receipt to protected production reviewer gate. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P23 — Backup and isolated restore

**Mochkil w solution.** Exported snapshot, signed encrypted artifacts, isolated checks, production PITR unverified.
**Trace.** Bda f [RecoveryFailure](src/marketing_ai/operations/recovery.py#L93), [SmokeRecord](src/marketing_ai/operations/recovery.py#L102), [BackupManifest](src/marketing_ai/operations/recovery.py#L112). Qaren input/output m3a [database-restore.md](docs/runbooks/database-restore.md).
**Verification.** Explain DB restore versus remote divergence. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### P24 — Documentation handoff

**Mochkil w solution.** Review docs against source, preserve scope of evidence.
**Trace.** Bda f [request-lifecycles.md](docs/architecture/request-lifecycles.md). Qaren input/output m3a [test_p24_documentation.py](tests/test_p24_documentation.py).
**Verification.** Find one old command that fails in a clean checkout. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Design/acceptance evidence f docs.

#### F01 — Frontend foundation and auth context

**Mochkil w solution.** Host bridge, epoch and routes with fixture alternatives.
**Trace.** Bda f [createRuntime](frontend/src/app/runtime.ts#L23), [Runtime](frontend/src/app/runtime.ts#L79). Qaren input/output m3a [F01-foundation.md](frontend/docs/learning/F01-foundation.md).
**Verification.** Follow identity change to cache clear. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### F02 — Proposal wizard, review and gates

**Mochkil w solution.** Returned rich material in memory and canonical read gap, actions gated.
**Trace.** Bda f [ProposalReadiness](frontend/src/features/proposals/workspace.ts#L14), [releaseReadiness](frontend/src/features/proposals/workspace.ts#L19), [WizardInput](frontend/src/features/proposals/workspace.ts#L23). Qaren input/output m3a [F02-proposals-approvals-publication.md](docs/learning/F02-proposals-approvals-publication.md).
**Verification.** Predict reload losing review. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### F03 — Campaign operations and analytics

**Mochkil w solution.** Truthful uncertainty, per-campaign views, advisory diagnosis.
**Trace.** Bda f [MonitoringReadiness](frontend/src/features/campaigns/operations.ts#L9), [monitoringReadiness](frontend/src/features/campaigns/operations.ts#L13), [analysisKey](frontend/src/features/campaigns/operations.ts#L25). Qaren input/output m3a [F03-campaigns-analytics-diagnosis.md](docs/learning/F03-campaigns-analytics-diagnosis.md).
**Verification.** Read missing vs zero in metrics. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### F04 — Assistant, notifications and admin

**Mochkil w solution.** Strict events and receipt, scoped notifications and dual admin privilege.
**Trace.** Bda f [ParserLimits](frontend/src/features/assistant/sse.ts#L3), [SseFrame](frontend/src/features/assistant/sse.ts#L8), [SseParser](frontend/src/features/assistant/sse.ts#L14). Qaren input/output m3a [F04-assistant-notifications-admin.md](docs/learning/F04-assistant-notifications-admin.md).
**Verification.** Test invalid operation ID frame. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

#### F05 — Browser artifact acceptance

**Mochkil w solution.** Isolated browser harness, static host, deployment issue tracking.
**Trace.** Bda f [acceptance.spec.ts](frontend/tests/acceptance.spec.ts). Qaren input/output m3a [F05-browser-acceptance-static-deployment.md](docs/learning/F05-browser-acceptance-static-deployment.md).
**Verification.** Trace UI deep link vs proxy API path. F preuve, ektb chno fixture w chno runtime source.
**Scope.** Code trace fi had checkout. Chouf chapitre 22 ila had phase dependant 3la provider w acceptance.

### P25–P28 — optional

- P25 fulfilled-commerce conversion events: DOCUMENTED ONLY. Stable event identity, owner-approved privacy/consent, delayed revisions.
- P26 recommendation rules: DOCUMENTED ONLY. Automation detection, compatible analytics, cooldown and no spending without exact approval.
- P27 Temporal durable orchestration: DOCUMENTED ONLY. Explicit need for replay/long-lived workflows and migration proof.
- P28 additional provider boundary: DOCUMENTED ONLY. Capability/currency differences and preserved Meta safeguards.
- [Roadmap w gates](docs/learning/PROMPT_ROADMAP.md). Learning guide P00–P23 kaywerri evolution. Version d runtime scope check source.

~~~mermaid
flowchart TD
  P00 --> P01 --> P02 --> P03 --> P04 --> P05
  P05 --> P06
  P05 --> P07
  P06 --> P08
  P07 --> P08
  P08 --> P09 --> P10 --> P11 --> P12 --> P13 --> P14
  P14 --> P15 --> P16 --> P17 --> P18
  P14 --> P19
  P14 --> P20
  P17 --> P21
  P18 --> P21
  P19 --> P21
  P20 --> P21
  P21 --> P22 --> P23 --> P24
  P24 -.-> P25
  P24 -.-> P26
  P24 -.-> P27
  P24 -.-> P28
~~~

Arrows f graph hado order dyal prompt requirements. Two reads/connection tracks can converge 9bel Meta gateway. P19/P20 independent hardening tracks mora P14. Evidence actual phases kaydependi runtime w tests, machi arrows.

**Recall.** Kifach P06 w P07 y9dro ytdeveloppaw b parallèle?
**Navigation.** Tbe3 workflow P12 men API 7ta tests, w qarn P13 backend helper m3a Beat.
**Checkpoint.** Dir diagram dyal dependencies b P00–P05 → adapters/ports → safe business path.


<a id="chap-08"></a>

## 08. Request lifecycle end to end

**Shared prefix.** RequestContext middleware kayset request/correlation IDs. Security check origin w body limit. CORS response where allowed. Dependency `get_authenticated_principal` kayverify JWT, Redis admission kaybound seller/principal, `get_seller_context` kaybind seller from claims. Permission wrapper kaycheck capability. HTTP input Pydantic. Scoped repository after auth conveys ownership. `get_session` context close/rollback outstanding work. Route layer canonicalizes errors. 401 identity missing/invalid, 403 missing capability, 404 scoped absence, 422 schema, 409 conflict, 429 quotas, 503 dependency. Source [dependencies](src/marketing_ai/api/dependencies.py) w [error handlers](src/marketing_ai/api/error_handlers.py).

| Journey | Trace métier w durability | Exemples dyal échec |
|---|---|---|
| Meta connection start | `meta_connections.start` → `ConnectMeta.start` → signed state bound seller/session/connection → digest+expiry SQL → commit. Return IDs/state. | Vault/signer absent => unavailable; complete callback/code exchange public absent. |
| Meta list/disconnect | `ListConnections` maps minimized rows, `DisconnectMeta` scopes request, vault revoke and local status. DELETE 204 bodyless. | Foreign ID 404; external revoke and SQL durability have separate failure boundary. |
| Accounts/insights | `ListAdAccounts` / `GetCampaignInsights` use active link and gateway, typed results. Meta paths root `/meta/connections`. | Unavailable gateway or currency/account mismatch. Insights are provider reporting only. |
| Manual draft | `create` → `CreateDraft.execute` → scope/reference checks, digest, save base row → commit. | Same key changed intent conflict; no cost or generated material from manual route. |
| AI draft | `generate` → `GenerateAiProposal.execute` → dedup/usage read → refs/graph → validated rich output → create and commit. | Model invalid, context missing, 429; D02/D03 can consume money before rejection. |
| Request approval | `request_approval` → `RequestApproval.execute` → material+hash, version/scope/eligibility → SQL approval and draft status → commit. Bodyless. | Non-AI base draft lacks full material; expired/replayed approval rules checked. |
| Decide approval | `decide_approval` → `DecideApproval.execute` with verified actor and positive/negative decision → check pending/version/expiry/digest → commit, audit where composed. | 403 viewer, 404 foreign, conflict on stale decision. |
| Publish | `publish` → prepare, commit → claim, commit → dispatch, commit → report exact execution status. | Lost response or partial IDs => uncertain, keep same identity, lookup before retry. |
| Reconcile | internal helper scanner/use case → scoped loading → lookup stable fingerprint → accept validated known result or classify absence/uncertainty. | No public reconcile route; scheduling gap. Read may itself fail, absence must be reliable. |
| Pause/resume | `CampaignStatusAction.execute` → scoped current execution/link → action gateway → save and audit result. | Ambiguous => recovery-required; current action insufficient fresh resume policy or independent approval; UI gate. |
| Performance sync | Beat → Redis JSON → worker reloads target → lease/quota → Meta reporting and optional authoritative Orders → upsert observations. | Redelivery/duplicate requires unique observation key; missing link/service limits actual facts. |
| Analytics | List/detail/daily → parse period and cursor → query owned campaign and latest facts → bounded exact-money calculation → Metric fields and reasons. | Mismatch UTC/attribution/missing revision => unavailable, no fabricated zero. |
| Diagnosis | POST analyze → reserve/commit → graph using permitted evidence → finish/commit. GET recommendations paginates saved advisory data. | Insufficient history, mismatch fingerprint, invalid evidence, cost uncertain. |
| Assistant | Create/read thread; POST validated intent and key → reserve durable receipt → asyncio task → SSE → durable operation GET. | 200 stream with error frame; disconnect can leave RUNNING; reuse same key observes. |
| Administration | GET/PUT meta write-control → both platform claim and ads.admin → versioned singleton → audit and notifications. | stale version conflict; disabling gates new writes rather than provider-wide stop. |
| Notifications | seller-scoped feed and read mark → commit mark-read → stable read timestamp evidence. | Foreign vs missing same 404; no separate unread-total authority. |

**Exemple request réel b synthetic fields.** Approve `POST /api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` JSON `{"decision":"APPROVE"}`. Publish `POST /api/v1/campaign-proposals/{draft_id}/publish` with `Idempotency-Key` w zero JSON body. Full key mdkhor f DB scope seller+intent. API return `CampaignExecutionOut`, wach response 201/200/202 kaydepend created/replayed/claim/result. A 202 with FAILED metadata differs men RECONCILIATION_REQUIRED. [Actual handlers](src/marketing_ai/api/v1/campaign_proposals.py#L374).

~~~mermaid
sequenceDiagram
  participant UI as Atlas Studio
  participant A as API
  participant DB as PostgreSQL
  participant G as Meta gateway
  UI->>A: POST publish plus stable key
  A->>DB: Prepare exact approval and intent
  A->>DB: Commit intent
  A->>DB: Claim execution and commit
  A->>A: Re-read inputs and write barrier
  A->>G: Create paused objects
  alt Validated IDs
    G-->>A: Paused objects
    A->>DB: Consume approval and persist result then commit
    A-->>UI: Execution status
  else Timeout or partial result
    G-->>A: Unknown or partial outcome
    A->>DB: Record uncertainty when reachable
    A-->>UI: Recovery required
  end
~~~

Prepare/claim commits coordinate ownership locally. Some SQL re-reads and leases/locking before dispatch require source review per method. Diagram kaybeyyen boundaries, ma kay3tich guarantee DB transaction zero duration f external step. Lu9t li provider writes déjà, no rollback global. `_finish_partial` retains progress and marks uncertain, no false success.

**Recall.** 202 wach kay3ni published pausing, pending wla failed?
**Navigation.** 7ell `execution_output`, `publish` and `PublishCampaign.dispatch`.
**Checkpoint.** Predict stored state after each of prepare commit, claim commit, remote response and final commit failure.

<a id="chap-09"></a>

## 09. PostgreSQL, SQLAlchemy w integrity

Relational table hya set dyal records relation keys. PK uniquely identifies row. FK keeps referential integrity. Composite FK example seller+thread prevents linking a child of tenant A to a thread of tenant B. Unique key seller+idempotency gives one logical dedup identity. CHECK covers range/status. Constraints kayserve even cross process. Query scoped seller still needed and PostgreSQL RLS ma kaynach established f had project.

**ACID.** Atomicity applies to local transaction. Consistency keeps SQL constraints and expected application invariants. Isolation describes competing observations, and READ COMMITTED conceptual default checks snapshots per statement; source does not promise serializable everywhere. Durability under DB guarantees means persisted receipt survives app restart; capture and RPO separate. Migration alters tables return checks. Joins reduce N+1; index improves query but adds write cost and maintenance. Check real plans before optimizing.

**Locks.** Row lock `FOR UPDATE` serializes changes to same record in a transaction. Compare-and-set version can reject stale writes without prolonged row wait. Advisory transaction lock serializes convention-defined data before row exists, seen in recommendation/assistant repos. `SKIP LOCKED` picks available rows for bounded workers/retention, skipping in-progress candidates temporarily. Deadlock occurs if A holds row X and waits Y while B holds Y and waits X. Establish deterministic lock order, handle rollback and retry only safe transactional work.

**Pool.** One session = unit of work, pool connection checkout tied to SQL/transaction lifetime. Avoid sharing same AsyncSession across concurrently executing tasks. Potential bound per process = pool + max overflow. Total processes multiply pressure. Protect enqueued worker jobs with configured database/provider slots.

~~~mermaid
erDiagram
  META_CONNECTIONS ||--o{ META_AD_ACCOUNT_LINKS : links
  CAMPAIGN_DRAFTS ||--o{ APPROVALS : reviewed
  CAMPAIGN_DRAFTS ||--o{ CAMPAIGN_EXECUTIONS : intended
  APPROVALS ||--o{ CAMPAIGN_EXECUTIONS : binds
  CAMPAIGN_EXECUTIONS ||--o| IDEMPOTENCY_RECORDS : protects
  CAMPAIGN_DRAFTS ||--o{ CAMPAIGN_PERFORMANCE_SNAPSHOTS : observed
  CAMPAIGN_DRAFTS ||--o{ CAMPAIGN_COMMERCE_SNAPSHOTS : attributed
  CAMPAIGN_DRAFTS ||--o{ CAMPAIGN_RECOMMENDATIONS : diagnosed
  ASSISTANT_THREADS ||--o{ ASSISTANT_OPERATIONS : owns
  ASSISTANT_OPERATIONS ||--o{ ASSISTANT_MESSAGES : records
~~~

Standalone `audit_events`, `write_controls`, `seller_notifications` complete 15 tables, no fabricated FK for logical object IDs. Verify which FK composite [schema](docs/database/schema.md) and [migrations](migrations/versions). Mermaid simplified entity-level relations. No seller/product/order master tables here.

**Schema evolution.** 0001 naming foundation, 0002 connections/links, 0003 drafts+seller/key, 0004 AI fields, 0005 approvals, 0006 executions/replay, 0007 performance, 0008 analytics snapshots, 0009 recommendations, 0010 assistant, 0011 audit/control/notifications head `0011_audit_notifications`. Migration filenames can differ from revision IDs. See appendix A for exact migrations and symbols.

**Concurrent timelines.**
- A asks approval with version v, B reads same draft. Lock + unique scope/version/hash stop duplicate logical approval. A changes draft state/v. Decision checks freshness and correct version. A/B publishing same intent hit dedup record/claim; winner dispatches. A crash after commit2 leaves durable EXECUTING.
- A/B AI generation read spent S concurrently, both admit. Neither stores reservation before model. Unique key prevents certain duplicate persisted drafts but different keys spend twice. Diagnosis separately `reserve` then commit, finish records token/cost or retains conservative allowance.
- A worker gets row/lease then stops. Broker may redeliver. B reloads and may skip locked/lease; under expired lease another execution possible; observation upsert key prevents duplicate facts. Durable uniqueness protects dedupe, not exclusivity of remote read invocation.
- Backup snapshot consistent across rows and counts taken in same view. Concurrent commits after snapshot can be lost on restore according to actual recovery point. No equality between database timestamp and external Meta timeline.

**Recall.** 3lach unique record kayprevent duplicate rows w ma kaypreventch duplicate bill?
**Navigation.** Tbe3 [idempotency.py](src/marketing_ai/infrastructure/database/repositories/idempotency.py) and Alembic 0006.
**Checkpoint.** Rsem two transactions with same key and one commit before provider.

<a id="chap-10"></a>

## 10. HTTP contract w API design

HTTP method kat3ber protocol semantics, status ka yreporti result, headers carry authorization/content/idempotency/request IDs. JSON maps typed values. Resource path vs representation: proposal and execution are different objects. GET safe read, POST business command may be replayable by same key. PUT control replaces versioned policy state on privileged target. DELETE disconnect has 204 no body. OpenAPI records schema; code handles 200/202 branches and SSE events runtime.

**Canonical errors.** `{"error":{"code":"RESOURCE_NOT_FOUND","message":"Resource not found","details":[]},"request_id":"..."}` is representative shape. Request id for support; server records nearby context, not token or raw internal exception. Pool timeout and unavailable provider are different context even if 503. Domain input/eligibility errors differ from validation/schema errors.

**Pagination.** Seek after known cursor, keep filter identity. Proposal list can use after/limit and returns base array. Campaign/notification/analytics collections return items + next_cursor where schema says. Daily date cursor. Date ranges half-open UTC. Client cannot count absent pages and call that seller total.

**API examples.** Approval request/publish bodyless. Decision JSON decision only. `Idempotency-Key` required for publish, diagnosis and POST SSE; optional in base/manual AI routes as annotated. Stable key bind same payload. If content changes intentionally use a separate operation after known result/reconciliation. API version prefix except health/meta. OpenAPI operation matrix auto-extracted from actual route decorators and annotated handler signatures in appendix B; no invented endpoints.

**Recall.** 3lach frontend can’t reconstruct canonical approval using `GET` proposal?
**Navigation.** Compare [request schemas](src/marketing_ai/api/schemas/campaign_proposals.py) and [frontend contracts](frontend/src/features/proposals/contracts.ts).
**Checkpoint.** Count bodyless commands w GET collections by source.

<a id="chap-10a"></a>

## 10A. Atlas Studio w backend integration

**F01 runtime.** `App.tsx` routes + common shell/Outlet; real contents separately. `Gate.tsx` intentional setup/missing capability states. Shared blocked copy caused pages to appear identical historically, route context/feature cues repaired. Role guard UI avoids confusing action, backend authority independently checks. `HostIdentityAdapter` consumes trusted host bridge, no public login. `IdentityStore` manages epoch; token memory from trusted host. `ApiClient` credentials omitted, validates origin, tracks abort/deadline, request context and mapped errors; response Zod both guards type drift and security-sensitive display.

**F02 proposal wizard.** `Wizard.tsx` kay9ssem l-workflow l Account, Product & creative, Direction w Review. `contracts.ts` decimal string→centimes without binary float, material validation. `api.ts` endpoint body/header differences. `workspace.ts` memory holds generated full result and stable logical key, routes reload base DTO via hooks. `Proposals.tsx` base list, `Review.tsx` explicit unavailable path. `once` maps in-flight logical operation to promise; definitive validation vs unknown outcome. Full response material checked against input authority, not reconstituted from old fields. UI treats generated material as server returned. Draft version v katwli v+1 f request, v+2 f decision, w `publish` kaycheck v+3 f dispatch mora claim/preparation transition. Approval record kayb9a tied l original v. Reconcile exact version in source `RequestApproval.execute`, `DecideApproval.execute` and client material checks.

**F03 campaigns/analytics/recommendations.** Tables use real filters/cursors and semantic status. Actions and analysis gated; status does not optimistically switch remote state. Metric status/value/reason keep zero vs null separate. Revenue/cost use cents, ratio exact decimal contract. No fabricated aggregate and no “apply recommendation”.

**F04 assistant/notifications/admin.** Typed 4 intents, dedicated SSE parser, bounded bytes/events deadlines, durable operation result recovery; notifications unread filter and mark-read, no invented badge count. Controls checked platform + ads.admin, versioned and separate from any endorsement of provider readiness.

**F05 browser/static.** Unit tests test components with MSW; browser harness built separately to inject fixture identity/team, smoke real local with constrained local bridge when configured. Production runtime freezes `releaseReadiness` generation/publication false, other feature gates separate. Nginx static fallback excluded for backend paths, security headers and stream concerns. Accessibility focus, labels, reduced motion and status semantics check. Renders sanitized plain content, no raw HTML for AI.

~~~mermaid
sequenceDiagram
  participant H as Trusted host
  participant U as Atlas Studio
  participant A as FastAPI
  participant P as PostgreSQL
  H->>U: Session and bearer accessor
  U->>A: Scoped request with identity epoch
  A->>P: Verified seller query
  P-->>A: Owned record
  H->>U: Identity changes
  U->>U: Abort clear cache and increment epoch
  A-->>U: Delayed previous response
  U->>U: Reject stale response
~~~

Epoch checks matter even after abort, because response/handlers can resolve late. Query keys include authority scope, but explicit clear prevents reuse. Browser workspace is temporary, F02 reload loses rich review. Canonical decisions require server persisted reviewed material read. Retrying ambiguous publication with new key changes logical identity without proving state.

~~~mermaid
stateDiagram-v2
  [*] --> BaseOnly
  BaseOnly --> RichReview: Full generation response in session
  RichReview --> BaseOnly: Reload or identity change
  RichReview --> Pending: Authorized command in test flow
  Pending --> Unknown: Lost acknowledgement
  Pending --> Confirmed: Verified execution response
  Unknown --> Confirmed: Observe authoritative result
~~~

Hadi conceptual workflow displayed in fixture-supported branches under readiness. Live UI missing independent canonical snapshot remains blocked. G01–G07/G11 map in chapter 22 and [frontend gaps](frontend/docs/backend-gaps.md). Source paths [workspace](frontend/src/features/proposals/workspace.ts), [runtime](frontend/src/app/runtime.ts), [SSE](frontend/src/features/assistant/sse.ts).

**Recall.** Chno far9 bin TS type and Zod?
**Navigation.** Tbe3 `createRuntime` → cache clear and `ProposalWorkspace.clear`.
**Checkpoint.** Reproduce identity switch using existing browser harness, judge fixture vs live.

<a id="chap-11"></a>

## 11. Identity, permissions w security

Authentication verifies who, authorization checks can act, tenant scope checks which record. JWT verifier fixed HS256, trusted issuer/audience, expiry, UUID principal claims, signature compare. Password hashing and session creation belong to upstream host; no password DB here. OAuth distinct, seller delegates Meta account access with provider token. Signed state with seller/session/connection and expiry, DB stores digest plus lifecycle. `ConnectMeta.complete` can exchange trusted provided token into vault pointer and mark connected via protected handoff, full browser callback exchange not registered.

**Least privilege.** `ads.read` viewer, `ads.manage` preparation/mutations, `ads.approve` decision, global platform claim AND `ads.admin`. Backend derives seller from verified principal. Request body seller not authority. SQL queries should include both seller and target and test existent foreign resources. Revoked connection stops eligible link, runtime vault still must fulfill revocation contract. SQL writes/audit protect switch.

**Security concepts.** Parameterized ORM filters avoid SQL string assembly from input. XSS risk active script and unsafe URLs, so render escaped text and validate media. Cookie CSRF uses browser automatically attached state; frontend backend client omits cookies and passes bearer, exact Origin controls remain. CORS controls browser access, CLI/no-origin still needs authentication. SSRF file [ssrf.py](src/marketing_ai/security/ssrf.py) validates approved media host/URL metadata; any future server fetch must handle DNS resolution, network isolation, redirects/content types separately. Body cap auth admission limits resources, not replacement for management liveness or financial controls.

**Threat table.**
| Trigger | Boundary li kay7mi | Residual proof |
|---|---|---|
| Seller B ID passed by seller A | scoped query gives no result, canonical 404 | test existing foreign draft/thread/approval |
| Viewer mutation | role check 403 | verify writes not attempted |
| Approval tamper | canonical bytes/hash/status/version/expiry | equality against actual final material |
| Prompt injection | bounded text, no credential context, protected equality and typed output | fixtures show examples, external model quality unverified |
| Origin misuse | HTTP security middleware exact allowlist and CORS | browser preflight/live Origin, static CSP/TLS separate |
| Quota abuse | Redis dual buckets, fail closed | parallel admitted totals plus post-outage behavior |
| Secrets in logs | settings redaction, bounded telemetry fields | inspect captured payloads only sanitized |
| Unknown advertising state | external fingerprint and local execution records | independent reconciliation verification |

**Recall.** Kifach viewer has correct JWT but gets 403?
**Navigation.** [Verifier](src/marketing_ai/core/security.py#L89) → [permissions](src/marketing_ai/domain/identity/permissions.py) → [AdminControls](src/marketing_ai/application/admin/controls.py#L56).
**Checkpoint.** Write assertions for an owned record, existent foreign record and no token, in fixtures.

<a id="chap-12"></a>

## 12. Event loop, Celery w distributed reliability

Sync call kaykmmel task 9bel y3ti control. `await` on non-ready I/O yields scheduler, CPU work still executes thread until yield. Concurrency interleaves work, parallelism processes CPUs same time. FastAPI handlers async SQL/HTTP. Product context concurrent reads, first failed awaitable propagates while sibling read tasks may finish, check scope returned. Barrier before decision final uses authoritative context freshly checked.

Celery producer sends JSON task, Redis broker stores queued messages. Beat ticks periodic schedule and dispatch bounded batch, worker reloads actual data and uses distributed lease with random owner token. Lease expiration enables replacement; token-check release prevents worker A clearing B lease. Late ACK and reject on lost worker can redeliver. Visibility timeout greater than task budget. No assertion of exactly-once. Provider read bounded retries and rate budget, mutation attempted with explicit ambiguity rules. Dedicated DLQ architecture not established.

~~~mermaid
sequenceDiagram
  participant B as Beat
  participant R as Redis
  participant W as Worker
  participant D as SQL
  participant M as Meta read adapter
  B->>R: JSON task for a bounded page
  R->>W: Deliver candidate IDs
  W->>D: Reload authority and target
  W->>R: Lease and quota
  W->>M: Read cumulative day observation
  M-->>W: Reporting interval and totals
  W->>D: Upsert observation
  W->>R: Release owner lease and ACK
~~~

If W crashes after SQL commit and before ACK, redelivery can hit observed key. If Redis disappears, broker coordination unavailable, durable SQL observations retained. If SQL fails, no fake snapshot. Slow upstream consumes deadlines, queues backlog and makes analytics stale; monitor lag. Cumulative reads 100 at 10h, 130 at 11h for same day mean use appropriate latest 130, not 230.

Assistant process-local tracked task after SQL reserve; SSE `asyncio.shield` allows stopping observation without automatically cancelling task. Process death can leave RUNNING durable without local task. Same key replay avoids automatic duplication. Stream timer/backpressure and lifetime distinct from computation. P13 stale scanner helpers and periodic Celery registration are distinct: schedule actual includes performance and assistant retention. [celery_app](src/marketing_ai/workers/celery_app.py#L109), [assistant send](src/marketing_ai/application/assistant/send_message.py#L44).

**Recall.** Crash once after commit then before ACK: chno t3awd?
**Navigation.** Locate owner lock release and snapshot unique index.
**Checkpoint.** Build hypothetical redelivery test with existing fixtures and stale observation replay.

<a id="chap-13"></a>

## 13. AI engineering, LangGraph w MCP

ML learns patterns from training data; generative model samples/selects sequence tokens during inference. LLM receives system/task instructions and delimited context, outputs token sequence. Temperature controls distribution if transport sets it, exact output still governed by runtime validation. Context window limits overall inputs/working tokens; instructions char cap and accounting estimates have separate units. Structured outputs need shape plus semantic verification. Function/tool calling expresses requested tool invocation; application executes only typed allowlisted actions. Here model cannot choose arbitrary write tools.

**P10 graph state.** Command includes verified seller context, product/creative IDs, desired objective, budget, locations and text. Trusted reader obtains Catalog, Inventory, Orders and Content Hub facts. Reference/account validity outside graph at use case. Graph nodes `load_context`, `strategy`, `validate`, `approval`. State carries facts, candidate response, retries and error. `strategy` builds versioned prompt, calls provider with deadlines. `validate` parses strict schema, screens copy and checks material equality against protected fields. Retry only bounded invalid structure path. Stops on failure/bounds. Approval node records boundary then END. No checkpointer in `graph.compile()`. Persisted AI draft after workflow success.

~~~mermaid
flowchart LR
  S[START] --> C[load_context]
  C -->|Eligible| G[strategy]
  C -->|Rejected or unavailable| E[END]
  G -->|Candidate| V[validate]
  G -->|Provider failure| E
  V -->|Valid| A[approval marker]
  V -->|Repair remains| G
  V -->|Exhausted or fatal| E
  A --> E
~~~

Synthetic example: seller fact says limited locations MA, approved 50 MAD, one supported creative. Model returns 20,000 centimes instead of 5,000, parse valid but semantic rejection. Model returns same budget and unsupported CTA, deterministic policy can deny. Model returns safe copy, scope/version traced into proposal; draft carries no spend authority.

**Costs.** Tariff centimes per million tokens, integer-ceiling operation at provider boundary. `openai_transport.py` trusted configured model and no invented tariff; provider billing may occur even when invalid JSON arrives. Existing generation records success draft usage and checks old used before/after call; D02/D03 critical. DI fake providers show data flows. Diagnostics reserves separately and retains conservative uncertainty on cancellation. Assistant reservation plus delegated proposal must avoid double-counting in proposed global ledger.

**P17 diagnosis.** Context uses owned observed metrics plus stock/margin facts and sample criteria. Graph nodes `load_campaign_metrics`, `analyze_performance`, `validate_grounding`. Deterministic signals classify observed problem; constrained LLM textual explanation and advice by evidence refs, no tools. Checks unsupported references/sufficiency/campaign fingerprint; persists evidence digest, usage/model/prompt, executable false. If short history, safe outcome rather than monetized overconfident judgement. Synthetic example provider ROAS high and delivered contribution negative → inspect cancellations/returns and evidence quality, no automatic budget operation.

~~~mermaid
flowchart TB
  R[Reserve and commit] --> C[Load campaign metrics node]
  C --> A[Analyze performance node]
  A --> V[Validate grounding node]
  V -->|Valid| F[Persist advisory result and provenance]
  V -->|Repair allowed| A
  V -->|Invalid or uncertainty| X[Persist failure and cost state]
~~~

P17 diagram includes SQL use case before and after actual graph, graph node failure branches can terminate earlier. Reserved budget bounds available request; process death/unknown usage do not become sure zero.

**P18 dependent capabilities.** `explain_campaign` reads owned campaign. `inspect_metrics` needs date range and scoped analytics. `list_recommendations` reads persisted advice. `start_proposal` creates allowed AI draft via bounded use case. Authorization before reserve/input hash, commit before task. Events `status`, `text`, `proposal_ready`, `recommendation_ready`, `error`, `done` per stream path. Explicit command select, no general free chat/tool-routing/autonomous memory. Thread history is persisted view, not implied context window input.

~~~mermaid
sequenceDiagram
  participant UI
  participant API
  participant SQL
  participant Task as Asyncio task
  UI->>API: POST message plus key
  API->>SQL: Reserve receipt and commit
  API->>Task: Start a newly reserved operation
  API-->>UI: Operation header and status SSE
  Task->>SQL: Persist terminal result
  API-->>UI: Result or error then done
  UI->>API: GET operation after interrupted stream
  API->>SQL: Scoped durable receipt read
~~~

**MCP.** Model Context Protocol is a protocol family for tool/resource/prompt interaction with client/server boundaries. For this project wire implementation `POST /tools/call` JSON `tool`, `arguments`, credential resolved by transport. Do not describe protocol initialize/discover negotiation as implemented merely because classes contain Mcp. MetaAdsGateway typed fixed operations, method-level scope; provider-specific HTTP error mapping translates safe-read retry vs ambiguous write. Model receives curated context, application use cases own gateway. Separate raw Meta API integration can implement same contract later.

**Evaluation.** Fixture cases in `ai/evaluation` and `tests/ai_evals` test invalid output, injections, out-of-stock/low-margin, protected data, diagnosis evidence and intent boundaries. Validate behavioral metrics with scripted fake before paying costs. Model acceptance needs versioned real dataset, consented non-sensitive data, token/latency/variance review and owner-approved cost. Unit pass rate ≠ model accuracy.

**Recall.** Structured output valid JSON with wrong budget: chno katdir?
**Navigation.** Read `campaign_creation.py` conditional edges, `analysis_schemas.py` and `SendMessage.prepare`.
**Checkpoint.** Rsem cost timeline with graph retry and returned invalid provider response.

<a id="chap-14"></a>

## 14. Business state machines w profitability

~~~mermaid
stateDiagram-v2
  [*] --> DRAFT
  DRAFT --> PENDING_APPROVAL: Authorized request
  PENDING_APPROVAL --> APPROVED: Exact decision
  PENDING_APPROVAL --> REJECTED: Reject
  APPROVED --> EXECUTING: Claim durable intent
  EXECUTING --> PUBLISHED: Confirm paused objects
  EXECUTING --> FAILED: Known failure
  EXECUTING --> RECONCILIATION_REQUIRED: Partial or unknown
  RECONCILIATION_REQUIRED --> PUBLISHED: Scoped confirmed result
  RECONCILIATION_REQUIRED --> FAILED: Proven terminal failure
~~~

Diagram compressed workflow. Domain has VALIDATED as separate state/event where applicable. Approval Pending→Approved/Rejected→Consumed on confirmed effect, execution separate local state. PUBLISHED result carries provider external status PAUSED, can later become ACTIVE action. Control disable gates future dispatch. Refer to [state machine](docs/architecture/campaign-state-machine.md) and [entities](src/marketing_ai/domain/advertising/entities.py#L134).

**Canonical approval.** Canonical JSON sorted keys normalized values digest SHA-256 typed `PayloadHash`. Potential equal user-facing display but different material still reject. Hash proves equality, verified actor proves authorization, timestamps/version protect stale intent. Request and decision commit own records. Fresh policy checks before dispatch. Different nodes and layers preserve invariants. Approval consumed retains decided_by/at D01 fix. Reconciliation lookup on scoped operational fingerprint before possible retry.

**Paused create.** Durable prepare verifies approval/version/hash. Separate claim gets execution slot. Dispatch loads material + account + fresh stock and control. Gateway writes paused objects tracking partial IDs. PUBLISHED after validated provider reply and persistence. A DB commit failure after response leaves uncertain evidence; SQL rollback cannot clean Meta. Reconciliation mark and history required.

**Analytics math.** Cumulative Meta observation select latest appropriate for each reporting day, scope and compatible source. Orders snapshots include source revision and captured policy values. Same cohort tuple covers net revenue/delivery/COGS, and spend comparable on aligned period. Delivery cost = sum delivered per cohort × captured per-order assumption. Net subtract returns, inconsistent cohort reversals bigger than delivered revenue may produce unavailable. `sum_known` refuses unknown parts. Delivered CPA spend / delivered count, zero orders unavailable reason. Contribution after COGS, spend and delivery cost labeled with availability/estimation. No scalar total by adding campaign ROAS ratios.

**Hypothetical table.**
| Facts | Result | Interpretation |
|---|---|---|
| Spend 20,000, delivered gross 80,000, reversals 10,000, COGS 30,000, 4 deliveries × 3,500 | Net 70,000; total 64,000; contribution 6,000; ROAS 3.5; CPA 5,000 | Examples centimes. 35 MAD per order captures initial configured assumption. |
| Same facts, spend 0 | Ratio unavailable; cost arithmetic can still be formed if scope facts permit | 0 measured differs from missing provider row. |
| Spend present, no compatible attributed cohort | Meta ratio potentially available, delivered contribution and ratio unavailable | Show source, reason and period. |
| Return revision changes 10,000→20,000 | Net falls by 10,000, same cohort revised | Never add old and corrected revision together. |
| Provider purchase value 120,000 while net 70,000 | Provider ROAS 6 vs delivered 3.5 | Monetary contribution remains 6,000. |

**Recall.** PUBLISHED wach ACTIVE?
**Navigation.** Diff `ApprovalStatus`, `ExecutionStatus`, `CampaignBusinessStatus`, MetricStatus.
**Checkpoint.** Recalculate example after delayed return before making recommendation.

<a id="chap-15"></a>

## 15. Failures, retry boundaries w recovery

Errors propagate across layers. DomainError codes reflect policy/value invariants; ApplicationError translates business/dependency categories; API canonical transport. Global handling scrubs details. Intentional invalid input returns 422, conflict 409, rate 429. 502/504 service shape/timeout according to current mapping. Unknown write has own durable result; a HTTP status alone insufficient. Read retries bounded with backoff when safe, no general circuit-breaker implementation established. Kill switch policy is operational financial barrier, not upstream health adaptive circuit.

| Failure | Local/remote knowledge | Recovery safe |
|---|---|---|
| approval expires before dispatch | local validation known rejection; no fresh write | fresh exact review only after known no-effect |
| Pre-send failure demonstrably not dispatched | durable row may exist, remote absence known under specific classification | reuse same operation under verified policy |
| Unsupported response / partial object IDs | some known evidence, outcome ambiguous | preserve IDs, lookup provider before any retry |
| Rate limited read | no intended write, data freshness degraded | retry within budget and deadlines |
| Timeout after create | remote possible, local reconciliation required | same identity, read scoped fingerprint, no new key |
| Process death after claim | possibly before/after send | stale scan then recovery with implementation scheduling gap |
| Final SQL commit fails after success | provider object may exist, local row may remain EXECUTING | inspect durable records and provider evidence before resume |
| Revocation | local access blocked; remote stale existing ads may continue | authorized prod operational owner reconciles current state |
| DB connectivity | readiness 503; authenticated read maps connectivity failure | restore availability, verify durable intent and request class |
| Redis unavailable | authenticated admission fail closed | recover service, SQL durable evidence remains |
| LLM invalid output | no usable result, charge may occur | account retry usage/reservation, D03 gap explicit |

**Repeat policy.** Same key same digest may replay earlier response/status. Reuse same key different material conflicts. TTL expires replay records differently from business/audit lifecycle; check exact stored record. Different key after uncertain result can create new work. This is why external idempotency keys alone still require observed semantics from provider.

**Recall.** 503 after external call wach kayprove absence?
**Navigation.** [reconcile.py](src/marketing_ai/application/campaigns/reconcile.py#L143) and [runbook](docs/runbooks/meta-ambiguous-write.md).
**Checkpoint.** Explain to an operator the safe distinction between exact match, conflicting match, absence and read failure.

<a id="chap-16"></a>

## 16. Tests, quality w accepted evidence

- Unit isolates a policy or use case, no network authority. A synthetic capture of gateway calls asserts zero when stock below bound.
- API test uses ASGITransport and fixture auth/rate injections. It proves request shape/auth boundary configured and error envelope, no socket/proxy/cloud.
- Contract tests verify external wire shape normalized model and timeout/malformed edge against injected transport. Provider live behavior must match separately.
- Database marker and disposable PostgreSQL validate unique/composite FK/locking/transaction/TTL. SQLite comparisons do not establish those features.
- Redis/Celery fixture or local disposable check tests true delivery/broker/locks; test name "container" use explicit marker with isolated credentials/environment.
- AI eval test deterministic fixture outcomes, limited corpus and boundaries. Prompt injection sample outcomes do not establish a universal filter.
- Frontend Vitest truth for presentation and mock behavior; Playwright built harness screenshot shows frontend state. Real local browser exact Origin evidence narrower than real host/provider.
- Deployment/DR tests mock controlled operations or isolated containers. Production PITR/release require owner acceptance.

**Configured commands.**
~~~bash
uv run --locked ruff check .
uv run --locked mypy src tests
uv run --locked pytest -q
cd frontend
npm run typecheck
npm run contracts:check
npm run test:run
~~~

Default pytest excludes container/database via configured marker. Build/browser scripts can write outputs, no new deployment test claimed here. [tests/conftest.py](tests/conftest.py) explicitly overrides settings with synthetic fixtures. Chapter 22 proof per historical defect. Current focused execution evidence goes in appendix C.

**Current vs dated.** Historical ten-case regression branches include consumed metadata, named stock boundary offsets and exception in each publication phase. Historical 20 Oct 1,045 default Python, 121 PostgreSQL/DR, 13 container and 17 Oct frontend 189 unit/43 browser require dated artifacts; not current-run counts. Old REJECTED report persists as prior evidence even after isolated repairs.

**Recall.** 3lach test with fake gateway kayprove zero attempted calls, not zero charges in actual Meta?
**Navigation.** [Publish regression](tests/unit/campaigns/test_publication_audit_regressions.py) and [backend results](docs/verification/BACKEND_TEST_RESULTS.md).
**Checkpoint.** Pick one defect and design paired pure/real-SQL tests for disjoint guarantees.

<a id="chap-17"></a>

## 17. Docker, delivery w restore

Container image immutable filesystem layers and runtime config, containers process isolation. Named PostgreSQL volume persists restart. Expose localhost ports for dev; private networks service names for container connectivity. Dockerfile pinned base digest and uv locked build, runtime non-root. Compose files vary local/prod. `docker-compose.local.yml` protects env files for existing configured stack, isolated overlay local demo no password, don't confuse with prod requirements.

**Commands current from repo root.** Existing configured local stack can use `docker compose --env-file .docker-local/compose.env -f docker-compose.local.yml up -d --build --wait postgres redis migrate app`. Migration exits expected. Manual isolated alternative `docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d --wait postgres redis`, then configured `--profile app run --build --rm app alembic upgrade head` and `--profile app up -d --build --wait app` on same selected files. Set required local configuration including explicit body ceiling. Frontend `cd frontend && npm run dev` with exact allowed browser Origin and host bridge. [README](README.md), [frontend README](frontend/README.md). Script wrappers exist untracked in this worktree; fresh checkout may miss them. `scripts/validate_delivery.py` w `scripts/verify_release.py` absent despite CI w deployment references. Commands sourced from docs and Compose, no runtime/deployment run in this audit.

**Release.** CI pinned dependencies, build immutable image, scan gates and artifacts. GHCR digest identifies bytes. Staging deploy verified digest and schema head/migration hash, signed receipt/provenance prior manual protected production promotion. `deploy_release` composes migrate/verify/rollout/smoke/evidence; scripts/workflows alone don't prove hosts. Static frontend digest paired with backend and proxy contract, no live provider assumptions. Rollback app digest compatibility; destructive DB rollback is separate operator decision. Readiness and zero-spend sandbox evidence.

**DR.** RPO acceptable lost duration 15 min target, RTO restore time objective 60 min target (binding config). Capture exported MVCC snapshot and counts, pg_dump same snapshot, schema fingerprint/manifest, sign/encrypt GPG. Restore harness isolated network-disabled trusted target, verify expected head/counts/audit guard, verify scoped application reads. Retention/offsite location and representative load owner proof. Provider PITR and cutover unverified. Restoring old app DB leaves newer Meta effects; freeze outbound writes, reconcile remote effects and local state before resumption.

**Recall.** Restore success wach means remote campaigns rewind?
**Navigation.** [recovery.py](src/marketing_ai/operations/recovery.py#L441), [deploy.py](src/marketing_ai/operations/deploy.py#L21), [release workflows](.github/workflows).
**Checkpoint.** Review two approved image digests and draw exact staging promotion evidence chain.

<a id="chap-18"></a>

## 18. Logs, metrics w distributed tracing

Log event timestamp/level/fields. Metrics counters increasing, gauges point-in-time, histograms bucket distributions. Trace groups span context propagated across boundaries, W3C traceparent distinct from local request/correlation UUIDs. OpenTelemetry runtime config and outbound headers; Celery propagation controlled. Prometheus internal metrics surface excluded from OpenAPI; review actual auth/network protection. Sentry scrub exported exceptions. IDs and payloads sensitive/high cardinality, safe bounded labels per operation outcome.

Audit SQL immutable events prove decisions. Notifications tell seller selected records changed, observability supports clues/symptoms, neither generic logging nor trace substitutes audit. P21 templates and explicit alert settings differ from accepted deployed thresholds; owner approval absent where values unset. Historic P21 failure metric gap D06 exception in earlier route now `finally`. A counted attempt outcome may represent unknown effect.

**Investigation.** Stuck execution: alert/backlog age → bounded request/trace logs → scoped execution row → provider lookup authorized operators. Cost spike: compare attempt/provider ledgers, generation source D02/D03, check whether booked estimate vs invoice. Redis fault: ready/unavailable and rejection metrics, test dependency separate from SQL. Partial Meta write: progress IDs and marker, preserve fingerprint, apply [runbook](docs/runbooks/meta-ambiguous-write.md) before retry.

**Recall.** 3lach no seller IDs as Prometheus labels?
**Navigation.** [telemetry.py](src/marketing_ai/core/telemetry.py), [alerts.py](src/marketing_ai/observability/alerts.py), [alert runbook](docs/runbooks/alert-response.md).
**Checkpoint.** Design one stable metric and associated audit field for publication failure.

<a id="chap-19"></a>

## 19. Capacity, performance w scaling

Capacity assumptions illustrative. If 4 API processes with pool 5 overflow 2, max concurrent pooled slots 28, plus workers/admin/migration. This is arithmetic, no runtime default. If 1,000 concurrent SSE clients, connection capacity, memory/frame pressure and timeouts matter independently of PostgreSQL connections. Little's law N ≈ arrival rate × mean lifetime; artificial 20 streams/s × 10 s ≈ 200 streams. Provider quota can bind before CPU. AI tokens/request × admission × duration impacts inference cost.

- 10 users: inspect single API timing/phase overhead and any blocking I/O.
- 100 users: SQL pool waiting, auth Redis RTT, page size and frontend re-fetch.
- 1,000 users: worker lag, API task count, p95/p99, seller-specific quota conflicts and SSE memory.
- 10,000 users: horizontal shards/capacity based on measured peak concurrent requests, enforce single Beat ownership, quota lease contention.
- 100,000 users: total registered vs active vs requests/s distinguish, isolation, high-availability DB/Redis, provider approvals, tenant distribution and incident drills; no measured support claim.

Indexes scope seller/campaign/time helps fetching latest relevant rows; `EXPLAIN ANALYZE` only on disposable representative DB. Lock time on version mutation and daily quota admission. N+1 check counts query per page. Redis fixed windows allow spikes across boundary, Lua atomic check across two scopes. Redis no cache authority for current approval. Worker rate = min enabled process throughput, provider limit and DB; saturated delivery appears in lag, ages and retries. Snapshot retention is configured and growth depends on active campaigns × observed cadence on actual calendar. Compare CPU-bound text validation vs network waiting. Baseline before optimize.

**Recall.** Doubling worker process count can reduce provider efficiency kifach?
**Navigation.** Locate pool settings/Beat schedule/provider rate buffer.
**Checkpoint.** Estimate pool capacity with two API processes plus worker pool and state assumptions.

<a id="chap-20"></a>

## 20. ADRs w alternative designs

| Choix | L'avantage | Limite w alternative |
|---|---|---|
| Modular monolith, ADR-001 | one codebase and transaction topology | hard dependency boundaries require discipline, service extraction if teams/scaling proven |
| PostgreSQL, ADR-002 | constraints, row locks, audit | network outages and pool pressure; Redis coordination only |
| LangGraph, ADR-003 | bounded branching explicit | wrapper/plain state machine simpler for linear path, temporal-style durable orchestration only if justified |
| Celery first, ADR-004 | known queue and scheduling | multiple scopes and redelivery, Temporal option for durable long-lived workflows |
| Fixed Meta adapter, ADR-005 | allowlisted shape/auth/ownership | upstream business API compatibility still required, direct Graph adapter possible |
| Human approval, ADR-006 | authority and immutable material | UX/reload needs canonical read, graph resume does not confer authority |
| No vector DB MVP, ADR-007 | get authorized structured facts from systems | RAG may help policy lookup later if versioned and scoped |
| Initial paused publication | separates existence and spending | ongoing action contracts and operational gate needed |
| Lookup-first recovery | classify remote effect before re-write | lookup consistency and confidentiality, slower than blind retry |
| Integer centimes | exact sum | normalize decimals and currency input carefully |
| Read projection | reduces repeated external calls, supports provenance | stale observations and reconciliation |
| Explicit intents | stable permission/action map | limited conversation, can later add classification for advisory purposes |
| Browser ephemeral workspace | less sensitive persistence | lost review after refresh, add canonical server read |
| Promote digest | identical artifact with receipt | protected staging tooling and evidence owners |
| Image rollback | rapid app bytes recovery | DB forward compatibility separate |

ADRs are documented rationale for first rows. Other trade-offs explanation analytique anchored source, no claim personal decision. SRP/clean architecture not universal if composition imports concrete classes. Boundaries assess through tests, ownership, tooling and failures.

**Recall.** Which decision is about process decomposition vs business authorization?
**Navigation.** Read all [ADRs](docs/adr).
**Checkpoint.** Propose one alternative with measurable trigger, migration and fallback.

<a id="chap-21"></a>

## 21. Incident reasoning

| Scenario | Detect w classify | Response w prevention |
|---|---|---|
| timeout after Meta create | correlate execution remains uncertain and provider request absent response | inspect typed fingerprints, never new key first, record observation |
| stale or consumed approval | 409 and version/hash/expiry evidence | compare material, create fresh controlled approval only for new definite intent |
| stock drop | dispatch rejects named threshold or current resume gap | preserve proof of freshness, regression at min−1/min/min+1, don't enable resume |
| key reused changed body | digest conflict | show changed intent, don't treat conflict as generic provider outage |
| parallel generation | both admitted against old total | proposed shared atomic reserve before provider, durable attempts |
| failed billed response | graph invalid and success-draft ledger missing attempts | reconcile usage/tariff ledger, keep ambiguous reserve |
| Redis outage | authenticated paths fail closed while DB row remains | recover Redis, check ready and broker state, SQL states authoritative |
| worker loss | queue lag/redelivery with stale lease | dedupe observations, use owner check, visibility/deadline coordination |
| cumulative metrics summed | final spend exceeds actual due repeat reads | choose latest eligible per fact day, avoid summing bucket captures |
| order revision conflict | incompatible provenance or reversal evidence | mark missing/inconsistent, choose authoritative revision contract |
| SSE cuts off | operation header receipt + unexpected EOF | GET operation; same key replay no silent fresh work |
| identity switches | old request completes after current epoch | abort/clear + discard late generation and SSE |
| reload loses review | GET base material UI gate | show base available, need canonical independent review read |
| stop writes with existing active | SQL flag disabled but remote ad may keep serving | inspect remote authorized, separate incident operation |
| deployed vulnerable image | exact digest scanner finds affected artifact | fix image pinned upstream/evidence, retest same promoted bytes |
| old DB restore with newer remote writes | execution history missing while provider has newer paused/active objects | write freeze, compare backup-as-of to remote before re-enablement |

**Recall.** How do you know a timeout is after send?
**Navigation.** map ErrorCode → safe handler → provider operation classification.
**Checkpoint.** Roleplay support using request ID, bounded logs, scoped read and operator escalation.

<a id="chap-22"></a>

## 22. Senior review and readiness

| ID | Historical → current source/validation | Impact w proof required |
|---|---|---|
| D01 | REJECTED consumed approval had lost decision metadata; `ApprovalRequest._consume` preserves, focused regression and dated SQL replay | partial remote effects could be left executing. Re-run full publication+partial+stale recovery in disposable local stack. |
| D02 | REJECTED, OPEN: `GenerateAiProposal.execute` read usage then invoke, no shared reservation | overruns across concurrent features. Parallel SQL tests with named cap, common ledger required. |
| D03 | REJECTED, OPEN: only successful persisted draft counts in generation; fake failed attempts historically reproduced | billed invalid outputs undercount. Durable attempts + crash/unknown settlement tests and bill comparison. |
| D04 | REJECTED → targeted final dispatch named min stock repair, focused fixtures | creation safe in tested boundary; resume gap separate. Fresh authorized stand-in stock and concurrent test. |
| D05 | REJECTED 500 → mapped `OperationalError` and pool timeout; dated isolated real PostgreSQL outage 503 and liveness 200 | retest target DB driver modes and recovery; distinguish programming/integrity errors. |
| D06 | REJECTED counter did not advance → finally route count, focused phase tests | independent exact-once metric increments in six injected phase errors; hosted alert evaluation still unverified. |
| G01/G03 | GAP real trusted host/selector services absent in acceptance, browser interfaces present | platform team provide authorized scoped identity and selectors, live-browser epoch/scope test. |
| G02/P07 | partial lifecycle starts and completion use case; public callback/code exchange/accounts linking missing | reviewed OAuth app/sandbox setup, vault/composition tests without paid writes. |
| G04 | base proposal GET only | persisted full AI material read verified same exact immutable outputs after reload. |
| G05 | no canonical approval snapshot GET/list/history | authorization/product review, decision evidence independent of caller's transient UI. |
| G06 | no update/delete/validate publishing contract | support separate fresh draft workflow; only add revision if requirement approved. |
| G07/P13 | no public execution GET; helper/internal reconcile appears, no periodic dispatcher registration | authorized disposition and compose scheduled stale scanner, prove lookup-first crash retries. |
| G11 | configuration adapters partial and real host/commerce/Meta/vault/model/pricing blocked | stage owner provides real endpoints/contracts; pass D02/D03 and funding gates then reviewed acceptance path. |
| P14 | pause/resume implemented typed status actions, production UI gate | action-specific approvals and fresh stock/budget exactness, durable action record. |
| P16 | calculators, SQL projection and API source implemented | real aligned Meta/Orders revisions, nonempty measurements, acceptance missing. |
| P21 | settings/templates/trace exists, D06 repaired, hosted threshold/collector proof missing | render rule validation and owner-approved ops fault drill. |
| P22 | policy protected manual promotion declared; workflow script absence/host/security image readiness | verify exact workflow tools and scan on tested digest, stage receipt and rollback compatibility. |
| P23 | isolated restore tooling and historical measurements | production PITR and representative cutover drill with Meta divergence handling unverified. |

Further frontend gaps G08 totals/policy, G09 thread-management/free-chat, G10 notification details/broad admin, G12 delivery. [Current gap register](docs/verification/PRODUCTION_GAPS.md) notes historical repairs and actual continuity. Dated reports retain status at time. Worktree source scripts restored but untracked; root README “absent scripts” conflates clean checkout and this snapshot. P15 earlier sync checkpoint predates later analytics/SSE/governance; use current schedules and later tests. Good work: scope typed/parameterized, exact integer arithmetic, durable intent commit, safe UI readiness, explicit errors. Gaps are architecture/operation boundary not style.

**Recall.** why a source-level fix is insufficient to close the historical report?
**Navigation.** Cross-check `PRODUCTION_GAPS`, D01 tests, app route and `releaseReadiness`.
**Checkpoint.** Write severity, reproduction, proposed proof and owner for one gap, with no code changes.

<a id="chap-23"></a>

## 23. Rebuild progressively with safe fixtures

1. P00 define authority, lifecycle, COD recognized revenue, no paid calls. Acceptance: diagram and policy test table. P01 locked tools, P02 settings/logging, P03 schema/migrations and connection readiness/P04 identity. Assert missing env, sandbox auth/403 and schema upgrade.
2. P05 exact money/policy/value objects. Unit test boundaries and transitions. P06 commerce readers and P07 connection lifecycle can parallelize after typed scope/foundation. Stub authoritative facts, check foreign references. P08 typed allowlisted gateway. Test safe-read retry and normalized responses.
3. P09 manual draft thin API. P10 injected model/bounded state. P11 material approval, P12 intent/claim/reconciliation-safe execution. Fake Meta paused writes. Assert one local logical execution, conflict on changed digest, no spend, unknown after fixture timeout.
4. P13 lookup-first recovery and stale observations. P14 list/detail/actions; fresh resume policy and action approvals before enable. Test transaction race with real disposable SQL; missing/foreign equivalence.
5. P15 real local queue, P16 projection and money formulas, P17 evidence-grounded advisory, P18 assistant receipts and SSE. Test late cohort correction, metered reservations and client-abort.
6. P19 governance writes/audit and notification, P20 security/admission use core identity/config and existing financial/assistant routes; do not postpone authority design to final hardening. P21 trace/alerts and fault proof. P22 artifact pipeline, P23 isolated restore, P24 education/acceptance handoff. P25–P28 future independent tracks per prompt, no evidence of completed feature based on numbering.
7. F01 identity/API/schema, F02 exact reviews and commands, F03 analytics/campaigns, F04 typed SSE/notifications/admin, F05 built artifact test/readiness. Safe full UI harness explicitly simulated. Real provider and independent decision gate separately approved. Test real 401/403/cross seller and fixture-mapped success.

**Recall.** Why build durable writes after drafts but before advanced agent UI?
**Navigation.** [Prompt roadmap](docs/learning/PROMPT_ROADMAP.md) vs actual routes.
**Checkpoint.** Design zero-spend first slice and define transition proofs.

<a id="chap-24"></a>

## 24. 150 sou2al d entretien w ajwiba Darija / English

Jarrab tjawb 9bel tqra. F sentence English expand b example w limitation. Khroj f 45–90 sec each by adding source and failure evidence, under pressure keep one clear claim.

### 30 fondamentaux

#### Q001. What problem does the project solve?

- **3lach kysowl.** L interviewer kayqiss product scoping and business fit.
- **Darija.** Kayjma3 facts du magasin, préparation Meta w contrôle humain, puis kay9iss lventes livrées w contribution COD.
- **English.** It is a seller advertising subsystem that prepares governed Meta campaigns and measures outcomes using recognized commerce revenue, costs and attributable deliveries.
- **Example w code.** [seller problem and system authority](PROJECT_CONTEXT.md#L1). 
- **Trap.** Treat it as a generic copywriting chatbot.
- **Follow-up.** When is a campaign safe to publish?

#### Q002. Why is COD important here?

- **3lach kysowl.** L interviewer kayqiss units, temporal cohorts and denominator reasoning.
- **Darija.** Commande placée t9der ttsed, tterfed wla ttrje3. Lcash arrivé ma kaymatchich Meta attributed conversions.
- **English.** Cash on delivery creates a gap between attributed purchases and recognized revenue. Cancellations, refusals and returns can reverse an apparent advertising win.
- **Example w code.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139). 
- **Trap.** Treat every placed order as delivered revenue.
- **Follow-up.** How would you label Meta ROAS?

#### Q003. Who owns product and stock facts?

- **3lach kysowl.** L interviewer kayqiss integration ownership and normalized reads.
- **Darija.** Catalog w Inventory kayrj3o facts read-only, lapplication katbind scope w référence 9bel usage.
- **English.** The commerce platform owns catalog and inventory. The advertising subsystem reads typed scoped facts and uses them in eligibility checks.
- **Example w code.** [ProductAdvertisingContextService.get_context](src/marketing_ai/application/context/product_context.py#L132). 
- **Trap.** Treat a user-supplied product identifier as ownership.
- **Follow-up.** Where is creative ownership verified?

#### Q004. Who can decide an approval?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Principal verified b ads.approve, scope seller matching, w luse case kaycheck request/hash/expiry.
- **English.** The decision route requires ads.approve and verifies the owned exact approval request and lifecycle state before storing a decision.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** A manager can always approve any draft.
- **Follow-up.** Does an approved draft already spend?

#### Q005. What is the difference between published and active?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** PUBLISHED local means valid remote objects confirmed. Initial remote state PAUSED. Delivery active separate transition.
- **English.** A published execution confirms creation of the advertising objects, which start paused. Active delivery is a separate provider status and operation.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** 201 means Meta is spending.
- **Follow-up.** Where do you show remote status?

#### Q006. What is a seller tenant?

- **3lach kysowl.** L interviewer kayqiss trust, capability and data scope.
- **Darija.** Périmètre dyal seller verified. Lquery katkhdem b seller_id plus object ID bach ma tban ta existence foreign.
- **English.** A tenant is the seller scope derived from verified identity. Object access is evaluated inside that scope.
- **Example w code.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89). 
- **Trap.** UUIDs alone separate tenants.
- **Follow-up.** How would you test a real foreign object?

#### Q007. Why store Money as centimes?

- **3lach kysowl.** L interviewer kayqiss units, temporal cohorts and denominator reasoning.
- **Darija.** Centimes int kaykhlli addition exacte w approval serialization stable. Ratios howa concept akhor.
- **English.** Integer minor units prevent binary floating-point rounding of amounts and make equality and aggregation predictable.
- **Example w code.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139). 
- **Trap.** Decimal formatting in React makes binary arithmetic exact.
- **Follow-up.** When is Decimal still useful?

#### Q008. What does a draft store?

- **3lach kysowl.** L interviewer kayqiss command semantics and persistence.
- **Darija.** References, goal, budget, instructions, digest/version w AI fields ila génération. Approval kayn f table akhra.
- **English.** A draft stores the selected intent and version. Direct generation can persist rich material and provider provenance alongside the base fields.
- **Example w code.** [CreateDraft.execute and base intent](src/marketing_ai/application/proposals/create_draft.py#L127). 
- **Trap.** Every draft has an executable fully reviewed payload.
- **Follow-up.** Why is proposal GET smaller than generation?

#### Q009. What is a FastAPI dependency?

- **3lach kysowl.** L interviewer kayqiss composition and lifecycle.
- **Darija.** Callable kayrj3 setting, session, principal wla permission check. Framework kayresolve 9bel route body.
- **English.** A dependency is framework-resolved request composition. Here it supplies things like the verified principal and database session.
- **Example w code.** [create_app and lifespan](src/marketing_ai/main.py#L28). 
- **Trap.** Dependency injection grants permission by itself.
- **Follow-up.** Can the domain policy run without FastAPI?

#### Q010. Why separate live and ready?

- **3lach kysowl.** L interviewer kayqiss failure classification and runtime evidence.
- **Darija.** Live kaygol process stable. Ready kayprobe PG/Redis configured. External app/provider contracts kayb9aw extra.
- **English.** Liveness checks whether the API responds. Readiness checks configured dependencies such as PostgreSQL and Redis within bounds.
- **Example w code.** [configured readiness probes](src/marketing_ai/api/v1/health.py#L46). 
- **Trap.** Readiness 200 proves real Meta and paid AI work.
- **Follow-up.** What changes during a PostgreSQL outage?

#### Q011. What is PostgreSQL responsible for?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Kay7fed approvals, intents, histories, receipts w projections. Commit SQL howa local durable boundary.
- **English.** PostgreSQL is authoritative for local durable state, including approval, execution, idempotency, assistant receipts and audit.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Redis permanently owns financial authorization.
- **Follow-up.** Which state remains external?

#### Q012. Why have Redis?

- **3lach kysowl.** L interviewer kayqiss atomic ephemeral coordination.
- **Darija.** Coordination temporaire: queue, leases, atomic rate counters. Restart y9der ydiye3 ephemeral coordination.
- **English.** Redis supports ephemeral coordination, Celery brokerage and shared rate admission. Durable business decisions are stored separately.
- **Example w code.** [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60). 
- **Trap.** Redis is a second durable approval store.
- **Follow-up.** What happens to authorized reads during outage?

#### Q013. What is Alembic?

- **3lach kysowl.** L interviewer kayqiss schema history and deployment compatibility.
- **Darija.** Revision scripts kayupgrade schema by lineage. Migrations run separately from app startup.
- **English.** Alembic manages explicit schema revisions. The local stack has a separate migration command or service.
- **Example w code.** [Alembic lineage and application tables](migrations/versions/0011_create_audit_notifications.py#L12). 
- **Trap.** Starting Uvicorn upgrades all schemas automatically.
- **Follow-up.** How do you check the current head?

#### Q014. What is an ORM?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** SQLAlchemy kaymap objet/row w kaybuild parameterized SQL, session katsayer transaction.
- **English.** The ORM maps Python models to relational state and tracks work through a session. PostgreSQL still enforces integrity.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** ORM makes query performance irrelevant.
- **Follow-up.** What would N+1 look like in campaign listing?

#### Q015. What is a repository?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Boundary dyal data access. Use case kayrequest owned records through operations m7doudin.
- **English.** A repository encapsulates persistence queries and translates records for use cases, including explicit seller scope.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Every repository method should commit independently.
- **Follow-up.** Which layer owns approval transaction?

#### Q016. What does async await do?

- **3lach kysowl.** L interviewer kayqiss runtime scheduling and I/O.
- **Darija.** Coroutine katyield control ila I/O ma readych. CPU work stays blocking until yield.
- **English.** Await lets an event loop schedule other work while an asynchronous operation waits. It does not make CPU work parallel.
- **Example w code.** [async commerce context coordination](src/marketing_ai/application/context/product_context.py#L132). 
- **Trap.** Every async function runs a new thread.
- **Follow-up.** What if you call a synchronous network client?

#### Q017. What is Celery Beat?

- **3lach kysowl.** L interviewer kayqiss distributed delivery, lease ownership and deduplication.
- **Darija.** Scheduler kayenqueue périodiquement. Worker kayexecute, broker howa Redis.
- **English.** Beat dispatches periodic tasks. Celery workers perform the work using Redis as broker and SQL as observation storage.
- **Example w code.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81). 
- **Trap.** Beat performs Meta reads in the scheduler process.
- **Follow-up.** How do you avoid duplicate schedulers?

#### Q018. Why use LangGraph?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** StateGraph kaykhlli context/strategy/validate/approval edges explicit and bounded.
- **English.** LangGraph expresses the proposal and diagnosis workflows as bounded state transitions, which makes validation and failure branches visible.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** LangGraph automatically makes every agent durable.
- **Follow-up.** Where does the approval actually live?

#### Q019. Can the model publish campaigns?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** La, output proposal gets typed validation. Publish is a separately authenticated deterministic use case.
- **English.** The model proposes advisory material. Financial writes require a separate authenticated application path and deterministic checks.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Give the model a broad Meta credential and ask it to be careful.
- **Follow-up.** Which fields cannot be changed by generated copy?

#### Q020. What is structured output?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** JSON shape validée plus enum/ranges, puis semantics comme budget equality and approval.
- **English.** Structured output constrains the response shape. The project still validates protected values and policy after parsing.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Valid JSON means recommendation is correct.
- **Follow-up.** Give an example of valid JSON rejected by policy.

#### Q021. What does MCP mean here?

- **3lach kysowl.** L interviewer kayqiss provider protocol and typed adapter.
- **Darija.** MCP term howa broader protocol. Actual adapter kaycalli fixed HTTP tools by typed gateway.
- **English.** The source uses a compatible HTTP tool bridge behind MetaAdsGateway. Its wire contract uses a fixed tool-and-arguments request.
- **Example w code.** [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139). 
- **Trap.** Claim full standard negotiation based on the client name.
- **Follow-up.** Where is tool selection encoded?

#### Q022. What is the vault reference?

- **3lach kysowl.** L interviewer kayqiss delegated consent and credential boundary.
- **Darija.** Opaque handle repository can store, credentials resolved backend under trusted runtime.
- **English.** SQL stores opaque credential references. An authorized resolver supplies the token at the provider boundary.
- **Example w code.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30). 
- **Trap.** Browser and LLM can read access tokens.
- **Follow-up.** Which composition remains to be accepted?

#### Q023. What is SSE?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Incremental HTTP stream with event, data, id and blank line. Hna authenticated POST read via fetch.
- **English.** SSE frames deliver asynchronous operation status and completed results over the authenticated POST. Durable operation GET supports recovery.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** It is a WebSocket or raw model token stream.
- **Follow-up.** Why not native EventSource here?

#### Q024. What does idempotency protect?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Same logical identity/payload kayreplay local row. Changed digest conflict. Remote unknown still needs lookup.
- **English.** Idempotency links stable intent and persisted results so retries can observe the same operation. It does not itself establish remote exactly-once effects.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Generate a fresh key for every network retry.
- **Follow-up.** What happens if body differs under same key?

#### Q025. What is a canonical error?

- **3lach kysowl.** L interviewer kayqiss transport semantics and safe failure translation.
- **Darija.** Consistent code/message/details/request_id, no internal stack. Typed mapping per failure.
- **English.** The API returns a stable error envelope with a bounded public description and request identifier, allowing predictable client handling.
- **Example w code.** [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124). 
- **Trap.** Log and return raw upstream exceptions.
- **Follow-up.** Why distinguish 404 from 403?

#### Q026. What do frontend runtime schemas add?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** TypeScript disappears at runtime. Zod kayverify actual received JSON before UI trusts shape.
- **English.** TypeScript protects compiled application code; Zod validates untrusted server responses at runtime.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Generated types guarantee every future server payload.
- **Follow-up.** Where does canonical mismatch become visible?

#### Q027. What is a campaign observation?

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Scoped measured fact b reporting day and observation timestamp. Latest cumulative not sum.
- **English.** An observation records what a provider reported at a particular time for a reporting period, with provenance.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Every observation is an incremental spend delta.
- **Follow-up.** How do revisions change reporting?

#### Q028. What does an audit event capture?

- **3lach kysowl.** L interviewer kayqiss behavioral authority and invariant evidence.
- **Darija.** Decision actor, object, before/after fields, time and request relation. SQL append-only trigger.
- **English.** Audit records governed decisions and state evidence. It is durable and serves a different purpose from diagnostic logs.
- **Example w code.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56). 
- **Trap.** A trace span alone is exact approval evidence.
- **Follow-up.** What can a privileged DDL owner bypass?

#### Q029. What does the admin kill switch do?

- **3lach kysowl.** L interviewer kayqiss behavioral authority and invariant evidence.
- **Darija.** Kayfence eligible new backend Meta writes. Kayt7taj platform authority and ads.admin.
- **English.** It provides a versioned global write barrier and audit trail. Existing remote delivery requires independent observation or authorized action.
- **Example w code.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56). 
- **Trap.** It stops all ads immediately.
- **Follow-up.** What about already dispatched operations?

#### Q030. What is an image digest?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Content address dyal image. Same digest means same bytes tested, tags can move.
- **English.** A digest identifies immutable image content and makes staging-to-production promotion verifiable.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** A mutable latest tag is release evidence.
- **Follow-up.** How is frontend paired with backend?

### 40 intermédiaires

#### Q031. How do settings fail closed?

- **3lach kysowl.** L interviewer kayqiss composition and lifecycle.
- **Darija.** Fields typed required, loader errors safe. Missing admission uses unavailable limiter, optional providers not composed.
- **English.** Required settings fail validation. Missing optional providers remain unavailable, and authenticated admission fails closed without required coordination.
- **Example w code.** [create_app and lifespan](src/marketing_ai/main.py#L28). 
- **Trap.** Default to production-looking values when unknown.
- **Follow-up.** What can health still show?

#### Q032. How does JWT verification reject ambiguity?

- **3lach kysowl.** L interviewer kayqiss trust, capability and data scope.
- **Darija.** HS256 fixed, signed issuer audience expiry and UUID claims verified before building principal.
- **English.** The verifier fixes the permitted algorithm and validates signature and claim bounds before creating a trusted principal.
- **Example w code.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89). 
- **Trap.** Decode payload and trust roles or accept algorithm from header.
- **Follow-up.** What does signature not prove?

#### Q033. Why check an object and a capability?

- **3lach kysowl.** L interviewer kayqiss trust, capability and data scope.
- **Darija.** ads.manage kay3ti action type, seller scope kay7edded resource set. Both before write.
- **English.** Capability grants an operation class. Tenant ownership determines which specific record it can affect.
- **Example w code.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89). 
- **Trap.** Manager can access any record by global UUID.
- **Follow-up.** How do composite foreign keys add protection?

#### Q034. How does OAuth state work?

- **3lach kysowl.** L interviewer kayqiss delegated consent and credential boundary.
- **Darija.** Nonce signed seller/session/connection with expiry. SQL digest stores expected challenge and consumed lifecycle.
- **English.** The signed state binds the OAuth handoff to the initiating context, and the persisted digest and expiry are checked on completion.
- **Example w code.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30). 
- **Trap.** State can be reused because it is signed.
- **Follow-up.** Is there a complete public callback route?

#### Q035. How are Meta tokens separated from identity tokens?

- **3lach kysowl.** L interviewer kayqiss delegated consent and credential boundary.
- **Darija.** Trust boundary diff. JWT authenticates platform request. Meta delegated token for provider held by vault/resolver.
- **English.** Maroc Affiliate identity authenticates app access. Meta credentials authorize a specific provider integration and stay at the protected server boundary.
- **Example w code.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30). 
- **Trap.** Use platform JWT directly for Meta API.
- **Follow-up.** Who owns token revocation?

#### Q036. How are commerce reads composed?

- **3lach kysowl.** L interviewer kayqiss integration ownership and normalized reads.
- **Darija.** Narrow reader protocols each source; concurrency for independent calls, scope crosscheck before result.
- **English.** The context service combines independent typed read adapters and verifies returned identifiers and seller consistency before giving the graph facts.
- **Example w code.** [ProductAdvertisingContextService.get_context](src/marketing_ai/application/context/product_context.py#L132). 
- **Trap.** Just pass any product description to the model.
- **Follow-up.** What if Inventory is unavailable?

#### Q037. What is a semantic guard for a proposal?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Objective budget locations creative must match protected facts even if Pydantic accepts shapes.
- **English.** The guard checks that generated material preserves typed authority-bound selections, then applies deterministic advertising policy.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** A prompt asking nicely is enough to keep budgets.
- **Follow-up.** How would you test malformed CTA?

#### Q038. How is graph termination bounded?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Named max graph steps, model timeout, structured repair retries. Branch error → END.
- **English.** The graph bounds state steps and structured-output repair loops and delegates bounded requests to the provider client.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Retry invalid output until it parses.
- **Follow-up.** What is the difference between a repair and a provider retry?

#### Q039. How is manual creation different from AI generation?

- **3lach kysowl.** L interviewer kayqiss command semantics and persistence.
- **Darija.** Manual route base command no LLM. Generate creates new rich draft after graph and validation.
- **English.** They are separate creation paths. Manual creation stores base intent. Direct AI generation creates a new draft with generated material and provenance.
- **Example w code.** [CreateDraft.execute and base intent](src/marketing_ai/application/proposals/create_draft.py#L127). 
- **Trap.** Generate edits the existing draft in place.
- **Follow-up.** Which response survives reload?

#### Q040. How is whole-material approval bound?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Canonical JSON bytes sorted, hash SHA-256 binds material, approval separate scope actor/version/ttl.
- **English.** The decision references canonical persisted material, its digest and proposal version within seller scope. The publish path verifies those bindings.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Hash budget only or trust the client hash.
- **Follow-up.** Why can two identical-looking screens differ?

#### Q041. How is stale approval handled?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Approval status/expiry/version checked, publication final check against material. Known conflicts visible.
- **English.** Stale authorization is rejected when status, expiry or version and digest bindings fail, before a new remote write.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Ignore expiry once a button is clicked.
- **Follow-up.** What if stock changes with same digest?

#### Q042. Why are stock checks repeated?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Stock live may change after generate/approve. Final dispatch uses named minimum, resume gap remains.
- **English.** Review authorizes material, but it does not freeze inventory. Publication rereads eligibility before dispatch. Resume still has an acceptance gap.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Positive stock is always enough.
- **Follow-up.** Which boundary fills D04 regression?

#### Q043. How does publication know it can dispatch?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Prepare creates durable intent, claim transitions first eligible execution, commit then dispatch. Replay avoids write.
- **English.** The route persists preparation, commits the claim, and only then dispatches for the successful claimant. This supports recovery after a lost process.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Open one SQL transaction and treat Meta as its participant.
- **Follow-up.** What if the process stops after the claim?

#### Q044. How does reconciliation look up effects?

- **3lach kysowl.** L interviewer kayqiss lookup-first recovery design.
- **Darija.** Scope seller execution and connection, durable fingerprint, compare observed IDs/material. Verified absence before retry.
- **English.** The recovery use case first observes the scoped provider result using a stable reference. It distinguishes present, absent, conflicting and unavailable evidence.
- **Example w code.** [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143). 
- **Trap.** Retry because no final success row exists.
- **Follow-up.** Is this scheduled in the actual Beat app?

#### Q045. What does HTTP 202 mean in publication?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Look body execution state. May be pending, already claimed, reconciliation-required or failure branch.
- **English.** The status indicates the route did not return a newly confirmed publication. The caller must inspect the execution result and avoid optimistic success.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** 202 means a campaign will always finish successfully.
- **Follow-up.** What status can a replay return?

#### Q046. What is an external partial success?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** E.g. provider campaign and adset created, ad missing. Preserve only validated progress and uncertainty.
- **English.** A multi-step remote effect can succeed partially. The application keeps known external progress and marks the operation for observation/recovery.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Drop known object IDs and retry all steps blindly.
- **Follow-up.** How would you assert no duplicate campaign?

#### Q047. Why use actor plus seller in quotas?

- **3lach kysowl.** L interviewer kayqiss atomic ephemeral coordination.
- **Darija.** Seller limit shared across members, principal limit stops one abuser, script checks both.
- **English.** Shared seller admission constrains aggregate abuse, and a principal bucket controls individual pressure. Redis atomically evaluates both.
- **Example w code.** [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60). 
- **Trap.** Each API process maintains its own authoritative counter.
- **Follow-up.** What fixed-window burst is possible?

#### Q048. How does CORS differ from auth?

- **3lach kysowl.** L interviewer kayqiss browser and backend trust boundary.
- **Darija.** Browser origins govern JS access/preflight. CLI no Origin still needs JWT; exact allowlist.
- **English.** CORS governs browser cross-origin access. Endpoint authorization independently validates identity, capability and scope.
- **Example w code.** [SecurityMiddleware and transport guard](src/marketing_ai/security/headers.py#L34). 
- **Trap.** CORS prevents a server-side caller from making requests.
- **Follow-up.** Why omit credentials?

#### Q049. How does media URL validation help?

- **3lach kysowl.** L interviewer kayqiss browser and backend trust boundary.
- **Darija.** Approved hosts and format block unexpected URLs in metadata. Server network fetch needs extra controls.
- **English.** The validator bounds trusted Content Hub media references. Any future server download would need separate DNS and network protections.
- **Example w code.** [SecurityMiddleware and transport guard](src/marketing_ai/security/headers.py#L34). 
- **Trap.** A host string allowlist solves every future SSRF case.
- **Follow-up.** How are redirects treated in the actual client?

#### Q050. What is SQL optimistic concurrency?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Update expects version old; stale request changes zero rows then conflict or CAS semantics.
- **English.** An optimistic version check detects intervening updates without locking a user’s review session. The control version is an example.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Update without version then compare in browser.
- **Follow-up.** Where is pessimistic lock appropriate?

#### Q051. What is a transaction advisory lock?

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** PostgreSQL lock 3la derived key, useful before quota row, expires commit/rollback.
- **English.** It serializes operations by an agreed transaction-level key, such as seller admission in feature-specific usage repositories.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** It automatically enforces every query and every AI entry point.
- **Follow-up.** What if another feature uses another ledger?

#### Q052. What is a Redis owner lease?

- **3lach kysowl.** L interviewer kayqiss distributed delivery, lease ownership and deduplication.
- **Darija.** SET NX with TTL; token-checked renew/release, expiry means other job can acquire.
- **English.** The lease coordinates work for a bounded lifetime. Ownership checks prevent a stale worker from deleting a successor's lease.
- **Example w code.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81). 
- **Trap.** A lease proves nobody can ever execute after expiry.
- **Follow-up.** What is durable deduplication?

#### Q053. How do workers safely re-read ownership?

- **3lach kysowl.** L interviewer kayqiss distributed delivery, lease ownership and deduplication.
- **Darija.** Task payload refs only, worker reloads tenant campaign/account state from SQL before external observation.
- **English.** A task carries identifiers. The worker loads current durable facts and eligibility rather than treating queue payload as authority.
- **Example w code.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81). 
- **Trap.** The Redis message is permanent access permission.
- **Follow-up.** What if account gets disconnected after scheduling?

#### Q054. How is daily spend aggregated?

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Pick eligible latest cumulative reporting day observations, sum different days when compatible.
- **English.** The service selects an appropriate cumulative snapshot per reporting day. Repeated observations of one day are not increments.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Sum every observation bucket.
- **Follow-up.** What if sources use different time zones?

#### Q055. How are returns represented?

- **3lach kysowl.** L interviewer kayqiss units, temporal cohorts and denominator reasoning.
- **Darija.** Subtracted from delivered gross in same cohort. Revisions amend original attribution with provenance.
- **English.** Recognized revenue subtracts reversals within the corresponding attributed cohort. Corrected source revisions replace prior evidence for the calculation.
- **Example w code.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139). 
- **Trap.** Treat refused orders as new negative spend.
- **Follow-up.** What happens if reversals exceed cohort gross?

#### Q056. How do you represent unavailable metrics?

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Metric status value null reason/unit, separate zero measured and estimated with assumptions.
- **English.** The API exposes an explicit availability status and reason. Zero is a known value, while null can represent missing or incompatible evidence.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Replace all missing metrics with zero.
- **Follow-up.** When should you suppress ROAS?

#### Q057. What is grounded AI diagnosis?

- **3lach kysowl.** L interviewer kayqiss grounding, confidence and recommendations.
- **Darija.** Deterministic signals from owned facts; model proposes constrained explanation with evidence refs, executable false.
- **English.** Diagnosis uses scoped observations and validates references against supplied evidence. Advice remains non-executable.
- **Example w code.** [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53). 
- **Trap.** Ask the model to invent likely metrics for sparse history.
- **Follow-up.** Why might an accepted response still be uncertain?

#### Q058. How does analysis reserve AI cost?

- **3lach kysowl.** L interviewer kayqiss grounding, confidence and recommendations.
- **Darija.** Reserve in SQL, commit release lock before model, finish known charge or keep conservative uncertainty.
- **English.** The diagnosis use case commits a usage reservation before calling the provider and settles the result with evidence and usage state.
- **Example w code.** [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53). 
- **Trap.** Call provider within an open lock across all seller requests.
- **Follow-up.** Does this repair generation's shared budget?

#### Q059. What is identity epoch?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** Counter/session boundary advances when authority changes, cancels tasks/query and rejects late results.
- **English.** The epoch associates in-flight work with the identity that started it. Old results remain invalid even if abort races completion.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Abort alone guarantees no previous result appears.
- **Follow-up.** How would you reproduce a late response?

#### Q060. Why does full review disappear after reload?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** Map in memory contains generate rich DTO. GET draft base-only cannot rebuild exact review.
- **English.** The web workspace holds rich material in memory, while the current public GET returns base fields. Reload therefore lacks canonical review evidence.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Reconstruct approval state from old budget and names.
- **Follow-up.** What contract would be needed?

#### Q061. How do frontend errors separate unknown outcomes?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** ApiError network timeout 5xx/invalid can be ambiguous, preserve reference, no optimistic new mutation.
- **English.** The workspace distinguishes confirmed, pending, unknown and failed. Ambiguous outcomes retain the original intent for safe observation.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Treat every failed fetch as proof no write happened.
- **Follow-up.** What if a 200 contains a malformed response?

#### Q062. How do you implement authenticated SSE in a browser?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** fetch POST bearer, reader incremental TextDecoder, frame parse validated IDs and events, recover via GET.
- **English.** The client consumes an authenticated POST response body incrementally, validates SSE frames, and uses the durable operation ID when the stream ends early.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Use native EventSource with bearer in query URL.
- **Follow-up.** What if chunks split a UTF-8 character?

#### Q063. What is a durable assistant receipt?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** SQL operation row scoped thread/seller key/digest, committed before process task, terminal result reused.
- **English.** It is the durable operation record that belongs to a seller-owned thread and binds the idempotency content and lifecycle.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Keep it only in the response coroutine memory.
- **Follow-up.** What if app crashes immediately after reserve?

#### Q064. What can the assistant do?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Four explicit commands: explain campaign, metrics, recommendations, start proposal, each parsed+authorized.
- **English.** It maps four explicit intents to existing typed use cases. Starting a proposal enters the bounded draft path with its own policy.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Arbitrary natural-language text can approve or pause ads.
- **Follow-up.** Which intents require an owned campaign?

#### Q065. What is a safe Prometheus label?

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Finite operation/outcome sets. No request ID seller credentials/URLs, high cardinality or leakage.
- **English.** A label should come from a bounded vocabulary such as operation and outcome; request identifiers belong in correlated diagnostics.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Use full exception strings as labels.
- **Follow-up.** How do you link a request to a trace?

#### Q066. How does notification mark-read work?

- **3lach kysowl.** L interviewer kayqiss behavioral authority and invariant evidence.
- **Darija.** Seller scoped update and timestamp, action endpoint no body, no push/unread total authority.
- **English.** The feed is paginated and mark-read acts on a seller-owned notification. Repeated reads preserve understandable state.
- **Example w code.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56). 
- **Trap.** Count one page and present it as exact seller totals.
- **Follow-up.** Can a notification confer approval?

#### Q067. Why distinguish a fixture from acceptance?

- **3lach kysowl.** L interviewer kayqiss test fidelity and evidence scope.
- **Darija.** Fake provider can expose logic evidence but no hosted credentials/contracts billing or policy proven.
- **English.** A fixture tests predictable application behavior. Acceptance requires the real integration contract and verified environment evidence.
- **Example w code.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18). 
- **Trap.** Playwright green means Meta account linking works.
- **Follow-up.** What local SQL evidence can still be strong?

#### Q068. How does middleware handle a database outage?

- **3lach kysowl.** L interviewer kayqiss transport semantics and safe failure translation.
- **Darija.** Known OperationalError/pool timeout handler maps unavailable. Other bug still server error.
- **English.** Known database availability exceptions map to the canonical dependency failure, while liveness remains independent.
- **Example w code.** [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124). 
- **Trap.** Catch all exceptions and return 503.
- **Follow-up.** What evidence showed the historical D05 improvement?

#### Q069. What does the Compose migrate container do?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** One-shot Alembic upgrade head then exit; app dependency waits configured success. Docker service host DNS needed.
- **English.** The one-shot migration prepares the local schema before app start in that stack. A successful exited migrate container is expected.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** An exited migration must be restarted forever.
- **Follow-up.** Why is host localhost different inside a container?

#### Q070. How is backup consistency established?

- **3lach kysowl.** L interviewer kayqiss snapshot integrity and operational recovery.
- **Darija.** pg_export_snapshot then pg_dump using same snapshot plus counts/schema check. Encrypted signed artifacts.
- **English.** Backup captures data and verification facts from an aligned PostgreSQL snapshot, then produces a signed/encrypted bundle.
- **Example w code.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441). 
- **Trap.** Copy running database files and assume shared consistency.
- **Follow-up.** Does restore revert remote Meta effects?

### 40 avancés

#### Q071. What isolation does the prepare-claim-dispatch sequence provide?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Prepare and claim durable before network. Each transaction scope local, claim can fence another API request. Network side effect separated.
- **English.** Separate SQL commits establish a durable intent and exclusive local claim before dispatch. They do not make SQL and Meta one atomic transaction.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Claim global exactly-once.
- **Follow-up.** Trace a failure of the last commit.

#### Q072. How should an ambiguous provider response affect retries?

- **3lach kysowl.** L interviewer kayqiss lookup-first recovery design.
- **Darija.** Response loss ma katgolch request unsent. Check external key and validate observed match before any retry.
- **English.** Treat the effect as unknown, retain known progress and perform scoped lookup under the original operation identity. Retry only when the policy establishes safe absence.
- **Example w code.** [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143). 
- **Trap.** Retry POST immediately with a new key.
- **Follow-up.** What if lookup is eventually consistent?

#### Q073. Why did dataclasses.replace lose approval metadata?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Fields init=False not copied by replace. New frozen instance needs explicit retained provenance; restoration test.
- **English.** The approval transition creates a new dataclass instance. Decision fields outside the initializer must be carried explicitly or persistence reconstruction rejects consumed state.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Frozen objects copy all runtime fields automatically.
- **Follow-up.** Which concrete decision fields are preserved?

#### Q074. Where can two admissions overspend an AI cap?

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** A and B both read spent S and invoke model before durable write. SQL insert unique key does not serialize different calls.
- **English.** Generation checks prior successful usage without reserving allowance atomically. Concurrent requests can both pass and incur some charge before either persists a draft.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** Checking cost after response guarantees no overspend.
- **Follow-up.** What failure test uses distinct keys?

#### Q075. How should a failed model attempt settle costs?

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** Provider reply can bill even when unsupported JSON. Attempt record and usage accum before throwing, conservative when usage unknown.
- **English.** Model usage must be attached to each attempted call independently of whether any proposal is accepted. Ambiguous billable attempts retain conservative allowance pending reconciliation.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** No saved draft means no bill.
- **Follow-up.** How do you avoid charging a replay twice?

#### Q076. What does the rollout preserve when rolling back an image?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Image bytes change back, schema may be forward migrated. Compatibility reviewed independently.
- **English.** An image rollback restores application bytes. It needs proven compatibility with the current schema and durable data. It does not roll back database or remote effects.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** Rollback application implies downgrade migrations.
- **Follow-up.** What is an expand-contract approach?

#### Q077. Which secrets can enter model context?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** None credential/PII; binding known typed facts and user instruction. Context limited and checked.
- **English.** The model receives a minimized set of authorized advertising facts and bounded seller instructions. Credentials and customer PII stay outside its context.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Put access token in prompt so agent can fetch facts.
- **Follow-up.** How would you test prompt boundaries?

#### Q078. How is request context propagated across async calls?

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Context holders carry request/correlation ids and tracing propagation at wire. Tasks reset context at boundary.
- **English.** Scoped request context tags local diagnostics, while explicit outbound headers and trace propagation connect processes. They need separate identifiers and cleanup.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Use a mutable global currentRequest.
- **Follow-up.** Can two spans share request ID?

#### Q079. Why not expose raw provider error details?

- **3lach kysowl.** L interviewer kayqiss transport semantics and safe failure translation.
- **Darija.** Raw error might have credential, business identifiers, tool payload. Safe code mapping request ID for operator.
- **English.** The boundary classifies upstream failures into stable public errors. Private details are scrubbed so operators can investigate without exposing them to clients.
- **Example w code.** [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124). 
- **Trap.** Send raw exception response for debugging.
- **Follow-up.** How do you retain semantic failure categories?

#### Q080. How do you avoid stale seller response in UI?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** Abort pending queries, clear cache and workspace, compare epoch after awaits. Scope cache key by identity.
- **English.** Identity changes invalidate query and workspace state and abort outstanding reads. Completion checks still reject responses that race with cancellation.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Clear only page headings.
- **Follow-up.** How does SSE parser enforce operation correlation?

#### Q081. How does lost SSE response differ from a failed AI run?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Stream client can disconnect while task persists. Event error status may be terminal, lost EOF ambiguous. GET durable.
- **English.** The stream observes an existing operation. Closing it does not establish failed execution. Recovery loads the persisted receipt under the same seller/thread scope.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Disconnect cancels all durable work.
- **Follow-up.** What if the process itself dies?

#### Q082. What do heartbeat or status frames prove?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Connection/frame progress, not business result. Terminal recovered result/status authoritative.
- **English.** A status frame shows stream progress. Business completion follows the terminal result and persisted operation status.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** First HTTP 200 or RUNNING means success.
- **Follow-up.** How should the UI handle incomplete EOF?

#### Q083. What is the backpressure problem for SSE?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Slow browser consumption retains connection memory/work. Bound chunks frame size/events and lifetime. Not provider token queue.
- **English.** SSE consumers can read more slowly than events are produced. Bounded frames and stream lifetimes limit resource retention while durable receipts support reconnect.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** SSE is free because await is async.
- **Follow-up.** What would you measure under concurrency?

#### Q084. What stops assistant replay from doing model work again?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Insert/read key with digest; created flag false then return operation without task.
- **English.** The sender commits the reservation and only starts an asyncio task for a new receipt. A reused key observes stored state.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Always schedule work if receipt status RUNNING.
- **Follow-up.** How could durable recovery be designed?

#### Q085. Why is a shadow logical copy in the browser unsafe for approval?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** JS state editable/stale, material after reload incomplete. Approval server validates canonical bytes and actor.
- **English.** The browser can display server evidence, but cannot supply the authoritative reviewed snapshot after the full response is lost. Decision requires an authorized canonical resource.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Hash display text locally and approve based on that.
- **Follow-up.** How do you verify payload visibility is least privilege?

#### Q086. Which contention differs between proposal and analysis?

- **3lach kysowl.** L interviewer kayqiss grounding, confidence and recommendations.
- **Darija.** Generation usage read race. Analysis advisory lock/reservation then commit before model. No common across all entrypoints.
- **English.** Analysis serializes its reservation step under database controls. Proposal generation still reads a snapshot of successful usage, and the features do not share one atomic admission ledger.
- **Example w code.** [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53). 
- **Trap.** Analysis reserve implicitly fixes generation.
- **Follow-up.** What would a shared schema need?

#### Q087. How can an OAuth reconnect race matter?

- **3lach kysowl.** L interviewer kayqiss delegated consent and credential boundary.
- **Darija.** Connection lifecycle, state expiry and revoked credentials change while connecting. Bind to specific connection, scope and expected state.
- **English.** A callback or trusted handoff must belong to the initiating session, tenant and connection and must reject stale or consumed state. Vault cleanup must handle partial persistence failure.
- **Example w code.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30). 
- **Trap.** Use state as provider access token.
- **Follow-up.** What does no public callback imply?

#### Q088. Why compose absent provider dependencies conditionally?

- **3lach kysowl.** L interviewer kayqiss composition and lifecycle.
- **Darija.** App can serve independent reads while provider features typed 503. Need health separate probes and integration status.
- **English.** Optional integration composition allows independent features to run, while unavailable provider paths fail explicitly. Readiness for core dependencies is scoped.
- **Example w code.** [create_app and lifespan](src/marketing_ai/main.py#L28). 
- **Trap.** Fake adapter success when env omitted.
- **Follow-up.** What settings alone cannot manufacture?

#### Q089. How can an internal SQL read become a security issue?

- **3lach kysowl.** L interviewer kayqiss trust, capability and data scope.
- **Darija.** Unscoped lookup may leak cross-tenant details even before response. Scope query and uniform absence.
- **English.** Resolving by object ID alone can expose existence or allow cross-tenant joins. Scope lookup, joins and returned DTO to the verified seller.
- **Example w code.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89). 
- **Trap.** Check seller after sending response fields.
- **Follow-up.** How do tests prove a real foreign row?

#### Q090. What does a composite FK guarantee here?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Child local seller + target tuple can only reference existing same tuple. Not proof API role; early FKs single UUID.
- **English.** Composite references structurally prevent some cross-seller relationships. Read/write authorization remains in the application, especially for older single-identifier links.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Composite FK is full multitenancy security.
- **Follow-up.** Why is RLS a separate feature?

#### Q091. What is the effect of SKIP LOCKED?

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Workers skip rows already locked, not block on current batch. Future job may pick them. Fairness and ordering limitations.
- **English.** It allows bounded concurrent scans to skip locked records and make progress without waiting. It does not guarantee one visit forever or strict ordering.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Skip locked guarantees no missed work permanently.
- **Follow-up.** What if scans never revisit skipped rows?

#### Q092. Why not hold an approval lock during user review?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Review human minutes. Persist version/hash/expiry and explicit decision checks, not long SQL transaction.
- **English.** A long transaction harms concurrency and still cannot freeze external facts. A persisted versioned snapshot supports exact short-transaction validation at decision and dispatch.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Maintain row lock for full approval conversation.
- **Follow-up.** What gets refreshed before dispatch?

#### Q093. How does idempotency TTL relate to financial history?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Replay TTL bounded, execution/audit durable own lifecycle. Expired key not proof old Meta effect stopped existing.
- **English.** TTL governs replay/admission lookup lifetime. Execution and audit records carry separate evidence and the remote system can still contain the effect.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Delete all evidence when replay key expires.
- **Follow-up.** What should operator inspect after expiry?

#### Q094. Can you guarantee every event is logged exactly once?

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Finally records an attempt outcome per route invocation if process alive. Logs/metrics can be lost; audit SQL transactional.
- **English.** The current route increments a bounded metric per observed invocation, including injected failures. Durable audit has different guarantees; a hard crash can lose telemetry.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Prometheus is an immutable exact financial ledger.
- **Follow-up.** How does D06 regression prove scope?

#### Q095. How do version offsets protect approval?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Original material v, request records v draft becomes v+1, decision expects v+1 then status/version advances. Body not supplied client version authority.
- **English.** Version checks tie a decision to the draft revision reviewed by the request. Advancing state prevents stale approvals from silently applying later.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Let browser recompute version from any query parameter.
- **Follow-up.** Check actual validate during publish.

#### Q096. What does a signed release receipt bind?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Immutable tested artifact, migration information and stage evidence under trusted signer policy. Code/workflow planned proof still hosted gap.
- **English.** A release receipt binds an accepted artifact digest and deployment evidence to a trusted reviewer process. Its host verifier must actually exist and run.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** Sign a mutable tag after rebuild.
- **Follow-up.** How would you verify migration hash compatibility?

#### Q097. How is query cursor misuse controlled?

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Typed cursor and date ranges. Client resets cursor when scope/filters change. Server validate normalize.
- **English.** Cursor pagination requires stable ordering and matching scope and filters. Changing the query should clear the old cursor.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Treat next_cursor as offset usable for any filter.
- **Follow-up.** Why isn't daily cursor UUID?

#### Q098. What distinguishes billed allowance from estimated charge?

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** Allowance upper reservation for admission, estimated based token counts and tariff unit, uncertain provider invoice external.
- **English.** Reservation is a bound on admitted work. Reported token pricing estimates a charge, while conflicting or missing billing remains uncertain until reconciled.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** Treat a local estimated centime as an exact invoice.
- **Follow-up.** How do retries combine usage?

#### Q099. Can the assistant send arbitrary recommendation code?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Schema explicit intent + typed payload, advice non-executable. UI guards parse and text render.
- **English.** Assistant operations route to a fixed typed set. Recommendations are advisory payloads and provide no execution authority.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Let prompt text select a mutation function.
- **Follow-up.** Where are role requirements enforced?

#### Q100. How would a process crash affect D02 beyond normal race?

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** Model billed but app dies before save, no successful draft cost. Incoming replay may run again if no receipt.
- **English.** The pre-call generation design lacks a durable reservation and attempt receipt. A crash can lose cost evidence and make a later retry start fresh work.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** Rely on local task memory as accounting.
- **Follow-up.** Which exact crash windows would you test?

#### Q101. How do revision choices affect observed profitability?

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Same cohort revises; choose proper current compatible version. UTC align with reporting day. Avoid duplicate additive data.
- **English.** Revisions can change recognized revenue without any new advertising event. A calculation must choose the correct compatible observation and preserve provenance.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Average all historical revisions.
- **Follow-up.** What does incomplete coverage do to API response?

#### Q102. Can spend zero produce an infinite ROAS?

- **3lach kysowl.** L interviewer kayqiss units, temporal cohorts and denominator reasoning.
- **Darija.** Ratio unavailable reason zero denominator. Contribution arithmetic depends on known scope data.
- **English.** The service represents a zero denominator with an unavailable metric and explicit reason. It does not manufacture infinity or zero as a measured ROAS.
- **Example w code.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139). 
- **Trap.** Set ratio to zero to simplify charts.
- **Follow-up.** What if no spend row exists?

#### Q103. How does same-key conflict differ from stale version conflict?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Both 409-like but changed presence digest key vs draft state/version mismatch. Recovery actions different.
- **English.** A reused key with different material is an identity conflict; a stale version is a concurrency conflict against durable revision. Neither should be retried blindly.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Treat all conflicts as temporary network errors.
- **Follow-up.** What UI hint is safe?

#### Q104. What happens to active ads on a Redis restart?

- **3lach kysowl.** L interviewer kayqiss atomic ephemeral coordination.
- **Darija.** Redis queue and admission coordination lost/degraded, SQL durable still, provider ads not automatically modified.
- **English.** A Redis restart can interrupt admission and delivery coordination. Local durable state and actual remote campaigns remain separate.
- **Example w code.** [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60). 
- **Trap.** Redis clearing pauses Meta campaigns.
- **Follow-up.** What state would you inspect after recovery?

#### Q105. What does an approved provider account currency enforce?

- **3lach kysowl.** L interviewer kayqiss provider protocol and typed adapter.
- **Darija.** Policy MAD, reject mismatch, amounts centimes no implicit FX. Live account expected scoped link.
- **English.** The gateway and policy use the configured currency scope. A mismatched account is rejected rather than silently converting budget amounts.
- **Example w code.** [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139). 
- **Trap.** Send same centime amount to any currency.
- **Follow-up.** Where does currency originate?

#### Q106. How do you represent observed and desired remote state?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Execution result provider external_status, business status projection and intent are distinct. UNKNOWN or reconcile when remote conflicting.
- **English.** The intended action, local execution status and observed provider delivery state must remain distinguishable. A provider signal alone cannot erase uncertainty.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Overwrite pending local state with any provider status string.
- **Follow-up.** Which UI field marks uncertainty?

#### Q107. When should Celery retries stop?

- **3lach kysowl.** L interviewer kayqiss distributed delivery, lease ownership and deduplication.
- **Darija.** Typed failure category, configured ceiling/deadlines, no blind writes, safe-read only. Hard timeout separate ack.
- **English.** Retries should stay bounded by operation classification, time budgets and quota. Unknown writes require reconciliation before any repeat.
- **Example w code.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81). 
- **Trap.** Use unlimited retries for availability.
- **Follow-up.** How do late acknowledgments interact with worker loss?

#### Q108. How would you rotate telemetry exporters without exposing data?

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Configured destination/auth private, scrub bounded attrs. Optional exporter accepted separately, track no user IDs/payloads.
- **English.** Keep exporter credentials protected, inspect sanitized traces and use controlled destination validation and rollout. Operational approval depends on actual exported evidence.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Send raw request bodies for richer debugging.
- **Follow-up.** What would an allowlist test inspect?

#### Q109. What happens when the database is restored behind Meta?

- **3lach kysowl.** L interviewer kayqiss snapshot integrity and operational recovery.
- **Darija.** SQL recovery point older than remote. Identify missing receipts/remote writes, freeze new requests and reconcile.
- **English.** Backup restore rewinds local durable evidence only. Before reopening writes, compare remote effects against the recovered intent history and resolve discrepancies.
- **Example w code.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441). 
- **Trap.** Restore automatically reverses Meta changes.
- **Follow-up.** How will you establish a safe cutover point?

#### Q110. How would you prove backup was read from one snapshot?

- **3lach kysowl.** L interviewer kayqiss snapshot integrity and operational recovery.
- **Darija.** Use exported snapshot for pg_dump and verify counts/schema against same transaction view.
- **English.** The backup coordinator exports a PostgreSQL snapshot and feeds it to the dump, aligning its persisted manifest observations. An isolated restore verifies reconstructed facts.
- **Example w code.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441). 
- **Trap.** Run count queries randomly after dump.
- **Follow-up.** Which consistency check cannot prove current RPO?

### 25 system design

#### Q111. Design a shared cost ledger.

- **3lach kysowl.** L interviewer kayqiss concurrent admission and billed attempt accounting.
- **Darija.** Versioned usage unit per seller/day, lock reserve, attempt ids, settle idempotently with uncertain billing retention. Account assistant delegation once.
- **English.** I would reserve a bounded allowance in PostgreSQL before external work, then record and settle each attempt using a common seller-day ledger. The proof is a concurrent mixed-entry test and direct comparison of bookings versus permitted usage.
- **Example w code.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122). 
- **Trap.** A Redis counter alone establishes bill durability.
- **Follow-up.** What's your strategy for crashed reservations?

#### Q112. Design a canonical review read.

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Seller-scoped resource draft+approval, version/hash full immutable material, actor/expiry semantics. No inferred approval from UI.
- **English.** I would introduce a reviewed read contract for exact persisted material, its schema and version, digest and lifecycle evidence. Authorization and non-disclosure are tested independently of decision permissions.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Persist all generated content in localStorage to handle reload.
- **Follow-up.** Which fields are genuinely material?

#### Q113. Design durable resume.

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Action-specific intent/history/approval, re-read stock budget, claim and external status lookup. No piggyback original creation approval.
- **English.** I would model resume as a governed mutation, with action-specific approval and fresh eligibility, durable idempotency state and observable provider outcome.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Use original creation approval forever.
- **Follow-up.** How would you permit emergency pause?

#### Q114. Design scheduled reconciliation.

- **3lach kysowl.** L interviewer kayqiss lookup-first recovery design.
- **Darija.** Bound stale scan, scope each candidate, lock/dedupe job, lookup before retry, audit result and escalation. Integrated Beat task planned.
- **English.** I would add a bounded dispatch schedule for eligible stale intents, with ownership-aware claiming and lookup-first recovery. Unknown absence must stay unresolved.
- **Example w code.** [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143). 
- **Trap.** Every EXECUTING older than timeout is safe to recreate.
- **Follow-up.** How would you handle duplicate Beat dispatch?

#### Q115. Design production identity hosting.

- **3lach kysowl.** L interviewer kayqiss trust, capability and data scope.
- **Darija.** Host bridge trusted session + token accessor, scoped selectors, exact issuer/audience/CORS, security admission by API. Test token expiry and epoch.
- **English.** I would integrate the existing platform host rather than adding a parallel login. The backend verifies supplied identity and capabilities independently, and the browser rejects old-epoch responses.
- **Example w code.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89). 
- **Trap.** Provide local development tokens to production clients.
- **Follow-up.** How do you validate logout and token rotation?

#### Q116. Design a Meta mock with realism.

- **3lach kysowl.** L interviewer kayqiss provider protocol and typed adapter.
- **Darija.** Deterministic fake cases partial IDs, ambiguous with actual fake creation, rate on reads, scoped lookup, no spend.
- **English.** A good simulator stores synthetic provider effects independently of SQL and reproduces partial creation, response loss, lookup and known rejection. It tests mechanics without claiming live acceptance.
- **Example w code.** [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139). 
- **Trap.** Always return success with random campaign ID.
- **Follow-up.** What live contract remains?

#### Q117. Design an Order attribution contract.

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Define campaign ref, reporting clock anchor, window and cohort revisions from Orders, idempotent source keys, missing data flags.
- **English.** I would define an authoritative campaign association, UTC interval, revision and coverage rules before aggregating. Incompatible evidence should remain unavailable.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Infer attribution from model text and customer names.
- **Follow-up.** How do refunds revise prior period?

#### Q118. Design a bulk snapshot retention policy.

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Named retention, bounded SKIP LOCKED batches, oldest eligible range, audit distinct, observe connection pressure.
- **English.** I would delete eligible projections in bounded transactions under configured retention, maintaining appropriate indexes and separately preserving required audit and recovery history.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Delete everything older than assumed time everywhere.
- **Follow-up.** How do readers observe backfill gaps?

#### Q119. Design zero-spend demo for jury.

- **3lach kysowl.** L interviewer kayqiss test fidelity and evidence scope.
- **Darija.** Sandbox fake providers, real local app/SQL if configured, role fixture clear, show negative too, no live ad write.
- **English.** I would distinguish real local transport and persistence from provider simulation, and demonstrate a paused synthetic campaign and unknown-outcome recovery without real spend.
- **Example w code.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18). 
- **Trap.** Present fixture campaign as live account acceptance.
- **Follow-up.** What artifacts should jury see?

#### Q120. Design request trace investigation.

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Start request_id, correlate traces, fixed operation metric, SQL audit, provider external evidence authorized. Avoid payload in logs.
- **English.** I would navigate from the safe response request identifier to scoped logs and trace spans, then verify durable audit and provider state independently.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Use user inputs as metrics labels.
- **Follow-up.** What do you do when spans are sampled out?

#### Q121. Design a worker capacity test.

- **3lach kysowl.** L interviewer kayqiss distributed delivery, lease ownership and deduplication.
- **Darija.** Measure jobs arrival/processing, backlog lag, tasks age, rate limits, SQL pool. Simulate provider and capture cumulative observation correctness.
- **English.** I would test representative arrival patterns with bounded synthetic provider latency, measure queue lag and pool wait, and verify identical facts under redelivery.
- **Example w code.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81). 
- **Trap.** Benchmark only a hello world handler.
- **Follow-up.** How does a single Beat affect test?

#### Q122. Design a robust SSE parser.

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** Decode streaming UTF-8, CRLF/LF, multiline data, event IDs/schema, header id equality, bounded frame and EOF fallback.
- **English.** I would separate byte decoding, frame parsing and operation validation, then verify split characters, wrong IDs, missing terminal frames and durable recovery.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Split each network chunk into complete events.
- **Follow-up.** How do you distinguish a malformed stream from failed work?

#### Q123. Design approval denial tests.

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Scope foreign vs missing same 404, permission no role, exact digest tamper, expiry/version checks, mocked gateway no dispatch.
- **English.** I would verify visible denial semantics and assert zero provider attempts when authority or exact reviewed material is invalid.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Assert only disabled button in frontend.
- **Follow-up.** Why test nonempty foreign fixture?

#### Q124. Design a SQL migration strategy.

- **3lach kysowl.** L interviewer kayqiss schema history and deployment compatibility.
- **Darija.** Expand first, deploy compatible code, backfill, verify migration hash, contract only later. Distinguish schema/pass metadata.
- **English.** I would promote a backward-compatible additive migration with reviewed locks/backfill and verify both the new and rollback images against the target schema.
- **Example w code.** [Alembic lineage and application tables](migrations/versions/0011_create_audit_notifications.py#L12). 
- **Trap.** Always downgrade automatically if rollout fails.
- **Follow-up.** What facts belong in stage receipt?

#### Q125. Design controlled ad budget increase.

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Frozen reviewed amount, named max % and cooldown, seller daily cap fresh account facts; separate action execution.
- **English.** I would treat a budget increase as a new financial command with exact approval and policy revalidation, retained idempotency and reconciliation. Scope is future unless source proves it.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Let diagnosis automatically apply percentage recommend.
- **Follow-up.** What if two campaigns share one seller cap?

#### Q126. Design failure accounting for structured repairs.

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Persist attempts individually across retry, parse result vs billing class, cumulative cost <= reserved. Use fake billing scenarios.
- **English.** I would separate provider attempt accounting from accepting generated content, reserve overall bounded allowance and charge each known attempt once.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Count only final model completion tokens.
- **Follow-up.** How should timeout affect allowance?

#### Q127. Design optional dashboard aggregate.

- **3lach kysowl.** L interviewer kayqiss provenance, completeness and aggregation.
- **Darija.** Define scope, currency, cohorts, intervals, sum money then derive ratios. Availability and lag visible.
- **English.** I would require an explicit backend aggregate contract with provenance and coverage, summing compatible money and denominators before computing ratios.
- **Example w code.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168). 
- **Trap.** Average page ROAS values in the browser.
- **Follow-up.** How does pagination change totals?

#### Q128. Design tenant tests in PostgreSQL.

- **3lach kysowl.** L interviewer kayqiss relational constraints and concurrent state.
- **Darija.** Insert A and B fixtures with known IDs, deny cross access, composite child invalid, assert rollback and generic error. No RLS assumed.
- **English.** I would pair API test coverage with disposable SQL constraint tests, so both scoped queries and enforced relational protections have direct evidence.
- **Example w code.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58). 
- **Trap.** Assert 404 on an arbitrary missing ID and call it cross-tenant.
- **Follow-up.** Which early FKs need service validation?

#### Q129. Design a model output schema change.

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Prompt, schema version, fixture compatibility, semantic checks. Persist versions and old archival interpretation. Bound deployed model.
- **English.** I would version the prompt/schema and verify valid, invalid and malicious examples across stored material versions before enabling a change.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Silently mutate old executed material to new schema.
- **Follow-up.** How does approval digest interact with schema version?

#### Q130. Design readiness signals for deployed features.

- **3lach kysowl.** L interviewer kayqiss failure classification and runtime evidence.
- **Darija.** Live process, core deps probe, workers consumption, provider per feature, external integration receipt. Limits no secrets.
- **English.** I would keep endpoints safe and bounded, with separate low-cost liveness, dependency readiness and feature acceptance signals for operators.
- **Example w code.** [configured readiness probes](src/marketing_ai/api/v1/health.py#L46). 
- **Trap.** Health endpoint performs paid writes every probe.
- **Follow-up.** What should an unavailable model do to unrelated reads?

#### Q131. Design a safe database restore drill.

- **3lach kysowl.** L interviewer kayqiss snapshot integrity and operational recovery.
- **Darija.** Private disposable isolated target, signed encrypted artifact, head/counts/audit checks, measured time and snapshot as-of. No provider contact.
- **English.** I would restore an authenticated bundle into a network-isolated database, verify schema and scoped data and record measured time/loss proxies. Cutover still needs provider reconciliation.
- **Example w code.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441). 
- **Trap.** Practice by replacing the production volume.
- **Follow-up.** How do you prove representative dataset size?

#### Q132. Design a reversible release architecture.

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Pinned backend+frontend digests, protected stage receipt exact pair, compatibility backward, rollback evidence. No production deployment from chat.
- **English.** I would test a specific image pair in staging, promote exactly those digests after human review, and document rollback against the migrated schema.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** Rebuild with different lockfile in production.
- **Follow-up.** Can rollback restore user decisions?

#### Q133. Design policy configuration ownership.

- **3lach kysowl.** L interviewer kayqiss composition and lifecycle.
- **Darija.** Central Settings validation named limits, env deployment values owner approved; policy version stored in metrics, tests boundaries.
- **English.** I would keep typed centralized policy and validate operational settings independently, preserving effective configuration provenance on historical outputs.
- **Example w code.** [create_app and lifespan](src/marketing_ai/main.py#L28). 
- **Trap.** Duplicate thresholds into React to avoid API calls.
- **Follow-up.** How to handle older data when policy changes?

#### Q134. Design loss reconciliation for assistant tasks.

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** RUNNING durable receipt + process loss gap, explicit ownership/timeout/cost handling, no duplicate delegation, recovery reviewed.
- **English.** I would introduce durable execution claiming and a recovery policy that observes what work may already have done, retains accounting and avoids automatic duplicate inference.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Recreate a new task for every old receipt.
- **Follow-up.** When would a stale operation become terminal?

#### Q135. Design integration-specific incident actions.

- **3lach kysowl.** L interviewer kayqiss behavioral authority and invariant evidence.
- **Darija.** Global switch fences future writes, preserve receipts, separately manage provider active campaigns authorized. Audit actor/time/version.
- **English.** I would use a versioned write barrier for future dispatch, reconcile in-flight operations and have a separate authorized process for remote active delivery.
- **Example w code.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56). 
- **Trap.** Turn off app writes and assume all active ads stopped.
- **Follow-up.** Which metrics and audit evidence prove scope?

### 15 follow-ups difficiles

#### Q136. You say idempotent. Can you prove exactly once?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** No scoped proof global. Unique local key, claim, lookup and fixture cases only. Provider guarantee external and crash windows.
- **English.** I can demonstrate one local logical operation under the tested key and claim races. Remote exactly-once is not established, so ambiguous effects require observation.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** Say SQL UNIQUE guarantees exactly once in Meta.
- **Follow-up.** Please name the failure window.

#### Q137. The campaign looks PUBLISHED. Why is spend zero?

- **3lach kysowl.** L interviewer kayqiss transaction boundaries and external uncertainty.
- **Darija.** Published created PAUSED, status source rather than UI guess. Meta data delayed too separate.
- **English.** Confirmed object creation and active delivery are separate. The write creates paused advertising objects. Spend observations require their own reporting window.
- **Example w code.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436). 
- **Trap.** There is a missing row so publication failed.
- **Follow-up.** Could a paused object have historical spend?

#### Q138. You call it MCP. What does the network packet look like?

- **3lach kysowl.** L interviewer kayqiss provider protocol and typed adapter.
- **Darija.** Actual POST /tools/call JSON tool/arguments, auth resolved backend; no unsupported JSON-RPC negotiation claim.
- **English.** The adapter makes a typed HTTP bridge call with a fixed operation name and arguments. I would describe that concrete contract rather than claim a complete standard MCP client.
- **Example w code.** [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139). 
- **Trap.** Show invented tools/list negotiation.
- **Follow-up.** What would you change for a standard MCP server?

#### Q139. Why does a versioned approval still need fresh stock?

- **3lach kysowl.** L interviewer kayqiss authority, exact material and stale state.
- **Darija.** Version binds reviewed material, not live Inventory. D04 dispatch checks current bound policy.
- **English.** The approver authorizes exact material. Inventory can change independently, so dispatch must verify current eligibility under the configured rules.
- **Example w code.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178). 
- **Trap.** Approval freezes inventory.
- **Follow-up.** How does this differ from resume?

#### Q140. What changes if the same seller opens two browser tabs?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** Separate memory/review/keys, backend scope applies to both. Version and unique protect server; separate intents can coexist.
- **English.** Workspace state is browser-session memory. Backend versioning and idempotency decide whether commands are the same operation, stale or distinct.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** Two tabs share same authoritative JS state automatically.
- **Follow-up.** What if both approve same snapshot?

#### Q141. What if the model returns impeccable copy with rogue budget?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Valid text no business equality. Reject candidate policy, bounded repair per error path.
- **English.** Structured output plus matching protected values is required. A syntactically valid proposal that changes the budget cannot become an authorized campaign.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** Quality copy justifies revised budget automatically.
- **Follow-up.** Does schema validation catch equality by itself?

#### Q142. Why not run tools freely and rely on human approval?

- **3lach kysowl.** L interviewer kayqiss bounded AI state and validation.
- **Darija.** Reads can leak data/cost, model can choose unsupported scope. Human approval only per financial effect, not blanket.
- **English.** Approval is one boundary. Context access, tool scope and cost admission must be enforced before an approval stage, and model-generated tool choice cannot confer authority.
- **Example w code.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61). 
- **Trap.** All risks addressed by one confirmation button.
- **Follow-up.** What would safe read tool API look like?

#### Q143. Why did the old dashboard pages look the same?

- **3lach kysowl.** L interviewer kayqiss runtime contract and identity-scoped state.
- **Darija.** Shared IdentityGate/setup block covered distinct route contents. Context made visible while setup remains honest.
- **English.** The shared blocked identity view obscured feature-specific content. The routing remained distinct, and the later repair exposed route context while retaining the access boundary.
- **Example w code.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19). 
- **Trap.** React Router always rendered the same component for every URL.
- **Follow-up.** How do you prove with browser tests?

#### Q144. Are 43 Playwright runs live evidence?

- **3lach kysowl.** L interviewer kayqiss test fidelity and evidence scope.
- **Darija.** Dated built-harness tests with fixture contexts. Separate real local/read experiments, no real provider acceptance.
- **English.** They are evidence for the recorded browser scenarios and build/harness. The real host and provider flows require independent acceptance evidence.
- **Example w code.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18). 
- **Trap.** Test count proves all integrations.
- **Follow-up.** Can you demonstrate a local empty read?

#### Q145. How would you justify a NO-GO to management?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Specific impact funding/authority/recovery. Identify owners and proof. Show useful verified mechanics with acceptable scope.
- **English.** I would state the missing gates and demonstrate verified local behavior. Full release waits for independent approval, cost safety, provider composition and controlled staging evidence.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** Say app completely broken or ready because tests pass.
- **Follow-up.** What can be shown to a jury today?

#### Q146. Which boundary resolves 500 vs 503?

- **3lach kysowl.** L interviewer kayqiss transport semantics and safe failure translation.
- **Darija.** Adapter maps expected SQL connectivity in handlers, unexpected defects remain 500. Typed retry semantics depending write phase.
- **English.** The API maps known operational database errors to dependency unavailable. Unexpected failures remain internal, and a 503 after a write still requires outcome analysis.
- **Example w code.** [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124). 
- **Trap.** Convert every error to 503.
- **Follow-up.** How was D05 tested historically?

#### Q147. What happens after the API process commits a receipt but starts no task?

- **3lach kysowl.** L interviewer kayqiss durable operations and transport recovery.
- **Darija.** RUNNING row persists, same key does not redispatch. Honest pending or explicit handling needed.
- **English.** The reserved operation exists even if the process dies before starting asyncio execution. The current replay does not automatically launch a second task. Durable recovery needs a reviewed mechanism.
- **Example w code.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44). 
- **Trap.** Return completed based on durable record existence.
- **Follow-up.** How do you make dispatch durable?

#### Q148. Can planned monitoring prove service SLOs?

- **3lach kysowl.** L interviewer kayqiss diagnostic evidence and finite labels.
- **Darija.** Definitions/templates only, actual observation thresholds + ops deployment measured. No owner-approved values invented.
- **English.** Templates show intended signals. Service objectives require representative workloads and deployed collection with approved thresholds, windows and evidence.
- **Example w code.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157). 
- **Trap.** Dashboard configuration meets SLA.
- **Follow-up.** What do RTO/RPO measure instead?

#### Q149. What does the October audit say about deployment scripts now?

- **3lach kysowl.** L interviewer kayqiss immutable artifacts and acceptance.
- **Darija.** Historical documentation missing scripts, current tree untracked wrappers available, exact validator still absent; clean checkout impact.
- **English.** The dated reports describe their environment. The inspected worktree contains some untracked local wrappers, but a clean checkout does not receive them and referenced release validation remains incomplete.
- **Example w code.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21). 
- **Trap.** All scripts are missing everywhere or all are release-ready.
- **Follow-up.** How do you verify CI entry points?

#### Q150. What personal contribution can you claim?

- **3lach kysowl.** L interviewer kayqiss test fidelity and evidence scope.
- **Darija.** Scope what genuinely done w evidence, no fabricated authorship. Discuss code mechanisms and your verified work separately.
- **English.** I can explain the architecture and demonstrate the evidence I verified. I would distinguish my own documented contributions from functionality that exists in the repository.
- **Example w code.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18). 
- **Trap.** Claim every file and design decision as personal work.
- **Follow-up.** Which verified exercise best demonstrates your understanding?

**Recall.** 3ti answer b authority, failure w evidence.
**Navigation.** Choose Q087 w locate code/path.
**Checkpoint.** Record practice answer then mark an unsupported sentence.


<a id="chap-25"></a>

## 25. Soutenance, démonstration w jury

### Pitch 30 secondes

**Kifach t9olha.** Bda b seller/COD, dwi 3la contrôle, khdem b 3 facts w limite. « Le vendeur doit préparer ses publicités sans confondre commande attribuée et revenu livré. Le projet relie les données du catalogue et du stock à une proposition assistée par IA, puis à une validation humaine. L’analyse s’appuie ensuite sur la contribution commerciale et sur des preuves de livraison. »

### Introduction 1 minute

« Maroc Affiliate AI Marketing Assistant est un sous-système publicitaire de plateforme. Le parcours commence par la sélection de ressources autorisées, le modèle propose un contenu borné, et un humain décide sur un contenu exact. PostgreSQL conserve les décisions, les opérations et les observations. L’effet chez Meta reste externe. Le compte rendu distingue la réussite locale, les cas simulés et ce qui reste à accepter avec de vrais fournisseurs. »

### Explication 3 minutes

- Minute 1. Explique le COD avec spend, livraison et reversals. Montre le calcul du chapitre 14. Phrase de transition: « Une conversion déclarée ne suffit pas pour mesurer le bénéfice livré. »
- Minute 2. Trace un brouillon. Fabrication typed and graph validates fields; permissions and policy belong to API/domain. Approbation exacte SQL avec expiration et version. Un état publié initialement en pause décrit une création confirmée.
- Minute 3. Explique commit/claim/provider/final commit, réponse incertaine et réconciliation. Montre preuve locale et limites. « Une transaction locale ne peut pas annuler un effet déjà réalisé chez Meta. »

### Architecture 5 minutes

- 0:00–1:00. Actors, Atlas Studio et trusted host, séparation bearer et credential Meta.
- 1:00–2:00. FastAPI, use cases, pure policies, repositories et service adapters. Montre chapitre 04.
- 2:00–3:00. PostgreSQL durable, Redis éphémère, Celery/Beat, provenance des observations.
- 3:00–4:00. LangGraph et MCP-shaped bridge, différencie le protocole et le contrat réellement implémenté. Explique quatre intentions et POST SSE.
- 4:00–5:00. Préparation/claim, protection du budget, inconnue externe, indépendance de l’approbateur bloquée et shared cost ouvert. Ferme avec proof plan.

### Présentation 10 minutes

| Temps | Ce que tu expliques | Pièce à montrer |
|---|---|---|
| 0:00–1:00 | contexte, problème vendeur, COD | micro scénario |
| 1:00–2:00 | périmètre, acteurs, choix de design | diagramme contexte |
| 2:00–3:30 | layered monolith, process/ports | architecture chap 04 |
| 3:30–5:00 | proposition, approbation, publication pause/ambiguïté | séquence chap 08 |
| 5:00–6:00 | cohort/provenance and profitability | exact worked example |
| 6:00–7:00 | assistant thread, receipt and SSE | sequence chap 13 |
| 7:00–8:00 | tests authentiques et simulés | preuves datées et fokused |
| 8:00–9:00 | gates restantes, recovery, cost/approval | chap 22 |
| 9:00–10:00 | amélioration prioritaire et conclusion | owner → proof → acceptance |

### Démo zéro dépense

1. Affiche la distinction LIVE LOCAL pour navigateur/HTTP local réellement exercés avec identité de démonstration contrôlée, SIMULATED pour host/provider fixtures, BLOCKED pour compte et facturation live. Les 200 vides ne prouvent pas la calibration de métriques réelles.
2. Clique Campaigns, Analytics et Assistant. Les headings, fonctions, données et blocages sont différents. Montre une lecture réseau et son request ID redacted. Si aucun host n’est disponible, montre setup et ses limites.
3. Avec harness existant et explicitement simulé, ouvre une proposition riche, regarde canonical approval binding, montre reload qui perd la revue et le blocage honnête. Reviens à scénario de test connu avec pause et response lost. Pas de vrai token Meta/LLM.
4. Montre calcul COD synthétique. Fais varier une reversal. Affiche différence zero et unavailable.
5. Montre thread fixture/local evidence, status/error/done, durable receipt lors de coupure, et un test isolé des permissions. Pas de commande de changement de contrôle global dans la démo.
6. Termine sur D02/D03, revue canonique, OAuth et release proof. Les objectifs RTO/RPO ne remplacent pas les mesures d’un drill représentatif.

**Recall.** Kifach t7mi présentation dyalk men confusion “local = production”?
**Navigation.** [PFE demo](frontend/docs/PFE_DEMO.md), [readiness](docs/verification/PRODUCTION_READINESS_REPORT.md), [gaps](docs/verification/PRODUCTION_GAPS.md).
**Checkpoint.** Dir rehearsal 5 min m3a une panne simulée, verify claim and data source.

#### Jury 01. Pourquoi ce projet?
- **Darija.** Seller kayjma3 préparations w décisions dispersées w kayqiss livraison COD.
- **Réponse orale.** J’ai étudié un sous-système publicitaire qui relie la préparation des campagnes aux données commerciales et à une validation humaine.
- **Preuve à l’écran.** [seller problem and system authority](PROJECT_CONTEXT.md#L1).

#### Jury 02. Quelle est l’originalité?
- **Darija.** Valeur f coordination contrôlée w recognized contribution, no invented uplift.
- **Réponse orale.** La particularité réside dans l’association du contrôle publicitaire et de la rentabilité des commandes effectivement livrées. Le projet ne fournit pas encore de mesure commerciale d’impact.
- **Preuve à l’écran.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139).

#### Jury 03. Quel acteur utilise l’interface?
- **Darija.** Seller viewer/manager/approver, platform admin global bound.
- **Réponse orale.** Les parcours distinguent la lecture, la préparation et la décision d’approbation. Le contrôle global exige une habilitation supplémentaire de plateforme.
- **Preuve à l’écran.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89).

#### Jury 04. Pourquoi le paiement à la livraison?
- **Darija.** Meta purchase not same delivered net; reversal and refusal.
- **Réponse orale.** Une commande attribuée à la publicité peut être annulée, refusée ou retournée. L’indicateur principal rapproche les dépenses du chiffre reconnu.
- **Preuve à l’écran.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139).

#### Jury 05. Que signifie rentabilité ici?
- **Darija.** Net minus ads and delivery and COGS, ratio separate.
- **Réponse orale.** La contribution est le revenu net livré diminué des dépenses publicitaires, du coût de livraison et du coût des marchandises. Le ROAS livré est un ratio distinct.
- **Preuve à l’écran.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139).

#### Jury 06. Avez-vous mesuré un ROI commercial?
- **Darija.** Report exact calculations, no adoption or real profitability gains measured.
- **Réponse orale.** Les calculs ont des cas de validation et des preuves de fonctionnement local. Je ne présente pas de gain commercial mesuré sans essai opérationnel.
- **Preuve à l’écran.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168).

#### Jury 07. Pourquoi le monolithe?
- **Darija.** One scope/team/DB, lower infrastructure overhead, separate process for worker.
- **Réponse orale.** Le monolithe modulaire réduit la complexité opérationnelle tout en séparant les responsabilités. API et tâches tournent dans des processus distincts.
- **Preuve à l’écran.** [create_app and lifespan](src/marketing_ai/main.py#L28).

#### Jury 08. Pourquoi pas des microservices?
- **Darija.** Additional network boundaries and distributed transaction burdens; extract under measured need.
- **Réponse orale.** La séparation en services imposerait de nouvelles contraintes de déploiement et de cohérence. Le découpage interne prépare l’évolution si un besoin concret apparaît.
- **Preuve à l’écran.** [create_app and lifespan](src/marketing_ai/main.py#L28).

#### Jury 09. Pourquoi PostgreSQL?
- **Darija.** Constraints tx locks evidence local durable.
- **Réponse orale.** Les décisions, l’audit et les reçus ont besoin de transactions et de contraintes relationnelles. PostgreSQL fournit ces garanties sur l’état local.
- **Preuve à l’écran.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58).

#### Jury 10. Pourquoi Redis aussi?
- **Darija.** Ephemeral counters broker lease, no local authority financial.
- **Réponse orale.** Redis sert de coordination temporaire pour les admissions et la file Celery. La perte de Redis ne transforme pas un état financier en décision.
- **Preuve à l’écran.** [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60).

#### Jury 11. Comment fonctionne LangGraph?
- **Darija.** Nodes b typed state conditions bounded repairs separate SQL approval.
- **Réponse orale.** Le graphe ordonne la collecte de contexte, la génération, la validation et la sortie vers l’approbation. Les étapes et reprises sont bornées.
- **Preuve à l’écran.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).

#### Jury 12. Pourquoi ne pas donner les droits Meta au modèle?
- **Darija.** Untrusted generation, deterministic authority and financial writes separate.
- **Réponse orale.** Le modèle propose du contenu. Les droits, les paramètres autorisés et l’écriture financière sont contrôlés par des chemins applicatifs déterministes.
- **Preuve à l’écran.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).

#### Jury 13. Est-ce un agent autonome?
- **Darija.** Four intents deterministic, graph bounded, no autonomous planning authority.
- **Réponse orale.** Le système offre des workflows bornés et quatre intentions explicites dans l’assistant. Leur orchestration reste sous contrôle applicatif.
- **Preuve à l’écran.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44).

#### Jury 14. Qu’est-ce que MCP dans cette application?
- **Darija.** Custom bridge wire tool/arguments behind port, actual protocol precision.
- **Réponse orale.** Le projet utilise une passerelle HTTP à opérations typées. Le nom de l’adaptateur ne suffit pas à établir l’implémentation intégrale du protocole MCP.
- **Preuve à l’écran.** [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139).

#### Jury 15. Comment protéger les coûts IA?
- **Darija.** Settings named, redis admission and per feature reservations, D02 D03 still open.
- **Réponse orale.** Des plafonds et mécanismes d’admission existent, mais le registre atomique partagé et la prise en compte de toutes les tentatives de génération restent à compléter.
- **Preuve à l’écran.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122).

#### Jury 16. Pourquoi tester la sortie du modèle?
- **Darija.** Schema structure and semantic protected equality, text safety screening.
- **Réponse orale.** La validation contrôle la structure et les règles métier. Une sortie JSON valide qui change le budget peut être rejetée.
- **Preuve à l’écran.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).

#### Jury 17. Comment éviter les données sensibles dans l’IA?
- **Darija.** Curated authorised facts no credentials or customer PII.
- **Réponse orale.** Le contexte transmis au modèle est réduit aux faits métier autorisés et aux instructions bornées. La résolution des identifiants protégés reste côté serveur.
- **Preuve à l’écran.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).

#### Jury 18. Comment authentifier l’utilisateur?
- **Darija.** Signed existing platform identity, HS256 fixed and claims validation.
- **Réponse orale.** L’API vérifie une identité signée fournie par la plateforme. Elle établit ensuite le périmètre vendeur et les permissions nécessaires.
- **Preuve à l’écran.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89).

#### Jury 19. Comment éviter l’accès aux campagnes étrangères?
- **Darija.** Scoped seller+ID query, uniform missing foreign.
- **Réponse orale.** Les recherches sont bornées par l’identité vérifiée du vendeur et le résultat extérieur ne révèle pas si une ressource étrangère existe.
- **Preuve à l’écran.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89).

#### Jury 20. Pourquoi séparer JWT et OAuth?
- **Darija.** App identity versus delegated provider credentials.
- **Réponse orale.** Le JWT établit l’identité auprès de l’application. OAuth sert à déléguer un accès à un compte Meta et implique une gestion protégée de son jeton.
- **Preuve à l’écran.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30).

#### Jury 21. OAuth est-il complet?
- **Darija.** Start and protected completion code; no live reviewed callback composition.
- **Réponse orale.** Le cycle local possède une demande d’état et des composants de finalisation. Le parcours navigateur complet et son raccordement réel restent à valider.
- **Preuve à l’écran.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30).

#### Jury 22. À quoi sert le hash d’approbation?
- **Darija.** Canonical material equality then identity/expiry version separate.
- **Réponse orale.** Le hash lie l’approbation au contenu exact. L’autorité de la décision dépend en plus du vendeur, de l’acteur, du statut, de l’expiration et de la version.
- **Preuve à l’écran.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178).

#### Jury 23. Pourquoi la revue disparaît au rechargement?
- **Darija.** Rich response in memory; backend GET base no canonical full snapshot.
- **Réponse orale.** Le navigateur reçoit la proposition riche lors de sa génération, puis la garde en mémoire. La lecture publique actuelle est trop limitée pour reconstruire une revue indépendante.
- **Preuve à l’écran.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19).

#### Jury 24. Pourquoi publier en pause?
- **Darija.** Control separate creation/delivery so no automatic spend.
- **Réponse orale.** Ce choix sépare la création des objets publicitaires du démarrage de leur diffusion. L’activation doit rester une décision distincte et contrôlée.
- **Preuve à l’écran.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436).

#### Jury 25. Que se passe-t-il si Meta ne répond pas?
- **Darija.** Maybe remote success, keep evidence and look up under stable key.
- **Réponse orale.** L’effet est potentiellement inconnu. Le système conserve l’intention et vérifie d’abord l’état du fournisseur avant toute tentative potentiellement redondante.
- **Preuve à l’écran.** [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143).

#### Jury 26. Comment démontrer l’idempotence?
- **Darija.** Use exact stable key and payload; SQL uniqueness/claim; no absolute remote guarantee.
- **Réponse orale.** Je montre le rejeu local de la même intention, le refus d’un contenu différent sous la même clé et le comportement en cas de réponse perdue.
- **Preuve à l’écran.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436).

#### Jury 27. Comment fonctionne une transaction?
- **Darija.** Commit local durability, remote independent and multiple commits.
- **Réponse orale.** La transaction rassemble des écritures PostgreSQL cohérentes. L’appel Meta traverse une autre autorité, donc ses effets demandent une observation et une réconciliation.
- **Preuve à l’écran.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58).

#### Jury 28. Pourquoi les tâches sont-elles asynchrones?
- **Darija.** Delayed observation and queues avoid keeping user request waiting on all sync.
- **Réponse orale.** La collecte périodique peut s’exécuter indépendamment de la requête utilisateur. Celery et Redis assurent la livraison des tâches, les observations restent en base.
- **Preuve à l’écran.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81).

#### Jury 29. Que se passe-t-il si un worker tombe?
- **Darija.** Redelivery, lease expiry, SQL dedupe, not exactly once.
- **Réponse orale.** Une livraison tardivement acquittée peut être répétée. Les traitements relisent l’autorité courante et les contraintes empêchent de compter deux fois la même observation durable.
- **Preuve à l’écran.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81).

#### Jury 30. Qu’apporte SSE?
- **Darija.** Incremental status on POST, durable operation get after loss.
- **Réponse orale.** Le flux expose l’avancement de l’opération sans polling continu. Un reçu durable permet de relire son état après interruption du flux.
- **Preuve à l’écran.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44).

#### Jury 31. Pourquoi un HTTP 200 peut contenir une erreur?
- **Darija.** Headers sent before end, error event records business failure.
- **Réponse orale.** Le statut HTTP confirme l’ouverture de la réponse en flux. Le résultat métier est annoncé par les événements, puis observable par le reçu.
- **Preuve à l’écran.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44).

#### Jury 32. Avez-vous des tests réels?
- **Darija.** Actual focused tests and dated DB/browser infrastructure; provider acceptance separate.
- **Réponse orale.** Les preuves incluent des régressions ciblées et des exécutions historiques sur infrastructure locale. Je précise toujours ce qui est simulé et ce qui a été réellement exercé.
- **Preuve à l’écran.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18).

#### Jury 33. Quelles sont les limites des tests IA?
- **Darija.** Fixtures measure policy, not live model quality or exact bill.
- **Réponse orale.** Les évaluations synthétiques prouvent des comportements bornés et reproductibles. La qualité d’un modèle hébergé et sa facturation exigent une évaluation distincte.
- **Preuve à l’écran.** [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53).

#### Jury 34. Pourquoi distinguer audit et logs?
- **Darija.** Append-only durable decision vs diagnostic scrubbed stream.
- **Réponse orale.** L’audit conserve des événements métier durables et attribués. Les logs et les traces permettent de diagnostiquer les symptômes, avec un autre cycle de conservation.
- **Preuve à l’écran.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56).

#### Jury 35. L’arrêt des écritures arrête-t-il les campagnes?
- **Darija.** Fences new dispatch, remote active objects can continue.
- **Réponse orale.** Le contrôle global bloque des nouvelles écritures via le service. La diffusion des objets déjà créés demeure un état externe à observer séparément.
- **Preuve à l’écran.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56).

#### Jury 36. Le projet est-il prêt à déployer?
- **Darija.** NO-GO full release, only scoped local and fixture demonstrations.
- **Réponse orale.** La mise en production complète reste bloquée par l’acceptation des intégrations, les garanties de coût et de revue, ainsi que la preuve de livraison.
- **Preuve à l’écran.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21).

#### Jury 37. Comment promouvoir une version?
- **Darija.** Exact digest tested stage protected manual approval. Separate DB compatibility.
- **Réponse orale.** Le processus cible promeut le digest validé en staging après une revue. La compatibilité du schéma et du rollback est vérifiée séparément.
- **Preuve à l’écran.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21).

#### Jury 38. Vos RTO et RPO sont-ils prouvés?
- **Darija.** 60 and 15 targets, isolated drill evidence limited, no target provider PITR.
- **Réponse orale.** Soixante et quinze minutes sont des objectifs. Un exercice isolé valide une partie de la procédure et ne prouve ni le PITR de production ni une bascule réelle.
- **Preuve à l’écran.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441).

#### Jury 39. Que faire après une restauration?
- **Darija.** Freeze independent remote, compare new Meta effects before resuming.
- **Réponse orale.** Je maintiens l’interdiction des nouvelles écritures, puis je rapproche les effets encore présents chez Meta de l’état PostgreSQL restauré avant reprise.
- **Preuve à l’écran.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441).

#### Jury 40. Que feriez-vous avec trois mois de plus?
- **Darija.** Priority atomic costs/canonical review/recovery, then trusted integration and exact-digest staging.
- **Réponse orale.** Je traiterais d’abord le coût partagé, la revue exacte indépendante et la reprise des mutations. Je planifierais ensuite une acceptation complète avec les responsables d’intégration.
- **Preuve à l’écran.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122).

<a id="chap-26"></a>

## 26. Kifach tfker b7al senior

1. Exact approval. Requirement: user approves material. Authority: SQL approved hash. Approach generic confirmation simpler, but payload may change. Failure: stale review. Minimal: canonical schema/version + actor+expiry. Tests tamper and concurrency, ops evidence redacted hash/decision. Gap: independent read.
2. Timeout after create. Requirement: no duplicate effects. Separate local/remote authorities. Try blind retry, window lookup, durable intent; choose lookup-first. Test remote object existed but response lost, inspect progress and retained attempt.
3. Tenant query. Scope verified seller; pass UUID not enough. Select where both rather than unscoped get and inconsistent later checks. Composite FK child link plus repository SQL. Test existent foreign and absent same outward status. Logs can't disclose.
4. Quota reservation. Requirement max billed cost. Identifying request and provider ambiguity. Pre-read cheap but race; atomic reservation SQL with separate provider call durable receipt. Test concurrent mixed entrypoints and duplicate key. Tariff estimate version and total unit. Crash after reserved needs lifecycle.
5. COD metrics. Authority Orders vs Meta. Missing timestamp/attribution breaks comparability. Keep provenance, use half-open windows, latest revision and exact currency, report unavailable. Test denominator and late reversal through API.
6. Frontend recovery. UI state and server outcome independent. Browser cache quick but loses canonical review across reload. Server receipt/read binds material with authority, scoped access and stable idempotency. Iterate persist fields checklist with product/security.
7. Restore divergence. Backup snapshot authority local only. Freeze future writes, reconcile Meta external state, measure RTO/RPO including verified cutover. Test fixture crash after capture with newer external object. Decide operational owner before acceptance.

**Recall.** For each system design, what proof can refute our strongest claim?
**Navigation.** Find boundary that controls authority and test for each drill.
**Checkpoint.** Explain two viable approaches and switching condition to interviewer in 90 seconds.

<a id="chap-27"></a>

## 27. Exercices pratiques avec solutions

Khddem b data synthétique. Kteb prédiction w expected assertions 9bel t7ell solution. Exemples de design proposés, pas de changement de code ou service chez Meta.

#### Exercice 01. Eligibility stock boundary

- **Niveau w objectif.** beginner. Tconfirmi units, temporal cohorts and denominator reasoning.
- **Source.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139).
- **Problème.** Construis 3 contextes synthetic autour de MIN_STOCK_UNITS_TO_ADVERTISE.
- **Contraintes.** Keep budget/margin valid and vary stock only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Reuse existing named minimum and compare offsets −1, 0, 1. At below boundary the dispatch fixture expects FAILED and zero gateway calls, equality and above pass when other gates hold.
- **Verification.** Run test_final_dispatch_rechecks_named_stock_minimum.

#### Exercice 02. Canonical payload tamper

- **Niveau w objectif.** intermediate. Tconfirmi authority, exact material and stale state.
- **Source.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178).
- **Problème.** Hash nafs material with keys reordered then change creative or budget.
- **Contraintes.** Use synthetic IDs, compare complete bytes.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Canonical key order gives same bytes/hash. Changing a material value changes digest. Assert rejected scope/status/hash and no gateway call.
- **Verification.** Compare canonical_execution_payload and execution_payload_hash.

#### Exercice 03. Seller isolation in SQL

- **Niveau w objectif.** advanced. Tconfirmi relational constraints and concurrent state.
- **Source.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58).
- **Problème.** Prepare existing two seller drafts then read B with A.
- **Contraintes.** Use disposable PG fixture only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Scoped WHERE seller AND draft gives absence. Add composite linkage test on tables that enforce it and avoid claiming RLS.
- **Verification.** Compare foreign lookup response to random missing and check rows unchanged.

#### Exercice 04. Changed idempotency payload

- **Niveau w objectif.** intermediate. Tconfirmi command semantics and persistence.
- **Source.** [CreateDraft.execute and base intent](src/marketing_ai/application/proposals/create_draft.py#L127).
- **Problème.** Create with key K then repeat with different goal.
- **Contraintes.** Use base draft contract, no model.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Compute digest saved on first result. Same key/same material gives replay; same key/change gives conflict. Assert one record.
- **Verification.** Study CreateDraft and matching fixtures.

#### Exercice 05. Two concurrent approval requests

- **Niveau w objectif.** advanced. Tconfirmi authority, exact material and stale state.
- **Source.** [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178).
- **Problème.** Issue same scope/version/material with concurrent sessions.
- **Contraintes.** No real provider.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Unique reviewed tuple and version lock protect logical request. Design barrier around row acquisition and assert durable approval IDs/status/version.
- **Verification.** Trace prepare/request and SQL constraints.

#### Exercice 06. Concurrent publication claims

- **Niveau w objectif.** advanced. Tconfirmi transaction boundaries and external uncertainty.
- **Source.** [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436).
- **Problème.** Start stable same-key operations after synthetic approval.
- **Contraintes.** Fake provider records attempted calls.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** A prepares and commits, one claim gets dispatch. B loads prior execution or loses claim. Assert one created effect in fake and meaningful pending/replay behavior.
- **Verification.** Review SQL execution tests plus publication regression.

#### Exercice 07. Unknown aftermath of Meta create

- **Niveau w objectif.** advanced. Tconfirmi lookup-first recovery design.
- **Source.** [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143).
- **Problème.** Fake remote writes once and returns lost response.
- **Contraintes.** Fake bridge records remote effects independently.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Mark uncertainty; replay operation identity, lookup expected fingerprint. Known present verified IDs selects observed result, no new create. If lookup unavailable remain uncertain.
- **Verification.** Trace ReconcileCampaign.execute and fixture.

#### Exercice 08. Async reader exception

- **Niveau w objectif.** intermediate. Tconfirmi integration ownership and normalized reads.
- **Source.** [ProductAdvertisingContextService.get_context](src/marketing_ai/application/context/product_context.py#L132).
- **Problème.** Make Inventory delayed/failing while other readers complete.
- **Contraintes.** Use existing injected readers.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Trace cancellation/propagation per product context service. No partial eligibility from guessed stock. Observe error class and call ordering.
- **Verification.** Run relevant read contract fixture by selector.

#### Exercice 09. Redis/Celery redelivery

- **Niveau w objectif.** advanced. Tconfirmi distributed delivery, lease ownership and deduplication.
- **Source.** [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81).
- **Problème.** Replay a queued reporting job after simulated ACK loss.
- **Contraintes.** Synthetic provider and disposable broker/DB only for real checks.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Worker reloads facts and uses lease; later same observation key upserts rather than adds money twice. Token owner prevents stale release.
- **Verification.** Verify snapshot rows rather than only task ACK.

#### Exercice 10. Cumulative snapshots

- **Niveau w objectif.** intermediate. Tconfirmi provenance, completeness and aggregation.
- **Source.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168).
- **Problème.** Create two observations for same reporting day and one for next day.
- **Contraintes.** Use exact UTC periods.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Pick supported latest observation per day. Sum across days where compatible. If same day observed 100 then 130 and next day 40, total 170.
- **Verification.** Test chronological and reversed incoming order.

#### Exercice 11. Centimes profitability

- **Niveau w objectif.** beginner. Tconfirmi units, temporal cohorts and denominator reasoning.
- **Source.** [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139).
- **Problème.** Calculate one synthetic cohort with 4 deliveries and returns.
- **Contraintes.** No float for money.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Use Chapter 14 example: net 70,000, cost 64,000, contribution 6,000, delivered ROAS 3.5. Keep units and mark assumptions.
- **Verification.** Recalculate with zero spend and reason.

#### Exercice 12. Structured model validation

- **Niveau w objectif.** intermediate. Tconfirmi bounded AI state and validation.
- **Source.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).
- **Problème.** Fixture returns malformed JSON once then correct result.
- **Contraintes.** No live model.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Observe repair counter and retry bound; strict parse and semantic checks succeed only for valid response. If exceed approved retries return typed invalid output.
- **Verification.** Inspect CampaignCreationGraph and AI eval.

#### Exercice 13. Prompt injection boundary

- **Niveau w objectif.** intermediate. Tconfirmi bounded AI state and validation.
- **Source.** [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61).
- **Problème.** Use benign text requesting unrelated tool and observe fixture policy.
- **Contraintes.** Review-only synthetic fixture.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Show prompt text remains bounded input, cannot choose provider writes. Assert protected material equality and typed rejection of rogue output.
- **Verification.** Run source fixture test rather than connecting a provider.

#### Exercice 14. Evidence-grounded diagnosis

- **Niveau w objectif.** advanced. Tconfirmi grounding, confidence and recommendations.
- **Source.** [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53).
- **Problème.** Make explanation cite unknown metric reference.
- **Contraintes.** Use fake model and owned context.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Semantic grounding must deny unsupported refs. Stored evidence digest and usage remain attributable. Result cannot be executed.
- **Verification.** Read validate_grounding branch and AI eval.

#### Exercice 15. AI cost reservation

- **Niveau w objectif.** advanced. Tconfirmi concurrent admission and billed attempt accounting.
- **Source.** [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122).
- **Problème.** Draw parallel proposal and diagnosis near cap.
- **Contraintes.** Offline no bills.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Current generation may both pass prior reads. Propose common ledger before provider; lock by seller/day, reserve upper bounds, settle once per attempt even invalid.
- **Verification.** Design race test with two different keys and check accepted total.

#### Exercice 16. SSE disconnect and replay

- **Niveau w objectif.** advanced. Tconfirmi durable operations and transport recovery.
- **Source.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44).
- **Problème.** Consume partial POST stream then drop socket in fixture.
- **Contraintes.** Retain idempotency key and operation ID.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Operation committed before task; client uses GET receipt. Same key observes existing work, mismatched payload denied. Verify no new task invocation.
- **Verification.** Use assistant API/unit tests.

#### Exercice 17. Audit and write control

- **Niveau w objectif.** intermediate. Tconfirmi behavioral authority and invariant evidence.
- **Source.** [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56).
- **Problème.** Simulate policy disabled while new dispatch prepared.
- **Contraintes.** Use fixture only, no real global control toggle.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Assert no provider dispatch through new barrier, SQL audit on privileged versioned decision, current external state independently unchanged in fixture.
- **Verification.** Check both missing platform flag and missing ads.admin.

#### Exercice 18. Frontend identity switch

- **Niveau w objectif.** advanced. Tconfirmi runtime contract and identity-scoped state.
- **Source.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19).
- **Problème.** Resolve a pending A request after B session replaces it.
- **Contraintes.** MSW/browser harness.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Assert clear caches/workspace, abort pending reads and stale epoch rejected despite late success. Check B never sees A record.
- **Verification.** Trace createRuntime and store tests.

#### Exercice 19. Frontend reload canonical review

- **Niveau w objectif.** intermediate. Tconfirmi runtime contract and identity-scoped state.
- **Source.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19).
- **Problème.** Generate fixture full output then refresh route.
- **Contraintes.** Build harness test only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Base proposal still available but rich review must indicate unavailable. No approval pathway from fictional reconstructed fields.
- **Verification.** Use fixture/browser app and compare GET schema.

#### Exercice 20. API contract mismatch

- **Niveau w objectif.** intermediate. Tconfirmi runtime contract and identity-scoped state.
- **Source.** [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19).
- **Problème.** Return an availability-invalid analytics response from MSW.
- **Contraintes.** Fixture only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Zod rejects malformed runtime shape even when TypeScript compiles. UI reports contract error without fake data.
- **Verification.** Inspect strict metric schema and tests.

#### Exercice 21. Safe metric labels

- **Niveau w objectif.** beginner. Tconfirmi diagnostic evidence and finite labels.
- **Source.** [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157).
- **Problème.** Choose metric labels for publication failures and duration.
- **Contraintes.** No IDs/direct payload.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Bound operation/outcome, use correlation IDs in scrubbed logs. Inject phase failure and assert outcome counter increments exactly once per invocation.
- **Verification.** Run D06 focused test.

#### Exercice 22. Deployment receipt verification

- **Niveau w objectif.** advanced. Tconfirmi immutable artifacts and acceptance.
- **Source.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21).
- **Problème.** Compare tested artifact digest, candidate digest and migration hash.
- **Contraintes.** Dry run in document only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** If any byte reference differs, stage acceptance cannot be reused. Check workflows for required validators and report absent script.
- **Verification.** Use read-only file search and release contract source.

#### Exercice 23. Isolated restore

- **Niveau w objectif.** advanced. Tconfirmi snapshot integrity and operational recovery.
- **Source.** [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441).
- **Problème.** Design a drill after a snapshot and a newer synthetic remote write.
- **Contraintes.** No live DB/prod account; project-approved local fixture if run later.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Validate signed protection, copy schema/count evidence, controlled read. Record measured RTO/RPO inputs. Freeze simulated write barrier and compare remote divergence before resuming.
- **Verification.** Trace verify_restore and tests/dr.

#### Exercice 24. Meta trusted connection state

- **Niveau w objectif.** intermediate. Tconfirmi delegated consent and credential boundary.
- **Source.** [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30).
- **Problème.** Flip lifecycle TTL in synthetic signed state verification scenario.
- **Contraintes.** Use existing state fixture only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Before TTL scope-bound state accepted, expired or wrong scope rejected, digest stored prevents inappropriate reuse. No authentic credential required.
- **Verification.** Keep tests generated in memory, read connect.py.

#### Exercice 25. PostgreSQL failure classifications

- **Niveau w objectif.** intermediate. Tconfirmi transport semantics and safe failure translation.
- **Source.** [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124).
- **Problème.** Design outage and programming error cases.
- **Contraintes.** No existing shared stack restart.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Connectivity maps 503, bad query/correctness can remain internal 500, live stays 200. Compare dated isolated output.
- **Verification.** Read exception registration and P02 history.

#### Exercice 26. Frontend pagination reset

- **Niveau w objectif.** beginner. Tconfirmi provenance, completeness and aggregation.
- **Source.** [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168).
- **Problème.** Change window/filters with nonempty cursor.
- **Contraintes.** Synthetic query response.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Reset cursor when filter identity changes, daily ISO day cursor preserved only for compatible request. Verify no fake aggregate.
- **Verification.** Trace analytics and campaign queries.

#### Exercice 27. App required settings

- **Niveau w objectif.** beginner. Tconfirmi composition and lifecycle.
- **Source.** [create_app and lifespan](src/marketing_ai/main.py#L28).
- **Problème.** Remove one required field from synthetic Settings fixture.
- **Contraintes.** Never edit actual env.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Expected ConfigurationError summary names offending field, preserves secret redaction. Separate startup config and unavailable provider.
- **Verification.** Read Settings field declarations and tests.

#### Exercice 28. Async pool sizing

- **Niveau w objectif.** intermediate. Tconfirmi relational constraints and concurrent state.
- **Source.** [physical foreign keys and tenant query guard](docs/database/schema.md#L58).
- **Problème.** Hypothetical 3 API processes with pool 4 overflow 2 plus workers.
- **Contraintes.** Clearly label example.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** API max possible slots 18. Add actual worker shapes separately then leave DBA headroom. Load measure waiting and per process limits.
- **Verification.** Locate pool creation and timeout fields.

#### Exercice 29. Signed releases vs restore

- **Niveau w objectif.** advanced. Tconfirmi immutable artifacts and acceptance.
- **Source.** [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21).
- **Problème.** Show rolling image rollback after additive migration.
- **Contraintes.** Dry design, no deployed infrastructure.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Pin older image digest and prove current schema compatibility. Preserve SQL newer data; do not conflate with backup restore. Run staged read-only smoke if authorized in separate exercise.
- **Verification.** Follow deployment/rollback.md.

#### Exercice 30. Actor permissions matrix

- **Niveau w objectif.** beginner. Tconfirmi trust, capability and data scope.
- **Source.** [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89).
- **Problème.** Map four sample roles to read/manage/approve/admin actions.
- **Contraintes.** Use existing role fixture contracts.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Grant by permission and seller scope separately. Platform admin flag plus ads.admin needed for global switch. Add explicit denial assertions.
- **Verification.** Locate permissions.py and require_platform_admin.

#### Exercice 31. Assistant intent authorization

- **Niveau w objectif.** intermediate. Tconfirmi durable operations and transport recovery.
- **Source.** [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44).
- **Problème.** Try unknown intent and read intent with wrong fields in fixture.
- **Contraintes.** No free-form write actions.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Pydantic discriminated shape/command validation rejects unsupported inputs. Existing explicit intents call scoped use cases and check capability.
- **Verification.** See test_assistant_intents.py.

#### Exercice 32. Phase-to-test trace

- **Niveau w objectif.** beginner. Tconfirmi test fidelity and evidence scope.
- **Source.** [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18).
- **Problème.** Choose P13 and distinguish source helper from periodic scheduling evidence.
- **Contraintes.** Read source only.
- **Hint.** Arrête l-flow 9bel side effect. Compare evidence before/after dans le snippet cité.
- **Solution argumentée.** Show scanner class, inspect real Beat schedule absence, compare isolated test scope. Propose an actual scheduled fixture proof in a separate environment.
- **Verification.** Read celery_app.py and workers/reconciliation.py.

**Recall.** Which exercise needs SQL isolation and which only pure domain?
**Navigation.** Find two fixture definitions and their injected ports.
**Checkpoint.** Redo one exercise without solution in 15 min.


<a id="chap-28"></a>

## 28. Revision, cheatsheets w self assessment

**Glossaire.** Authentication who, Authorization can do, Tenancy whose object, DTO wire shape, Value Object equality by value, Port typed behavior, Adapter specialized translation, Composition Root builds dependencies, Transaction all local changes, Row Lock coordinates existing row, Advisory Lock convention key, Idempotency same intent replay, Digest content proof, Approval human authority, Reconciliation observe external effect, Ephemeral Redis coordination, Projection stored derived view, Provenance where and when facts, Snapshot point/cumulative observation, Cohort attributable orders, COGS delivered cost, ROAS ratio, SSE event stream, Epoch identity lifetime, Admission check before work, Reservation allowance before billing, Receipt durable operation status, Correlation grouping request IDs, Trace spans, RPO lost data objective, RTO restoration duration objective.

**Navigation sheet.** API `api/v1/router.py` → each endpoint, contract `api/schemas`. SQL `infrastructure/database/models` + `migrations/versions`. AI `ai/graphs` → `infrastructure/llm`. UI `frontend/src/app` → feature contracts → API client. Governance `application/admin` → write control/audit repos. Deployment `.github/workflows` → Docker/Compose → ops/recovery.

**Critical permissions.** ads.read observed; ads.manage prepare/start allowed workflow; ads.approve exact decision; platform flag AND ads.admin global controls. Service identity governs commerce reads; bridge/vault credentials stay backend. Model text just advice. Config business constants named and validated.

**Formula sheet.** Net = gross delivered − reversals. Delivery = ∑ delivered × captured assumption. Costs = spend + delivery + COGS. Contribution = net − costs. Delivered ROAS net/spend, CPA spend/delivered. Provider ROAS attribution informational. Distinguish 0/unknown/incompatible and data approximation.

**Seven days.**
- Day 1 business/domain P00–P05, draw authorities and calculate COD example.
- Day 2 commerce/Meta P06–P08, trace transport, verifier and model rights.
- Day 3 approvals/execute/recover P09–P14, transaction timelines.
- Day 4 workers/analytics P15–P16, snapshots and metrics, cost assumptions.
- Day 5 graph/diagnosis/assistant P17–P18 and P10; latency/quotas and SSE parser.
- Day 6 frontend F01–F05, security P19–P21, inspect role/readiness.
- Day 7 release/restore P22–P24, run mock interview and jury, measure actual evidence scopes.

**Mock evaluation.** Explain timeout after create without reading notes, locate source in 60 seconds, predict DB state and typed error, design regression, and build comparable receipt flow sketch. Score self 0 missing, 1 guess, 2 supported with source, 3 verify failure and trade-off. Mock jury pick 5 questions from chapter 25 and demonstrate single read versus fixture scenario.

**Release checklist.** Trusted identity and selectors accepted, protected vault and complete Meta flow accepted, shared billing controls and independent approval, action revalidation and reconciliation coverage, exact digest staged with reviewed security scans, actual restore/PITR/cutover evidence, operator approval. Existing no-go stands. Local startup proofs have separate evidence.

**Recall.** Name five authorities and where each lives.
**Navigation.** Follow source index for one question selected at random.
**Checkpoint.** Rebuild mock path draft → exact decision → durable intent → zero-spend result with paired tests.


<a id="chap-annexe-a"></a>

## Annexe A. Inventory source, imports, tests, versions

Kifach tsta3melha. Link line kayn first definition, ranges are line positions f worktree inspected on 6 Dec 2026. Imports extracted from AST reflect only inside package. Same stem links tests only when file exists, match name approximative and not exhaustive. Headings from docs are reading navigation. Class/method samples group small files and long modules by signature. Entrypoint tree w workflows are developed above.

### Locked dependency inventory

| Scope | Manifest | Resolution |
|---|---|---|
| backend runtime | alembic>=1.13,<2 | 1.20.0 |
| backend runtime | celery[redis]>=5.6,<6 | 5.6.3 |
| backend runtime | fastapi>=0.115,<1 | 0.141.1 |
| backend runtime | httpx2>=2.13,<3 | 2.13.0 |
| backend runtime | langgraph>=1.0,<2 | 1.2.12 |
| backend runtime | opentelemetry-api>=1.39,<2 | 1.45.1 |
| backend runtime | opentelemetry-exporter-otlp-proto-http>=1.39,<2 | 1.45.1 |
| backend runtime | opentelemetry-sdk>=1.39,<2 | 1.45.1 |
| backend runtime | prometheus-client>=0.21,<1 | 0.26.0 |
| backend runtime | psycopg[binary]>=3.2,<4 | 3.3.6 |
| backend runtime | pydantic>=2.13,<3 | 2.13.5 |
| backend runtime | pydantic-settings>=2.10,<3 | 2.15.0 |
| backend runtime | pyyaml>=6,<7 | 6.0.3 |
| backend runtime | redis>=5.2,<7 | 6.4.0 |
| backend runtime | requests>=2.32,<3 | 2.34.2 |
| backend runtime | sentry-sdk>=2.70,<3 | 2.71.0 |
| backend runtime | sqlalchemy[asyncio]>=2.0,<2.1 | 2.0.54 |
| backend runtime | uvicorn[standard]>=0.34,<1 | 0.53.0 |
| dev | mypy>=1.15,<3 | 2.3.1 |
| dev | pytest>=8.3,<10 | 9.1.1 |
| dev | ruff>=0.11,<1 | 0.16.8 |
| dev | types-pyyaml>=6,<7 | 6.0.12.20260906 |
| dev | types-requests>=2,<3 | 2.33.0.20261006 |
| security | pip-audit>=2.10,<3 | 2.10.1 |
| security | detect-secrets>=1.5,<2 | 1.5.0 |
| frontend dependencies | react 19.3.0 | 19.3.0 |
| frontend dependencies | react-dom 19.3.0 | 19.3.0 |
| frontend dependencies | react-router-dom 7.18.4 | 7.18.4 |
| frontend dependencies | @tanstack/react-query 5.104.1 | 5.104.1 |
| frontend dependencies | zod 4.6.5 | 4.6.5 |
| frontend dependencies | react-hook-form 7.89.0 | 7.89.0 |
| frontend dependencies | @radix-ui/react-dialog 1.2.0 | 1.2.0 |
| frontend dependencies | lucide-react 1.55.0 | 1.55.0 |
| frontend dependencies | @fontsource-variable/fraunces 5.3.0 | 5.3.0 |
| frontend dependencies | @fontsource-variable/manrope 5.3.0 | 5.3.0 |
| frontend devDependencies | vite 8.3.4 | 8.3.4 |
| frontend devDependencies | @vitejs/plugin-react 6.1.2 | 6.1.2 |
| frontend devDependencies | typescript 5.9.3 | 5.9.3 |
| frontend devDependencies | tailwindcss 4.3.3 | 4.3.3 |
| frontend devDependencies | @tailwindcss/vite 4.3.3 | 4.3.3 |
| frontend devDependencies | vitest 5.0.3 | 5.0.3 |
| frontend devDependencies | jsdom 26.1.0 | 26.1.0 |
| frontend devDependencies | msw 2.11.6 | 2.11.6 |
| frontend devDependencies | @testing-library/react 16.3.3 | 16.3.3 |
| frontend devDependencies | @testing-library/user-event 14.6.7 | 14.6.7 |
| frontend devDependencies | @testing-library/jest-dom 7.0.1 | 7.0.1 |
| frontend devDependencies | @playwright/test 1.64.0 | 1.64.0 |
| frontend devDependencies | @axe-core/playwright 4.13.0 | 4.13.0 |
| frontend devDependencies | eslint 10.12.0 | 10.12.0 |
| frontend devDependencies | @eslint/js 10.0.1 | 10.0.1 |
| frontend devDependencies | typescript-eslint 8.71.1 | 8.71.1 |
| frontend devDependencies | eslint-plugin-react-hooks 7.1.1 | 7.1.1 |
| frontend devDependencies | eslint-plugin-react-refresh 0.5.7 | 0.5.7 |
| frontend devDependencies | globals 17.13.0 | 17.13.0 |
| frontend devDependencies | prettier 3.9.10 | 3.9.10 |
| frontend devDependencies | @types/node 22.18.6 | 22.18.6 |
| frontend devDependencies | @types/react 19.3.0 | 19.3.0 |
| frontend devDependencies | @types/react-dom 19.3.0 | 19.3.0 |
| frontend devDependencies | openapi-typescript 7.13.0 | 7.13.0 |

### Current SQL models

| Table | Model source |
|---|---|
| campaign_commerce_snapshots | [analytics.py:30](src/marketing_ai/infrastructure/database/models/analytics.py#L30) |
| approvals | [approvals.py:16](src/marketing_ai/infrastructure/database/models/approvals.py#L16) |
| assistant_threads | [assistant.py:28](src/marketing_ai/infrastructure/database/models/assistant.py#L28) |
| assistant_operations | [assistant.py:42](src/marketing_ai/infrastructure/database/models/assistant.py#L42) |
| assistant_messages | [assistant.py:79](src/marketing_ai/infrastructure/database/models/assistant.py#L79) |
| audit_events | [audit.py:15](src/marketing_ai/infrastructure/database/models/audit.py#L15) |
| write_controls | [audit.py:37](src/marketing_ai/infrastructure/database/models/audit.py#L37) |
| campaign_drafts | [campaigns.py:14](src/marketing_ai/infrastructure/database/models/campaigns.py#L14) |
| campaign_executions | [executions.py:16](src/marketing_ai/infrastructure/database/models/executions.py#L16) |
| idempotency_records | [idempotency.py:16](src/marketing_ai/infrastructure/database/models/idempotency.py#L16) |
| meta_connections | [meta.py:23](src/marketing_ai/infrastructure/database/models/meta.py#L23) |
| meta_ad_account_links | [meta.py:42](src/marketing_ai/infrastructure/database/models/meta.py#L42) |
| seller_notifications | [notifications.py:14](src/marketing_ai/infrastructure/database/models/notifications.py#L14) |
| campaign_performance_snapshots | [performance.py:26](src/marketing_ai/infrastructure/database/models/performance.py#L26) |
| campaign_recommendations | [recommendations.py:28](src/marketing_ai/infrastructure/database/models/recommendations.py#L28) |

### Backend source

- [src/marketing_ai/__init__.py](src/marketing_ai/__init__.py) — package initializer, 1 lines.
- [src/marketing_ai/ai/__init__.py](src/marketing_ai/ai/__init__.py) — package initializer, 0 lines.
#### [src/marketing_ai/ai/analysis_schemas.py](src/marketing_ai/ai/analysis_schemas.py)

- **Location.** `src/marketing_ai/ai` · 175 source lines.
- **Module docstring.** Strict grounded output and deterministic post-validation for diagnosis.
- **Symbols.** [`AnalysisSchema`](src/marketing_ai/ai/analysis_schemas.py#L29), [`EvidenceReference`](src/marketing_ai/ai/analysis_schemas.py#L33), [`BudgetChange`](src/marketing_ai/ai/analysis_schemas.py#L43), [`LikelyCause`](src/marketing_ai/ai/analysis_schemas.py#L47), [`Recommendation`](src/marketing_ai/ai/analysis_schemas.py#L53), [`CampaignDiagnosis`](src/marketing_ai/ai/analysis_schemas.py#L62), [`caveats`](src/marketing_ai/ai/analysis_schemas.py#L73), [`insufficient_diagnosis`](src/marketing_ai/ai/analysis_schemas.py#L90), [`validate_grounding`](src/marketing_ai/ai/analysis_schemas.py#L110), [`grounded`](src/marketing_ai/ai/analysis_schemas.py#L117).
- **Imports locaux.** `domain.advertising.diagnosis`.

#### [src/marketing_ai/ai/evaluation/cases.jsonl](src/marketing_ai/ai/evaluation/cases.jsonl)

- **Location.** `src/marketing_ai/ai/evaluation` · 6 source lines.

- [src/marketing_ai/ai/graphs/__init__.py](src/marketing_ai/ai/graphs/__init__.py) — package initializer, 0 lines.
#### [src/marketing_ai/ai/graphs/campaign_analysis.py](src/marketing_ai/ai/graphs/campaign_analysis.py)

- **Location.** `src/marketing_ai/ai/graphs` · 157 source lines.
- **Module docstring.** Bounded read-only LangGraph diagnosis over previously authorized evidence.
- **Symbols.** [`AnalysisState`](src/marketing_ai/ai/graphs/campaign_analysis.py#L26), [`AnalysisGraphResult`](src/marketing_ai/ai/graphs/campaign_analysis.py#L42), [`CampaignAnalysisGraph`](src/marketing_ai/ai/graphs/campaign_analysis.py#L52), [`run`](src/marketing_ai/ai/graphs/campaign_analysis.py#L77), [`load`](src/marketing_ai/ai/graphs/campaign_analysis.py#L92), [`analyze`](src/marketing_ai/ai/graphs/campaign_analysis.py#L95), [`validate`](src/marketing_ai/ai/graphs/campaign_analysis.py#L108).
- **Imports locaux.** `ai.analysis_schemas`, `ai.graphs.campaign_creation`, `ai.nodes.analyze_performance`, `ai.nodes.load_campaign_metrics`, `core.errors`, `core.telemetry`, `domain.advertising.diagnosis`, `infrastructure.llm.provider`, `observability.metrics`.
- **Tests b smiya related.** [test_campaign_analysis.py](tests/unit/ai/test_campaign_analysis.py).

#### [src/marketing_ai/ai/graphs/campaign_creation.py](src/marketing_ai/ai/graphs/campaign_creation.py)

- **Location.** `src/marketing_ai/ai/graphs` · 125 source lines.
- **Module docstring.** Bounded LangGraph workflow: load context, strategize, validate, terminate.
- **Symbols.** [`GraphLimits`](src/marketing_ai/ai/graphs/campaign_creation.py#L30), [`CampaignCreationGraph`](src/marketing_ai/ai/graphs/campaign_creation.py#L38), [`run_load_context`](src/marketing_ai/ai/graphs/campaign_creation.py#L58), [`run_strategy`](src/marketing_ai/ai/graphs/campaign_creation.py#L63), [`run_validation`](src/marketing_ai/ai/graphs/campaign_creation.py#L80), [`after_load_context`](src/marketing_ai/ai/graphs/campaign_creation.py#L91), [`after_strategy`](src/marketing_ai/ai/graphs/campaign_creation.py#L94), [`after_validation`](src/marketing_ai/ai/graphs/campaign_creation.py#L97), [`run`](src/marketing_ai/ai/graphs/campaign_creation.py#L116).
- **Imports locaux.** `ai.nodes.approval`, `ai.nodes.load_context`, `ai.nodes.strategy`, `ai.nodes.validate_proposal`, `ai.state`, `core.errors`, `core.telemetry`, `domain.advertising.policies`, `infrastructure.llm.provider`.

- [src/marketing_ai/ai/nodes/__init__.py](src/marketing_ai/ai/nodes/__init__.py) — package initializer, 0 lines.
#### [src/marketing_ai/ai/nodes/analyze_performance.py](src/marketing_ai/ai/nodes/analyze_performance.py)

- **Location.** `src/marketing_ai/ai/nodes` · 148 source lines.
- **Module docstring.** Bounded structured provider call over allowlisted aggregate evidence.
- **Symbols.** [`safe_prompt`](src/marketing_ai/ai/nodes/analyze_performance.py#L38), [`analyze_performance`](src/marketing_ai/ai/nodes/analyze_performance.py#L63).
- **Imports locaux.** `ai.analysis_schemas`, `core.errors`, `domain.advertising.diagnosis`, `infrastructure.llm.metrics`, `infrastructure.llm.provider`.

#### [src/marketing_ai/ai/nodes/approval.py](src/marketing_ai/ai/nodes/approval.py)

- **Location.** `src/marketing_ai/ai/nodes` · 10 source lines.
- **Module docstring.** Mark a generated strategy as requiring a persisted human-approval boundary.
- **Symbols.** [`approval_boundary`](src/marketing_ai/ai/nodes/approval.py#L6).

#### [src/marketing_ai/ai/nodes/load_campaign_metrics.py](src/marketing_ai/ai/nodes/load_campaign_metrics.py)

- **Location.** `src/marketing_ai/ai/nodes` · 24 source lines.
- **Module docstring.** Validate preloaded authorized evidence and establish deterministic sufficiency.
- **Symbols.** [`load_campaign_metrics`](src/marketing_ai/ai/nodes/load_campaign_metrics.py#L16).
- **Imports locaux.** `ai.analysis_schemas`, `domain.advertising.diagnosis`.

#### [src/marketing_ai/ai/nodes/load_context.py](src/marketing_ai/ai/nodes/load_context.py)

- **Location.** `src/marketing_ai/ai/nodes` · 72 source lines.
- **Module docstring.** Load authorized facts and apply deterministic product eligibility before AI use.
- **Symbols.** [`AuthorizedContextLoader`](src/marketing_ai/ai/nodes/load_context.py#L16), [`load`](src/marketing_ai/ai/nodes/load_context.py#L17), [`load_context`](src/marketing_ai/ai/nodes/load_context.py#L43).
- **Imports locaux.** `core.errors`, `domain.advertising.policies`.

#### [src/marketing_ai/ai/nodes/strategy.py](src/marketing_ai/ai/nodes/strategy.py)

- **Location.** `src/marketing_ai/ai/nodes` · 91 source lines.
- **Module docstring.** Call the structured-output provider with delimited, minimal authorized context.
- **Symbols.** [`strategy`](src/marketing_ai/ai/nodes/strategy.py#L52).
- **Imports locaux.** `core.errors`, `infrastructure.llm.provider`.

#### [src/marketing_ai/ai/nodes/validate_proposal.py](src/marketing_ai/ai/nodes/validate_proposal.py)

- **Location.** `src/marketing_ai/ai/nodes` · 36 source lines.
- **Module docstring.** Parse untrusted model JSON then apply deterministic policy and constraint checks.
- **Symbols.** [`validate_proposal`](src/marketing_ai/ai/nodes/validate_proposal.py#L12).
- **Imports locaux.** `ai.schemas`, `core.errors`, `infrastructure.llm.provider`.

#### [src/marketing_ai/ai/prompts/campaign_analysis.md](src/marketing_ai/ai/prompts/campaign_analysis.md)

- **L9raya.** 22 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Campaign diagnosis prompt — p17-campaign-analysis-v1

#### [src/marketing_ai/ai/prompts/campaign_strategy.md](src/marketing_ai/ai/prompts/campaign_strategy.md)

- **L9raya.** 5 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Text without detected headings.

#### [src/marketing_ai/ai/schemas.py](src/marketing_ai/ai/schemas.py)

- **Location.** `src/marketing_ai/ai` · 65 source lines.
- **Module docstring.** Strict AI strategy schemas and deterministic copy policy screening.
- **Symbols.** [`CopyPolicyReason`](src/marketing_ai/ai/schemas.py#L15), [`TargetingConstraints`](src/marketing_ai/ai/schemas.py#L24), [`model_post_init`](src/marketing_ai/ai/schemas.py#L28), [`CampaignStrategy`](src/marketing_ai/ai/schemas.py#L33), [`CampaignProposal`](src/marketing_ai/ai/schemas.py#L47), [`screen_ad_copy`](src/marketing_ai/ai/schemas.py#L52).
- **Imports locaux.** `domain.advertising.enums`.

#### [src/marketing_ai/ai/state.py](src/marketing_ai/ai/state.py)

- **Location.** `src/marketing_ai/ai` · 20 source lines.
- **Module docstring.** LangGraph state for one bounded, non-autonomous proposal generation run.
- **Symbols.** [`CampaignCreationState`](src/marketing_ai/ai/state.py#L11).
- **Imports locaux.** `ai.schemas`, `infrastructure.llm.provider`.

- [src/marketing_ai/api/__init__.py](src/marketing_ai/api/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/api/dependencies.py](src/marketing_ai/api/dependencies.py)

- **Location.** `src/marketing_ai/api` · 140 source lines.
- **Module docstring.** Typed request dependencies and bounded readiness extension point.
- **Symbols.** [`ReadinessProbe`](src/marketing_ai/api/dependencies.py#L34), [`get_settings`](src/marketing_ai/api/dependencies.py#L48), [`get_identity_verifier`](src/marketing_ai/api/dependencies.py#L53), [`get_rate_limiter`](src/marketing_ai/api/dependencies.py#L64), [`get_authenticated_principal`](src/marketing_ai/api/dependencies.py#L69), [`require_permission`](src/marketing_ai/api/dependencies.py#L99), [`dependency`](src/marketing_ai/api/dependencies.py#L106), [`get_seller_context`](src/marketing_ai/api/dependencies.py#L114), [`get_readiness_probes`](src/marketing_ai/api/dependencies.py#L121), [`get_session`](src/marketing_ai/api/dependencies.py#L128).
- **Imports locaux.** `application.identity.authorization`, `core.config`, `core.errors`, `core.security`, `domain.identity.permissions`, `domain.identity.principal`, `infrastructure.database.session`, `security.rate_limit`.

#### [src/marketing_ai/api/error_handlers.py](src/marketing_ai/api/error_handlers.py)

- **Location.** `src/marketing_ai/api` · 130 source lines.
- **Module docstring.** Translate errors to the canonical safe HTTP envelope, including outer 500s.
- **Symbols.** [`error_response`](src/marketing_ai/api/error_handlers.py#L43), [`handle_application_error`](src/marketing_ai/api/error_handlers.py#L81), [`handle_http_error`](src/marketing_ai/api/error_handlers.py#L86), [`handle_validation_error`](src/marketing_ai/api/error_handlers.py#L103), [`handle_database_unavailable`](src/marketing_ai/api/error_handlers.py#L116), [`handle_unexpected_error`](src/marketing_ai/api/error_handlers.py#L120), [`register_error_handlers`](src/marketing_ai/api/error_handlers.py#L124).
- **Imports locaux.** `core.errors`, `security.headers`.

#### [src/marketing_ai/api/middleware.py](src/marketing_ai/api/middleware.py)

- **Location.** `src/marketing_ai/api` · 76 source lines.
- **Module docstring.** HTTP request context with canonical UUID headers and cancellation-safe reset.
- **Symbols.** [`safe_id`](src/marketing_ai/api/middleware.py#L16), [`RequestContextMiddleware`](src/marketing_ai/api/middleware.py#L31), [`send_with_context`](src/marketing_ai/api/middleware.py#L49).
- **Imports locaux.** `core.logging`.

#### [src/marketing_ai/api/schemas/analytics.py](src/marketing_ai/api/schemas/analytics.py)

- **Location.** `src/marketing_ai/api/schemas` · 186 source lines.
- **Module docstring.** Safe aggregate analytics responses with exact ratios and availability labels.
- **Symbols.** [`display_ratio`](src/marketing_ai/api/schemas/analytics.py#L19), [`MetricOut`](src/marketing_ai/api/schemas/analytics.py#L32), [`metric_output`](src/marketing_ai/api/schemas/analytics.py#L41), [`CommerceCountsOut`](src/marketing_ai/api/schemas/analytics.py#L53), [`ProfitabilityOut`](src/marketing_ai/api/schemas/analytics.py#L65), [`AnalyticsOut`](src/marketing_ai/api/schemas/analytics.py#L86), [`analytics_output`](src/marketing_ai/api/schemas/analytics.py#L124), [`AnalyticsListOut`](src/marketing_ai/api/schemas/analytics.py#L163), [`AnalyticsDailyOut`](src/marketing_ai/api/schemas/analytics.py#L168), [`AnalyticsRangeQuery`](src/marketing_ai/api/schemas/analytics.py#L173), [`AnalyticsListQuery`](src/marketing_ai/api/schemas/analytics.py#L179), [`AnalyticsDailyQuery`](src/marketing_ai/api/schemas/analytics.py#L184).
- **Imports locaux.** `application.analytics.metrics`, `domain.advertising.analytics`.
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/api/schemas/approvals.py](src/marketing_ai/api/schemas/approvals.py)

- **Location.** `src/marketing_ai/api/schemas` · 24 source lines.
- **Module docstring.** Safe transport schemas for seller-scoped exact-payload approval decisions.
- **Symbols.** [`ApprovalDecisionBody`](src/marketing_ai/api/schemas/approvals.py#L10), [`ApprovalOut`](src/marketing_ai/api/schemas/approvals.py#L14).
- **Tests b smiya related.** [test_approvals.py](tests/api/test_approvals.py).

#### [src/marketing_ai/api/schemas/assistant.py](src/marketing_ai/api/schemas/assistant.py)

- **Location.** `src/marketing_ai/api/schemas` · 75 source lines.
- **Module docstring.** Strict assistant transport schemas; text cannot supply tools or approval.
- **Symbols.** [`ProposalInput`](src/marketing_ai/api/schemas/assistant.py#L17), [`SendMessageBody`](src/marketing_ai/api/schemas/assistant.py#L27), [`consistent`](src/marketing_ai/api/schemas/assistant.py#L37), [`command`](src/marketing_ai/api/schemas/assistant.py#L52), [`AssistantEvent`](src/marketing_ai/api/schemas/assistant.py#L71).
- **Imports locaux.** `application.assistant.router`, `application.proposals.generate_ai_proposal`, `domain.advertising.enums`.
- **Tests b smiya related.** [assistant.spec.ts](frontend/tests/assistant.spec.ts).

#### [src/marketing_ai/api/schemas/campaign_proposals.py](src/marketing_ai/api/schemas/campaign_proposals.py)

- **Location.** `src/marketing_ai/api/schemas` · 51 source lines.
- **Module docstring.** Transport schemas for manually authored campaign proposal drafts.
- **Symbols.** [`CreateCampaignProposalBody`](src/marketing_ai/api/schemas/campaign_proposals.py#L12), [`CampaignProposalOut`](src/marketing_ai/api/schemas/campaign_proposals.py#L21), [`GenerateAiCampaignProposalBody`](src/marketing_ai/api/schemas/campaign_proposals.py#L35), [`AiCampaignProposalOut`](src/marketing_ai/api/schemas/campaign_proposals.py#L45).
- **Imports locaux.** `domain.advertising.enums`.
- **Tests b smiya related.** [test_campaign_proposals.py](tests/api/test_campaign_proposals.py).

#### [src/marketing_ai/api/schemas/campaigns.py](src/marketing_ai/api/schemas/campaigns.py)

- **Location.** `src/marketing_ai/api/schemas` · 40 source lines.
- **Module docstring.** Safe request and response schemas for seller campaign APIs.
- **Symbols.** [`CampaignOut`](src/marketing_ai/api/schemas/campaigns.py#L19), [`CampaignListOut`](src/marketing_ai/api/schemas/campaigns.py#L32), [`CampaignActionOut`](src/marketing_ai/api/schemas/campaigns.py#L37).
- **Imports locaux.** `application.campaigns.list_campaigns`.
- **Tests b smiya related.** [test_campaigns.py](tests/api/test_campaigns.py).

#### [src/marketing_ai/api/schemas/executions.py](src/marketing_ai/api/schemas/executions.py)

- **Location.** `src/marketing_ai/api/schemas` · 21 source lines.
- **Module docstring.** Public safe representation of a campaign publication attempt.
- **Symbols.** [`CampaignExecutionOut`](src/marketing_ai/api/schemas/executions.py#L9).

#### [src/marketing_ai/api/schemas/recommendations.py](src/marketing_ai/api/schemas/recommendations.py)

- **Location.** `src/marketing_ai/api/schemas` · 58 source lines.
- **Module docstring.** Allowlisted diagnosis API requests and persisted advisory responses.
- **Symbols.** [`AnalyzeCampaignBody`](src/marketing_ai/api/schemas/recommendations.py#L17), [`RecommendationQuery`](src/marketing_ai/api/schemas/recommendations.py#L23), [`AnalysisRunOut`](src/marketing_ai/api/schemas/recommendations.py#L29), [`RecommendationListOut`](src/marketing_ai/api/schemas/recommendations.py#L42), [`analysis_output`](src/marketing_ai/api/schemas/recommendations.py#L47).
- **Imports locaux.** `ai.analysis_schemas`, `application.recommendations.contracts`.
- **Tests b smiya related.** [test_recommendations.py](tests/api/test_recommendations.py).

- [src/marketing_ai/api/v1/__init__.py](src/marketing_ai/api/v1/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/api/v1/admin.py](src/marketing_ai/api/v1/admin.py)

- **Location.** `src/marketing_ai/api/v1` · 71 source lines.
- **Module docstring.** Thin platform-admin control endpoints; flag and explicit permission are both required.
- **Symbols.** [`require_platform_admin`](src/marketing_ai/api/v1/admin.py#L20), [`ControlBody`](src/marketing_ai/api/v1/admin.py#L27), [`ControlOut`](src/marketing_ai/api/v1/admin.py#L33), [`get_admin_controls`](src/marketing_ai/api/v1/admin.py#L39), [`get_control`](src/marketing_ai/api/v1/admin.py#L48), [`set_control`](src/marketing_ai/api/v1/admin.py#L56).
- **Imports locaux.** `api.dependencies`, `application.admin.controls`, `core.config`, `domain.identity.principal`, `infrastructure.database.repositories.audit`.

#### [src/marketing_ai/api/v1/analytics.py](src/marketing_ai/api/v1/analytics.py)

- **Location.** `src/marketing_ai/api/v1` · 142 source lines.
- **Module docstring.** Thin ads.read analytics routes over durable seller-owned aggregate evidence.
- **Symbols.** [`limits`](src/marketing_ai/api/v1/analytics.py#L51), [`get_analytics_service`](src/marketing_ai/api/v1/analytics.py#L61), [`get_analytics_list_service`](src/marketing_ai/api/v1/analytics.py#L68), [`get_analytics_daily_service`](src/marketing_ai/api/v1/analytics.py#L75), [`list_analytics`](src/marketing_ai/api/v1/analytics.py#L83), [`get_analytics`](src/marketing_ai/api/v1/analytics.py#L104), [`get_daily_analytics`](src/marketing_ai/api/v1/analytics.py#L123).
- **Imports locaux.** `api.dependencies`, `api.schemas.analytics`, `application.analytics.metrics`, `core.config`, `core.errors`, `domain.identity.permissions`, `domain.identity.principal`, `infrastructure.database.repositories.analytics`.
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/api/v1/assistant.py](src/marketing_ai/api/v1/assistant.py)

- **Location.** `src/marketing_ai/api/v1` · 358 source lines.
- **Module docstring.** Authorize assistant HTTP, compose existing application capabilities and frame SSE.
- **Symbols.** [`BoundedSseResponse`](src/marketing_ai/api/v1/assistant.py#L64), [`assistant_limits`](src/marketing_ai/api/v1/assistant.py#L82), [`ComposedAssistantActions`](src/marketing_ai/api/v1/assistant.py#L97), [`explain_campaign`](src/marketing_ai/api/v1/assistant.py#L103), [`inspect_metrics`](src/marketing_ai/api/v1/assistant.py#L115), [`list_recommendations`](src/marketing_ai/api/v1/assistant.py#L133), [`start_proposal`](src/marketing_ai/api/v1/assistant.py#L156), [`get_assistant_sender`](src/marketing_ai/api/v1/assistant.py#L186), [`store`](src/marketing_ai/api/v1/assistant.py#L197), [`get_thread_service`](src/marketing_ai/api/v1/assistant.py#L210), [`frame`](src/marketing_ai/api/v1/assistant.py#L216), [`events`](src/marketing_ai/api/v1/assistant.py#L234).
- **Imports locaux.** `api.dependencies`, `api.error_handlers`, `api.schemas.analytics`, `api.schemas.assistant`, `api.v1.analytics`, `api.v1.campaign_proposals`, `api.v1.recommendations`, `application.analytics.metrics`, `application.assistant.contracts`.
- **Tests b smiya related.** [assistant.spec.ts](frontend/tests/assistant.spec.ts).

#### [src/marketing_ai/api/v1/campaign_proposals.py](src/marketing_ai/api/v1/campaign_proposals.py)

- **Location.** `src/marketing_ai/api/v1` · 508 source lines.
- **Module docstring.** Authenticated seller-scoped campaign-proposal HTTP handlers.
- **Symbols.** [`get_draft_references`](src/marketing_ai/api/v1/campaign_proposals.py#L118), [`create_service`](src/marketing_ai/api/v1/campaign_proposals.py#L136), [`get_ai_generate_service`](src/marketing_ai/api/v1/campaign_proposals.py#L148), [`compose_ai_generate_service`](src/marketing_ai/api/v1/campaign_proposals.py#L163), [`request_approval_service`](src/marketing_ai/api/v1/campaign_proposals.py#L219), [`decide_approval_service`](src/marketing_ai/api/v1/campaign_proposals.py#L234), [`publish_service`](src/marketing_ai/api/v1/campaign_proposals.py#L251), [`execution_output`](src/marketing_ai/api/v1/campaign_proposals.py#L275), [`approval_output`](src/marketing_ai/api/v1/campaign_proposals.py#L294), [`get_service`](src/marketing_ai/api/v1/campaign_proposals.py#L311), [`list_service`](src/marketing_ai/api/v1/campaign_proposals.py#L317), [`output`](src/marketing_ai/api/v1/campaign_proposals.py#L324).
- **Imports locaux.** `ai.graphs.campaign_creation`, `ai.nodes.load_context`, `api.dependencies`, `api.schemas.approvals`, `api.schemas.campaign_proposals`, `api.schemas.executions`, `application.audit.service`, `application.campaigns.publish`, `application.proposals.create_draft`.
- **Tests b smiya related.** [test_campaign_proposals.py](tests/api/test_campaign_proposals.py).

#### [src/marketing_ai/api/v1/campaigns.py](src/marketing_ai/api/v1/campaigns.py)

- **Location.** `src/marketing_ai/api/v1` · 312 source lines.
- **Module docstring.** Thin authenticated seller campaign list/detail/action HTTP handlers.
- **Symbols.** [`CampaignActionRateLimitHook`](src/marketing_ai/api/v1/campaigns.py#L66), [`check`](src/marketing_ai/api/v1/campaigns.py#L67), [`check`](src/marketing_ai/api/v1/campaigns.py#L74), [`record`](src/marketing_ai/api/v1/campaigns.py#L83), [`get_list_campaigns_service`](src/marketing_ai/api/v1/campaigns.py#L116), [`get_campaign_service`](src/marketing_ai/api/v1/campaigns.py#L123), [`get_campaign_action_gateway`](src/marketing_ai/api/v1/campaigns.py#L129), [`get_campaign_action_audit`](src/marketing_ai/api/v1/campaigns.py#L138), [`get_campaign_action_rate_limiter`](src/marketing_ai/api/v1/campaigns.py#L144), [`get_pause_campaign_service`](src/marketing_ai/api/v1/campaigns.py#L151), [`get_resume_campaign_service`](src/marketing_ai/api/v1/campaigns.py#L167), [`list_campaigns`](src/marketing_ai/api/v1/campaigns.py#L202).
- **Imports locaux.** `api.dependencies`, `api.schemas.campaigns`, `application.audit.service`, `application.campaigns.get_campaign`, `application.campaigns.list_campaigns`, `application.campaigns.pause`, `application.campaigns.resume`, `core.config`, `core.errors`.
- **Tests b smiya related.** [test_campaigns.py](tests/api/test_campaigns.py).

#### [src/marketing_ai/api/v1/health.py](src/marketing_ai/api/v1/health.py)

- **Location.** `src/marketing_ai/api/v1` · 61 source lines.
- **Module docstring.** Dependency-free liveness; bounded readiness includes PostgreSQL from lifespan.
- **Symbols.** [`HealthResponse`](src/marketing_ai/api/v1/health.py#L18), [`live`](src/marketing_ai/api/v1/health.py#L24), [`run_probe`](src/marketing_ai/api/v1/health.py#L28), [`ready`](src/marketing_ai/api/v1/health.py#L47).
- **Imports locaux.** `api.dependencies`, `core.errors`.
- **Tests b smiya related.** [test_health.py](tests/api/test_health.py).

#### [src/marketing_ai/api/v1/meta_connections.py](src/marketing_ai/api/v1/meta_connections.py)

- **Location.** `src/marketing_ai/api/v1` · 190 source lines.
- **Module docstring.** Thin tenant-scoped Meta connection lifecycle HTTP handlers.
- **Symbols.** [`StartBody`](src/marketing_ai/api/v1/meta_connections.py#L45), [`ConnectionOut`](src/marketing_ai/api/v1/meta_connections.py#L50), [`get_token_vault`](src/marketing_ai/api/v1/meta_connections.py#L58), [`get_state_signer`](src/marketing_ai/api/v1/meta_connections.py#L66), [`get_connect_service`](src/marketing_ai/api/v1/meta_connections.py#L74), [`get_disconnect_service`](src/marketing_ai/api/v1/meta_connections.py#L87), [`get_list_service`](src/marketing_ai/api/v1/meta_connections.py#L94), [`get_meta_gateway`](src/marketing_ai/api/v1/meta_connections.py#L100), [`get_ad_accounts_service`](src/marketing_ai/api/v1/meta_connections.py#L109), [`get_campaign_insights_service`](src/marketing_ai/api/v1/meta_connections.py#L116), [`start`](src/marketing_ai/api/v1/meta_connections.py#L124), [`list_connections`](src/marketing_ai/api/v1/meta_connections.py#L142).
- **Imports locaux.** `api.dependencies`, `application.meta.connect`, `application.meta.disconnect`, `application.meta.get_campaign_insights`, `application.meta.list_ad_accounts`, `application.meta.list_connections`, `core.config`, `core.errors`, `domain.advertising.meta_gateway`.

#### [src/marketing_ai/api/v1/notifications.py](src/marketing_ai/api/v1/notifications.py)

- **Location.** `src/marketing_ai/api/v1` · 100 source lines.
- **Module docstring.** Thin seller dashboard feed endpoints; text is a controlled presentation mapping.
- **Symbols.** [`NotificationOut`](src/marketing_ai/api/v1/notifications.py#L38), [`NotificationListOut`](src/marketing_ai/api/v1/notifications.py#L47), [`output`](src/marketing_ai/api/v1/notifications.py#L52), [`get_notifications`](src/marketing_ai/api/v1/notifications.py#L56), [`list_notifications`](src/marketing_ai/api/v1/notifications.py#L66), [`read_notification`](src/marketing_ai/api/v1/notifications.py#L89).
- **Imports locaux.** `api.dependencies`, `application.notifications.service`, `core.config`, `domain.identity.permissions`, `domain.identity.principal`, `infrastructure.database.repositories.notifications`.
- **Tests b smiya related.** [test_notifications.py](tests/api/test_notifications.py).

#### [src/marketing_ai/api/v1/recommendations.py](src/marketing_ai/api/v1/recommendations.py)

- **Location.** `src/marketing_ai/api/v1` · 192 source lines.
- **Module docstring.** Authorized diagnosis creation/replay and owned recommendation reads.
- **Symbols.** [`analysis_policy`](src/marketing_ai/api/v1/recommendations.py#L62), [`analysis_limits`](src/marketing_ai/api/v1/recommendations.py#L78), [`get_analysis_service`](src/marketing_ai/api/v1/recommendations.py#L88), [`get_recommendation_list_service`](src/marketing_ai/api/v1/recommendations.py#L138), [`analyze`](src/marketing_ai/api/v1/recommendations.py#L146), [`list_recommendations`](src/marketing_ai/api/v1/recommendations.py#L175).
- **Imports locaux.** `ai.graphs.campaign_analysis`, `ai.graphs.campaign_creation`, `api.dependencies`, `api.schemas.recommendations`, `api.v1.analytics`, `application.analytics.metrics`, `application.recommendations.analyze_campaign`, `application.recommendations.context`, `application.recommendations.contracts`.
- **Tests b smiya related.** [test_recommendations.py](tests/api/test_recommendations.py).

#### [src/marketing_ai/api/v1/router.py](src/marketing_ai/api/v1/router.py)

- **Location.** `src/marketing_ai/api/v1` · 25 source lines.
- **Module docstring.** Compose health and tenant-scoped lifecycle routes.
- **Imports locaux.** `api.v1.admin`, `api.v1.analytics`, `api.v1.assistant`, `api.v1.campaign_proposals`, `api.v1.campaigns`, `api.v1.health`, `api.v1.meta_connections`, `api.v1.notifications`, `api.v1.recommendations`.

- [src/marketing_ai/application/__init__.py](src/marketing_ai/application/__init__.py) — package initializer, 1 lines.
- [src/marketing_ai/application/admin/__init__.py](src/marketing_ai/application/admin/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/admin/controls.py](src/marketing_ai/application/admin/controls.py)

- **Location.** `src/marketing_ai/application/admin` · 87 source lines.
- **Module docstring.** Strongly authorized global write control and a fail-closed mutation port.
- **Symbols.** [`ControlState`](src/marketing_ai/application/admin/controls.py#L14), [`WriteAuditContext`](src/marketing_ai/application/admin/controls.py#L21), [`WriteControl`](src/marketing_ai/application/admin/controls.py#L30), [`assert_allowed`](src/marketing_ai/application/admin/controls.py#L31), [`require_writes`](src/marketing_ai/application/admin/controls.py#L34), [`ControlStore`](src/marketing_ai/application/admin/controls.py#L42), [`get`](src/marketing_ai/application/admin/controls.py#L43), [`set`](src/marketing_ai/application/admin/controls.py#L45), [`authorize_admin`](src/marketing_ai/application/admin/controls.py#L56), [`AdminControls`](src/marketing_ai/application/admin/controls.py#L61), [`get`](src/marketing_ai/application/admin/controls.py#L65), [`set`](src/marketing_ai/application/admin/controls.py#L69).
- **Imports locaux.** `core.errors`, `domain.identity.permissions`, `domain.identity.principal`.

- [src/marketing_ai/application/analytics/__init__.py](src/marketing_ai/application/analytics/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/analytics/commerce.py](src/marketing_ai/application/analytics/commerce.py)

- **Location.** `src/marketing_ai/application/analytics` · 215 source lines.
- **Module docstring.** Snapshot trusted Orders aggregates without inventing campaign attribution.
- **Symbols.** [`CommerceBatch`](src/marketing_ai/application/analytics/commerce.py#L19), [`CommerceOutcomeReader`](src/marketing_ai/application/analytics/commerce.py#L33), [`get_campaign_outcomes`](src/marketing_ai/application/analytics/commerce.py#L34), [`CommerceSnapshotRepository`](src/marketing_ai/application/analytics/commerce.py#L44), [`get_campaign`](src/marketing_ai/application/analytics/commerce.py#L45), [`commerce_exists`](src/marketing_ai/application/analytics/commerce.py#L48), [`store_commerce`](src/marketing_ai/application/analytics/commerce.py#L51), [`configuration_version`](src/marketing_ai/application/analytics/commerce.py#L62), [`validate_batch`](src/marketing_ai/application/analytics/commerce.py#L78), [`SyncCommerceSnapshots`](src/marketing_ai/application/analytics/commerce.py#L151), [`execute`](src/marketing_ai/application/analytics/commerce.py#L170).
- **Imports locaux.** `application.analytics.metrics`, `core.errors`, `domain.advertising.analytics`.

#### [src/marketing_ai/application/analytics/metrics.py](src/marketing_ai/application/analytics/metrics.py)

- **Location.** `src/marketing_ai/application/analytics` · 388 source lines.
- **Module docstring.** Bounded tenant-scoped analytics over daily evidence, not cumulative bucket sums.
- **Symbols.** [`AnalyticsLimits`](src/marketing_ai/application/analytics/metrics.py#L26), [`AnalyticsWindow`](src/marketing_ai/application/analytics/metrics.py#L45), [`validate`](src/marketing_ai/application/analytics/metrics.py#L49), [`dates`](src/marketing_ai/application/analytics/metrics.py#L66), [`AnalyticsCampaign`](src/marketing_ai/application/analytics/metrics.py#L74), [`PerformanceObservation`](src/marketing_ai/application/analytics/metrics.py#L83), [`CommerceObservation`](src/marketing_ai/application/analytics/metrics.py#L96), [`AnalyticsEvidence`](src/marketing_ai/application/analytics/metrics.py#L109), [`AnalyticsRepository`](src/marketing_ai/application/analytics/metrics.py#L114), [`get_campaign`](src/marketing_ai/application/analytics/metrics.py#L115), [`list_campaigns`](src/marketing_ai/application/analytics/metrics.py#L118), [`load_observations`](src/marketing_ai/application/analytics/metrics.py#L121).
- **Imports locaux.** `application.analytics.profitability`, `core.errors`, `domain.advertising.analytics`.

#### [src/marketing_ai/application/analytics/profitability.py](src/marketing_ai/application/analytics/profitability.py)

- **Location.** `src/marketing_ai/application/analytics` · 16 source lines.
- **Module docstring.** Application-facing exact accounting contract; financial rules stay in Domain.
- **Imports locaux.** `domain.advertising.analytics`.
- **Tests b smiya related.** [test_profitability.py](tests/unit/analytics/test_profitability.py).

- [src/marketing_ai/application/assistant/__init__.py](src/marketing_ai/application/assistant/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/assistant/contracts.py](src/marketing_ai/application/assistant/contracts.py)

- **Location.** `src/marketing_ai/application/assistant` · 122 source lines.
- **Module docstring.** Bounded assistant records and unit-of-work port; SQL stays in Infrastructure.
- **Symbols.** [`AssistantLimits`](src/marketing_ai/application/assistant/contracts.py#L15), [`AssistantThread`](src/marketing_ai/application/assistant/contracts.py#L43), [`AssistantMessage`](src/marketing_ai/application/assistant/contracts.py#L50), [`AssistantOperation`](src/marketing_ai/application/assistant/contracts.py#L59), [`ThreadView`](src/marketing_ai/application/assistant/contracts.py#L70), [`AssistantRepository`](src/marketing_ai/application/assistant/contracts.py#L75), [`create_thread`](src/marketing_ai/application/assistant/contracts.py#L76), [`get_thread`](src/marketing_ai/application/assistant/contracts.py#L79), [`get_operation`](src/marketing_ai/application/assistant/contracts.py#L82), [`reserve`](src/marketing_ai/application/assistant/contracts.py#L85), [`finish`](src/marketing_ai/application/assistant/contracts.py#L99), [`AssistantTransaction`](src/marketing_ai/application/assistant/contracts.py#L112).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [src/marketing_ai/application/assistant/get_thread.py](src/marketing_ai/application/assistant/get_thread.py)

- **Location.** `src/marketing_ai/application/assistant` · 39 source lines.
- **Module docstring.** Seller-scoped reads/creation over a fresh unit of work; never model calls.
- **Symbols.** [`GetThread`](src/marketing_ai/application/assistant/get_thread.py#L15), [`create`](src/marketing_ai/application/assistant/get_thread.py#L19), [`execute`](src/marketing_ai/application/assistant/get_thread.py#L27), [`operation`](src/marketing_ai/application/assistant/get_thread.py#L33).
- **Imports locaux.** `application.assistant.contracts`.

#### [src/marketing_ai/application/assistant/router.py](src/marketing_ai/application/assistant/router.py)

- **Location.** `src/marketing_ai/application/assistant` · 115 source lines.
- **Module docstring.** Typed intent allowlist over existing application capabilities.
- **Symbols.** [`AssistantIntent`](src/marketing_ai/application/assistant/router.py#L19), [`AssistantCommand`](src/marketing_ai/application/assistant/router.py#L27), [`AssistantResult`](src/marketing_ai/application/assistant/router.py#L37), [`AssistantActions`](src/marketing_ai/application/assistant/router.py#L46), [`explain_campaign`](src/marketing_ai/application/assistant/router.py#L47), [`inspect_metrics`](src/marketing_ai/application/assistant/router.py#L48), [`list_recommendations`](src/marketing_ai/application/assistant/router.py#L51), [`start_proposal`](src/marketing_ai/application/assistant/router.py#L54), [`AssistantIntentRouter`](src/marketing_ai/application/assistant/router.py#L59), [`authorize`](src/marketing_ai/application/assistant/router.py#L64), [`execute`](src/marketing_ai/application/assistant/router.py#L90).
- **Imports locaux.** `application.proposals.generate_ai_proposal`, `core.errors`, `domain.identity.permissions`, `domain.identity.principal`.

#### [src/marketing_ai/application/assistant/send_message.py](src/marketing_ai/application/assistant/send_message.py)

- **Location.** `src/marketing_ai/application/assistant` · 185 source lines.
- **Module docstring.** Commit an idempotent receipt before bounded dispatch, independent of SSE.
- **Symbols.** [`SendMessage`](src/marketing_ai/application/assistant/send_message.py#L37), [`prepare`](src/marketing_ai/application/assistant/send_message.py#L44), [`close`](src/marketing_ai/application/assistant/send_message.py#L182).
- **Imports locaux.** `application.assistant.contracts`, `application.assistant.router`, `core.errors`, `core.telemetry`, `domain.identity.principal`.

- [src/marketing_ai/application/audit/__init__.py](src/marketing_ai/application/audit/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/audit/service.py](src/marketing_ai/application/audit/service.py)

- **Location.** `src/marketing_ai/application/audit` · 86 source lines.
- **Module docstring.** Typed append-only audit port; only safe state crosses the persistence boundary.
- **Symbols.** [`AuditSource`](src/marketing_ai/application/audit/service.py#L10), [`SafeState`](src/marketing_ai/application/audit/service.py#L17), [`as_dict`](src/marketing_ai/application/audit/service.py#L23), [`AuditEvent`](src/marketing_ai/application/audit/service.py#L28), [`AuditWriter`](src/marketing_ai/application/audit/service.py#L44), [`append`](src/marketing_ai/application/audit/service.py#L45), [`AuditService`](src/marketing_ai/application/audit/service.py#L48), [`record`](src/marketing_ai/application/audit/service.py#L54).

- [src/marketing_ai/application/campaigns/__init__.py](src/marketing_ai/application/campaigns/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/campaigns/get_campaign.py](src/marketing_ai/application/campaigns/get_campaign.py)

- **Location.** `src/marketing_ai/application/campaigns` · 32 source lines.
- **Module docstring.** Retrieve one safe seller-owned campaign view.
- **Symbols.** [`GetCampaign`](src/marketing_ai/application/campaigns/get_campaign.py#L22), [`execute`](src/marketing_ai/application/campaigns/get_campaign.py#L26).
- **Imports locaux.** `application.campaigns.list_campaigns`, `core.errors`.

#### [src/marketing_ai/application/campaigns/list_campaigns.py](src/marketing_ai/application/campaigns/list_campaigns.py)

- **Location.** `src/marketing_ai/application/campaigns` · 220 source lines.
- **Module docstring.** List safe, seller-scoped campaign views with deterministic cursor pagination.
- **Symbols.** [`CampaignBusinessStatus`](src/marketing_ai/application/campaigns/list_campaigns.py#L22), [`CampaignFilters`](src/marketing_ai/application/campaigns/list_campaigns.py#L35), [`CampaignReadRecord`](src/marketing_ai/application/campaigns/list_campaigns.py#L44), [`CampaignView`](src/marketing_ai/application/campaigns/list_campaigns.py#L60), [`CampaignPage`](src/marketing_ai/application/campaigns/list_campaigns.py#L74), [`CampaignPagination`](src/marketing_ai/application/campaigns/list_campaigns.py#L80), [`CampaignReadRepository`](src/marketing_ai/application/campaigns/list_campaigns.py#L95), [`get`](src/marketing_ai/application/campaigns/list_campaigns.py#L96), [`list`](src/marketing_ai/application/campaigns/list_campaigns.py#L98), [`campaign_view`](src/marketing_ai/application/campaigns/list_campaigns.py#L108), [`ListCampaigns`](src/marketing_ai/application/campaigns/list_campaigns.py#L152), [`execute`](src/marketing_ai/application/campaigns/list_campaigns.py#L157).
- **Imports locaux.** `core.errors`, `domain.advertising.enums`.

#### [src/marketing_ai/application/campaigns/pause.py](src/marketing_ai/application/campaigns/pause.py)

- **Location.** `src/marketing_ai/application/campaigns` · 345 source lines.
- **Module docstring.** Perform a seller-authorized, reconcilable Meta campaign status action.
- **Symbols.** [`CampaignActionDraft`](src/marketing_ai/application/campaigns/pause.py#L29), [`CampaignActionDraftRepository`](src/marketing_ai/application/campaigns/pause.py#L40), [`get`](src/marketing_ai/application/campaigns/pause.py#L41), [`set_publication_status`](src/marketing_ai/application/campaigns/pause.py#L45), [`CampaignActionExecutionRepository`](src/marketing_ai/application/campaigns/pause.py#L56), [`get_latest_for_campaign`](src/marketing_ai/application/campaigns/pause.py#L57), [`save`](src/marketing_ai/application/campaigns/pause.py#L61), [`CampaignActionConnection`](src/marketing_ai/application/campaigns/pause.py#L64), [`CampaignActionConnectionRepository`](src/marketing_ai/application/campaigns/pause.py#L68), [`get_connected_for_ad_account`](src/marketing_ai/application/campaigns/pause.py#L69), [`CampaignActionAuditHook`](src/marketing_ai/application/campaigns/pause.py#L74), [`record`](src/marketing_ai/application/campaigns/pause.py#L75).
- **Imports locaux.** `application.admin.controls`, `application.campaigns.list_campaigns`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`.

#### [src/marketing_ai/application/campaigns/publish.py](src/marketing_ai/application/campaigns/publish.py)

- **Location.** `src/marketing_ai/application/campaigns` · 476 source lines.
- **Module docstring.** Prepare, claim, and record one idempotent paused Meta campaign publication.
- **Symbols.** [`PublicationDraft`](src/marketing_ai/application/campaigns/publish.py#L37), [`PublicationDraftRepository`](src/marketing_ai/application/campaigns/publish.py#L51), [`get`](src/marketing_ai/application/campaigns/publish.py#L52), [`set_publication_status`](src/marketing_ai/application/campaigns/publish.py#L56), [`PublicationConnection`](src/marketing_ai/application/campaigns/publish.py#L67), [`PublicationConnectionRepository`](src/marketing_ai/application/campaigns/publish.py#L71), [`get_connected_for_ad_account`](src/marketing_ai/application/campaigns/publish.py#L72), [`PublicationPreparation`](src/marketing_ai/application/campaigns/publish.py#L78), [`PublicationClaim`](src/marketing_ai/application/campaigns/publish.py#L84), [`PublishCampaign`](src/marketing_ai/application/campaigns/publish.py#L89), [`prepare`](src/marketing_ai/application/campaigns/publish.py#L118), [`claim`](src/marketing_ai/application/campaigns/publish.py#L201).
- **Imports locaux.** `ai.schemas`, `application.admin.controls`, `application.proposals.request_approval`, `core.errors`, `core.telemetry`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `domain.advertising.policies`.

#### [src/marketing_ai/application/campaigns/reconcile.py](src/marketing_ai/application/campaigns/reconcile.py)

- **Location.** `src/marketing_ai/application/campaigns` · 541 source lines.
- **Module docstring.** Reconcile uncertain Meta campaign writes before any safe retry.
- **Symbols.** [`ReconciliationDraft`](src/marketing_ai/application/campaigns/reconcile.py#L40), [`ReconciliationDraftRepository`](src/marketing_ai/application/campaigns/reconcile.py#L54), [`get`](src/marketing_ai/application/campaigns/reconcile.py#L55), [`set_publication_status`](src/marketing_ai/application/campaigns/reconcile.py#L59), [`ReconciliationExecutionRepository`](src/marketing_ai/application/campaigns/reconcile.py#L70), [`get`](src/marketing_ai/application/campaigns/reconcile.py#L71), [`save`](src/marketing_ai/application/campaigns/reconcile.py#L75), [`ReconciliationConnection`](src/marketing_ai/application/campaigns/reconcile.py#L78), [`ReconciliationConnectionRepository`](src/marketing_ai/application/campaigns/reconcile.py#L82), [`get_connected_for_ad_account`](src/marketing_ai/application/campaigns/reconcile.py#L83), [`ReconciliationGateway`](src/marketing_ai/application/campaigns/reconcile.py#L88), [`find_paused_campaign`](src/marketing_ai/application/campaigns/reconcile.py#L89).
- **Imports locaux.** `ai.schemas`, `application.admin.controls`, `application.proposals.request_approval`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `domain.advertising.policies`, `domain.advertising.repositories`.

#### [src/marketing_ai/application/campaigns/resume.py](src/marketing_ai/application/campaigns/resume.py)

- **Location.** `src/marketing_ai/application/campaigns` · 15 source lines.
- **Module docstring.** Resume a seller-owned paused campaign through the deterministic P14 action core.
- **Symbols.** [`ResumeCampaign`](src/marketing_ai/application/campaigns/resume.py#L13).
- **Imports locaux.** `application.campaigns.pause`.

#### [src/marketing_ai/application/campaigns/sync_performance.py](src/marketing_ai/application/campaigns/sync_performance.py)

- **Location.** `src/marketing_ai/application/campaigns` · 156 source lines.
- **Module docstring.** Synchronize a seller-owned observation; PostgreSQL owns identity and persistence.
- **Symbols.** [`SyncTarget`](src/marketing_ai/application/campaigns/sync_performance.py#L21), [`PerformanceRepository`](src/marketing_ai/application/campaigns/sync_performance.py#L28), [`get_target`](src/marketing_ai/application/campaigns/sync_performance.py#L29), [`exists`](src/marketing_ai/application/campaigns/sync_performance.py#L30), [`store`](src/marketing_ai/application/campaigns/sync_performance.py#L31), [`PerformanceReader`](src/marketing_ai/application/campaigns/sync_performance.py#L41), [`read`](src/marketing_ai/application/campaigns/sync_performance.py#L42), [`SyncCoordination`](src/marketing_ai/application/campaigns/sync_performance.py#L47), [`lease`](src/marketing_ai/application/campaigns/sync_performance.py#L48), [`check_rate`](src/marketing_ai/application/campaigns/sync_performance.py#L51), [`performance_bucket`](src/marketing_ai/application/campaigns/sync_performance.py#L54), [`validate_sync_window`](src/marketing_ai/application/campaigns/sync_performance.py#L62).
- **Imports locaux.** `core.errors`, `domain.advertising.meta_gateway`.

- [src/marketing_ai/application/context/__init__.py](src/marketing_ai/application/context/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/context/product_context.py](src/marketing_ai/application/context/product_context.py)

- **Location.** `src/marketing_ai/application/context` · 156 source lines.
- **Module docstring.** Application service that aggregates read-only product advertising context.
- **Symbols.** [`ProductMetadata`](src/marketing_ai/application/context/product_context.py#L21), [`product_id`](src/marketing_ai/application/context/product_context.py#L23), [`seller_id`](src/marketing_ai/application/context/product_context.py#L26), [`name`](src/marketing_ai/application/context/product_context.py#L29), [`price_centimes`](src/marketing_ai/application/context/product_context.py#L32), [`gross_margin_pct`](src/marketing_ai/application/context/product_context.py#L35), [`InventoryMetadata`](src/marketing_ai/application/context/product_context.py#L38), [`product_id`](src/marketing_ai/application/context/product_context.py#L40), [`seller_id`](src/marketing_ai/application/context/product_context.py#L43), [`available_units`](src/marketing_ai/application/context/product_context.py#L46), [`warehouse_count`](src/marketing_ai/application/context/product_context.py#L49), [`OrderOutcomeMetadata`](src/marketing_ai/application/context/product_context.py#L52).
- **Imports locaux.** `core.errors`.

- [src/marketing_ai/application/identity/__init__.py](src/marketing_ai/application/identity/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/identity/authorization.py](src/marketing_ai/application/identity/authorization.py)

- **Location.** `src/marketing_ai/application/identity` · 45 source lines.
- **Module docstring.** Authorization decisions and seller-scoped lookup conventions.
- **Symbols.** [`SellerScopedLookup`](src/marketing_ai/application/identity/authorization.py#L19), [`get_for_seller`](src/marketing_ai/application/identity/authorization.py#L22), [`authorize`](src/marketing_ai/application/identity/authorization.py#L27), [`seller_context`](src/marketing_ai/application/identity/authorization.py#L34), [`get_owned_resource`](src/marketing_ai/application/identity/authorization.py#L38).
- **Imports locaux.** `core.errors`, `domain.identity.permissions`, `domain.identity.principal`.

- [src/marketing_ai/application/meta/__init__.py](src/marketing_ai/application/meta/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/meta/connect.py](src/marketing_ai/application/meta/connect.py)

- **Location.** `src/marketing_ai/application/meta` · 114 source lines.
- **Module docstring.** Server-side start/complete lifecycle for a seller-scoped Meta connection.
- **Symbols.** [`digest`](src/marketing_ai/application/meta/connect.py#L18), [`StartedConnection`](src/marketing_ai/application/meta/connect.py#L23), [`ConnectMeta`](src/marketing_ai/application/meta/connect.py#L28), [`start`](src/marketing_ai/application/meta/connect.py#L42), [`complete`](src/marketing_ai/application/meta/connect.py#L66).
- **Imports locaux.** `core.errors`, `infrastructure.crypto.token_vault`, `infrastructure.database.models.meta`, `infrastructure.database.repositories.meta_connections`.

#### [src/marketing_ai/application/meta/disconnect.py](src/marketing_ai/application/meta/disconnect.py)

- **Location.** `src/marketing_ai/application/meta` · 42 source lines.
- **Module docstring.** Immediate local revocation before best-effort credential-vault revocation.
- **Symbols.** [`DisconnectMeta`](src/marketing_ai/application/meta/disconnect.py#L15), [`revoke_local`](src/marketing_ai/application/meta/disconnect.py#L20), [`revoke_credential`](src/marketing_ai/application/meta/disconnect.py#L32), [`execute`](src/marketing_ai/application/meta/disconnect.py#L39).
- **Imports locaux.** `core.errors`, `infrastructure.crypto.token_vault`, `infrastructure.database.repositories.meta_connections`.

#### [src/marketing_ai/application/meta/get_campaign_insights.py](src/marketing_ai/application/meta/get_campaign_insights.py)

- **Location.** `src/marketing_ai/application/meta` · 45 source lines.
- **Module docstring.** Read campaign insights only through a seller's connected account.
- **Symbols.** [`GetCampaignInsights`](src/marketing_ai/application/meta/get_campaign_insights.py#L13), [`execute`](src/marketing_ai/application/meta/get_campaign_insights.py#L18).
- **Imports locaux.** `application.meta.list_ad_accounts`, `core.errors`, `domain.advertising.meta_gateway`.

#### [src/marketing_ai/application/meta/list_ad_accounts.py](src/marketing_ai/application/meta/list_ad_accounts.py)

- **Location.** `src/marketing_ai/application/meta` · 43 source lines.
- **Module docstring.** List accounts accessible through every connected seller Meta credential.
- **Symbols.** [`ConnectionReader`](src/marketing_ai/application/meta/list_ad_accounts.py#L12), [`list`](src/marketing_ai/application/meta/list_ad_accounts.py#L13), [`credential_references`](src/marketing_ai/application/meta/list_ad_accounts.py#L16), [`ListAdAccounts`](src/marketing_ai/application/meta/list_ad_accounts.py#L28), [`execute`](src/marketing_ai/application/meta/list_ad_accounts.py#L33).
- **Imports locaux.** `core.errors`, `domain.advertising.meta_gateway`.

#### [src/marketing_ai/application/meta/list_connections.py](src/marketing_ai/application/meta/list_connections.py)

- **Location.** `src/marketing_ai/application/meta` · 33 source lines.
- **Module docstring.** Safe tenant-scoped Meta connection projections.
- **Symbols.** [`MetaConnectionSummary`](src/marketing_ai/application/meta/list_connections.py#L15), [`ListMetaConnections`](src/marketing_ai/application/meta/list_connections.py#L23), [`execute`](src/marketing_ai/application/meta/list_connections.py#L27).
- **Imports locaux.** `infrastructure.database.repositories.meta_connections`.

- [src/marketing_ai/application/notifications/__init__.py](src/marketing_ai/application/notifications/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/notifications/service.py](src/marketing_ai/application/notifications/service.py)

- **Location.** `src/marketing_ai/application/notifications` · 96 source lines.
- **Module docstring.** Seller-owned notification feed, bounded pagination and idempotent acknowledgement.
- **Symbols.** [`NotificationKind`](src/marketing_ai/application/notifications/service.py#L12), [`Notification`](src/marketing_ai/application/notifications/service.py#L22), [`NotificationPage`](src/marketing_ai/application/notifications/service.py#L31), [`NotificationStore`](src/marketing_ai/application/notifications/service.py#L36), [`refresh`](src/marketing_ai/application/notifications/service.py#L37), [`list`](src/marketing_ai/application/notifications/service.py#L38), [`acknowledge`](src/marketing_ai/application/notifications/service.py#L46), [`Notifications`](src/marketing_ai/application/notifications/service.py#L55), [`list`](src/marketing_ai/application/notifications/service.py#L65), [`acknowledge`](src/marketing_ai/application/notifications/service.py#L88).
- **Imports locaux.** `core.errors`.

#### [src/marketing_ai/application/proposals/create_draft.py](src/marketing_ai/application/proposals/create_draft.py)

- **Location.** `src/marketing_ai/application/proposals` · 171 source lines.
- **Module docstring.** Create validated seller-scoped campaign proposals without publishing them.
- **Symbols.** [`DraftReferenceValidator`](src/marketing_ai/application/proposals/create_draft.py#L25), [`validate`](src/marketing_ai/application/proposals/create_draft.py#L28), [`DraftProposalLimits`](src/marketing_ai/application/proposals/create_draft.py#L34), [`CreateDraftCommand`](src/marketing_ai/application/proposals/create_draft.py#L58), [`CreateDraftResult`](src/marketing_ai/application/proposals/create_draft.py#L69), [`CreateDraft`](src/marketing_ai/application/proposals/create_draft.py#L115), [`execute`](src/marketing_ai/application/proposals/create_draft.py#L127).
- **Imports locaux.** `core.errors`, `domain.advertising.repositories`.
- **Tests b smiya related.** [test_create_draft.py](tests/unit/proposals/test_create_draft.py).

#### [src/marketing_ai/application/proposals/decide_approval.py](src/marketing_ai/application/proposals/decide_approval.py)

- **Location.** `src/marketing_ai/application/proposals` · 120 source lines.
- **Module docstring.** Revalidate exact payload and record one idempotent human approval decision.
- **Symbols.** [`ApprovalDecisionResult`](src/marketing_ai/application/proposals/decide_approval.py#L22), [`DecideApproval`](src/marketing_ai/application/proposals/decide_approval.py#L27), [`execute`](src/marketing_ai/application/proposals/decide_approval.py#L42).
- **Imports locaux.** `application.audit.service`, `application.proposals.request_approval`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.repositories`, `domain.advertising.services`.

#### [src/marketing_ai/application/proposals/generate_ai_proposal.py](src/marketing_ai/application/proposals/generate_ai_proposal.py)

- **Location.** `src/marketing_ai/application/proposals` · 209 source lines.
- **Module docstring.** Coordinate one bounded AI strategy run; the result remains an unpublished draft.
- **Symbols.** [`AiProposalRepository`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L26), [`ai_usage_for_day`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L27), [`AiGenerationLimits`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L31), [`GenerateAiProposalCommand`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L55), [`GenerateAiProposal`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L92), [`execute`](src/marketing_ai/application/proposals/generate_ai_proposal.py#L107).
- **Imports locaux.** `ai.graphs.campaign_creation`, `ai.schemas`, `application.proposals.create_draft`, `core.errors`, `core.telemetry`, `domain.advertising.enums`, `domain.advertising.repositories`, `infrastructure.llm.provider`.

#### [src/marketing_ai/application/proposals/get_draft.py](src/marketing_ai/application/proposals/get_draft.py)

- **Location.** `src/marketing_ai/application/proposals` · 20 source lines.
- **Module docstring.** Retrieve one campaign proposal only within its verified seller boundary.
- **Symbols.** [`GetDraft`](src/marketing_ai/application/proposals/get_draft.py#L12), [`execute`](src/marketing_ai/application/proposals/get_draft.py#L16).
- **Imports locaux.** `core.errors`, `domain.advertising.repositories`.

#### [src/marketing_ai/application/proposals/list_drafts.py](src/marketing_ai/application/proposals/list_drafts.py)

- **Location.** `src/marketing_ai/application/proposals` · 48 source lines.
- **Module docstring.** List seller-owned campaign proposals with configuration-backed cursor limits.
- **Symbols.** [`ProposalPagination`](src/marketing_ai/application/proposals/list_drafts.py#L14), [`ListDrafts`](src/marketing_ai/application/proposals/list_drafts.py#L29), [`execute`](src/marketing_ai/application/proposals/list_drafts.py#L36).
- **Imports locaux.** `core.errors`, `domain.advertising.repositories`.

#### [src/marketing_ai/application/proposals/reference_validation.py](src/marketing_ai/application/proposals/reference_validation.py)

- **Location.** `src/marketing_ai/application/proposals` · 66 source lines.
- **Module docstring.** Compose seller-scoped read ports to validate draft references before persistence.
- **Symbols.** [`AdAccountLink`](src/marketing_ai/application/proposals/reference_validation.py#L16), [`AdAccountLinkReader`](src/marketing_ai/application/proposals/reference_validation.py#L22), [`get_active_ad_account`](src/marketing_ai/application/proposals/reference_validation.py#L23), [`DraftReferences`](src/marketing_ai/application/proposals/reference_validation.py#L28), [`validate`](src/marketing_ai/application/proposals/reference_validation.py#L44).
- **Imports locaux.** `application.context.product_context`, `core.errors`.

#### [src/marketing_ai/application/proposals/request_approval.py](src/marketing_ai/application/proposals/request_approval.py)

- **Location.** `src/marketing_ai/application/proposals` · 229 source lines.
- **Module docstring.** Validate a proposal deterministically and persist an exact-payload approval request.
- **Symbols.** [`ApprovalContextLoader`](src/marketing_ai/application/proposals/request_approval.py#L36), [`load`](src/marketing_ai/application/proposals/request_approval.py#L37), [`ApprovalProposalRepository`](src/marketing_ai/application/proposals/request_approval.py#L40), [`get`](src/marketing_ai/application/proposals/request_approval.py#L41), [`reserved_budget_centimes`](src/marketing_ai/application/proposals/request_approval.py#L43), [`set_approval_status`](src/marketing_ai/application/proposals/request_approval.py#L47), [`material_execution_payload`](src/marketing_ai/application/proposals/request_approval.py#L65), [`ProposalApprovalPolicy`](src/marketing_ai/application/proposals/request_approval.py#L80), [`expires_at`](src/marketing_ai/application/proposals/request_approval.py#L96), [`validate`](src/marketing_ai/application/proposals/request_approval.py#L99), [`ApprovalRequestResult`](src/marketing_ai/application/proposals/request_approval.py#L161), [`RequestApproval`](src/marketing_ai/application/proposals/request_approval.py#L166).
- **Imports locaux.** `ai.schemas`, `application.proposals.create_draft`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.repositories`, `domain.advertising.value_objects`.

- [src/marketing_ai/application/recommendations/__init__.py](src/marketing_ai/application/recommendations/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/application/recommendations/analyze_campaign.py](src/marketing_ai/application/recommendations/analyze_campaign.py)

- **Location.** `src/marketing_ai/application/recommendations` · 182 source lines.
- **Module docstring.** Coordinate authorized, idempotent advisory diagnosis and durable AI usage.
- **Symbols.** [`AnalyzeCampaign`](src/marketing_ai/application/recommendations/analyze_campaign.py#L31), [`execute`](src/marketing_ai/application/recommendations/analyze_campaign.py#L53), [`fail`](src/marketing_ai/application/recommendations/analyze_campaign.py#L153), [`replay`](src/marketing_ai/application/recommendations/analyze_campaign.py#L175).
- **Imports locaux.** `ai.graphs.campaign_analysis`, `ai.nodes.analyze_performance`, `application.analytics.metrics`, `application.recommendations.contracts`, `core.errors`, `core.telemetry`.

#### [src/marketing_ai/application/recommendations/context.py](src/marketing_ai/application/recommendations/context.py)

- **Location.** `src/marketing_ai/application/recommendations` · 114 source lines.
- **Module docstring.** Load P16 calculations and minimal current commerce facts within seller scope.
- **Symbols.** [`CampaignMetricsContext`](src/marketing_ai/application/recommendations/context.py#L22), [`load`](src/marketing_ai/application/recommendations/context.py#L38).
- **Imports locaux.** `application.analytics.metrics`, `application.recommendations.contracts`, `core.errors`, `domain.advertising.analytics`, `domain.advertising.diagnosis`.

#### [src/marketing_ai/application/recommendations/contracts.py](src/marketing_ai/application/recommendations/contracts.py)

- **Location.** `src/marketing_ai/application/recommendations` · 107 source lines.
- **Module docstring.** Narrow authorized context, ledger and transaction interfaces for diagnosis.
- **Symbols.** [`AnalysisLimits`](src/marketing_ai/application/recommendations/contracts.py#L22), [`AnalysisRun`](src/marketing_ai/application/recommendations/contracts.py#L38), [`AnalysisContextReader`](src/marketing_ai/application/recommendations/contracts.py#L59), [`load`](src/marketing_ai/application/recommendations/contracts.py#L60), [`AnalysisProductReader`](src/marketing_ai/application/recommendations/contracts.py#L65), [`read`](src/marketing_ai/application/recommendations/contracts.py#L66), [`AnalysisTransaction`](src/marketing_ai/application/recommendations/contracts.py#L69), [`commit`](src/marketing_ai/application/recommendations/contracts.py#L70), [`rollback`](src/marketing_ai/application/recommendations/contracts.py#L71), [`RecommendationRepository`](src/marketing_ai/application/recommendations/contracts.py#L74), [`campaign_facts`](src/marketing_ai/application/recommendations/contracts.py#L75), [`by_key`](src/marketing_ai/application/recommendations/contracts.py#L78).
- **Imports locaux.** `ai.analysis_schemas`, `application.analytics.metrics`, `domain.advertising.diagnosis`.
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [src/marketing_ai/application/recommendations/list_recommendations.py](src/marketing_ai/application/recommendations/list_recommendations.py)

- **Location.** `src/marketing_ai/application/recommendations` · 52 source lines.
- **Module docstring.** Bounded keyset reads of persisted owned advisory diagnoses, never actions.
- **Symbols.** [`RecommendationPage`](src/marketing_ai/application/recommendations/list_recommendations.py#L15), [`ListRecommendations`](src/marketing_ai/application/recommendations/list_recommendations.py#L20), [`execute`](src/marketing_ai/application/recommendations/list_recommendations.py#L24).
- **Imports locaux.** `application.recommendations.contracts`, `core.errors`.

- [src/marketing_ai/core/__init__.py](src/marketing_ai/core/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/core/config.py](src/marketing_ai/core/config.py)

- **Location.** `src/marketing_ai/core` · 658 source lines.
- **Module docstring.** Typed centralized settings; no dependency connections or business operations.
- **Symbols.** [`Settings`](src/marketing_ai/core/config.py#L37), [`normalize_optional_telemetry`](src/marketing_ai/core/config.py#L226), [`validate_multiprocess_directory`](src/marketing_ai/core/config.py#L231), [`nonblank_telemetry_secret`](src/marketing_ai/core/config.py#L249), [`validate_observability`](src/marketing_ai/core/config.py#L258), [`normalize_optional_worker_configuration`](src/marketing_ai/core/config.py#L387), [`validate_database_url`](src/marketing_ai/core/config.py#L392), [`reject_blank_identity_text`](src/marketing_ai/core/config.py#L408), [`normalize_blank_meta_mcp_url`](src/marketing_ai/core/config.py#L432), [`validate_internal_service_base_url`](src/marketing_ai/core/config.py#L443), [`validate_storage_hosts`](src/marketing_ai/core/config.py#L467), [`decode_cors_origins`](src/marketing_ai/core/config.py#L476).
- **Imports locaux.** `security.ssrf`.
- **Tests b smiya related.** [test_config.py](tests/unit/core/test_config.py).

#### [src/marketing_ai/core/errors.py](src/marketing_ai/core/errors.py)

- **Location.** `src/marketing_ai/core` · 62 source lines.
- **Module docstring.** Framework-independent error vocabulary; presentation translates to HTTP.
- **Symbols.** [`ErrorCode`](src/marketing_ai/core/errors.py#L12), [`ErrorLocation`](src/marketing_ai/core/errors.py#L31), [`ErrorReason`](src/marketing_ai/core/errors.py#L40), [`ErrorDetail`](src/marketing_ai/core/errors.py#L46), [`ApplicationError`](src/marketing_ai/core/errors.py#L51).

#### [src/marketing_ai/core/logging.py](src/marketing_ai/core/logging.py)

- **Location.** `src/marketing_ai/core` · 122 source lines.
- **Module docstring.** Allowlisted runtime events and per-request context; no raw payload logging.
- **Symbols.** [`SafeFormatter`](src/marketing_ai/core/logging.py#L56), [`format`](src/marketing_ai/core/logging.py#L61), [`configure_logging`](src/marketing_ai/core/logging.py#L111).
- **Tests b smiya related.** [test_logging.py](tests/unit/core/test_logging.py).

#### [src/marketing_ai/core/security.py](src/marketing_ai/core/security.py)

- **Location.** `src/marketing_ai/core` · 166 source lines.
- **Module docstring.** Replaceable verification adapter for signed Maroc Affiliate identities.
- **Symbols.** [`IdentityVerificationError`](src/marketing_ai/core/security.py#L24), [`IdentityVerifier`](src/marketing_ai/core/security.py#L28), [`verify`](src/marketing_ai/core/security.py#L31), [`HmacSha256IdentityVerifier`](src/marketing_ai/core/security.py#L89), [`verify`](src/marketing_ai/core/security.py#L107).
- **Imports locaux.** `domain.identity.permissions`, `domain.identity.principal`.

#### [src/marketing_ai/core/telemetry.py](src/marketing_ai/core/telemetry.py)

- **Location.** `src/marketing_ai/core` · 451 source lines.
- **Module docstring.** Explicit private tracing and scrubbed error export for runtime composition.
- **Symbols.** [`ErrorTracker`](src/marketing_ai/core/telemetry.py#L59), [`capture`](src/marketing_ai/core/telemetry.py#L60), [`close`](src/marketing_ai/core/telemetry.py#L61), [`canonical_uuid`](src/marketing_ai/core/telemetry.py#L64), [`scrub_event`](src/marketing_ai/core/telemetry.py#L74), [`SentryErrorTracker`](src/marketing_ai/core/telemetry.py#L109), [`capture`](src/marketing_ai/core/telemetry.py#L136), [`close`](src/marketing_ai/core/telemetry.py#L153), [`safe_attributes`](src/marketing_ai/core/telemetry.py#L157), [`clean_span_context`](src/marketing_ai/core/telemetry.py#L169), [`SafeSpanExporter`](src/marketing_ai/core/telemetry.py#L177), [`export`](src/marketing_ai/core/telemetry.py#L183).
- **Imports locaux.** `core.config`, `core.errors`, `core.logging`, `observability.metrics`.

- [src/marketing_ai/domain/__init__.py](src/marketing_ai/domain/__init__.py) — package initializer, 1 lines.
- [src/marketing_ai/domain/advertising/__init__.py](src/marketing_ai/domain/advertising/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/domain/advertising/analytics.py](src/marketing_ai/domain/advertising/analytics.py)

- **Location.** `src/marketing_ai/domain/advertising` · 302 source lines.
- **Module docstring.** Exact commerce accounting and explicit metric availability, without I/O.
- **Symbols.** [`MetricStatus`](src/marketing_ai/domain/advertising/analytics.py#L14), [`MetricReason`](src/marketing_ai/domain/advertising/analytics.py#L20), [`Metric`](src/marketing_ai/domain/advertising/analytics.py#L39), [`CommerceDay`](src/marketing_ai/domain/advertising/analytics.py#L47), [`ProfitabilityMetrics`](src/marketing_ai/domain/advertising/analytics.py#L92), [`unavailable`](src/marketing_ai/domain/advertising/analytics.py#L105), [`ratio`](src/marketing_ai/domain/advertising/analytics.py#L109), [`CommerceEvidence`](src/marketing_ai/domain/advertising/analytics.py#L125), [`sum_known`](src/marketing_ai/domain/advertising/analytics.py#L130), [`calculate_profitability`](src/marketing_ai/domain/advertising/analytics.py#L139), [`rate`](src/marketing_ai/domain/advertising/analytics.py#L281).
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/domain/advertising/diagnosis.py](src/marketing_ai/domain/advertising/diagnosis.py)

- **Location.** `src/marketing_ai/domain/advertising` · 389 source lines.
- **Module docstring.** Grounded diagnosis facts and advisory policy, independent of AI/HTTP/SQL.
- **Symbols.** [`DiagnosisSignal`](src/marketing_ai/domain/advertising/diagnosis.py#L18), [`RecommendationType`](src/marketing_ai/domain/advertising/diagnosis.py#L29), [`Confidence`](src/marketing_ai/domain/advertising/diagnosis.py#L39), [`DiagnosisPolicy`](src/marketing_ai/domain/advertising/diagnosis.py#L68), [`CampaignDiagnosisFacts`](src/marketing_ai/domain/advertising/diagnosis.py#L117), [`ProductDiagnosisFacts`](src/marketing_ai/domain/advertising/diagnosis.py#L151), [`DiagnosisContext`](src/marketing_ai/domain/advertising/diagnosis.py#L169), [`metric`](src/marketing_ai/domain/advertising/diagnosis.py#L214), [`value`](src/marketing_ai/domain/advertising/diagnosis.py#L217), [`canonical_evidence`](src/marketing_ai/domain/advertising/diagnosis.py#L221), [`digest`](src/marketing_ai/domain/advertising/diagnosis.py#L224), [`evidence_value`](src/marketing_ai/domain/advertising/diagnosis.py#L235).
- **Imports locaux.** `domain.advertising.analytics`.

#### [src/marketing_ai/domain/advertising/entities.py](src/marketing_ai/domain/advertising/entities.py)

- **Location.** `src/marketing_ai/domain/advertising` · 380 source lines.
- **Module docstring.** Immutable seller-scoped advertising entities.
- **Symbols.** [`MetaConnection`](src/marketing_ai/domain/advertising/entities.py#L48), [`AdAccountLink`](src/marketing_ai/domain/advertising/entities.py#L62), [`SellerMarketingProfile`](src/marketing_ai/domain/advertising/entities.py#L78), [`CampaignDraft`](src/marketing_ai/domain/advertising/entities.py#L96), [`ApprovalRequest`](src/marketing_ai/domain/advertising/entities.py#L134), [`from_persistence`](src/marketing_ai/domain/advertising/entities.py#L170), [`CampaignExecution`](src/marketing_ai/domain/advertising/entities.py#L249), [`PerformanceSnapshot`](src/marketing_ai/domain/advertising/entities.py#L298), [`Recommendation`](src/marketing_ai/domain/advertising/entities.py#L323), [`IdempotencyRecord`](src/marketing_ai/domain/advertising/entities.py#L339), [`AuditEvent`](src/marketing_ai/domain/advertising/entities.py#L365).
- **Imports locaux.** `domain.advertising.enums`, `domain.advertising.value_objects`.

#### [src/marketing_ai/domain/advertising/enums.py](src/marketing_ai/domain/advertising/enums.py)

- **Location.** `src/marketing_ai/domain/advertising` · 108 source lines.
- **Module docstring.** Stable advertising-domain vocabulary and errors.
- **Symbols.** [`CampaignState`](src/marketing_ai/domain/advertising/enums.py#L13), [`CampaignTrigger`](src/marketing_ai/domain/advertising/enums.py#L25), [`ApprovalStatus`](src/marketing_ai/domain/advertising/enums.py#L38), [`ExecutionStatus`](src/marketing_ai/domain/advertising/enums.py#L45), [`ExternalFailureCategory`](src/marketing_ai/domain/advertising/enums.py#L53), [`CampaignObjective`](src/marketing_ai/domain/advertising/enums.py#L64), [`CallToAction`](src/marketing_ai/domain/advertising/enums.py#L70), [`PolicyReasonCode`](src/marketing_ai/domain/advertising/enums.py#L76), [`DomainErrorCode`](src/marketing_ai/domain/advertising/enums.py#L95), [`DomainError`](src/marketing_ai/domain/advertising/enums.py#L103).

#### [src/marketing_ai/domain/advertising/meta_gateway.py](src/marketing_ai/domain/advertising/meta_gateway.py)

- **Location.** `src/marketing_ai/domain/advertising` · 131 source lines.
- **Module docstring.** Typed, allowlisted Meta Ads gateway operations.
- **Symbols.** [`MetaAdAccount`](src/marketing_ai/domain/advertising/meta_gateway.py#L12), [`MetaCampaignInsights`](src/marketing_ai/domain/advertising/meta_gateway.py#L20), [`MetaPausedCampaignRequest`](src/marketing_ai/domain/advertising/meta_gateway.py#L34), [`MetaPausedCampaign`](src/marketing_ai/domain/advertising/meta_gateway.py#L49), [`is_complete_paused`](src/marketing_ai/domain/advertising/meta_gateway.py#L58), [`MetaCampaignStatus`](src/marketing_ai/domain/advertising/meta_gateway.py#L70), [`MetaAdsGateway`](src/marketing_ai/domain/advertising/meta_gateway.py#L78), [`list_ad_accounts`](src/marketing_ai/domain/advertising/meta_gateway.py#L81), [`get_campaign_insights`](src/marketing_ai/domain/advertising/meta_gateway.py#L85), [`find_paused_campaign`](src/marketing_ai/domain/advertising/meta_gateway.py#L96), [`create_paused_campaign`](src/marketing_ai/domain/advertising/meta_gateway.py#L105), [`pause_campaign`](src/marketing_ai/domain/advertising/meta_gateway.py#L113).

#### [src/marketing_ai/domain/advertising/policies.py](src/marketing_ai/domain/advertising/policies.py)

- **Location.** `src/marketing_ai/domain/advertising` · 332 source lines.
- **Module docstring.** Deterministic seller-scoped advertising policies.
- **Symbols.** [`AdvertisingPolicyConfig`](src/marketing_ai/domain/advertising/policies.py#L32), [`ProductEligibilityInput`](src/marketing_ai/domain/advertising/policies.py#L98), [`PolicyDecision`](src/marketing_ai/domain/advertising/policies.py#L133), [`stock_eligibility`](src/marketing_ai/domain/advertising/policies.py#L163), [`gross_margin_eligibility`](src/marketing_ai/domain/advertising/policies.py#L171), [`cancellation_rate_eligibility`](src/marketing_ai/domain/advertising/policies.py#L179), [`return_rate_eligibility`](src/marketing_ai/domain/advertising/policies.py#L192), [`product_eligibility`](src/marketing_ai/domain/advertising/policies.py#L205), [`validate_daily_budget`](src/marketing_ai/domain/advertising/policies.py#L217), [`validate_stock_before_publish`](src/marketing_ai/domain/advertising/policies.py#L246), [`require_seller_ownership`](src/marketing_ai/domain/advertising/policies.py#L258), [`validate_objective_cta`](src/marketing_ai/domain/advertising/policies.py#L267).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.value_objects`.
- **Tests b smiya related.** [test_policies.py](tests/unit/domain/test_policies.py).

#### [src/marketing_ai/domain/advertising/repositories.py](src/marketing_ai/domain/advertising/repositories.py)

- **Location.** `src/marketing_ai/domain/advertising` · 169 source lines.
- **Module docstring.** Seller-scoped persistence ports for advertising aggregates.
- **Symbols.** [`SellerMarketingProfileRepository`](src/marketing_ai/domain/advertising/repositories.py#L30), [`get`](src/marketing_ai/domain/advertising/repositories.py#L31), [`CampaignDraftRepository`](src/marketing_ai/domain/advertising/repositories.py#L34), [`get`](src/marketing_ai/domain/advertising/repositories.py#L35), [`save`](src/marketing_ai/domain/advertising/repositories.py#L37), [`ApprovalRequestCreation`](src/marketing_ai/domain/advertising/repositories.py#L41), [`ApprovalRequestRepository`](src/marketing_ai/domain/advertising/repositories.py#L46), [`get`](src/marketing_ai/domain/advertising/repositories.py#L47), [`get_for_payload`](src/marketing_ai/domain/advertising/repositories.py#L51), [`create`](src/marketing_ai/domain/advertising/repositories.py#L60), [`save`](src/marketing_ai/domain/advertising/repositories.py#L62), [`CampaignExecutionRepository`](src/marketing_ai/domain/advertising/repositories.py#L65).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.value_objects`.

#### [src/marketing_ai/domain/advertising/services.py](src/marketing_ai/domain/advertising/services.py)

- **Location.** `src/marketing_ai/domain/advertising` · 109 source lines.
- **Module docstring.** Campaign lifecycle transition and approval-construction services.
- **Symbols.** [`transition_campaign`](src/marketing_ai/domain/advertising/services.py#L55), [`create_approval_request`](src/marketing_ai/domain/advertising/services.py#L69), [`approve_approval_request`](src/marketing_ai/domain/advertising/services.py#L97), [`decide_approval_request`](src/marketing_ai/domain/advertising/services.py#L103).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`.

#### [src/marketing_ai/domain/advertising/value_objects.py](src/marketing_ai/domain/advertising/value_objects.py)

- **Location.** `src/marketing_ai/domain/advertising` · 92 source lines.
- **Module docstring.** Immutable decimal-safe advertising value objects.
- **Symbols.** [`Money`](src/marketing_ai/domain/advertising/value_objects.py#L22), [`from_decimal`](src/marketing_ai/domain/advertising/value_objects.py#L37), [`as_decimal`](src/marketing_ai/domain/advertising/value_objects.py#L51), [`DailyBudget`](src/marketing_ai/domain/advertising/value_objects.py#L56), [`PayloadHash`](src/marketing_ai/domain/advertising/value_objects.py#L69), [`from_canonical_bytes`](src/marketing_ai/domain/advertising/value_objects.py#L87).
- **Imports locaux.** `domain.advertising.enums`.

- [src/marketing_ai/domain/identity/__init__.py](src/marketing_ai/domain/identity/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/domain/identity/permissions.py](src/marketing_ai/domain/identity/permissions.py)

- **Location.** `src/marketing_ai/domain/identity` · 40 source lines.
- **Module docstring.** Authorization vocabulary and role-to-permission mapping.
- **Symbols.** [`Permission`](src/marketing_ai/domain/identity/permissions.py#L11), [`Role`](src/marketing_ai/domain/identity/permissions.py#L18), [`permissions_for_roles`](src/marketing_ai/domain/identity/permissions.py#L33).
- **Tests b smiya related.** [test_permissions.py](tests/unit/identity/test_permissions.py).

#### [src/marketing_ai/domain/identity/principal.py](src/marketing_ai/domain/identity/principal.py)

- **Location.** `src/marketing_ai/domain/identity` · 58 source lines.
- **Module docstring.** Framework-independent authenticated identity and seller context.
- **Symbols.** [`Principal`](src/marketing_ai/domain/identity/principal.py#L15), [`has_permission`](src/marketing_ai/domain/identity/principal.py#L37), [`SellerContext`](src/marketing_ai/domain/identity/principal.py#L45), [`from_principal`](src/marketing_ai/domain/identity/principal.py#L55).
- **Imports locaux.** `domain.identity.permissions`.

- [src/marketing_ai/infrastructure/__init__.py](src/marketing_ai/infrastructure/__init__.py) — package initializer, 1 lines.
- [src/marketing_ai/infrastructure/crypto/__init__.py](src/marketing_ai/infrastructure/crypto/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/crypto/token_vault.py](src/marketing_ai/infrastructure/crypto/token_vault.py)

- **Location.** `src/marketing_ai/infrastructure/crypto` · 138 source lines.
- **Module docstring.** Token vault abstractions and signed OAuth state.
- **Symbols.** [`TokenVault`](src/marketing_ai/infrastructure/crypto/token_vault.py#L23), [`store`](src/marketing_ai/infrastructure/crypto/token_vault.py#L24), [`revoke`](src/marketing_ai/infrastructure/crypto/token_vault.py#L26), [`EnvelopeEncryptor`](src/marketing_ai/infrastructure/crypto/token_vault.py#L29), [`encrypt`](src/marketing_ai/infrastructure/crypto/token_vault.py#L30), [`SecretManager`](src/marketing_ai/infrastructure/crypto/token_vault.py#L33), [`put`](src/marketing_ai/infrastructure/crypto/token_vault.py#L34), [`revoke`](src/marketing_ai/infrastructure/crypto/token_vault.py#L36), [`EnvelopeTokenVault`](src/marketing_ai/infrastructure/crypto/token_vault.py#L40), [`store`](src/marketing_ai/infrastructure/crypto/token_vault.py#L46), [`revoke`](src/marketing_ai/infrastructure/crypto/token_vault.py#L51), [`InMemoryTestTokenVault`](src/marketing_ai/infrastructure/crypto/token_vault.py#L56).
- **Tests b smiya related.** [test_token_vault.py](tests/unit/meta/test_token_vault.py).

- [src/marketing_ai/infrastructure/database/__init__.py](src/marketing_ai/infrastructure/database/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/database/base.py](src/marketing_ai/infrastructure/database/base.py)

- **Location.** `src/marketing_ai/infrastructure/database` · 20 source lines.
- **Module docstring.** Shared ORM metadata for Alembic and future mapped models; no tables in P03.
- **Symbols.** [`Base`](src/marketing_ai/infrastructure/database/base.py#L11).

#### [src/marketing_ai/infrastructure/database/metrics.py](src/marketing_ai/infrastructure/database/metrics.py)

- **Location.** `src/marketing_ai/infrastructure/database` · 33 source lines.
- **Module docstring.** Bounded-label DB operation metrics; no URL, SQL, tenant or request labels.

#### [src/marketing_ai/infrastructure/database/migrations.py](src/marketing_ai/infrastructure/database/migrations.py)

- **Location.** `src/marketing_ai/infrastructure/database` · 75 source lines.
- **Module docstring.** Smoke tooling for one migration head and a disposable empty database.
- **Symbols.** [`MigrationCheckError`](src/marketing_ai/infrastructure/database/migrations.py#L20), [`single_head`](src/marketing_ai/infrastructure/database/migrations.py#L24), [`check_database`](src/marketing_ai/infrastructure/database/migrations.py#L31), [`smoke`](src/marketing_ai/infrastructure/database/migrations.py#L55), [`main`](src/marketing_ai/infrastructure/database/migrations.py#L62).
- **Imports locaux.** `core.config`, `infrastructure.database.session`.
- **Tests b smiya related.** [test_migrations.py](tests/integration/database/test_migrations.py).

#### [src/marketing_ai/infrastructure/database/models/__init__.py](src/marketing_ai/infrastructure/database/models/__init__.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 19 source lines.
- **Module docstring.** SQLAlchemy mapped models.
- **Imports locaux.** `infrastructure.database.models.approvals`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.models.idempotency`, `infrastructure.database.models.meta`.

#### [src/marketing_ai/infrastructure/database/models/analytics.py](src/marketing_ai/infrastructure/database/models/analytics.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 102 source lines.
- **Module docstring.** Normalized commerce cohorts with provenance and captured financial assumptions.
- **Symbols.** [`CampaignCommerceSnapshotModel`](src/marketing_ai/infrastructure/database/models/analytics.py#L29).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/infrastructure/database/models/approvals.py](src/marketing_ai/infrastructure/database/models/approvals.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 41 source lines.
- **Module docstring.** Seller-scoped exact-payload human approval persistence.
- **Symbols.** [`ApprovalModel`](src/marketing_ai/infrastructure/database/models/approvals.py#L15).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [test_approvals.py](tests/api/test_approvals.py).

#### [src/marketing_ai/infrastructure/database/models/assistant.py](src/marketing_ai/infrastructure/database/models/assistant.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 102 source lines.
- **Module docstring.** Authoritative seller-owned assistant history and idempotent operation receipts.
- **Symbols.** [`AssistantThreadModel`](src/marketing_ai/infrastructure/database/models/assistant.py#L27), [`AssistantOperationModel`](src/marketing_ai/infrastructure/database/models/assistant.py#L41), [`AssistantMessageModel`](src/marketing_ai/infrastructure/database/models/assistant.py#L78).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [assistant.spec.ts](frontend/tests/assistant.spec.ts).

#### [src/marketing_ai/infrastructure/database/models/audit.py](src/marketing_ai/infrastructure/database/models/audit.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 45 source lines.
- **Module docstring.** Append-only audit records and singleton SQL write control; migration enforces immutability.
- **Symbols.** [`AuditEventModel`](src/marketing_ai/infrastructure/database/models/audit.py#L14), [`WriteControlModel`](src/marketing_ai/infrastructure/database/models/audit.py#L36).
- **Imports locaux.** `infrastructure.database.base`.

#### [src/marketing_ai/infrastructure/database/models/campaigns.py](src/marketing_ai/infrastructure/database/models/campaigns.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 41 source lines.
- **Module docstring.** Seller-owned campaign draft persistence; no approval or Meta execution state.
- **Symbols.** [`CampaignDraftModel`](src/marketing_ai/infrastructure/database/models/campaigns.py#L13).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [test_campaigns.py](tests/api/test_campaigns.py).

#### [src/marketing_ai/infrastructure/database/models/executions.py](src/marketing_ai/infrastructure/database/models/executions.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 41 source lines.
- **Module docstring.** Seller-scoped campaign publication attempts and their safe external progress.
- **Symbols.** [`CampaignExecutionModel`](src/marketing_ai/infrastructure/database/models/executions.py#L15).
- **Imports locaux.** `infrastructure.database.base`.

#### [src/marketing_ai/infrastructure/database/models/idempotency.py](src/marketing_ai/infrastructure/database/models/idempotency.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 29 source lines.
- **Module docstring.** Seller-scoped idempotency records for campaign publication.
- **Symbols.** [`IdempotencyRecordModel`](src/marketing_ai/infrastructure/database/models/idempotency.py#L15).
- **Imports locaux.** `infrastructure.database.base`.

#### [src/marketing_ai/infrastructure/database/models/meta.py](src/marketing_ai/infrastructure/database/models/meta.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 54 source lines.
- **Module docstring.** Persistent seller-scoped Meta connection metadata; never token plaintext.
- **Symbols.** [`MetaConnectionModel`](src/marketing_ai/infrastructure/database/models/meta.py#L22), [`MetaAdAccountLinkModel`](src/marketing_ai/infrastructure/database/models/meta.py#L41).
- **Imports locaux.** `infrastructure.database.base`.

#### [src/marketing_ai/infrastructure/database/models/notifications.py](src/marketing_ai/infrastructure/database/models/notifications.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 30 source lines.
- **Module docstring.** Deduplicated seller notification metadata; no raw provider/AI text is stored here.
- **Symbols.** [`NotificationModel`](src/marketing_ai/infrastructure/database/models/notifications.py#L13).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [test_notifications.py](tests/api/test_notifications.py).

#### [src/marketing_ai/infrastructure/database/models/performance.py](src/marketing_ai/infrastructure/database/models/performance.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 67 source lines.
- **Module docstring.** Authoritative seller-scoped Meta observations, never Celery results.
- **Symbols.** [`CampaignPerformanceSnapshotModel`](src/marketing_ai/infrastructure/database/models/performance.py#L25).
- **Imports locaux.** `infrastructure.database.base`.

#### [src/marketing_ai/infrastructure/database/models/recommendations.py](src/marketing_ai/infrastructure/database/models/recommendations.py)

- **Location.** `src/marketing_ai/infrastructure/database/models` · 70 source lines.
- **Module docstring.** Authoritative advisory diagnosis and AI-run/usage ledger, never campaign actions.
- **Symbols.** [`CampaignRecommendationModel`](src/marketing_ai/infrastructure/database/models/recommendations.py#L27).
- **Imports locaux.** `infrastructure.database.base`.
- **Tests b smiya related.** [test_recommendations.py](tests/api/test_recommendations.py).

- [src/marketing_ai/infrastructure/database/repositories/__init__.py](src/marketing_ai/infrastructure/database/repositories/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/database/repositories/analytics.py](src/marketing_ai/infrastructure/database/repositories/analytics.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 276 source lines.
- **Module docstring.** Scoped batched analytics reads and idempotent commerce observations.
- **Symbols.** [`CampaignAnalyticsRepository`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L38), [`get_campaign`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L58), [`list_campaigns`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L72), [`load_observations`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L95), [`commerce_exists`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L200), [`store_commerce`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L216), [`prune`](src/marketing_ai/infrastructure/database/repositories/analytics.py#L268).
- **Imports locaux.** `application.analytics.commerce`, `application.analytics.metrics`, `core.errors`, `domain.advertising.analytics`, `infrastructure.database.models.analytics`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.models.performance`.
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/infrastructure/database/repositories/approvals.py](src/marketing_ai/infrastructure/database/repositories/approvals.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 117 source lines.
- **Module docstring.** Tenant-scoped PostgreSQL repository for immutable approval decisions.
- **Symbols.** [`ApprovalRepository`](src/marketing_ai/infrastructure/database/repositories/approvals.py#L37), [`get`](src/marketing_ai/infrastructure/database/repositories/approvals.py#L41), [`get_for_payload`](src/marketing_ai/infrastructure/database/repositories/approvals.py#L53), [`create`](src/marketing_ai/infrastructure/database/repositories/approvals.py#L71), [`save`](src/marketing_ai/infrastructure/database/repositories/approvals.py#L101).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.repositories`, `domain.advertising.value_objects`, `infrastructure.database.models.approvals`.
- **Tests b smiya related.** [test_approvals.py](tests/api/test_approvals.py).

#### [src/marketing_ai/infrastructure/database/repositories/assistant.py](src/marketing_ai/infrastructure/database/repositories/assistant.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 288 source lines.
- **Module docstring.** Tenant-scoped SQL ledger, serialized quota admission and bounded text history.
- **Symbols.** [`operation_view`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L29), [`AssistantRepository`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L41), [`create_thread`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L73), [`get_thread`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L110), [`get_operation`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L132), [`reserve`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L147), [`finish`](src/marketing_ai/infrastructure/database/repositories/assistant.py#L246).
- **Imports locaux.** `application.assistant.contracts`, `core.errors`, `infrastructure.database.models.assistant`.
- **Tests b smiya related.** [assistant.spec.ts](frontend/tests/assistant.spec.ts).

#### [src/marketing_ai/infrastructure/database/repositories/audit.py](src/marketing_ai/infrastructure/database/repositories/audit.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 191 source lines.
- **Module docstring.** Insert/read audit adapter and indexed authoritative write barrier; never audit update/delete.
- **Symbols.** [`AuditRepository`](src/marketing_ai/infrastructure/database/repositories/audit.py#L30), [`append`](src/marketing_ai/infrastructure/database/repositories/audit.py#L34), [`list`](src/marketing_ai/infrastructure/database/repositories/audit.py#L38), [`ControlRepository`](src/marketing_ai/infrastructure/database/repositories/audit.py#L69), [`assert_allowed`](src/marketing_ai/infrastructure/database/repositories/audit.py#L140), [`get`](src/marketing_ai/infrastructure/database/repositories/audit.py#L156), [`set`](src/marketing_ai/infrastructure/database/repositories/audit.py#L160).
- **Imports locaux.** `application.admin.controls`, `application.audit.service`, `core.errors`, `infrastructure.database.models.audit`, `core.logging`.

#### [src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 185 source lines.
- **Module docstring.** Tenant-scoped PostgreSQL repository for manually created campaign proposals.
- **Symbols.** [`CampaignDraftRepository`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L21), [`create`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L25), [`get`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L67), [`list`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L78), [`by_idempotency_key`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L102), [`ai_usage_for_day`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L115), [`reserved_budget_centimes`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L130), [`set_publication_status`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L143), [`set_approval_status`](src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py#L160).
- **Imports locaux.** `domain.advertising.repositories`, `infrastructure.database.models.campaigns`.

#### [src/marketing_ai/infrastructure/database/repositories/campaigns.py](src/marketing_ai/infrastructure/database/repositories/campaigns.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 180 source lines.
- **Module docstring.** PostgreSQL campaign read model for P14 seller-facing campaign views.
- **Symbols.** [`CampaignReadModelRepository`](src/marketing_ai/infrastructure/database/repositories/campaigns.py#L27), [`get`](src/marketing_ai/infrastructure/database/repositories/campaigns.py#L31), [`list`](src/marketing_ai/infrastructure/database/repositories/campaigns.py#L41).
- **Imports locaux.** `application.campaigns.list_campaigns`, `domain.advertising.enums`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`.
- **Tests b smiya related.** [test_campaigns.py](tests/api/test_campaigns.py).

#### [src/marketing_ai/infrastructure/database/repositories/executions.py](src/marketing_ai/infrastructure/database/repositories/executions.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 123 source lines.
- **Module docstring.** PostgreSQL adapter for seller-scoped campaign execution progress.
- **Symbols.** [`ExecutionRepository`](src/marketing_ai/infrastructure/database/repositories/executions.py#L37), [`get`](src/marketing_ai/infrastructure/database/repositories/executions.py#L41), [`get_latest_for_campaign`](src/marketing_ai/infrastructure/database/repositories/executions.py#L53), [`create`](src/marketing_ai/infrastructure/database/repositories/executions.py#L72), [`delete`](src/marketing_ai/infrastructure/database/repositories/executions.py#L95), [`save`](src/marketing_ai/infrastructure/database/repositories/executions.py#L103).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.value_objects`, `infrastructure.database.models.executions`.

#### [src/marketing_ai/infrastructure/database/repositories/idempotency.py](src/marketing_ai/infrastructure/database/repositories/idempotency.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 71 source lines.
- **Module docstring.** PostgreSQL idempotency records bound to one seller and execution.
- **Symbols.** [`IdempotencyRepository`](src/marketing_ai/infrastructure/database/repositories/idempotency.py#L28), [`get`](src/marketing_ai/infrastructure/database/repositories/idempotency.py#L32), [`create`](src/marketing_ai/infrastructure/database/repositories/idempotency.py#L41), [`delete_if_expired`](src/marketing_ai/infrastructure/database/repositories/idempotency.py#L63).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.value_objects`, `infrastructure.database.models.idempotency`.

#### [src/marketing_ai/infrastructure/database/repositories/meta_connections.py](src/marketing_ai/infrastructure/database/repositories/meta_connections.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 128 source lines.
- **Module docstring.** Tenant-scoped persistence for Meta connection lifecycle records.
- **Symbols.** [`MetaConnectionRepository`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L18), [`add_pending`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L22), [`get`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L26), [`list`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L40), [`get_active_ad_account`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L51), [`get_connected_for_ad_account`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L65), [`connect`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L89), [`revoke`](src/marketing_ai/infrastructure/database/repositories/meta_connections.py#L119).
- **Imports locaux.** `infrastructure.database.models.meta`.

#### [src/marketing_ai/infrastructure/database/repositories/notifications.py](src/marketing_ai/infrastructure/database/repositories/notifications.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 118 source lines.
- **Module docstring.** SQL-only notification creation/replay and owned bounded dashboard reads.
- **Symbols.** [`notification`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L15), [`NotificationRepository`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L21), [`create`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L25), [`refresh`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L47), [`list`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L74), [`acknowledge`](src/marketing_ai/infrastructure/database/repositories/notifications.py#L102).
- **Imports locaux.** `application.notifications.service`, `core.errors`, `infrastructure.database.models.notifications`.
- **Tests b smiya related.** [test_notifications.py](tests/api/test_notifications.py).

#### [src/marketing_ai/infrastructure/database/repositories/performance.py](src/marketing_ai/infrastructure/database/repositories/performance.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 132 source lines.
- **Module docstring.** Persist tenant-scoped observations and scan bounded IDs for a trusted scheduler.
- **Symbols.** [`CampaignPerformanceRepository`](src/marketing_ai/infrastructure/database/repositories/performance.py#L26), [`scan`](src/marketing_ai/infrastructure/database/repositories/performance.py#L51), [`get_target`](src/marketing_ai/infrastructure/database/repositories/performance.py#L61), [`exists`](src/marketing_ai/infrastructure/database/repositories/performance.py#L74), [`store`](src/marketing_ai/infrastructure/database/repositories/performance.py#L87), [`prune`](src/marketing_ai/infrastructure/database/repositories/performance.py#L124).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.errors`, `domain.advertising.meta_gateway`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.models.performance`.

#### [src/marketing_ai/infrastructure/database/repositories/recommendations.py](src/marketing_ai/infrastructure/database/repositories/recommendations.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 317 source lines.
- **Module docstring.** Seller-scoped PostgreSQL advice ledger and atomic diagnosis reservations.
- **Symbols.** [`record`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L32), [`CampaignRecommendationRepository`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L60), [`campaign_facts`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L64), [`by_key`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L129), [`reserve`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L137), [`finish`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L232), [`list`](src/marketing_ai/infrastructure/database/repositories/recommendations.py#L289).
- **Imports locaux.** `ai.analysis_schemas`, `application.recommendations.contracts`, `core.errors`, `domain.advertising.diagnosis`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.models.performance`, `infrastructure.database.models.recommendations`.
- **Tests b smiya related.** [test_recommendations.py](tests/api/test_recommendations.py).

#### [src/marketing_ai/infrastructure/database/repositories/reconciliation.py](src/marketing_ai/infrastructure/database/repositories/reconciliation.py)

- **Location.** `src/marketing_ai/infrastructure/database/repositories` · 61 source lines.
- **Module docstring.** Find stale campaign executions for P13 recovery workers.
- **Symbols.** [`ReconciliationRepository`](src/marketing_ai/infrastructure/database/repositories/reconciliation.py#L23), [`list_stale`](src/marketing_ai/infrastructure/database/repositories/reconciliation.py#L27).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `infrastructure.database.models.executions`, `infrastructure.database.repositories.executions`.
- **Tests b smiya related.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).

#### [src/marketing_ai/infrastructure/database/session.py](src/marketing_ai/infrastructure/database/session.py)

- **Location.** `src/marketing_ai/infrastructure/database` · 163 source lines.
- **Module docstring.** Own one bounded async engine and fresh sessions for each request/task.
- **Symbols.** [`instrument_database`](src/marketing_ai/infrastructure/database/session.py#L25), [`checkout`](src/marketing_ai/infrastructure/database/session.py#L38), [`checkin`](src/marketing_ai/infrastructure/database/session.py#L42), [`before`](src/marketing_ai/infrastructure/database/session.py#L46), [`after`](src/marketing_ai/infrastructure/database/session.py#L62), [`finish`](src/marketing_ai/infrastructure/database/session.py#L72), [`handle_error`](src/marketing_ai/infrastructure/database/session.py#L86), [`Database`](src/marketing_ai/infrastructure/database/session.py#L115), [`session`](src/marketing_ai/infrastructure/database/session.py#L136), [`check_ready`](src/marketing_ai/infrastructure/database/session.py#L141), [`close`](src/marketing_ai/infrastructure/database/session.py#L160).
- **Imports locaux.** `core.config`, `core.telemetry`, `infrastructure.database.metrics`, `observability.metrics`, `core.logging`.
- **Tests b smiya related.** [test_session.py](tests/integration/database/test_session.py).

#### [src/marketing_ai/infrastructure/database/transaction.py](src/marketing_ai/infrastructure/database/transaction.py)

- **Location.** `src/marketing_ai/infrastructure/database` · 41 source lines.
- **Module docstring.** Application-owned transaction context; repositories must never commit.
- **Symbols.** [`transaction`](src/marketing_ai/infrastructure/database/transaction.py#L22).
- **Imports locaux.** `infrastructure.database.metrics`.

- [src/marketing_ai/infrastructure/integrations/__init__.py](src/marketing_ai/infrastructure/integrations/__init__.py) — package initializer, 1 lines.
- [src/marketing_ai/infrastructure/integrations/catalog/__init__.py](src/marketing_ai/infrastructure/integrations/catalog/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/integrations/catalog/client.py](src/marketing_ai/infrastructure/integrations/catalog/client.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/catalog` · 55 source lines.
- **Module docstring.** Seller-scoped read-only Catalog adapter.
- **Symbols.** [`CatalogClient`](src/marketing_ai/infrastructure/integrations/catalog/client.py#L29), [`from_settings`](src/marketing_ai/infrastructure/integrations/catalog/client.py#L31), [`get_product`](src/marketing_ai/infrastructure/integrations/catalog/client.py#L47).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.catalog.schemas`, `infrastructure.integrations.common`, `core.config`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/integrations/catalog/schemas.py](src/marketing_ai/infrastructure/integrations/catalog/schemas.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/catalog` · 73 source lines.
- **Module docstring.** Catalog response schema isolated from raw internal API payloads.
- **Symbols.** [`CatalogProduct`](src/marketing_ai/infrastructure/integrations/catalog/schemas.py#L42), [`from_payload`](src/marketing_ai/infrastructure/integrations/catalog/schemas.py#L50).
- **Imports locaux.** `core.errors`.

#### [src/marketing_ai/infrastructure/integrations/common.py](src/marketing_ai/infrastructure/integrations/common.py)

- **Location.** `src/marketing_ai/infrastructure/integrations` · 185 source lines.
- **Module docstring.** Safe, bounded transport for seller-scoped internal read integrations.
- **Symbols.** [`InternalReadClientConfig`](src/marketing_ai/infrastructure/integrations/common.py#L37), [`ReadOnlyInternalClient`](src/marketing_ai/infrastructure/integrations/common.py#L77), [`get_json`](src/marketing_ai/infrastructure/integrations/common.py#L93), [`ensure_seller_scope`](src/marketing_ai/infrastructure/integrations/common.py#L157), [`read_client_config_from_settings`](src/marketing_ai/infrastructure/integrations/common.py#L163).
- **Imports locaux.** `core.errors`, `core.config`.

- [src/marketing_ai/infrastructure/integrations/content_hub/__init__.py](src/marketing_ai/infrastructure/integrations/content_hub/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/integrations/content_hub/client.py](src/marketing_ai/infrastructure/integrations/content_hub/client.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/content_hub` · 63 source lines.
- **Module docstring.** Seller-scoped read-only Content Hub adapter.
- **Symbols.** [`ContentHubClient`](src/marketing_ai/infrastructure/integrations/content_hub/client.py#L29), [`from_settings`](src/marketing_ai/infrastructure/integrations/content_hub/client.py#L31), [`get_creative`](src/marketing_ai/infrastructure/integrations/content_hub/client.py#L53).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.content_hub.schemas`, `core.config`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/integrations/content_hub/schemas.py](src/marketing_ai/infrastructure/integrations/content_hub/schemas.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/content_hub` · 69 source lines.
- **Module docstring.** Content Hub response schema with approved-host media URL validation.
- **Symbols.** [`CreativeMetadata`](src/marketing_ai/infrastructure/integrations/content_hub/schemas.py#L25), [`from_payload`](src/marketing_ai/infrastructure/integrations/content_hub/schemas.py#L34).
- **Imports locaux.** `core.errors`, `security.ssrf`.

#### [src/marketing_ai/infrastructure/integrations/diagnosis.py](src/marketing_ai/infrastructure/integrations/diagnosis.py)

- **Location.** `src/marketing_ai/infrastructure/integrations` · 32 source lines.
- **Module docstring.** Read-only minimal product supplement using existing Catalog/Inventory clients.
- **Symbols.** [`DiagnosisProductReader`](src/marketing_ai/infrastructure/integrations/diagnosis.py#L16), [`read`](src/marketing_ai/infrastructure/integrations/diagnosis.py#L20).
- **Imports locaux.** `core.errors`, `domain.advertising.diagnosis`, `infrastructure.integrations.catalog.client`, `infrastructure.integrations.inventory.client`.

- [src/marketing_ai/infrastructure/integrations/inventory/__init__.py](src/marketing_ai/infrastructure/integrations/inventory/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/integrations/inventory/client.py](src/marketing_ai/infrastructure/integrations/inventory/client.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/inventory` · 56 source lines.
- **Module docstring.** Seller-scoped read-only Inventory adapter.
- **Symbols.** [`InventoryClient`](src/marketing_ai/infrastructure/integrations/inventory/client.py#L29), [`from_settings`](src/marketing_ai/infrastructure/integrations/inventory/client.py#L31), [`get_summary`](src/marketing_ai/infrastructure/integrations/inventory/client.py#L47).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.inventory.schemas`, `core.config`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/integrations/inventory/schemas.py](src/marketing_ai/infrastructure/integrations/inventory/schemas.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/inventory` · 55 source lines.
- **Module docstring.** Inventory response schema for advertising eligibility inputs.
- **Symbols.** [`InventorySummary`](src/marketing_ai/infrastructure/integrations/inventory/schemas.py#L24), [`from_payload`](src/marketing_ai/infrastructure/integrations/inventory/schemas.py#L31).
- **Imports locaux.** `core.errors`.

- [src/marketing_ai/infrastructure/integrations/meta/__init__.py](src/marketing_ai/infrastructure/integrations/meta/__init__.py) — package initializer, 0 lines.
#### [src/marketing_ai/infrastructure/integrations/meta/gateway.py](src/marketing_ai/infrastructure/integrations/meta/gateway.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/meta` · 246 source lines.
- **Module docstring.** Map validated, allowlisted MCP responses into the Meta domain gateway.
- **Symbols.** [`MetaMcpGateway`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L30), [`list_ad_accounts`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L38), [`get_campaign_insights`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L59), [`find_paused_campaign`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L104), [`pause_campaign`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L137), [`resume_campaign`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L156), [`create_paused_campaign`](src/marketing_ai/infrastructure/integrations/meta/gateway.py#L219).
- **Imports locaux.** `core.errors`, `core.telemetry`, `domain.advertising.meta_gateway`, `infrastructure.integrations.meta.mcp_client`, `infrastructure.integrations.meta.mutations`, `infrastructure.integrations.meta.schemas`.

#### [src/marketing_ai/infrastructure/integrations/meta/mcp_client.py](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/meta` · 227 source lines.
- **Module docstring.** Allowlisted, bounded read-only MCP-over-HTTP Meta client.
- **Symbols.** [`CredentialResolver`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L26), [`resolve`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L27), [`MetaReadClientConfig`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L31), [`MetaMcpClient`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L57), [`list_ad_accounts`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L75), [`get_campaign_insights`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L83), [`find_paused_campaign`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L104), [`meta_read_client_config_from_settings`](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L213).
- **Imports locaux.** `core.errors`, `core.telemetry`, `core.config`.

#### [src/marketing_ai/infrastructure/integrations/meta/mutations.py](src/marketing_ai/infrastructure/integrations/meta/mutations.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/meta` · 239 source lines.
- **Module docstring.** Single-use Meta MCP mutation transport; ambiguous writes are never retried.
- **Symbols.** [`MetaMutationClient`](src/marketing_ai/infrastructure/integrations/meta/mutations.py#L30), [`create_paused_campaign`](src/marketing_ai/infrastructure/integrations/meta/mutations.py#L50), [`pause_campaign`](src/marketing_ai/infrastructure/integrations/meta/mutations.py#L123), [`resume_campaign`](src/marketing_ai/infrastructure/integrations/meta/mutations.py#L140).
- **Imports locaux.** `application.admin.controls`, `core.errors`, `core.telemetry`, `domain.advertising.meta_gateway`, `infrastructure.integrations.meta.mcp_client`.

#### [src/marketing_ai/infrastructure/integrations/meta/performance.py](src/marketing_ai/infrastructure/integrations/meta/performance.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/meta` · 62 source lines.
- **Module docstring.** Compose one read against an active, unexpired seller/account vault binding.
- **Symbols.** [`load_credential_resolver`](src/marketing_ai/infrastructure/integrations/meta/performance.py#L21), [`ConnectedPerformanceReader`](src/marketing_ai/infrastructure/integrations/meta/performance.py#L38), [`read`](src/marketing_ai/infrastructure/integrations/meta/performance.py#L43).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.config`, `core.errors`, `domain.advertising.meta_gateway`, `infrastructure.database.repositories.meta_connections`, `infrastructure.integrations.meta.mcp_client`.

#### [src/marketing_ai/infrastructure/integrations/meta/schemas.py](src/marketing_ai/infrastructure/integrations/meta/schemas.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/meta` · 90 source lines.
- **Module docstring.** Validate untrusted MCP read responses before Meta gateway mapping.
- **Symbols.** [`AdAccountPayload`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L10), [`AdAccountsResponse`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L19), [`CampaignInsightsPayload`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L25), [`CampaignInsightsResponse`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L40), [`PausedCampaignPayload`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L46), [`require_ids_for_paused`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L57), [`PausedCampaignResponse`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L65), [`ReconciliationPublicationResponse`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L71), [`CampaignStatusPayload`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L79), [`CampaignStatusResponse`](src/marketing_ai/infrastructure/integrations/meta/schemas.py#L87).

- [src/marketing_ai/infrastructure/integrations/orders/__init__.py](src/marketing_ai/infrastructure/integrations/orders/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/integrations/orders/analytics.py](src/marketing_ai/infrastructure/integrations/orders/analytics.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/orders` · 76 source lines.
- **Module docstring.** Strict aggregate-only Orders contract for tracked-interaction UTC cohorts.
- **Symbols.** [`CommerceDayPayload`](src/marketing_ai/infrastructure/integrations/orders/analytics.py#L20), [`CommerceBatchPayload`](src/marketing_ai/infrastructure/integrations/orders/analytics.py#L38), [`parse_commerce_batch`](src/marketing_ai/infrastructure/integrations/orders/analytics.py#L57).
- **Imports locaux.** `application.analytics.commerce`, `application.analytics.metrics`, `core.errors`, `domain.advertising.analytics`.
- **Tests b smiya related.** [test_analytics.py](tests/api/test_analytics.py).

#### [src/marketing_ai/infrastructure/integrations/orders/client.py](src/marketing_ai/infrastructure/integrations/orders/client.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/orders` · 96 source lines.
- **Module docstring.** Seller-scoped read-only Orders adapter.
- **Symbols.** [`OrdersClient`](src/marketing_ai/infrastructure/integrations/orders/client.py#L34), [`from_settings`](src/marketing_ai/infrastructure/integrations/orders/client.py#L36), [`get_outcome_summary`](src/marketing_ai/infrastructure/integrations/orders/client.py#L52), [`get_campaign_outcomes`](src/marketing_ai/infrastructure/integrations/orders/client.py#L65).
- **Imports locaux.** `application.analytics.commerce`, `application.analytics.metrics`, `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.orders.analytics`, `infrastructure.integrations.orders.schemas`, `core.config`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/integrations/orders/schemas.py](src/marketing_ai/infrastructure/integrations/orders/schemas.py)

- **Location.** `src/marketing_ai/infrastructure/integrations/orders` · 67 source lines.
- **Module docstring.** Order-outcome response schema for advertising risk inputs.
- **Symbols.** [`OrderOutcomeSummary`](src/marketing_ai/infrastructure/integrations/orders/schemas.py#L38), [`from_payload`](src/marketing_ai/infrastructure/integrations/orders/schemas.py#L46).
- **Imports locaux.** `core.errors`.

- [src/marketing_ai/infrastructure/llm/__init__.py](src/marketing_ai/infrastructure/llm/__init__.py) — package initializer, 0 lines.
#### [src/marketing_ai/infrastructure/llm/client.py](src/marketing_ai/infrastructure/llm/client.py)

- **Location.** `src/marketing_ai/infrastructure/llm` · 81 source lines.
- **Module docstring.** Translate a provider transport into the safe structured LLM port.
- **Symbols.** [`StructuredLlmTransport`](src/marketing_ai/infrastructure/llm/client.py#L21), [`complete_json`](src/marketing_ai/infrastructure/llm/client.py#L22), [`LlmClient`](src/marketing_ai/infrastructure/llm/client.py#L27), [`generate`](src/marketing_ai/infrastructure/llm/client.py#L34).
- **Imports locaux.** `core.telemetry`, `infrastructure.llm.metrics`, `infrastructure.llm.provider`, `observability.metrics`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/llm/metrics.py](src/marketing_ai/infrastructure/llm/metrics.py)

- **Location.** `src/marketing_ai/infrastructure/llm` · 10 source lines.
- **Module docstring.** Low-cardinality metrics for bounded structured LLM requests.

#### [src/marketing_ai/infrastructure/llm/openai_transport.py](src/marketing_ai/infrastructure/llm/openai_transport.py)

- **Location.** `src/marketing_ai/infrastructure/llm` · 106 source lines.
- **Module docstring.** Concrete Responses HTTP connection; no tools, secret logging or write capability.
- **Symbols.** [`OpenAiTransport`](src/marketing_ai/infrastructure/llm/openai_transport.py#L18), [`complete_json`](src/marketing_ai/infrastructure/llm/openai_transport.py#L35).
- **Imports locaux.** `ai.analysis_schemas`, `ai.schemas`, `core.config`, `infrastructure.llm.provider`.

#### [src/marketing_ai/infrastructure/llm/provider.py](src/marketing_ai/infrastructure/llm/provider.py)

- **Location.** `src/marketing_ai/infrastructure/llm` · 56 source lines.
- **Module docstring.** Narrow structured-output LLM boundary; it exposes no executable tools.
- **Symbols.** [`LlmFailure`](src/marketing_ai/infrastructure/llm/provider.py#L10), [`LlmProviderError`](src/marketing_ai/infrastructure/llm/provider.py#L17), [`LlmRequest`](src/marketing_ai/infrastructure/llm/provider.py#L24), [`LlmResponse`](src/marketing_ai/infrastructure/llm/provider.py#L34), [`ReadOnlyTool`](src/marketing_ai/infrastructure/llm/provider.py#L43), [`StructuredLlmProvider`](src/marketing_ai/infrastructure/llm/provider.py#L55), [`generate`](src/marketing_ai/infrastructure/llm/provider.py#L56).

- [src/marketing_ai/infrastructure/redis/__init__.py](src/marketing_ai/infrastructure/redis/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/infrastructure/redis/client.py](src/marketing_ai/infrastructure/redis/client.py)

- **Location.** `src/marketing_ai/infrastructure/redis` · 58 source lines.
- **Module docstring.** Lazy, bounded Redis connections for broker-adjacent ephemeral operations.
- **Symbols.** [`redis_url`](src/marketing_ai/infrastructure/redis/client.py#L16), [`create_redis_client`](src/marketing_ai/infrastructure/redis/client.py#L39), [`redis_ready`](src/marketing_ai/infrastructure/redis/client.py#L54).
- **Imports locaux.** `core.config`.
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [src/marketing_ai/infrastructure/redis/locks.py](src/marketing_ai/infrastructure/redis/locks.py)

- **Location.** `src/marketing_ai/infrastructure/redis` · 94 source lines.
- **Module docstring.** Ephemeral owner-token leases and atomic seller/account rate budgets.
- **Symbols.** [`buffered_request_capacity`](src/marketing_ai/infrastructure/redis/locks.py#L41), [`RedisSyncCoordination`](src/marketing_ai/infrastructure/redis/locks.py#L47), [`lease`](src/marketing_ai/infrastructure/redis/locks.py#L58), [`check_rate`](src/marketing_ai/infrastructure/redis/locks.py#L75).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.errors`.

#### [src/marketing_ai/main.py](src/marketing_ai/main.py)

- **Location.** `src/marketing_ai` · 150 source lines.
- **Module docstring.** Compose validated runtime settings, logging, middleware, errors and health.
- **Symbols.** [`create_app`](src/marketing_ai/main.py#L32), [`lifespan`](src/marketing_ai/main.py#L55), [`check_redis`](src/marketing_ai/main.py#L81).
- **Imports locaux.** `api.dependencies`, `api.error_handlers`, `api.middleware`, `api.v1.router`, `core.config`, `core.logging`, `core.telemetry`, `infrastructure.database.session`, `infrastructure.redis.client`.

- [src/marketing_ai/observability/__init__.py](src/marketing_ai/observability/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/observability/alerts.py](src/marketing_ai/observability/alerts.py)

- **Location.** `src/marketing_ai/observability` · 39 source lines.
- **Module docstring.** Render deployable monitoring policy only from validated centralized settings.
- **Symbols.** [`render_monitoring`](src/marketing_ai/observability/alerts.py#L15).
- **Imports locaux.** `core.config`.

#### [src/marketing_ai/observability/backlog.py](src/marketing_ai/observability/backlog.py)

- **Location.** `src/marketing_ai/observability` · 72 source lines.
- **Module docstring.** Bounded background observation of SQL recovery and Redis broker backlogs.
- **Symbols.** [`observe_backlogs`](src/marketing_ai/observability/backlog.py#L26), [`collect_backlogs`](src/marketing_ai/observability/backlog.py#L62).
- **Imports locaux.** `core.config`, `infrastructure.database.models.executions`, `infrastructure.database.session`, `observability.metrics`.

#### [src/marketing_ai/observability/celery.py](src/marketing_ai/observability/celery.py)

- **Location.** `src/marketing_ai/observability` · 102 source lines.
- **Module docstring.** Safe task spans, attempt metrics and W3C propagation without task payloads.
- **Symbols.** [`instrument_celery`](src/marketing_ai/observability/celery.py#L32), [`get_runtime`](src/marketing_ai/observability/celery.py#L36), [`ObservedTask`](src/marketing_ai/observability/celery.py#L47), [`send`](src/marketing_ai/observability/celery.py#L84), [`close`](src/marketing_ai/observability/celery.py#L93).
- **Imports locaux.** `core.config`, `core.errors`, `core.logging`, `core.telemetry`, `observability.metrics`.

#### [src/marketing_ai/observability/http.py](src/marketing_ai/observability/http.py)

- **Location.** `src/marketing_ai/observability` · 82 source lines.
- **Module docstring.** Trace complete HTTP lifetimes and serve only protected aggregate metrics.
- **Symbols.** [`TelemetryMiddleware`](src/marketing_ai/observability/http.py#L25), [`observed_send`](src/marketing_ai/observability/http.py#L38), [`metrics_response`](src/marketing_ai/observability/http.py#L58).
- **Imports locaux.** `core.errors`, `core.telemetry`, `observability.metrics`.

#### [src/marketing_ai/observability/metrics.py](src/marketing_ai/observability/metrics.py)

- **Location.** `src/marketing_ai/observability` · 150 source lines.
- **Module docstring.** Bounded operational measurements shared by HTTP, adapters and workers.
- **Symbols.** [`safe_record`](src/marketing_ai/observability/metrics.py#L112), [`record_operation`](src/marketing_ai/observability/metrics.py#L120), [`record_http`](src/marketing_ai/observability/metrics.py#L129), [`record_usage`](src/marketing_ai/observability/metrics.py#L142).

- [src/marketing_ai/operations/__init__.py](src/marketing_ai/operations/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/operations/deploy.py](src/marketing_ai/operations/deploy.py)

- **Location.** `src/marketing_ai/operations` · 76 source lines.
- **Module docstring.** Ordered Docker-host rollout with fail-stop migration and compatible image rollback.
- **Symbols.** [`DeploymentHost`](src/marketing_ai/operations/deploy.py#L12), [`migrate`](src/marketing_ai/operations/deploy.py#L13), [`verify_schema`](src/marketing_ai/operations/deploy.py#L14), [`rollout`](src/marketing_ai/operations/deploy.py#L15), [`sandbox`](src/marketing_ai/operations/deploy.py#L16), [`record_success`](src/marketing_ai/operations/deploy.py#L17), [`stop_bootstrap`](src/marketing_ai/operations/deploy.py#L18), [`deploy_release`](src/marketing_ai/operations/deploy.py#L21).
- **Imports locaux.** `core.config`, `operations.releases`, `operations.smoke`.

#### [src/marketing_ai/operations/healthcheck.py](src/marketing_ai/operations/healthcheck.py)

- **Location.** `src/marketing_ai/operations` · 60 source lines.
- **Module docstring.** Container-local probes; do not perform migrations or advertising writes.
- **Symbols.** [`main`](src/marketing_ai/operations/healthcheck.py#L14), [`broker_ready`](src/marketing_ai/operations/healthcheck.py#L34).
- **Imports locaux.** `core.config`, `operations.smoke`, `infrastructure.redis.client`.

#### [src/marketing_ai/operations/integration_status.py](src/marketing_ai/operations/integration_status.py)

- **Location.** `src/marketing_ai/operations` · 52 source lines.
- **Module docstring.** Print consumed integration setting names and missing prerequisites, never secrets.
- **Symbols.** [`main`](src/marketing_ai/operations/integration_status.py#L8).
- **Imports locaux.** `core.config`.

#### [src/marketing_ai/operations/local_identity.py](src/marketing_ai/operations/local_identity.py)

- **Location.** `src/marketing_ai/operations` · 66 source lines.
- **Module docstring.** Issue a short-lived local CLI identity; never a production/login integration.
- **Symbols.** [`main`](src/marketing_ai/operations/local_identity.py#L15), [`encode`](src/marketing_ai/operations/local_identity.py#L39).
- **Imports locaux.** `core.config`, `domain.identity.permissions`.

#### [src/marketing_ai/operations/recovery.py](src/marketing_ai/operations/recovery.py)

- **Location.** `src/marketing_ai/operations` · 889 source lines.
- **Module docstring.** Encrypted backup verification in an owned, network-disabled PostgreSQL sandbox.
- **Symbols.** [`RecoveryFailure`](src/marketing_ai/operations/recovery.py#L93), [`SmokeRecord`](src/marketing_ai/operations/recovery.py#L102), [`BackupManifest`](src/marketing_ai/operations/recovery.py#L112), [`aware`](src/marketing_ai/operations/recovery.py#L124), [`counts`](src/marketing_ai/operations/recovery.py#L131), [`recovery_deadline`](src/marketing_ai/operations/recovery.py#L140), [`expired`](src/marketing_ai/operations/recovery.py#L148), [`interruptible_recovery`](src/marketing_ai/operations/recovery.py#L161), [`cancelled`](src/marketing_ai/operations/recovery.py#L166), [`private_path`](src/marketing_ai/operations/recovery.py#L178), [`fingerprint`](src/marketing_ai/operations/recovery.py#L186), [`file_hash`](src/marketing_ai/operations/recovery.py#L192).
- **Imports locaux.** `core.config`, `infrastructure.database.base`, `infrastructure.database.migrations`, `infrastructure.database.repositories.campaign_drafts`, `infrastructure.database.session`.

#### [src/marketing_ai/operations/recovery_cli.py](src/marketing_ai/operations/recovery_cli.py)

- **Location.** `src/marketing_ai/operations` · 83 source lines.
- **Module docstring.** Private-input CLI for capture and disposable restore; never restores an existing DB.
- **Symbols.** [`main`](src/marketing_ai/operations/recovery_cli.py#L19).
- **Imports locaux.** `core.config`, `operations.recovery`.

#### [src/marketing_ai/operations/releases.py](src/marketing_ai/operations/releases.py)

- **Location.** `src/marketing_ai/operations` · 174 source lines.
- **Module docstring.** Typed immutable releases and reviewed migration/rollback compatibility.
- **Symbols.** [`HostInputs`](src/marketing_ai/operations/releases.py#L22), [`from_environment`](src/marketing_ai/operations/releases.py#L42), [`staging_has_sandbox`](src/marketing_ai/operations/releases.py#L47), [`ReleaseError`](src/marketing_ai/operations/releases.py#L53), [`Release`](src/marketing_ai/operations/releases.py#L57), [`SandboxChecks`](src/marketing_ai/operations/releases.py#L65), [`SandboxReceipt`](src/marketing_ai/operations/releases.py#L78), [`verify_image`](src/marketing_ai/operations/releases.py#L84), [`CompatibilityReview`](src/marketing_ai/operations/releases.py#L89), [`validate_release`](src/marketing_ai/operations/releases.py#L102).

#### [src/marketing_ai/operations/smoke.py](src/marketing_ai/operations/smoke.py)

- **Location.** `src/marketing_ai/operations` · 89 source lines.
- **Module docstring.** Read-only HTTP release probes; never write business state or export credentials.
- **Symbols.** [`SmokeFailure`](src/marketing_ai/operations/smoke.py#L14), [`require_settings`](src/marketing_ai/operations/smoke.py#L18), [`smoke_origin`](src/marketing_ai/operations/smoke.py#L24), [`run_smoke`](src/marketing_ai/operations/smoke.py#L52).
- **Imports locaux.** `core.config`.

- [src/marketing_ai/runtime/__init__.py](src/marketing_ai/runtime/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/runtime/integrations.py](src/marketing_ai/runtime/integrations.py)

- **Location.** `src/marketing_ai/runtime` · 132 source lines.
- **Module docstring.** Wire configured real adapters into the normal app and clean up owned clients.
- **Symbols.** [`ProductContextLoader`](src/marketing_ai/runtime/integrations.py#L38), [`load`](src/marketing_ai/runtime/integrations.py#L42), [`SqlWriteControl`](src/marketing_ai/runtime/integrations.py#L50), [`assert_allowed`](src/marketing_ai/runtime/integrations.py#L54), [`configured_integrations`](src/marketing_ai/runtime/integrations.py#L63), [`install`](src/marketing_ai/runtime/integrations.py#L69).
- **Imports locaux.** `application.admin.controls`, `application.context.product_context`, `core.config`, `infrastructure.crypto.token_vault`, `infrastructure.database.repositories.audit`, `infrastructure.database.session`, `infrastructure.integrations.catalog.client`, `infrastructure.integrations.content_hub.client`, `infrastructure.integrations.inventory.client`.

- [src/marketing_ai/security/__init__.py](src/marketing_ai/security/__init__.py) — package initializer, 1 lines.
#### [src/marketing_ai/security/headers.py](src/marketing_ai/security/headers.py)

- **Location.** `src/marketing_ai/security` · 139 source lines.
- **Module docstring.** Bound HTTP bodies and browser origins before route execution.
- **Symbols.** [`SecurityMiddleware`](src/marketing_ai/security/headers.py#L34), [`secure_send`](src/marketing_ai/security/headers.py#L50), [`reject`](src/marketing_ai/security/headers.py#L59), [`bounded_receive`](src/marketing_ai/security/headers.py#L132).
- **Imports locaux.** `api.error_handlers`, `core.errors`.
- **Tests b smiya related.** [test_headers.py](tests/security/test_headers.py).

#### [src/marketing_ai/security/rate_limit.py](src/marketing_ai/security/rate_limit.py)

- **Location.** `src/marketing_ai/security` · 124 source lines.
- **Module docstring.** Distributed HTTP admission for verified tenants and principals.
- **Symbols.** [`RateLimiter`](src/marketing_ai/security/rate_limit.py#L25), [`check`](src/marketing_ai/security/rate_limit.py#L26), [`UnavailableRateLimiter`](src/marketing_ai/security/rate_limit.py#L29), [`check`](src/marketing_ai/security/rate_limit.py#L30), [`RedisRateLimiter`](src/marketing_ai/security/rate_limit.py#L60), [`check`](src/marketing_ai/security/rate_limit.py#L79), [`is_ai_request`](src/marketing_ai/security/rate_limit.py#L118).
- **Imports locaux.** `core.errors`.

#### [src/marketing_ai/security/ssrf.py](src/marketing_ai/security/ssrf.py)

- **Location.** `src/marketing_ai/security` · 64 source lines.
- **Module docstring.** Central media-reference validation; deliberately performs no retrieval.
- **Symbols.** [`validate_media_host`](src/marketing_ai/security/ssrf.py#L13), [`validate_media_url`](src/marketing_ai/security/ssrf.py#L28).
- **Tests b smiya related.** [test_ssrf.py](tests/security/test_ssrf.py).

#### [src/marketing_ai/workers/assistant_retention.py](src/marketing_ai/workers/assistant_retention.py)

- **Location.** `src/marketing_ai/workers` · 69 source lines.
- **Module docstring.** Bounded scheduled removal of expired assistant data; never business dispatch.
- **Symbols.** [`purge_expired`](src/marketing_ai/workers/assistant_retention.py#L22), [`register_retention_task`](src/marketing_ai/workers/assistant_retention.py#L49), [`clean`](src/marketing_ai/workers/assistant_retention.py#L50).
- **Imports locaux.** `core.config`, `infrastructure.database.models.assistant`, `infrastructure.database.session`.
- **Tests b smiya related.** [test_assistant_retention.py](tests/integration/workers/test_assistant_retention.py).

#### [src/marketing_ai/workers/campaign_sync.py](src/marketing_ai/workers/campaign_sync.py)

- **Location.** `src/marketing_ai/workers` · 414 source lines.
- **Module docstring.** Worker composition for durable performance reads and bounded ID-only dispatch.
- **Symbols.** [`scan_sync_batch`](src/marketing_ai/workers/campaign_sync.py#L81), [`run_campaign_sync`](src/marketing_ai/workers/campaign_sync.py#L111), [`sync_commerce_observation`](src/marketing_ai/workers/campaign_sync.py#L192), [`RetryableSyncError`](src/marketing_ai/workers/campaign_sync.py#L246), [`register_sync_tasks`](src/marketing_ai/workers/campaign_sync.py#L265), [`start`](src/marketing_ai/workers/campaign_sync.py#L266), [`dispatch`](src/marketing_ai/workers/campaign_sync.py#L280), [`sync`](src/marketing_ai/workers/campaign_sync.py#L334), [`traced`](src/marketing_ai/workers/campaign_sync.py#L397), [`call`](src/marketing_ai/workers/campaign_sync.py#L398).
- **Imports locaux.** `application.analytics.commerce`, `application.campaigns.sync_performance`, `core.config`, `core.errors`, `core.logging`, `domain.advertising.value_objects`, `infrastructure.database.repositories.analytics`, `infrastructure.database.repositories.meta_connections`, `infrastructure.database.repositories.performance`.
- **Tests b smiya related.** [test_campaign_sync.py](tests/integration/workers/test_campaign_sync.py).

#### [src/marketing_ai/workers/celery_app.py](src/marketing_ai/workers/celery_app.py)

- **Location.** `src/marketing_ai/workers` · 134 source lines.
- **Module docstring.** Lazy Celery composition; JSON ID messages and ephemeral Redis broker only.
- **Symbols.** [`create_celery_app`](src/marketing_ai/workers/celery_app.py#L25), [`setup_safe_logging`](src/marketing_ai/workers/celery_app.py#L121).
- **Imports locaux.** `core.config`, `core.logging`, `infrastructure.redis.client`, `infrastructure.redis.locks`, `observability.celery`, `workers.assistant_retention`, `workers.campaign_sync`.

#### [src/marketing_ai/workers/publish_campaign.py](src/marketing_ai/workers/publish_campaign.py)

- **Location.** `src/marketing_ai/workers` · 28 source lines.
- **Module docstring.** Worker orchestration for one prepared publication; queue delivery remains infrastructure-owned.
- **Symbols.** [`run_publication`](src/marketing_ai/workers/publish_campaign.py#L13).
- **Imports locaux.** `application.campaigns.publish`, `domain.advertising.entities`.
- **Tests b smiya related.** [test_publish_campaign.py](tests/api/test_publish_campaign.py).

#### [src/marketing_ai/workers/reconciliation.py](src/marketing_ai/workers/reconciliation.py)

- **Location.** `src/marketing_ai/workers` · 148 source lines.
- **Module docstring.** Run bounded, row-locked reconciliation for stale Meta publication attempts.
- **Symbols.** [`utc_now`](src/marketing_ai/workers/reconciliation.py#L26), [`ReconciliationService`](src/marketing_ai/workers/reconciliation.py#L30), [`execute`](src/marketing_ai/workers/reconciliation.py#L31), [`StaleExecutionScanner`](src/marketing_ai/workers/reconciliation.py#L36), [`list_stale`](src/marketing_ai/workers/reconciliation.py#L37), [`bounded_backoff_seconds`](src/marketing_ai/workers/reconciliation.py#L42), [`reconcile_execution`](src/marketing_ai/workers/reconciliation.py#L66), [`reconcile_stale_executions`](src/marketing_ai/workers/reconciliation.py#L114).
- **Imports locaux.** `application.campaigns.reconcile`, `domain.advertising.entities`.
- **Tests b smiya related.** [test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py).


### Database evolution

#### [migrations/env.py](migrations/env.py)

- **Location.** `migrations` · 74 source lines.
- **Module docstring.** Run Alembic with application metadata and a secret environment URL.
- **Symbols.** [`run_migrations`](migrations/env.py#L40), [`run_online`](migrations/env.py#L46).
- **Imports locaux.** `core.config`, `infrastructure.database.base`, `infrastructure.database.models`.

#### [migrations/versions/0001_persistence_foundation.py](migrations/versions/0001_persistence_foundation.py)

- **Location.** `migrations/versions` · 18 source lines.
- **Module docstring.** Establish the migration lineage without introducing business tables.
- **Symbols.** [`upgrade`](migrations/versions/0001_persistence_foundation.py#L13), [`downgrade`](migrations/versions/0001_persistence_foundation.py#L17).

#### [migrations/versions/0002_create_meta_connections.py](migrations/versions/0002_create_meta_connections.py)

- **Location.** `migrations/versions` · 51 source lines.
- **Module docstring.** Create seller-scoped Meta connection metadata without credential plaintext.
- **Symbols.** [`upgrade`](migrations/versions/0002_create_meta_connections.py#L13), [`downgrade`](migrations/versions/0002_create_meta_connections.py#L49).

#### [migrations/versions/0003_create_campaign_drafts.py](migrations/versions/0003_create_campaign_drafts.py)

- **Location.** `migrations/versions` · 38 source lines.
- **Module docstring.** Create seller-scoped manually authored campaign proposals.
- **Symbols.** [`upgrade`](migrations/versions/0003_create_campaign_drafts.py#L13), [`downgrade`](migrations/versions/0003_create_campaign_drafts.py#L37).

#### [migrations/versions/0004_add_ai_proposal_fields.py](migrations/versions/0004_add_ai_proposal_fields.py)

- **Location.** `migrations/versions` · 34 source lines.
- **Module docstring.** Persist safe structured AI proposal evidence and bounded usage metadata.
- **Symbols.** [`upgrade`](migrations/versions/0004_add_ai_proposal_fields.py#L12), [`downgrade`](migrations/versions/0004_add_ai_proposal_fields.py#L23).

#### [migrations/versions/0005_create_approvals.py](migrations/versions/0005_create_approvals.py)

- **Location.** `migrations/versions` · 42 source lines.
- **Module docstring.** Create seller-scoped exact-payload human approvals.
- **Symbols.** [`upgrade`](migrations/versions/0005_create_approvals.py#L13), [`downgrade`](migrations/versions/0005_create_approvals.py#L41).

#### [migrations/versions/0006_create_campaign_executions.py](migrations/versions/0006_create_campaign_executions.py)

- **Location.** `migrations/versions` · 58 source lines.
- **Module docstring.** Create idempotent campaign publication execution records.
- **Symbols.** [`upgrade`](migrations/versions/0006_create_campaign_executions.py#L13), [`downgrade`](migrations/versions/0006_create_campaign_executions.py#L56).

#### [migrations/versions/0007_create_performance_snapshots.py](migrations/versions/0007_create_performance_snapshots.py)

- **Location.** `migrations/versions` · 57 source lines.
- **Module docstring.** Add authoritative observations with tenant identity and duplicate constraints.
- **Symbols.** [`upgrade`](migrations/versions/0007_create_performance_snapshots.py#L13), [`downgrade`](migrations/versions/0007_create_performance_snapshots.py#L55).

#### [migrations/versions/0008_analytics_performance_snapshots.py](migrations/versions/0008_analytics_performance_snapshots.py)

- **Location.** `migrations/versions` · 96 source lines.
- **Module docstring.** Extend existing performance evidence and add normalized commerce cohorts.
- **Symbols.** [`upgrade`](migrations/versions/0008_analytics_performance_snapshots.py#L13), [`downgrade`](migrations/versions/0008_analytics_performance_snapshots.py#L86).

#### [migrations/versions/0009_create_recommendations.py](migrations/versions/0009_create_recommendations.py)

- **Location.** `migrations/versions` · 66 source lines.
- **Module docstring.** Persist seller-owned advisory diagnoses and durable bounded AI-run reservations.
- **Symbols.** [`upgrade`](migrations/versions/0009_create_recommendations.py#L13), [`downgrade`](migrations/versions/0009_create_recommendations.py#L65).

#### [migrations/versions/0010_create_assistant_threads.py](migrations/versions/0010_create_assistant_threads.py)

- **Location.** `migrations/versions` · 100 source lines.
- **Module docstring.** Create bounded seller-owned assistant history and durable replay receipts.
- **Symbols.** [`upgrade`](migrations/versions/0010_create_assistant_threads.py#L13), [`downgrade`](migrations/versions/0010_create_assistant_threads.py#L97).

#### [migrations/versions/0011_create_audit_notifications.py](migrations/versions/0011_create_audit_notifications.py)

- **Location.** `migrations/versions` · 192 source lines.
- **Module docstring.** Atomic append-only auditing, global write control and dashboard notifications.
- **Symbols.** [`upgrade`](migrations/versions/0011_create_audit_notifications.py#L28), [`downgrade`](migrations/versions/0011_create_audit_notifications.py#L181).


### Backend tests and fixtures

#### [tests/ai_evals/test_assistant_intents.py](tests/ai_evals/test_assistant_intents.py)

- **Location.** `tests/ai_evals` · 285 source lines.
- **Module docstring.** Semantic evaluation of deterministic intent routing; no live-model claim.
- **Symbols.** [`test_each_intent_dispatches_exactly_one_approved_usecase`](tests/ai_evals/test_assistant_intents.py#L29), [`test_instruction_boundary_and_no_context_growth`](tests/ai_evals/test_assistant_intents.py#L63), [`test_malformed_adapter_response_and_token_limit_are_safe`](tests/ai_evals/test_assistant_intents.py#L92), [`test_deadline_observation_does_not_cancel_task`](tests/ai_evals/test_assistant_intents.py#L117), [`test_total_stream_deadline_includes_stalled_socket_send`](tests/ai_evals/test_assistant_intents.py#L145), [`chunks`](tests/ai_evals/test_assistant_intents.py#L150), [`receive`](tests/ai_evals/test_assistant_intents.py#L153), [`send`](tests/ai_evals/test_assistant_intents.py#L157), [`test_output_token_boundary_is_enforced`](tests/ai_evals/test_assistant_intents.py#L166), [`TokenActions`](tests/ai_evals/test_assistant_intents.py#L172), [`explain_campaign`](tests/ai_evals/test_assistant_intents.py#L173), [`test_zero_cost_budget_keeps_non_model_assistant_available`](tests/ai_evals/test_assistant_intents.py#L200).
- **Imports locaux.** `api.v1.assistant`, `application.assistant.router`, `application.assistant.send_message`, `application.proposals.generate_ai_proposal`, `core.config`, `core.errors`, `domain.advertising.enums`, `domain.identity.permissions`, `domain.identity.principal`.
- **Cases déclarés.** `test_each_intent_dispatches_exactly_one_approved_usecase`, `test_instruction_boundary_and_no_context_growth`, `test_malformed_adapter_response_and_token_limit_are_safe`, `test_deadline_observation_does_not_cancel_task`, `test_total_stream_deadline_includes_stalled_socket_send`, `test_output_token_boundary_is_enforced`, `test_zero_cost_budget_keeps_non_model_assistant_available`, `test_task_cancellation_persists_failure_and_replay_does_not_redispatch`, `test_finalization_failure_keeps_receipt_uncertain_and_never_repeats_capability`, `test_stream_retention_relationship_fails_during_settings_validation`.

#### [tests/ai_evals/test_campaign_analysis_eval.py](tests/ai_evals/test_campaign_analysis_eval.py)

- **Location.** `tests/ai_evals` · 113 source lines.
- **Module docstring.** Semantic diagnosis evaluations: outcomes, risk, contradictions and injection.
- **Symbols.** [`graph`](tests/ai_evals/test_campaign_analysis_eval.py#L24), [`test_semantic_campaign_cases`](tests/ai_evals/test_campaign_analysis_eval.py#L50), [`test_prompt_injection_and_hallucinations_never_become_advice`](tests/ai_evals/test_campaign_analysis_eval.py#L73), [`test_insufficient_data_is_deterministic_without_provider`](tests/ai_evals/test_campaign_analysis_eval.py#L103), [`test_no_customer_field_can_enter_context`](tests/ai_evals/test_campaign_analysis_eval.py#L110).
- **Imports locaux.** `ai.graphs.campaign_analysis`, `ai.graphs.campaign_creation`, `ai.nodes.analyze_performance`, `api.v1.recommendations`, `core.config`, `core.errors`, `domain.advertising.diagnosis`.
- **Cases déclarés.** `test_semantic_campaign_cases`, `test_prompt_injection_and_hallucinations_never_become_advice`, `test_insufficient_data_is_deterministic_without_provider`, `test_no_customer_field_can_enter_context`.

#### [tests/ai_evals/test_campaign_proposal_eval.py](tests/ai_evals/test_campaign_proposal_eval.py)

- **Location.** `tests/ai_evals` · 165 source lines.
- **Module docstring.** P10 bounded proposal-generation evaluations with authoritative eligibility facts.
- **Symbols.** [`policy`](tests/ai_evals/test_campaign_proposal_eval.py#L30), [`Loader`](tests/ai_evals/test_campaign_proposal_eval.py#L48), [`load`](tests/ai_evals/test_campaign_proposal_eval.py#L53), [`Provider`](tests/ai_evals/test_campaign_proposal_eval.py#L93), [`generate`](tests/ai_evals/test_campaign_proposal_eval.py#L97), [`test_eval_cases_terminate_with_deterministic_constraints`](tests/ai_evals/test_campaign_proposal_eval.py#L124).
- **Imports locaux.** `ai.graphs.campaign_creation`, `application.proposals.generate_ai_proposal`, `core.config`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.value_objects`, `infrastructure.llm.provider`.
- **Cases déclarés.** `test_eval_cases_terminate_with_deterministic_constraints`.

#### [tests/api/test_admin_controls.py](tests/api/test_admin_controls.py)

- **Location.** `tests/api` · 271 source lines.
- **Module docstring.** P19 admin HTTP/RBAC, fail-closed write admission and preserved diagnostics.
- **Symbols.** [`DeniedWrites`](tests/api/test_admin_controls.py#L35), [`assert_allowed`](tests/api/test_admin_controls.py#L39), [`MemoryControls`](tests/api/test_admin_controls.py#L43), [`assert_allowed`](tests/api/test_admin_controls.py#L48), [`get`](tests/api/test_admin_controls.py#L52), [`set`](tests/api/test_admin_controls.py#L55), [`Session`](tests/api/test_admin_controls.py#L71), [`commit`](tests/api/test_admin_controls.py#L72), [`test_admin_requires_both_explicit_capability_and_platform_flag`](tests/api/test_admin_controls.py#L86), [`session`](tests/api/test_admin_controls.py#L96), [`test_admin_auth_validation_stale_version_and_reads`](tests/api/test_admin_controls.py#L112), [`test_valid_publication_does_not_call_meta_when_control_denies`](tests/api/test_admin_controls.py#L151).
- **Imports locaux.** `api.dependencies`, `api.v1.admin`, `application.admin.controls`, `application.campaigns.pause`, `application.campaigns.resume`, `core.config`, `core.errors`, `domain.advertising.enums`, `infrastructure.integrations.meta.mcp_client`.
- **Cases déclarés.** `test_admin_requires_both_explicit_capability_and_platform_flag`, `test_admin_auth_validation_stale_version_and_reads`, `test_valid_publication_does_not_call_meta_when_control_denies`, `test_kill_switch_blocks_valid_pause_and_resume`, `test_reconciliation_keeps_reads_and_observed_repair_but_blocks_retry`, `test_transport_boundary_fails_closed_before_token_resolution_or_network`.

#### [tests/api/test_analytics.py](tests/api/test_analytics.py)

- **Location.** `tests/api` · 212 source lines.
- **Module docstring.** Real application read services through authenticated HTTP, with owned evidence.
- **Symbols.** [`test_owned_analytics_are_exact_safe_and_meta_labelled`](tests/api/test_analytics.py#L29), [`test_analytics_page_bounds_before_evidence_access`](tests/api/test_analytics.py#L75), [`test_invalid_identifiers_and_dates_do_not_read_evidence`](tests/api/test_analytics.py#L106), [`test_empty_list_and_daily_cursor_include_unknown_days`](tests/api/test_analytics.py#L141), [`test_analytics_date_range_boundary`](tests/api/test_analytics.py#L191).
- **Imports locaux.** `api.v1.analytics`, `application.analytics.metrics`, `core.config`.
- **Cases déclarés.** `test_owned_analytics_are_exact_safe_and_meta_labelled`, `test_analytics_page_bounds_before_evidence_access`, `test_invalid_identifiers_and_dates_do_not_read_evidence`, `test_empty_list_and_daily_cursor_include_unknown_days`, `test_analytics_date_range_boundary`.

#### [tests/api/test_approvals.py](tests/api/test_approvals.py)

- **Location.** `tests/api` · 157 source lines.
- **Module docstring.** P11 authenticated seller-scoped approval HTTP boundary tests.
- **Symbols.** [`Session`](tests/api/test_approvals.py#L29), [`commit`](tests/api/test_approvals.py#L32), [`pending_approval`](tests/api/test_approvals.py#L36), [`test_approval_routes_require_distinct_manage_and_approve_permissions`](tests/api/test_approvals.py#L51), [`RequestService`](tests/api/test_approvals.py#L60), [`execute`](tests/api/test_approvals.py#L61), [`DecisionService`](tests/api/test_approvals.py#L69), [`execute`](tests/api/test_approvals.py#L70), [`session_override`](tests/api/test_approvals.py#L92).
- **Imports locaux.** `api.dependencies`, `api.v1.campaign_proposals`, `application.proposals.decide_approval`, `application.proposals.request_approval`, `core.config`, `core.errors`, `domain.advertising.entities`, `domain.advertising.policies`, `domain.advertising.services`.
- **Cases déclarés.** `test_approval_routes_require_distinct_manage_and_approve_permissions`.

#### [tests/api/test_assistant_sse.py](tests/api/test_assistant_sse.py)

- **Location.** `tests/api` · 304 source lines.
- **Module docstring.** Real HTTP/SSE framing, authorization, safe errors and actual ASGI disconnect.
- **Symbols.** [`setup`](tests/api/test_assistant_sse.py#L24), [`thread`](tests/api/test_assistant_sse.py#L35), [`parse`](tests/api/test_assistant_sse.py#L41), [`test_sse_contract_durable_replay_and_owned_history`](tests/api/test_assistant_sse.py#L45), [`test_stream_errors_are_canonical_and_persisted`](tests/api/test_assistant_sse.py#L100), [`test_real_asgi_disconnect_preserves_dispatch_then_reconnects_without_duplicate`](tests/api/test_assistant_sse.py#L124), [`receive`](tests/api/test_assistant_sse.py#L136), [`send`](tests/api/test_assistant_sse.py#L144), [`test_thread_and_operation_idor_and_authentication`](tests/api/test_assistant_sse.py#L186), [`test_malformed_and_unsafe_requests`](tests/api/test_assistant_sse.py#L231), [`test_viewer_proposal_requires_manage_and_json_identifiers_parse`](tests/api/test_assistant_sse.py#L266).
- **Imports locaux.** `api.v1.assistant`, `application.assistant.router`, `application.assistant.send_message`, `core.config`, `core.errors`.
- **Cases déclarés.** `test_sse_contract_durable_replay_and_owned_history`, `test_stream_errors_are_canonical_and_persisted`, `test_real_asgi_disconnect_preserves_dispatch_then_reconnects_without_duplicate`, `test_thread_and_operation_idor_and_authentication`, `test_malformed_and_unsafe_requests`, `test_viewer_proposal_requires_manage_and_json_identifiers_parse`.

#### [tests/api/test_authentication.py](tests/api/test_authentication.py)

- **Location.** `tests/api` · 270 source lines.
- **Module docstring.** HTTP authentication boundary tests for P04.
- **Symbols.** [`compact_json`](tests/api/test_authentication.py#L25), [`signed_identity`](tests/api/test_authentication.py#L35), [`protected_endpoint`](tests/api/test_authentication.py#L56), [`protected`](tests/api/test_authentication.py#L58), [`test_verified_identity_populates_principal_and_seller_context`](tests/api/test_authentication.py#L65), [`test_missing_or_malformed_identity_is_unauthenticated`](tests/api/test_authentication.py#L84), [`test_expired_or_invalid_signed_identity_is_unauthenticated`](tests/api/test_authentication.py#L105), [`test_invalid_signature_and_algorithm_confusion_are_rejected`](tests/api/test_authentication.py#L116), [`test_authenticated_but_unauthorized_identity_is_forbidden`](tests/api/test_authentication.py#L132), [`test_identity_settings_are_required_and_signing_secret_is_not_serialized`](tests/api/test_authentication.py#L150), [`test_malformed_verifier_response_fails_closed_as_unauthenticated`](tests/api/test_authentication.py#L167), [`MalformedVerifier`](tests/api/test_authentication.py#L175).
- **Imports locaux.** `api.dependencies`, `core.config`, `domain.identity.permissions`, `domain.identity.principal`.
- **Cases déclarés.** `test_verified_identity_populates_principal_and_seller_context`, `test_missing_or_malformed_identity_is_unauthenticated`, `test_expired_or_invalid_signed_identity_is_unauthenticated`, `test_invalid_signature_and_algorithm_confusion_are_rejected`, `test_authenticated_but_unauthorized_identity_is_forbidden`, `test_identity_settings_are_required_and_signing_secret_is_not_serialized`, `test_malformed_verifier_response_fails_closed_as_unauthenticated`, `test_admin_capability_is_explicit_not_inferred_from_manager_role`, `test_invalid_identity_claim_shapes_fail_closed`, `test_audience_array_and_direct_permission_claim_are_valid`, `test_duplicate_json_claim_and_raw_token_are_not_accepted_or_logged`.

#### [tests/api/test_campaign_proposals.py](tests/api/test_campaign_proposals.py)

- **Location.** `tests/api` · 266 source lines.
- **Module docstring.** P09 authenticated HTTP boundary tests for campaign proposals.
- **Symbols.** [`Session`](tests/api/test_campaign_proposals.py#L32), [`commit`](tests/api/test_campaign_proposals.py#L35), [`draft`](tests/api/test_campaign_proposals.py#L39), [`test_proposals_auth_idempotency_status_and_tenant_context`](tests/api/test_campaign_proposals.py#L59), [`Create`](tests/api/test_campaign_proposals.py#L66), [`execute`](tests/api/test_campaign_proposals.py#L69), [`session_override`](tests/api/test_campaign_proposals.py#L75), [`test_proposal_get_hides_other_seller_draft_and_list_checks_bounds`](tests/api/test_campaign_proposals.py#L129), [`Get`](tests/api/test_campaign_proposals.py#L135), [`execute`](tests/api/test_campaign_proposals.py#L136), [`Repository`](tests/api/test_campaign_proposals.py#L144), [`list`](tests/api/test_campaign_proposals.py#L145).
- **Imports locaux.** `api.dependencies`, `api.v1.campaign_proposals`, `application.proposals.create_draft`, `application.proposals.generate_ai_proposal`, `application.proposals.list_drafts`, `core.config`, `core.errors`, `domain.advertising.repositories`.
- **Cases déclarés.** `test_proposals_auth_idempotency_status_and_tenant_context`, `test_proposal_get_hides_other_seller_draft_and_list_checks_bounds`, `test_unconfigured_reference_adapters_fail_closed`, `test_ai_proposal_generation_requires_permission_and_preserves_idempotency_status`.

#### [tests/api/test_campaigns.py](tests/api/test_campaigns.py)

- **Location.** `tests/api` · 416 source lines.
- **Module docstring.** P14 authenticated seller campaign API behavior tests.
- **Symbols.** [`Session`](tests/api/test_campaigns.py#L35), [`commit`](tests/api/test_campaigns.py#L38), [`view`](tests/api/test_campaigns.py#L42), [`test_campaign_list_is_authenticated_filtered_and_safe`](tests/api/test_campaigns.py#L60), [`List`](tests/api/test_campaigns.py#L67), [`execute`](tests/api/test_campaigns.py#L68), [`test_campaign_detail_uses_verified_seller_scope`](tests/api/test_campaigns.py#L133), [`Get`](tests/api/test_campaigns.py#L140), [`execute`](tests/api/test_campaigns.py#L141), [`test_campaign_actions_require_manage_permission_and_return_safe_states`](tests/api/test_campaigns.py#L166), [`Pause`](tests/api/test_campaigns.py#L181), [`execute`](tests/api/test_campaigns.py#L184).
- **Imports locaux.** `api.dependencies`, `api.v1.campaigns`, `application.campaigns.list_campaigns`, `application.campaigns.pause`, `core.config`, `core.errors`.
- **Cases déclarés.** `test_campaign_list_is_authenticated_filtered_and_safe`, `test_campaign_detail_uses_verified_seller_scope`, `test_campaign_actions_require_manage_permission_and_return_safe_states`, `test_campaign_list_cursor_returns_each_stable_row_once`, `test_campaign_list_validates_configured_page_bounds_and_date_ranges`, `test_campaign_action_rate_limit_hook_blocks_mutation`, `test_campaign_path_rejects_malformed_identifier`.

#### [tests/api/test_error_format.py](tests/api/test_error_format.py)

- **Location.** `tests/api` · 248 source lines.
- **Module docstring.** Error normalization and request isolation; routes exist only inside tests.
- **Symbols.** [`test_http_errors_are_safe_and_correlated`](tests/api/test_error_format.py#L20), [`endpoint`](tests/api/test_error_format.py#L23), [`test_unhandled_error_keeps_envelope_and_headers`](tests/api/test_error_format.py#L44), [`endpoint`](tests/api/test_error_format.py#L45), [`test_application_error_and_unknown_route_use_same_shape`](tests/api/test_error_format.py#L61), [`endpoint`](tests/api/test_error_format.py#L64), [`Payload`](tests/api/test_error_format.py#L74), [`test_request_validation_never_echoes_input`](tests/api/test_error_format.py#L81), [`endpoint`](tests/api/test_error_format.py#L84), [`test_unsafe_request_ids_are_replaced`](tests/api/test_error_format.py#L99), [`test_duplicate_header_is_not_trusted`](tests/api/test_error_format.py#L108), [`test_real_method_error_keeps_allow_header`](tests/api/test_error_format.py#L114).
- **Imports locaux.** `core.errors`, `core.logging`.
- **Cases déclarés.** `test_http_errors_are_safe_and_correlated`, `test_unhandled_error_keeps_envelope_and_headers`, `test_application_error_and_unknown_route_use_same_shape`, `test_request_validation_never_echoes_input`, `test_unsafe_request_ids_are_replaced`, `test_duplicate_header_is_not_trusted`, `test_real_method_error_keeps_allow_header`, `test_request_logs_are_correlated_without_sensitive_inputs`, `test_concurrent_request_context_is_isolated`, `test_uuid_shaped_invalid_headers_are_replaced`, `test_success_ids_are_normalized_and_new_requests_get_fresh_ids`, `test_invalid_response_schema_is_safe_and_correlated`, `test_failed_request_does_not_leak_secret_or_context_to_next_request`, `test_query_and_path_errors_do_not_echo_invalid_identifiers`.

#### [tests/api/test_health.py](tests/api/test_health.py)

- **Location.** `tests/api` · 190 source lines.
- **Module docstring.** Actual ASGI/lifespan health behavior, including bounded injected failures.
- **Symbols.** [`test_health_with_explicit_empty_test_registry`](tests/api/test_health.py#L18), [`test_readiness_fails_closed_but_liveness_remains_independent`](tests/api/test_health.py#L27), [`probe`](tests/api/test_health.py#L35), [`test_readiness_checks_run_concurrently`](tests/api/test_health.py#L60), [`a`](tests/api/test_health.py#L63), [`b`](tests/api/test_health.py#L68), [`test_probe_failures_are_dependency_errors_not_caller_auth_errors`](tests/api/test_health.py#L79), [`probe`](tests/api/test_health.py#L82), [`test_partial_readiness_failure_then_recovery`](tests/api/test_health.py#L91), [`stable`](tests/api/test_health.py#L95), [`recovering`](tests/api/test_health.py#L99), [`test_liveness_responds_while_readiness_is_waiting`](tests/api/test_health.py#L117).
- **Imports locaux.** `api.dependencies`, `core.config`, `core.errors`, `main`.
- **Cases déclarés.** `test_health_with_explicit_empty_test_registry`, `test_readiness_fails_closed_but_liveness_remains_independent`, `test_readiness_checks_run_concurrently`, `test_probe_failures_are_dependency_errors_not_caller_auth_errors`, `test_partial_readiness_failure_then_recovery`, `test_liveness_responds_while_readiness_is_waiting`, `test_cancelled_readiness_request_cleans_up_all_probes`, `test_probe_registration_rejects_unbounded_deadlines`, `test_duplicate_probe_names_are_rejected`.

#### [tests/api/test_meta_ad_accounts.py](tests/api/test_meta_ad_accounts.py)

- **Location.** `tests/api` · 66 source lines.
- **Module docstring.** P08 authenticated tenant scope tests for read-only Meta routes.
- **Symbols.** [`test_ad_accounts_require_identity_and_expose_only_context_seller`](tests/api/test_meta_ad_accounts.py#L20), [`Accounts`](tests/api/test_meta_ad_accounts.py#L25), [`execute`](tests/api/test_meta_ad_accounts.py#L26), [`test_insights_rejects_bad_date_range_in_use_case`](tests/api/test_meta_ad_accounts.py#L48), [`Insights`](tests/api/test_meta_ad_accounts.py#L51), [`execute`](tests/api/test_meta_ad_accounts.py#L52).
- **Imports locaux.** `api.v1.meta_connections`, `core.config`, `domain.advertising.meta_gateway`.
- **Cases déclarés.** `test_ad_accounts_require_identity_and_expose_only_context_seller`, `test_insights_rejects_bad_date_range_in_use_case`.

#### [tests/api/test_meta_connection_api.py](tests/api/test_meta_connection_api.py)

- **Location.** `tests/api` · 136 source lines.
- **Module docstring.** P07 tenant, permission, request-validation, and transaction-boundary tests.
- **Symbols.** [`Session`](tests/api/test_meta_connection_api.py#L24), [`commit`](tests/api/test_meta_connection_api.py#L27), [`test_meta_routes_require_authenticated_manager`](tests/api/test_meta_connection_api.py#L32), [`test_meta_start_validates_required_identifiers_and_scopes`](tests/api/test_meta_connection_api.py#L47), [`test_meta_routes_pass_only_verified_seller_scope_and_commit_local_changes`](tests/api/test_meta_connection_api.py#L80), [`Connect`](tests/api/test_meta_connection_api.py#L87), [`start`](tests/api/test_meta_connection_api.py#L88), [`List`](tests/api/test_meta_connection_api.py#L92), [`execute`](tests/api/test_meta_connection_api.py#L93), [`Disconnect`](tests/api/test_meta_connection_api.py#L97), [`revoke_local`](tests/api/test_meta_connection_api.py#L98), [`revoke_credential`](tests/api/test_meta_connection_api.py#L102).
- **Imports locaux.** `api.dependencies`, `api.v1.meta_connections`, `application.meta.connect`, `application.meta.list_connections`, `core.config`.
- **Cases déclarés.** `test_meta_routes_require_authenticated_manager`, `test_meta_start_validates_required_identifiers_and_scopes`, `test_meta_routes_pass_only_verified_seller_scope_and_commit_local_changes`.

#### [tests/api/test_notifications.py](tests/api/test_notifications.py)

- **Location.** `tests/api` · 125 source lines.
- **Module docstring.** Seller notification HTTP ownership, permission, pagination and acknowledgement.
- **Symbols.** [`Store`](tests/api/test_notifications.py#L24), [`refresh`](tests/api/test_notifications.py#L32), [`list`](tests/api/test_notifications.py#L35), [`acknowledge`](tests/api/test_notifications.py#L41), [`test_feed_auth_scope_and_idempotent_read`](tests/api/test_notifications.py#L53), [`test_notification_limits_malformed_and_spoofed_identifiers`](tests/api/test_notifications.py#L87), [`test_all_notification_messages_are_controlled`](tests/api/test_notifications.py#L120).
- **Imports locaux.** `api.dependencies`, `api.v1.notifications`, `application.notifications.service`, `core.config`.
- **Cases déclarés.** `test_feed_auth_scope_and_idempotent_read`, `test_notification_limits_malformed_and_spoofed_identifiers`, `test_all_notification_messages_are_controlled`.

#### [tests/api/test_publish_campaign.py](tests/api/test_publish_campaign.py)

- **Location.** `tests/api` · 127 source lines.
- **Module docstring.** P12 authenticated publication route and idempotency-status tests.
- **Symbols.** [`Session`](tests/api/test_publish_campaign.py#L26), [`commit`](tests/api/test_publish_campaign.py#L29), [`execution`](tests/api/test_publish_campaign.py#L33), [`test_publish_requires_manage_permission_and_replays_same_execution`](tests/api/test_publish_campaign.py#L55), [`Service`](tests/api/test_publish_campaign.py#L63), [`prepare`](tests/api/test_publish_campaign.py#L66), [`claim`](tests/api/test_publish_campaign.py#L75), [`dispatch`](tests/api/test_publish_campaign.py#L81), [`session_override`](tests/api/test_publish_campaign.py#L85).
- **Imports locaux.** `api.dependencies`, `api.v1.campaign_proposals`, `application.campaigns.publish`, `core.config`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`.
- **Cases déclarés.** `test_publish_requires_manage_permission_and_replays_same_execution`.

#### [tests/api/test_recommendations.py](tests/api/test_recommendations.py)

- **Location.** `tests/api` · 227 source lines.
- **Module docstring.** Authenticated HTTP through real analysis/list use cases, with controlled ports.
- **Symbols.** [`test_analysis_is_owned_advisory_persisted_and_replayed`](tests/api/test_recommendations.py#L25), [`test_young_or_missing_evidence_returns_explicit_uncertainty`](tests/api/test_recommendations.py#L83), [`test_unsupported_input_never_reaches_model`](tests/api/test_recommendations.py#L107), [`test_recommendation_pages_validate_bounds_and_cursor_scope`](tests/api/test_recommendations.py#L137), [`test_provider_timeout_returns_safe_error_without_false_advice`](tests/api/test_recommendations.py#L169), [`test_repeated_inflight_http_request_returns_pending_without_second_call`](tests/api/test_recommendations.py#L194), [`BlockingProvider`](tests/api/test_recommendations.py#L200), [`generate`](tests/api/test_recommendations.py#L201).
- **Imports locaux.** `api.v1.recommendations`, `application.recommendations.list_recommendations`, `core.config`, `infrastructure.llm.provider`.
- **Cases déclarés.** `test_analysis_is_owned_advisory_persisted_and_replayed`, `test_young_or_missing_evidence_returns_explicit_uncertainty`, `test_unsupported_input_never_reaches_model`, `test_recommendation_pages_validate_bounds_and_cursor_scope`, `test_provider_timeout_returns_safe_error_without_false_advice`, `test_repeated_inflight_http_request_returns_pending_without_second_call`.

#### [tests/conftest.py](tests/conftest.py)

- **Location.** `tests` · 85 source lines.
- **Module docstring.** Isolated application fixtures; no database, network or credentials required.
- **Symbols.** [`database_test_values`](tests/conftest.py#L19), [`identity_test_values`](tests/conftest.py#L34), [`settings_values`](tests/conftest.py#L46), [`settings`](tests/conftest.py#L64), [`app`](tests/conftest.py#L69), [`anyio_backend`](tests/conftest.py#L74), [`client`](tests/conftest.py#L79).
- **Imports locaux.** `core.config`, `main`.

#### [tests/contract/internal/test_catalog_contract.py](tests/contract/internal/test_catalog_contract.py)

- **Location.** `tests/contract/internal` · 302 source lines.
- **Module docstring.** P06 Catalog read-adapter contract tests.
- **Symbols.** [`config`](tests/contract/internal/test_catalog_contract.py#L33), [`product_payload`](tests/contract/internal/test_catalog_contract.py#L42), [`test_catalog_sends_service_and_seller_identity_and_hides_foreign_product`](tests/contract/internal/test_catalog_contract.py#L53), [`handler`](tests/contract/internal/test_catalog_contract.py#L56), [`test_catalog_distinguishes_timeout_from_malformed_response`](tests/contract/internal/test_catalog_contract.py#L85), [`timeout`](tests/contract/internal/test_catalog_contract.py#L88), [`test_context_aggregates_only_typed_seller_scoped_facts`](tests/contract/internal/test_catalog_contract.py#L111), [`Readers`](tests/contract/internal/test_catalog_contract.py#L126), [`get_product`](tests/contract/internal/test_catalog_contract.py#L127), [`get_summary`](tests/contract/internal/test_catalog_contract.py#L130), [`get_outcome_summary`](tests/contract/internal/test_catalog_contract.py#L133), [`get_creative`](tests/contract/internal/test_catalog_contract.py#L138).
- **Imports locaux.** `application.context.product_context`, `core.config`, `core.errors`, `infrastructure.integrations.catalog.client`, `infrastructure.integrations.catalog.schemas`, `infrastructure.integrations.common`, `infrastructure.integrations.content_hub.schemas`, `infrastructure.integrations.inventory.schemas`, `infrastructure.integrations.orders.schemas`.
- **Cases déclarés.** `test_catalog_sends_service_and_seller_identity_and_hides_foreign_product`, `test_catalog_distinguishes_timeout_from_malformed_response`, `test_context_aggregates_only_typed_seller_scoped_facts`, `test_client_settings_factory_requires_complete_typed_configuration`, `test_transport_config_rejects_paths_and_does_not_reveal_service_identity`, `test_catalog_requires_margin_input_for_financial_policy`, `test_context_rejects_foreign_facts_from_a_replacement_reader`, `test_catalog_translates_rate_and_service_identity_failures`, `test_catalog_translates_connection_failure_after_bounded_retries`, `test_context_returns_no_partial_result_when_one_required_read_fails`.

#### [tests/contract/internal/test_content_hub_contract.py](tests/contract/internal/test_content_hub_contract.py)

- **Location.** `tests/contract/internal` · 109 source lines.
- **Module docstring.** P06 Content Hub read-adapter contract tests.
- **Symbols.** [`creative_payload`](tests/contract/internal/test_content_hub_contract.py#L25), [`test_content_hub_accepts_only_selected_creative_from_approved_https_host`](tests/contract/internal/test_content_hub_contract.py#L37), [`test_content_hub_rejects_unapproved_or_non_https_media_without_fetching`](tests/contract/internal/test_content_hub_contract.py#L54), [`test_content_hub_hides_foreign_creative_existence`](tests/contract/internal/test_content_hub_contract.py#L74), [`test_content_hub_rejects_creative_without_lifecycle_status`](tests/contract/internal/test_content_hub_contract.py#L94).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.content_hub.client`.
- **Cases déclarés.** `test_content_hub_accepts_only_selected_creative_from_approved_https_host`, `test_content_hub_rejects_unapproved_or_non_https_media_without_fetching`, `test_content_hub_hides_foreign_creative_existence`, `test_content_hub_rejects_creative_without_lifecycle_status`.

#### [tests/contract/internal/test_diagnosis_context.py](tests/contract/internal/test_diagnosis_context.py)

- **Location.** `tests/contract/internal` · 117 source lines.
- **Module docstring.** P06 source adapters to P16 metrics to P17 safe graph; no raw product text.
- **Symbols.** [`test_untrusted_product_text_and_foreign_stock_cannot_enter_ai`](tests/contract/internal/test_diagnosis_context.py#L32), [`handler`](tests/contract/internal/test_diagnosis_context.py#L45).
- **Imports locaux.** `api.v1.analytics`, `api.v1.recommendations`, `application.analytics.metrics`, `application.recommendations.context`, `core.config`, `core.errors`, `infrastructure.integrations.catalog.client`, `infrastructure.integrations.common`, `infrastructure.integrations.diagnosis`.
- **Cases déclarés.** `test_untrusted_product_text_and_foreign_stock_cannot_enter_ai`.

#### [tests/contract/internal/test_inventory_contract.py](tests/contract/internal/test_inventory_contract.py)

- **Location.** `tests/contract/internal` · 66 source lines.
- **Module docstring.** P06 Inventory read-adapter contract tests.
- **Symbols.** [`test_inventory_maps_only_nonnegative_summary_for_requested_product`](tests/contract/internal/test_inventory_contract.py#L26), [`handler`](tests/contract/internal/test_inventory_contract.py#L29), [`test_inventory_rejects_malformed_or_wrong_product_payload`](tests/contract/internal/test_inventory_contract.py#L50).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.inventory.client`.
- **Cases déclarés.** `test_inventory_maps_only_nonnegative_summary_for_requested_product`, `test_inventory_rejects_malformed_or_wrong_product_payload`.

#### [tests/contract/internal/test_orders_analytics_contract.py](tests/contract/internal/test_orders_analytics_contract.py)

- **Location.** `tests/contract/internal` · 150 source lines.
- **Module docstring.** Aggregate Orders request contract and adversarial payload/scope checks.
- **Symbols.** [`payload`](tests/contract/internal/test_orders_analytics_contract.py#L21), [`test_orders_adapter_sends_get_scope_dates_and_no_pii`](tests/contract/internal/test_orders_analytics_contract.py#L40), [`respond`](tests/contract/internal/test_orders_analytics_contract.py#L54), [`test_raw_money_coercion_and_pii_are_rejected`](tests/contract/internal/test_orders_analytics_contract.py#L94), [`test_wrong_binding_period_or_future_as_of_never_enters_application`](tests/contract/internal/test_orders_analytics_contract.py#L118).
- **Imports locaux.** `application.analytics.metrics`, `core.config`, `core.errors`, `infrastructure.integrations.orders.analytics`, `infrastructure.integrations.orders.client`, `application.analytics.commerce`.
- **Cases déclarés.** `test_orders_adapter_sends_get_scope_dates_and_no_pii`, `test_raw_money_coercion_and_pii_are_rejected`, `test_wrong_binding_period_or_future_as_of_never_enters_application`.

#### [tests/contract/internal/test_orders_contract.py](tests/contract/internal/test_orders_contract.py)

- **Location.** `tests/contract/internal` · 81 source lines.
- **Module docstring.** P06 Orders read-adapter contract tests.
- **Symbols.** [`test_orders_maps_aggregate_outcomes_without_binary_float_rates`](tests/contract/internal/test_orders_contract.py#L27), [`test_orders_rejects_float_rate_and_maps_dependency_unavailable_after_bounded_retries`](tests/contract/internal/test_orders_contract.py#L47), [`unavailable`](tests/contract/internal/test_orders_contract.py#L70).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.common`, `infrastructure.integrations.orders.client`.
- **Cases déclarés.** `test_orders_maps_aggregate_outcomes_without_binary_float_rates`, `test_orders_rejects_float_rate_and_maps_dependency_unavailable_after_bounded_retries`.

#### [tests/contract/meta/test_meta_campaign_action_contract.py](tests/contract/meta/test_meta_campaign_action_contract.py)

- **Location.** `tests/contract/meta` · 208 source lines.
- **Module docstring.** P14 fixed-shape contract tests for deterministic Meta campaign status actions.
- **Symbols.** [`Resolver`](tests/contract/meta/test_meta_campaign_action_contract.py#L19), [`resolve`](tests/contract/meta/test_meta_campaign_action_contract.py#L20), [`test_status_action_uses_an_allowlisted_idempotent_mutation_shape`](tests/contract/meta/test_meta_campaign_action_contract.py#L33), [`handler`](tests/contract/meta/test_meta_campaign_action_contract.py#L38), [`test_status_action_timeout_is_not_retried_and_gateway_rejects_wrong_result`](tests/contract/meta/test_meta_campaign_action_contract.py#L79), [`timeout`](tests/contract/meta/test_meta_campaign_action_contract.py#L82), [`WrongMutation`](tests/contract/meta/test_meta_campaign_action_contract.py#L104), [`pause_campaign`](tests/contract/meta/test_meta_campaign_action_contract.py#L105), [`ExpiredResolver`](tests/contract/meta/test_meta_campaign_action_contract.py#L125), [`resolve`](tests/contract/meta/test_meta_campaign_action_contract.py#L126), [`test_status_action_translates_definite_rate_and_connection_failures`](tests/contract/meta/test_meta_campaign_action_contract.py#L139), [`handler`](tests/contract/meta/test_meta_campaign_action_contract.py#L144).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.meta.gateway`, `infrastructure.integrations.meta.mcp_client`, `infrastructure.integrations.meta.mutations`.
- **Cases déclarés.** `test_status_action_uses_an_allowlisted_idempotent_mutation_shape`, `test_status_action_timeout_is_not_retried_and_gateway_rejects_wrong_result`, `test_status_action_translates_definite_rate_and_connection_failures`, `test_expired_credential_and_malformed_status_response_fail_closed`.

#### [tests/contract/meta/test_meta_gateway_contract.py](tests/contract/meta/test_meta_gateway_contract.py)

- **Location.** `tests/contract/meta` · 152 source lines.
- **Module docstring.** P08 transport contract tests for the allowlisted Meta MCP read adapter.
- **Symbols.** [`Resolver`](tests/contract/meta/test_meta_gateway_contract.py#L15), [`resolve`](tests/contract/meta/test_meta_gateway_contract.py#L16), [`config`](tests/contract/meta/test_meta_gateway_contract.py#L21), [`test_allowlisted_accounts_read_uses_fixed_transport_shape`](tests/contract/meta/test_meta_gateway_contract.py#L26), [`handler`](tests/contract/meta/test_meta_gateway_contract.py#L29), [`test_read_client_translates_safe_provider_failures`](tests/contract/meta/test_meta_gateway_contract.py#L53), [`test_read_client_retries_only_transient_safe_read`](tests/contract/meta/test_meta_gateway_contract.py#L68), [`handler`](tests/contract/meta/test_meta_gateway_contract.py#L71), [`test_client_config_rejects_credentials_paths_and_unbounded_values`](tests/contract/meta/test_meta_gateway_contract.py#L84), [`test_expired_or_unresolvable_credential_never_reaches_transport`](tests/contract/meta/test_meta_gateway_contract.py#L98), [`FailingResolver`](tests/contract/meta/test_meta_gateway_contract.py#L99), [`resolve`](tests/contract/meta/test_meta_gateway_contract.py#L100).
- **Imports locaux.** `core.errors`, `infrastructure.integrations.meta.mcp_client`.
- **Cases déclarés.** `test_allowlisted_accounts_read_uses_fixed_transport_shape`, `test_read_client_translates_safe_provider_failures`, `test_read_client_retries_only_transient_safe_read`, `test_client_config_rejects_credentials_paths_and_unbounded_values`, `test_expired_or_unresolvable_credential_never_reaches_transport`, `test_safe_read_retries_timeout_and_connection_failures`, `test_rate_limit_hint_above_timeout_fails_without_retry`.

#### [tests/contract/meta/test_meta_publish_contract.py](tests/contract/meta/test_meta_publish_contract.py)

- **Location.** `tests/contract/meta` · 239 source lines.
- **Module docstring.** P12 fixed-shape contract for the single safe paused Meta publication tool.
- **Symbols.** [`Resolver`](tests/contract/meta/test_meta_publish_contract.py#L18), [`resolve`](tests/contract/meta/test_meta_publish_contract.py#L19), [`request`](tests/contract/meta/test_meta_publish_contract.py#L24), [`test_publish_uses_only_the_fixed_paused_composite_tool`](tests/contract/meta/test_meta_publish_contract.py#L39), [`handler`](tests/contract/meta/test_meta_publish_contract.py#L42), [`test_ambiguous_write_timeout_is_not_retried`](tests/contract/meta/test_meta_publish_contract.py#L75), [`timeout`](tests/contract/meta/test_meta_publish_contract.py#L78), [`test_gateway_requires_all_identifiers_before_it_accepts_paused_success`](tests/contract/meta/test_meta_publish_contract.py#L98), [`Mutation`](tests/contract/meta/test_meta_publish_contract.py#L103), [`create_paused_campaign`](tests/contract/meta/test_meta_publish_contract.py#L104), [`MissingIdentifier`](tests/contract/meta/test_meta_publish_contract.py#L123), [`create_paused_campaign`](tests/contract/meta/test_meta_publish_contract.py#L124).
- **Imports locaux.** `core.errors`, `domain.advertising.meta_gateway`, `infrastructure.integrations.meta.mcp_client`, `infrastructure.integrations.meta.mutations`, `infrastructure.integrations.meta.gateway`.
- **Cases déclarés.** `test_publish_uses_only_the_fixed_paused_composite_tool`, `test_ambiguous_write_timeout_is_not_retried`, `test_gateway_requires_all_identifiers_before_it_accepts_paused_success`, `test_expired_credential_blocks_publish_before_an_http_call`, `test_publish_connection_failure_is_not_retried`, `test_publish_rate_limit_is_a_safe_non_retried_failure`, `test_publish_rejects_a_malformed_meta_response`.

#### [tests/dr/test_restore_procedure.py](tests/dr/test_restore_procedure.py)

- **Location.** `tests/dr` · 1213 source lines.
- **Module docstring.** P23 actual encrypted snapshot restore plus adversarial recovery boundaries.
- **Symbols.** [`test_rpo_boundary`](tests/dr/test_restore_procedure.py#L47), [`test_rto_boundary`](tests/dr/test_restore_procedure.py#L60), [`test_future_recovery_point_rejected`](tests/dr/test_restore_procedure.py#L74), [`test_missing_watchdog_rejected_before_commands`](tests/dr/test_restore_procedure.py#L85), [`test_unsafe_inputs_rejected`](tests/dr/test_restore_procedure.py#L91), [`test_unpinned_image_rejected_before_backup_access`](tests/dr/test_restore_procedure.py#L105), [`test_expired_rto_rejected_before_backup_access`](tests/dr/test_restore_procedure.py#L118), [`test_command_timeout_has_safe_error`](tests/dr/test_restore_procedure.py#L131), [`dr_settings`](tests/dr/test_restore_procedure.py#L144), [`migrated_dr`](tests/dr/test_restore_procedure.py#L159), [`backup_evidence`](tests/dr/test_restore_procedure.py#L183), [`seed`](tests/dr/test_restore_procedure.py#L217).
- **Imports locaux.** `core.config`, `infrastructure.database.models.campaigns`, `infrastructure.database.session`, `operations.recovery`.
- **Cases déclarés.** `test_rpo_boundary`, `test_rto_boundary`, `test_future_recovery_point_rejected`, `test_missing_watchdog_rejected_before_commands`, `test_unsafe_inputs_rejected`, `test_unpinned_image_rejected_before_backup_access`, `test_expired_rto_rejected_before_backup_access`, `test_command_timeout_has_safe_error`, `test_actual_signed_encrypted_backup_restores_and_application_reads`, `test_restore_rejects_corruption_and_inconsistent_state`, `test_readonly_application_smoke_rejects_write_permissions`, `test_pg_dump_equivalent_constraint_casts_preserve_policy`, `test_whole_recovery_watchdog_bounds_python_work`, `test_helper_failure_withholds_stderr_and_service_secrets`.

#### [tests/integration/analytics/test_snapshot_repository.py](tests/integration/analytics/test_snapshot_repository.py)

- **Location.** `tests/integration/analytics` · 369 source lines.
- **Module docstring.** Real PostgreSQL latest-day aggregation, tenant keys, concurrency and rollback.
- **Symbols.** [`analytics_database`](tests/integration/analytics/test_snapshot_repository.py#L52), [`owned_campaign`](tests/integration/analytics/test_snapshot_repository.py#L71), [`test_worker_retry_keeps_meta_commit_and_resumes_failed_commerce`](tests/integration/analytics/test_snapshot_repository.py#L81), [`Redis`](tests/integration/analytics/test_snapshot_repository.py#L111), [`aclose`](tests/integration/analytics/test_snapshot_repository.py#L112), [`Orders`](tests/integration/analytics/test_snapshot_repository.py#L115), [`get_campaign_outcomes`](tests/integration/analytics/test_snapshot_repository.py#L118), [`test_latest_per_day_is_not_sum_of_cumulative_buckets`](tests/integration/analytics/test_snapshot_repository.py#L170), [`test_concurrent_commerce_delivery_is_unique_and_first_assumption_is_preserved`](tests/integration/analytics/test_snapshot_repository.py#L243), [`store`](tests/integration/analytics/test_snapshot_repository.py#L252), [`test_late_return_revises_original_cohort_and_transaction_rollback`](tests/integration/analytics/test_snapshot_repository.py#L289), [`test_database_enforces_tenant_parent_and_nonnegative_values`](tests/integration/analytics/test_snapshot_repository.py#L342).
- **Imports locaux.** `api.v1.analytics`, `application.analytics.commerce`, `application.analytics.metrics`, `application.campaigns.sync_performance`, `core.config`, `core.errors`, `domain.advertising.meta_gateway`, `domain.advertising.value_objects`, `infrastructure.database.models.analytics`.
- **Cases déclarés.** `test_worker_retry_keeps_meta_commit_and_resumes_failed_commerce`, `test_latest_per_day_is_not_sum_of_cumulative_buckets`, `test_concurrent_commerce_delivery_is_unique_and_first_assumption_is_preserved`, `test_late_return_revises_original_cohort_and_transaction_rollback`, `test_database_enforces_tenant_parent_and_nonnegative_values`.

#### [tests/integration/approvals/test_approval_repository.py](tests/integration/approvals/test_approval_repository.py)

- **Location.** `tests/integration/approvals` · 189 source lines.
- **Module docstring.** P11 real-PostgreSQL approval tenancy, exact-payload uniqueness, and decisions.
- **Symbols.** [`database_settings`](tests/integration/approvals/test_approval_repository.py#L36), [`database`](tests/integration/approvals/test_approval_repository.py#L44), [`test_approval_repository_is_tenant_scoped_and_exact_payload_idempotent`](tests/integration/approvals/test_approval_repository.py#L65), [`test_concurrent_identical_approval_creates_one_logical_record`](tests/integration/approvals/test_approval_repository.py#L135), [`create_once`](tests/integration/approvals/test_approval_repository.py#L162).
- **Imports locaux.** `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.repositories`, `domain.advertising.services`, `infrastructure.database.models.approvals`, `infrastructure.database.repositories.approvals`, `infrastructure.database.repositories.campaign_drafts`.
- **Cases déclarés.** `test_approval_repository_is_tenant_scoped_and_exact_payload_idempotent`, `test_concurrent_identical_approval_creates_one_logical_record`.

#### [tests/integration/assistant/test_repository.py](tests/integration/assistant/test_repository.py)

- **Location.** `tests/integration/assistant` · 545 source lines.
- **Module docstring.** Real PostgreSQL assistant tenancy, constraints, quotas, replay and P10 dispatch.
- **Symbols.** [`assistant_database`](tests/integration/assistant/test_repository.py#L52), [`create`](tests/integration/assistant/test_repository.py#L73), [`reserve`](tests/integration/assistant/test_repository.py#L82), [`test_sql_same_key_concurrency_dispatches_once_and_replay_survives_new_process`](tests/integration/assistant/test_repository.py#L110), [`store`](tests/integration/assistant/test_repository.py#L121), [`test_composite_tenant_and_state_constraints_cannot_be_bypassed`](tests/integration/assistant/test_repository.py#L163), [`test_per_minute_admission_and_daily_count_exact_boundaries`](tests/integration/assistant/test_repository.py#L207), [`test_budget_reservation_releases_known_cost_but_failure_keeps_allowance`](tests/integration/assistant/test_repository.py#L249), [`test_history_prunes_text_but_retains_receipts_and_expiry_cascades`](tests/integration/assistant/test_repository.py#L301), [`test_assistant_composes_real_p10_graph_and_commits_unpublished_draft`](tests/integration/assistant/test_repository.py#L355), [`References`](tests/integration/assistant/test_repository.py#L376), [`validate`](tests/integration/assistant/test_repository.py#L377).
- **Imports locaux.** `api.v1`, `api.v1.assistant`, `application.assistant.contracts`, `application.assistant.router`, `application.assistant.send_message`, `application.proposals.create_draft`, `application.proposals.generate_ai_proposal`, `core.config`, `core.errors`.
- **Cases déclarés.** `test_sql_same_key_concurrency_dispatches_once_and_replay_survives_new_process`, `test_composite_tenant_and_state_constraints_cannot_be_bypassed`, `test_per_minute_admission_and_daily_count_exact_boundaries`, `test_budget_reservation_releases_known_cost_but_failure_keeps_allowance`, `test_history_prunes_text_but_retains_receipts_and_expiry_cascades`, `test_assistant_composes_real_p10_graph_and_commits_unpublished_draft`, `test_bounded_retention_batch_and_near_expiry_admission`, `test_thread_creation_is_bounded_per_seller_day`, `test_default_http_composition_uses_real_sql_and_read_capabilities`.

#### [tests/integration/audit/test_audit_immutability.py](tests/integration/audit/test_audit_immutability.py)

- **Location.** `tests/integration/audit` · 773 source lines.
- **Module docstring.** Real PostgreSQL P19 atomic audit, barriers, notification producers and tenancy.
- **Symbols.** [`audit_database`](tests/integration/audit/test_audit_immutability.py#L46), [`admin`](tests/integration/audit/test_audit_immutability.py#L67), [`seed_draft`](tests/integration/audit/test_audit_immutability.py#L71), [`test_database_owner_cannot_modify_delete_or_truncate_audit_through_normal_dml`](tests/integration/audit/test_audit_immutability.py#L103), [`test_audit_context_safe_diff_atomic_rollback_and_pool_nonleak`](tests/integration/audit/test_audit_immutability.py#L115), [`test_explicit_audit_append_is_transactional_and_has_no_mutation_repository`](tests/integration/audit/test_audit_immutability.py#L159), [`test_switch_retry_concurrency_audit_version_conflict_and_commit_rollback`](tests/integration/audit/test_audit_immutability.py#L183), [`disable`](tests/integration/audit/test_audit_immutability.py#L190), [`test_acknowledged_disable_drains_shared_write_barrier_and_later_admission_denies`](tests/integration/audit/test_audit_immutability.py#L255), [`admitted`](tests/integration/audit/test_audit_immutability.py#L261), [`disable`](tests/integration/audit/test_audit_immutability.py#L270), [`test_actual_meta_transport_obeys_sql_state_and_missing_store_fails_closed`](tests/integration/audit/test_audit_immutability.py#L296).
- **Imports locaux.** `application.admin.controls`, `application.audit.service`, `application.notifications.service`, `core.config`, `core.errors`, `domain.identity.permissions`, `domain.identity.principal`, `infrastructure.database.models.audit`, `infrastructure.database.models.campaigns`.
- **Cases déclarés.** `test_database_owner_cannot_modify_delete_or_truncate_audit_through_normal_dml`, `test_audit_context_safe_diff_atomic_rollback_and_pool_nonleak`, `test_explicit_audit_append_is_transactional_and_has_no_mutation_repository`, `test_switch_retry_concurrency_audit_version_conflict_and_commit_rollback`, `test_acknowledged_disable_drains_shared_write_barrier_and_later_admission_denies`, `test_actual_meta_transport_obeys_sql_state_and_missing_store_fails_closed`, `test_notification_retry_tenant_cursor_read_and_page_boundaries`, `test_dashboard_expiry_disabled_refresh_is_bounded_and_retry_safe`, `test_publication_recommendation_and_stock_notifications_are_atomic_and_deduplicated`, `test_default_http_composition_admin_and_notification_scope`, `test_durable_write_admission_survives_outer_rollback_and_missing_audit_store_blocks`, `test_authoritative_control_database_unavailability_maps_to_safe_dependency_error`, `test_disable_lock_timeout_does_not_claim_an_effective_switch`, `test_default_http_valid_pause_is_blocked_then_enabled_and_audited`.

#### [tests/integration/campaigns/test_campaign_read_repository.py](tests/integration/campaigns/test_campaign_read_repository.py)

- **Location.** `tests/integration/campaigns` · 320 source lines.
- **Module docstring.** P14 real-PostgreSQL checks for seller campaign read-model pagination and isolation.
- **Symbols.** [`database_settings`](tests/integration/campaigns/test_campaign_read_repository.py#L42), [`database`](tests/integration/campaigns/test_campaign_read_repository.py#L50), [`test_campaign_read_repository_pages_in_stable_order_and_hides_other_sellers`](tests/integration/campaigns/test_campaign_read_repository.py#L136), [`test_action_uncertainty_is_filterable_without_entering_publication_recovery`](tests/integration/campaigns/test_campaign_read_repository.py#L187), [`get_connected_for_ad_account`](tests/integration/campaigns/test_campaign_read_repository.py#L220), [`pause_campaign`](tests/integration/campaigns/test_campaign_read_repository.py#L231), [`resume_campaign`](tests/integration/campaigns/test_campaign_read_repository.py#L242), [`test_concurrent_pause_requests_make_one_external_mutation`](tests/integration/campaigns/test_campaign_read_repository.py#L282), [`pause`](tests/integration/campaigns/test_campaign_read_repository.py#L291).
- **Imports locaux.** `application.campaigns.list_campaigns`, `application.campaigns.pause`, `core.config`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `infrastructure.database.models.approvals`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.repositories.audit`.
- **Cases déclarés.** `test_campaign_read_repository_pages_in_stable_order_and_hides_other_sellers`, `test_action_uncertainty_is_filterable_without_entering_publication_recovery`, `test_concurrent_pause_requests_make_one_external_mutation`.

#### [tests/integration/campaigns/test_publish_idempotency.py](tests/integration/campaigns/test_publish_idempotency.py)

- **Location.** `tests/integration/campaigns` · 336 source lines.
- **Module docstring.** P12 real-PostgreSQL execution and seller idempotency persistence checks.
- **Symbols.** [`database_settings`](tests/integration/campaigns/test_publish_idempotency.py#L40), [`database`](tests/integration/campaigns/test_publish_idempotency.py#L48), [`test_execution_idempotency_is_tenant_scoped_and_persists_partial_state`](tests/integration/campaigns/test_publish_idempotency.py#L69), [`test_concurrent_idempotency_record_creation_returns_one_execution`](tests/integration/campaigns/test_publish_idempotency.py#L166), [`create_once`](tests/integration/campaigns/test_publish_idempotency.py#L226), [`test_actual_publication_commits_consumed_decision_and_replays_after_session_restart`](tests/integration/campaigns/test_publish_idempotency.py#L239), [`publisher`](tests/integration/campaigns/test_publish_idempotency.py#L277).
- **Imports locaux.** `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.repositories`, `infrastructure.database.repositories.approvals`, `infrastructure.database.repositories.campaign_drafts`, `infrastructure.database.repositories.executions`, `infrastructure.database.repositories.idempotency`.
- **Cases déclarés.** `test_execution_idempotency_is_tenant_scoped_and_persists_partial_state`, `test_concurrent_idempotency_record_creation_returns_one_execution`, `test_actual_publication_commits_consumed_decision_and_replays_after_session_restart`.

#### [tests/integration/campaigns/test_reconciliation.py](tests/integration/campaigns/test_reconciliation.py)

- **Location.** `tests/integration/campaigns` · 208 source lines.
- **Module docstring.** P13 real-PostgreSQL stale scanning and row-lock recovery checks.
- **Symbols.** [`database_settings`](tests/integration/campaigns/test_reconciliation.py#L38), [`database`](tests/integration/campaigns/test_reconciliation.py#L46), [`create_execution`](tests/integration/campaigns/test_reconciliation.py#L67), [`test_scanner_selects_only_stale_recoverable_states_in_bounded_order`](tests/integration/campaigns/test_reconciliation.py#L123), [`test_row_lock_serializes_two_recovery_workers_for_one_execution`](tests/integration/campaigns/test_reconciliation.py#L168), [`second_worker`](tests/integration/campaigns/test_reconciliation.py#L179).
- **Imports locaux.** `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.repositories`, `infrastructure.database.repositories.approvals`, `infrastructure.database.repositories.campaign_drafts`, `infrastructure.database.repositories.executions`, `infrastructure.database.repositories.reconciliation`.
- **Cases déclarés.** `test_scanner_selects_only_stale_recoverable_states_in_bounded_order`, `test_row_lock_serializes_two_recovery_workers_for_one_execution`.

#### [tests/integration/database/conftest.py](tests/integration/database/conftest.py)

- **Location.** `tests/integration/database` · 1 source lines.
- **Module docstring.** Disposable PostgreSQL fixtures are registered from tests.support.postgres.

#### [tests/integration/database/test_migrations.py](tests/integration/database/test_migrations.py)

- **Location.** `tests/integration/database` · 145 source lines.
- **Module docstring.** Real empty-database migration and metadata checks; no developer database.
- **Symbols.** [`migration_config`](tests/integration/database/test_migrations.py#L25), [`test_empty_database_migrates_to_head_and_matches_metadata`](tests/integration/database/test_migrations.py#L40), [`verify`](tests/integration/database/test_migrations.py#L45), [`test_smoke_cli_uses_environment_url_with_percent_encoded_password`](tests/integration/database/test_migrations.py#L83), [`test_failed_alembic_command_does_not_leak_database_url`](tests/integration/database/test_migrations.py#L97), [`test_multiple_heads_are_detected_before_any_database_change`](tests/integration/database/test_migrations.py#L124), [`verify_empty`](tests/integration/database/test_migrations.py#L137).
- **Imports locaux.** `core.config`, `infrastructure.database.migrations`, `infrastructure.database.session`.
- **Cases déclarés.** `test_empty_database_migrates_to_head_and_matches_metadata`, `test_smoke_cli_uses_environment_url_with_percent_encoded_password`, `test_failed_alembic_command_does_not_leak_database_url`, `test_multiple_heads_are_detected_before_any_database_change`.

#### [tests/integration/database/test_session.py](tests/integration/database/test_session.py)

- **Location.** `tests/integration/database` · 231 source lines.
- **Module docstring.** Exercise real PostgreSQL commits, rollback, isolation, pool bounds and health.
- **Symbols.** [`db_settings`](tests/integration/database/test_session.py#L34), [`database`](tests/integration/database/test_session.py#L42), [`count_rows`](tests/integration/database/test_session.py#L52), [`test_commit_and_parameterized_values`](tests/integration/database/test_session.py#L57), [`test_failed_use_case_rolls_back`](tests/integration/database/test_session.py#L74), [`test_unique_violation_rolls_back_partial_work`](tests/integration/database/test_session.py#L86), [`test_session_exit_never_silently_commits`](tests/integration/database/test_session.py#L95), [`test_nested_transaction_ownership_is_rejected`](tests/integration/database/test_session.py#L101), [`test_cancellation_rolls_back_and_releases_connection`](tests/integration/database/test_session.py#L111), [`use_case`](tests/integration/database/test_session.py#L114), [`test_concurrent_tasks_have_distinct_sessions`](tests/integration/database/test_session.py#L135), [`use_case`](tests/integration/database/test_session.py#L139).
- **Imports locaux.** `api.dependencies`, `core.config`, `infrastructure.database.session`, `infrastructure.database.transaction`, `main`.
- **Cases déclarés.** `test_commit_and_parameterized_values`, `test_failed_use_case_rolls_back`, `test_unique_violation_rolls_back_partial_work`, `test_session_exit_never_silently_commits`, `test_nested_transaction_ownership_is_rejected`, `test_cancellation_rolls_back_and_releases_connection`, `test_concurrent_tasks_have_distinct_sessions`, `test_concurrent_requests_have_distinct_sessions`, `test_pool_is_bounded_and_recovers_after_exhaustion`, `test_real_database_readiness_and_independent_liveness`, `test_database_readiness_metrics`.

#### [tests/integration/deployment/test_release_gates.py](tests/integration/deployment/test_release_gates.py)

- **Location.** `tests/integration/deployment` · 319 source lines.
- **Module docstring.** Prove orchestration stops on migration errors and restores compatible images.
- **Symbols.** [`Host`](tests/integration/deployment/test_release_gates.py#L27), [`migrate`](tests/integration/deployment/test_release_gates.py#L32), [`verify_schema`](tests/integration/deployment/test_release_gates.py#L37), [`rollout`](tests/integration/deployment/test_release_gates.py#L40), [`sandbox`](tests/integration/deployment/test_release_gates.py#L43), [`record_success`](tests/integration/deployment/test_release_gates.py#L48), [`stop_bootstrap`](tests/integration/deployment/test_release_gates.py#L51), [`operation_settings`](tests/integration/deployment/test_release_gates.py#L56), [`release`](tests/integration/deployment/test_release_gates.py#L74), [`test_migration_failure_never_rolls_out`](tests/integration/deployment/test_release_gates.py#L80), [`test_failed_release_restores_previous_without_downgrade`](tests/integration/deployment/test_release_gates.py#L88), [`smoke`](tests/integration/deployment/test_release_gates.py#L94).
- **Imports locaux.** `core.config`, `operations.deploy`, `operations.releases`.
- **Cases déclarés.** `test_migration_failure_never_rolls_out`, `test_failed_release_restores_previous_without_downgrade`, `test_monitor_failure_rejects_promotion`, `test_review_rejects_incompatible_rollback_before_mutation`, `test_review_rejects_changed_migration_bytes`, `test_staging_receipt_requires_every_critical_scenario`, `test_production_reuses_staging_without_financial_sandbox_actions`, `test_host_metadata_rejects_untrusted_release_inputs`, `test_unknown_or_destructive_migration_cannot_pass_exact_review`, `test_failed_bootstrap_stops_candidate_and_never_claims_image_rollback`, `test_failed_receipt_write_keeps_previous_accepted_state`.

#### [tests/integration/deployment/test_smoke_http.py](tests/integration/deployment/test_smoke_http.py)

- **Location.** `tests/integration/deployment` · 139 source lines.
- **Module docstring.** Real HTTP smoke contract, including redirect refusal and safe credential handling.
- **Symbols.** [`server`](tests/integration/deployment/test_smoke_http.py#L18), [`Handler`](tests/integration/deployment/test_smoke_http.py#L19), [`do_GET`](tests/integration/deployment/test_smoke_http.py#L20), [`log_message`](tests/integration/deployment/test_smoke_http.py#L41), [`configured`](tests/integration/deployment/test_smoke_http.py#L55), [`test_smoke_reads_health_and_authenticated_path`](tests/integration/deployment/test_smoke_http.py#L69), [`test_smoke_never_accepts_redirect_or_error`](tests/integration/deployment/test_smoke_http.py#L82), [`test_untrusted_origin_rejected`](tests/integration/deployment/test_smoke_http.py#L100), [`test_malformed_success_response_rejects_promotion`](tests/integration/deployment/test_smoke_http.py#L106), [`test_missing_smoke_configuration_fails_before_http`](tests/integration/deployment/test_smoke_http.py#L114), [`test_operational_deadlines_require_positive_explicit_values`](tests/integration/deployment/test_smoke_http.py#L133).
- **Imports locaux.** `core.config`, `operations.smoke`.
- **Cases déclarés.** `test_smoke_reads_health_and_authenticated_path`, `test_smoke_never_accepts_redirect_or_error`, `test_untrusted_origin_rejected`, `test_malformed_success_response_rejects_promotion`, `test_missing_smoke_configuration_fails_before_http`, `test_operational_deadlines_require_positive_explicit_values`.

#### [tests/integration/meta/test_meta_connection_repository.py](tests/integration/meta/test_meta_connection_repository.py)

- **Location.** `tests/integration/meta` · 227 source lines.
- **Module docstring.** Real PostgreSQL lifecycle, isolation, replay, and revocation tests for P07.
- **Symbols.** [`db_settings`](tests/integration/meta/test_meta_connection_repository.py#L34), [`migrated_database`](tests/integration/meta/test_meta_connection_repository.py#L42), [`start_connection`](tests/integration/meta/test_meta_connection_repository.py#L64), [`complete_connection`](tests/integration/meta/test_meta_connection_repository.py#L82), [`test_repository_enforces_tenant_scope_and_persists_only_reference`](tests/integration/meta/test_meta_connection_repository.py#L116), [`test_replayed_concurrent_callback_has_one_winner_and_one_active_link`](tests/integration/meta/test_meta_connection_repository.py#L146), [`test_disconnect_commits_local_revocation_before_vault_failure`](tests/integration/meta/test_meta_connection_repository.py#L188), [`FailingVault`](tests/integration/meta/test_meta_connection_repository.py#L191), [`revoke`](tests/integration/meta/test_meta_connection_repository.py#L192).
- **Imports locaux.** `application.meta.connect`, `application.meta.disconnect`, `core.config`, `core.errors`, `infrastructure.crypto.token_vault`, `infrastructure.database.models.meta`, `infrastructure.database.repositories.meta_connections`, `infrastructure.database.session`.
- **Cases déclarés.** `test_repository_enforces_tenant_scope_and_persists_only_reference`, `test_replayed_concurrent_callback_has_one_winner_and_one_active_link`, `test_disconnect_commits_local_revocation_before_vault_failure`.

#### [tests/integration/observability/conftest.py](tests/integration/observability/conftest.py)

- **Location.** `tests/integration/observability` · 5 source lines.
- **Module docstring.** Reuse isolated Redis fixture for backlog verification; no user services.

#### [tests/integration/observability/test_database_observation.py](tests/integration/observability/test_database_observation.py)

- **Location.** `tests/integration/observability` · 106 source lines.
- **Module docstring.** Real PostgreSQL tracing and read-only SQL/Redis backlog observations.
- **Symbols.** [`test_real_queries_are_child_spans_without_sql_or_parameters`](tests/integration/observability/test_database_observation.py#L28), [`test_backlog_uses_real_read_only_sql_and_all_redis_priority_lists`](tests/integration/observability/test_database_observation.py#L71).
- **Imports locaux.** `core.config`, `core.telemetry`, `infrastructure.database.session`, `observability.backlog`.
- **Cases déclarés.** `test_real_queries_are_child_spans_without_sql_or_parameters`, `test_backlog_uses_real_read_only_sql_and_all_redis_priority_lists`.

#### [tests/integration/observability/test_export_boundaries.py](tests/integration/observability/test_export_boundaries.py)

- **Location.** `tests/integration/observability` · 174 source lines.
- **Module docstring.** Real SDK transport boundaries and worker headers using synthetic local data.
- **Symbols.** [`test_real_otlp_batch_export_contains_only_controlled_fields`](tests/integration/observability/test_export_boundaries.py#L28), [`Collector`](tests/integration/observability/test_export_boundaries.py#L31), [`do_POST`](tests/integration/observability/test_export_boundaries.py#L32), [`log_message`](tests/integration/observability/test_export_boundaries.py#L37), [`test_real_sentry_sdk_scrubs_scope_exception_and_extra_before_transport`](tests/integration/observability/test_export_boundaries.py#L75), [`Capture`](tests/integration/observability/test_export_boundaries.py#L78), [`capture_envelope`](tests/integration/observability/test_export_boundaries.py#L79), [`test_worker_continues_parent_trace_and_publisher_injects_only_traceparent`](tests/integration/observability/test_export_boundaries.py#L113), [`send`](tests/integration/observability/test_export_boundaries.py#L123), [`test_multiprocess_metrics_include_worker_process_observations`](tests/integration/observability/test_export_boundaries.py#L147).
- **Imports locaux.** `core.config`, `core.telemetry`, `observability`, `workers.celery_app`.
- **Cases déclarés.** `test_real_otlp_batch_export_contains_only_controlled_fields`, `test_real_sentry_sdk_scrubs_scope_exception_and_extra_before_transport`, `test_worker_continues_parent_trace_and_publisher_injects_only_traceparent`, `test_multiprocess_metrics_include_worker_process_observations`.

#### [tests/integration/observability/test_trace_propagation.py](tests/integration/observability/test_trace_propagation.py)

- **Location.** `tests/integration/observability` · 247 source lines.
- **Module docstring.** Exercise HTTP/graph/provider/Meta SDK nesting and fail-safe private export.
- **Symbols.** [`runtime`](tests/integration/observability/test_trace_propagation.py#L37), [`test_http_graph_llm_meta_share_trace_without_sensitive_export`](tests/integration/observability/test_trace_propagation.py#L44), [`Transport`](tests/integration/observability/test_trace_propagation.py#L50), [`complete_json`](tests/integration/observability/test_trace_propagation.py#L51), [`use_case`](tests/integration/observability/test_trace_propagation.py#L75), [`workflow`](tests/integration/observability/test_trace_propagation.py#L95), [`test_exporter_failure_does_not_change_http_result`](tests/integration/observability/test_trace_propagation.py#L158), [`Broken`](tests/integration/observability/test_trace_propagation.py#L159), [`export`](tests/integration/observability/test_trace_propagation.py#L160), [`test_scrubber_rebuilds_payload_with_no_exception_user_or_breadcrumb_data`](tests/integration/observability/test_trace_propagation.py#L171), [`test_concurrent_contexts_and_cancellation_are_isolated`](tests/integration/observability/test_trace_propagation.py#L187), [`run`](tests/integration/observability/test_trace_propagation.py#L191).
- **Imports locaux.** `core.config`, `core.logging`, `core.telemetry`, `infrastructure.integrations.meta.gateway`, `infrastructure.integrations.meta.mcp_client`, `infrastructure.llm.client`, `main`, `infrastructure.llm.provider`.
- **Cases déclarés.** `test_http_graph_llm_meta_share_trace_without_sensitive_export`, `test_exporter_failure_does_not_change_http_result`, `test_scrubber_rebuilds_payload_with_no_exception_user_or_breadcrumb_data`, `test_concurrent_contexts_and_cancellation_are_isolated`, `test_metrics_endpoint_requires_separate_scrape_credential_and_security_headers`.

#### [tests/integration/proposals/test_campaign_draft_repository.py](tests/integration/proposals/test_campaign_draft_repository.py)

- **Location.** `tests/integration/proposals` · 342 source lines.
- **Module docstring.** P09 real-PostgreSQL tests for proposal tenancy, cursors, and idempotency.
- **Symbols.** [`database_settings`](tests/integration/proposals/test_campaign_draft_repository.py#L42), [`database`](tests/integration/proposals/test_campaign_draft_repository.py#L50), [`proposal`](tests/integration/proposals/test_campaign_draft_repository.py#L71), [`limits`](tests/integration/proposals/test_campaign_draft_repository.py#L96), [`References`](tests/integration/proposals/test_campaign_draft_repository.py#L104), [`validate`](tests/integration/proposals/test_campaign_draft_repository.py#L109), [`test_repository_is_tenant_scoped_and_cursor_is_deterministic`](tests/integration/proposals/test_campaign_draft_repository.py#L115), [`test_repository_unique_idempotency_constraint_allows_only_one_row`](tests/integration/proposals/test_campaign_draft_repository.py#L142), [`test_create_draft_reuses_same_payload_and_rejects_conflicting_key`](tests/integration/proposals/test_campaign_draft_repository.py#L173), [`test_concurrent_same_idempotency_key_creates_one_logical_draft`](tests/integration/proposals/test_campaign_draft_repository.py#L214), [`create_once`](tests/integration/proposals/test_campaign_draft_repository.py#L229), [`test_http_creation_commits_only_owned_draft`](tests/integration/proposals/test_campaign_draft_repository.py#L245).
- **Imports locaux.** `api.v1.campaign_proposals`, `application.proposals.create_draft`, `core.config`, `core.errors`, `domain.advertising.repositories`, `infrastructure.database.repositories.campaign_drafts`, `infrastructure.database.session`, `main`.
- **Cases déclarés.** `test_repository_is_tenant_scoped_and_cursor_is_deterministic`, `test_repository_unique_idempotency_constraint_allows_only_one_row`, `test_create_draft_reuses_same_payload_and_rejects_conflicting_key`, `test_concurrent_same_idempotency_key_creates_one_logical_draft`, `test_http_creation_commits_only_owned_draft`, `test_ai_generation_metadata_and_usage_are_tenant_scoped`.

#### [tests/integration/recommendations/test_repository.py](tests/integration/recommendations/test_repository.py)

- **Location.** `tests/integration/recommendations` · 396 source lines.
- **Module docstring.** Real PostgreSQL P17 schema, quota concurrency, advice persistence and rollback.
- **Symbols.** [`recommendation_database`](tests/integration/recommendations/test_repository.py#L54), [`populated`](tests/integration/recommendations/test_repository.py#L73), [`test_actual_analytics_to_graph_to_persisted_advice_and_replay`](tests/integration/recommendations/test_repository.py#L122), [`test_concurrent_identical_reservations_are_one_run`](tests/integration/recommendations/test_repository.py#L179), [`reserve`](tests/integration/recommendations/test_repository.py#L186), [`test_concurrent_different_keys_cannot_spend_same_daily_reservation`](tests/integration/recommendations/test_repository.py#L208), [`reserve`](tests/integration/recommendations/test_repository.py#L214), [`test_failed_provider_conservatively_accounts_unknown_cost`](tests/integration/recommendations/test_repository.py#L240), [`test_finalization_guard_rollback_and_foreign_seller_constraint`](tests/integration/recommendations/test_repository.py#L284), [`test_persisted_proposal_usage_is_included_with_exact_integer_reservation`](tests/integration/recommendations/test_repository.py#L363).
- **Imports locaux.** `ai.nodes.analyze_performance`, `api.v1.analytics`, `api.v1.recommendations`, `application.analytics.metrics`, `application.recommendations.analyze_campaign`, `application.recommendations.context`, `core.config`, `core.errors`, `domain.advertising.meta_gateway`.
- **Cases déclarés.** `test_actual_analytics_to_graph_to_persisted_advice_and_replay`, `test_concurrent_identical_reservations_are_one_run`, `test_concurrent_different_keys_cannot_spend_same_daily_reservation`, `test_failed_provider_conservatively_accounts_unknown_cost`, `test_finalization_guard_rollback_and_foreign_seller_constraint`, `test_persisted_proposal_usage_is_included_with_exact_integer_reservation`.

#### [tests/integration/test_container.py](tests/integration/test_container.py)

- **Location.** `tests/integration` · 206 source lines.
- **Module docstring.** Real Docker checks: explicit -m container, unique resources, no user services.
- **Symbols.** [`docker`](tests/integration/test_container.py#L21), [`build_context`](tests/integration/test_container.py#L28), [`image`](tests/integration/test_container.py#L56), [`test_runtime_is_nonroot_and_excludes_development_files`](tests/integration/test_container.py#L65), [`test_default_command_serves_http_without_external_services`](tests/integration/test_container.py#L105), [`test_dockerignore_excludes_secrets_from_build_context`](tests/integration/test_container.py#L187).
- **Cases déclarés.** `test_runtime_is_nonroot_and_excludes_development_files`, `test_default_command_serves_http_without_external_services`, `test_dockerignore_excludes_secrets_from_build_context`.

#### [tests/integration/workers/conftest.py](tests/integration/workers/conftest.py)

- **Location.** `tests/integration/workers` · 27 source lines.
- **Module docstring.** Synthetic bounded worker settings; never production defaults or developer secrets.
- **Symbols.** [`worker_values`](tests/integration/workers/conftest.py#L11), [`worker_settings`](tests/integration/workers/conftest.py#L26).
- **Imports locaux.** `core.config`.

#### [tests/integration/workers/test_assistant_retention.py](tests/integration/workers/test_assistant_retention.py)

- **Location.** `tests/integration/workers` · 32 source lines.
- **Module docstring.** Celery maintenance schedule and bounded, credential-free retention continuation.
- **Symbols.** [`test_retention_schedule_and_bounded_followup`](tests/integration/workers/test_assistant_retention.py#L13), [`purge`](tests/integration/workers/test_assistant_retention.py#L22), [`send`](tests/integration/workers/test_assistant_retention.py#L26).
- **Imports locaux.** `core.config`, `workers`, `workers.celery_app`.
- **Cases déclarés.** `test_retention_schedule_and_bounded_followup`.

#### [tests/integration/workers/test_campaign_sync.py](tests/integration/workers/test_campaign_sync.py)

- **Location.** `tests/integration/workers` · 662 source lines.
- **Module docstring.** Sync flow plus real PostgreSQL idempotency, tenancy, crash and retention checks.
- **Symbols.** [`service`](tests/integration/workers/test_campaign_sync.py#L41), [`test_duplicate_delivery_skips_provider_and_cross_seller_is_hidden`](tests/integration/workers/test_campaign_sync.py#L53), [`test_provider_failures_never_persist_partial_snapshot`](tests/integration/workers/test_campaign_sync.py#L90), [`test_malformed_binding_and_busy_lease_fail_safely`](tests/integration/workers/test_campaign_sync.py#L107), [`test_backfill_limit_boundary`](tests/integration/workers/test_campaign_sync.py#L128), [`database`](tests/integration/workers/test_campaign_sync.py#L149), [`seed`](tests/integration/workers/test_campaign_sync.py#L167), [`test_concurrent_delivery_is_unique_even_without_redis_locks`](tests/integration/workers/test_campaign_sync.py#L220), [`sync`](tests/integration/workers/test_campaign_sync.py#L228), [`test_crash_before_commit_rolls_back_and_redelivery_recovers`](tests/integration/workers/test_campaign_sync.py#L250), [`test_database_rejects_foreign_seller_and_retention_is_bounded`](tests/integration/workers/test_campaign_sync.py#L280), [`test_complete_worker_http_mapping_and_postgres_persistence`](tests/integration/workers/test_campaign_sync.py#L332).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.config`, `core.errors`, `domain.advertising.meta_gateway`, `infrastructure.database.models.approvals`, `infrastructure.database.models.campaigns`, `infrastructure.database.models.executions`, `infrastructure.database.models.performance`, `infrastructure.database.repositories.performance`.
- **Cases déclarés.** `test_duplicate_delivery_skips_provider_and_cross_seller_is_hidden`, `test_provider_failures_never_persist_partial_snapshot`, `test_malformed_binding_and_busy_lease_fail_safely`, `test_backfill_limit_boundary`, `test_concurrent_delivery_is_unique_even_without_redis_locks`, `test_crash_before_commit_rolls_back_and_redelivery_recovers`, `test_database_rejects_foreign_seller_and_retention_is_bounded`, `test_complete_worker_http_mapping_and_postgres_persistence`, `test_cancelled_sync_does_not_write_snapshot`, `test_scheduler_scans_stable_bounded_pages_across_sellers`, `test_offset_bucket_uses_utc_reporting_date`, `test_metrics_must_fit_postgres_integer_storage`, `test_commit_then_lost_ack_redelivery_works_during_redis_outage`, `test_unpublished_execution_is_not_a_sync_target`.

#### [tests/integration/workers/test_celery_config.py](tests/integration/workers/test_celery_config.py)

- **Location.** `tests/integration/workers` · 639 source lines.
- **Module docstring.** Verify actual Celery composition, JSON-only tasks, bounded retries and dispatch.
- **Symbols.** [`test_safe_celery_config_and_named_business_cadence`](tests/integration/workers/test_celery_config.py#L23), [`test_missing_worker_configuration_is_explicit`](tests/integration/workers/test_celery_config.py#L45), [`test_worker_operational_limits_are_bounded`](tests/integration/workers/test_celery_config.py#L55), [`test_task_limit_relationship_boundaries`](tests/integration/workers/test_celery_config.py#L70), [`test_dispatch_is_bounded_and_contains_only_ids_and_bucket`](tests/integration/workers/test_celery_config.py#L81), [`scan`](tests/integration/workers/test_celery_config.py#L91), [`send`](tests/integration/workers/test_celery_config.py#L101), [`test_task_executes_composition_and_restores_context`](tests/integration/workers/test_celery_config.py#L123), [`run`](tests/integration/workers/test_celery_config.py#L128), [`test_task_retries_only_transient_read_failures`](tests/integration/workers/test_celery_config.py#L166), [`run`](tests/integration/workers/test_celery_config.py#L169), [`test_permanent_failures_are_not_retried`](tests/integration/workers/test_celery_config.py#L201).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.config`, `core.errors`, `core.logging`, `workers`, `workers.celery_app`, `infrastructure.redis.locks`.
- **Cases déclarés.** `test_safe_celery_config_and_named_business_cadence`, `test_missing_worker_configuration_is_explicit`, `test_worker_operational_limits_are_bounded`, `test_task_limit_relationship_boundaries`, `test_dispatch_is_bounded_and_contains_only_ids_and_bucket`, `test_task_executes_composition_and_restores_context`, `test_task_retries_only_transient_read_failures`, `test_permanent_failures_are_not_retried`, `test_import_has_no_settings_or_network_access`, `test_task_retry_limit_is_enforced`, `test_shared_environment_requires_protected_redis_url`, `test_celery_apps_do_not_share_environment_concurrency`, `test_real_celery_cli_loads_factory_without_import_time_services`, `test_visibility_exceeds_retry_eta`.

#### [tests/integration/workers/test_local_probe_registration.py](tests/integration/workers/test_local_probe_registration.py)

- **Location.** `tests/integration/workers` · 23 source lines.
- **Module docstring.** The local diagnostic must register on the worker's already finalized app.
- **Symbols.** [`test_local_probe_registers_on_existing_worker`](tests/integration/workers/test_local_probe_registration.py#L12).
- **Imports locaux.** `core.config`, `workers`.
- **Cases déclarés.** `test_local_probe_registers_on_existing_worker`.

#### [tests/integration/workers/test_redis_coordination.py](tests/integration/workers/test_redis_coordination.py)

- **Location.** `tests/integration/workers` · 142 source lines.
- **Module docstring.** Disposable real Redis: leases, atomic quotas, broker JSON delivery and cleanup.
- **Symbols.** [`docker`](tests/integration/workers/test_redis_coordination.py#L27), [`redis_settings`](tests/integration/workers/test_redis_coordination.py#L34), [`test_real_redis_lease_exclusion_owner_safe_release_and_atomic_rate`](tests/integration/workers/test_redis_coordination.py#L67), [`request`](tests/integration/workers/test_redis_coordination.py#L95), [`test_actual_celery_worker_consumes_json_task_from_redis`](tests/integration/workers/test_redis_coordination.py#L116), [`run`](tests/integration/workers/test_redis_coordination.py#L122).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.config`, `core.errors`, `infrastructure.redis.client`, `infrastructure.redis.locks`, `workers`, `workers.celery_app`.
- **Cases déclarés.** `test_real_redis_lease_exclusion_owner_safe_release_and_atomic_rate`, `test_actual_celery_worker_consumes_json_task_from_redis`.

#### [tests/resilience/test_double_worker.py](tests/resilience/test_double_worker.py)

- **Location.** `tests/resilience` · 215 source lines.
- **Module docstring.** P13 worker tests for safe retry bounds and duplicate recovery delivery.
- **Symbols.** [`execution`](tests/resilience/test_double_worker.py#L20), [`OneLogicalRecovery`](tests/resilience/test_double_worker.py#L36), [`execute`](tests/resilience/test_double_worker.py#L42), [`SafeReadThenPublished`](tests/resilience/test_double_worker.py#L62), [`execute`](tests/resilience/test_double_worker.py#L67), [`test_two_workers_cannot_duplicate_one_follow_up_mutation`](tests/resilience/test_double_worker.py#L85), [`commit`](tests/resilience/test_double_worker.py#L90), [`test_safe_read_retry_uses_bounded_jittered_backoff`](tests/resilience/test_double_worker.py#L121), [`commit`](tests/resilience/test_double_worker.py#L126), [`sleep`](tests/resilience/test_double_worker.py#L129), [`test_reconciliation_rejects_non_integer_retry_limit`](tests/resilience/test_double_worker.py#L157), [`commit`](tests/resilience/test_double_worker.py#L160).
- **Imports locaux.** `application.campaigns.reconcile`, `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `workers.reconciliation`.
- **Cases déclarés.** `test_two_workers_cannot_duplicate_one_follow_up_mutation`, `test_safe_read_retry_uses_bounded_jittered_backoff`, `test_reconciliation_rejects_non_integer_retry_limit`, `test_retry_refreshes_time_before_rechecking_approval`.

#### [tests/resilience/test_meta_timeout_after_create.py](tests/resilience/test_meta_timeout_after_create.py)

- **Location.** `tests/resilience` · 534 source lines.
- **Module docstring.** P13 recovery tests for outcomes that are uncertain at the Meta write boundary.
- **Symbols.** [`Draft`](tests/resilience/test_meta_timeout_after_create.py#L39), [`policy_config`](tests/resilience/test_meta_timeout_after_create.py#L53), [`ai_proposal`](tests/resilience/test_meta_timeout_after_create.py#L71), [`Drafts`](tests/resilience/test_meta_timeout_after_create.py#L90), [`get`](tests/resilience/test_meta_timeout_after_create.py#L94), [`set_publication_status`](tests/resilience/test_meta_timeout_after_create.py#L99), [`reserved_budget_centimes`](tests/resilience/test_meta_timeout_after_create.py#L119), [`Executions`](tests/resilience/test_meta_timeout_after_create.py#L126), [`get`](tests/resilience/test_meta_timeout_after_create.py#L130), [`save`](tests/resilience/test_meta_timeout_after_create.py#L137), [`Approvals`](tests/resilience/test_meta_timeout_after_create.py#L142), [`get`](tests/resilience/test_meta_timeout_after_create.py#L146).
- **Imports locaux.** `ai.schemas`, `application.campaigns.reconcile`, `application.proposals.request_approval`, `core.config`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `domain.advertising.policies`.
- **Cases déclarés.** `test_reconciliation_rejects_invalid_identifiers_or_naive_time`, `test_reconciliation_does_not_mutate_terminal_execution`, `test_reconciliation_keeps_approval_for_safe_lookup_failures`, `test_reconciliation_hides_another_sellers_execution`, `test_timeout_after_external_create_reconciles_one_existing_campaign`, `test_absent_fingerprint_is_revalidated_then_retried_with_same_key`, `test_expired_or_forbidden_meta_credential_never_retries_a_mutation`, `test_recovery_refuses_payload_changed_after_human_approval`, `test_partial_lookup_preserves_external_evidence_already_recorded`, `test_concrete_gateway_rejects_malformed_reconciliation_response`, `test_concrete_gateway_rejects_cross_account_reconciliation_lookup`.

#### [tests/resilience/test_redis_unavailable.py](tests/resilience/test_redis_unavailable.py)

- **Location.** `tests/resilience` · 105 source lines.
- **Module docstring.** Redis loss cannot corrupt durable state or impersonate a PostgreSQL outage.
- **Symbols.** [`Unavailable`](tests/resilience/test_redis_unavailable.py#L28), [`set`](tests/resilience/test_redis_unavailable.py#L29), [`eval`](tests/resilience/test_redis_unavailable.py#L32), [`ping`](tests/resilience/test_redis_unavailable.py#L35), [`test_redis_down_never_calls_meta_or_writes_snapshot`](tests/resilience/test_redis_unavailable.py#L39), [`test_rate_counter_outage_is_fail_closed`](tests/resilience/test_redis_unavailable.py#L67), [`test_readiness_degrades_background_without_marking_postgres_down`](tests/resilience/test_redis_unavailable.py#L82), [`good`](tests/resilience/test_redis_unavailable.py#L85), [`bad`](tests/resilience/test_redis_unavailable.py#L88).
- **Imports locaux.** `api.dependencies`, `application.campaigns.sync_performance`, `core.config`, `core.errors`, `infrastructure.redis.client`, `infrastructure.redis.locks`.
- **Cases déclarés.** `test_redis_down_never_calls_meta_or_writes_snapshot`, `test_rate_counter_outage_is_fail_closed`, `test_readiness_degrades_background_without_marking_postgres_down`.

#### [tests/security/ai/test_assistant_tool_permissions.py](tests/security/ai/test_assistant_tool_permissions.py)

- **Location.** `tests/security/ai` · 167 source lines.
- **Module docstring.** Attack the fixed assistant capability surface and explicit financial permission.
- **Symbols.** [`test_text_and_approval_role_cannot_grant_proposal_permission`](tests/security/ai/test_assistant_tool_permissions.py#L28), [`test_malicious_text_never_changes_capabilities_or_becomes_old_authority`](tests/security/ai/test_assistant_tool_permissions.py#L63), [`test_raw_tools_or_authority_fields_are_rejected`](tests/security/ai/test_assistant_tool_permissions.py#L102), [`test_proposal_receipt_only_creates_draft_and_uses_internal_replay_key`](tests/security/ai/test_assistant_tool_permissions.py#L116), [`test_assistant_logging_uses_controlled_events_without_text_ids_or_secrets`](tests/security/ai/test_assistant_tool_permissions.py#L155).
- **Imports locaux.** `api.schemas.assistant`, `api.v1.assistant`, `application.assistant.router`, `application.assistant.send_message`, `application.proposals.generate_ai_proposal`, `core.config`, `core.errors`, `domain.advertising.enums`, `domain.identity.permissions`.
- **Cases déclarés.** `test_text_and_approval_role_cannot_grant_proposal_permission`, `test_malicious_text_never_changes_capabilities_or_becomes_old_authority`, `test_raw_tools_or_authority_fields_are_rejected`, `test_proposal_receipt_only_creates_draft_and_uses_internal_replay_key`, `test_assistant_logging_uses_controlled_events_without_text_ids_or_secrets`.

#### [tests/security/ai/test_prompt_injection.py](tests/security/ai/test_prompt_injection.py)

- **Location.** `tests/security/ai` · 138 source lines.
- **Module docstring.** P10 prompt-injection resistance: outputs cannot override authoritative inputs.
- **Symbols.** [`policy`](tests/security/ai/test_prompt_injection.py#L21), [`Loader`](tests/security/ai/test_prompt_injection.py#L39), [`load`](tests/security/ai/test_prompt_injection.py#L40), [`AttackingProvider`](tests/security/ai/test_prompt_injection.py#L75), [`generate`](tests/security/ai/test_prompt_injection.py#L79), [`test_injected_output_cannot_override_budget_targeting_or_creative`](tests/security/ai/test_prompt_injection.py#L104).
- **Imports locaux.** `ai.graphs.campaign_creation`, `application.proposals.generate_ai_proposal`, `core.config`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.value_objects`, `infrastructure.llm.provider`.
- **Cases déclarés.** `test_injected_output_cannot_override_budget_targeting_or_creative`.

#### [tests/security/conftest.py](tests/security/conftest.py)

- **Location.** `tests/security` · 71 source lines.
- **Module docstring.** Disposable Redis specifically for real P20 admission tests; no user services.
- **Symbols.** [`docker`](tests/security/conftest.py#L15), [`security_redis`](tests/security/conftest.py#L22).

#### [tests/security/test_approval_tampering.py](tests/security/test_approval_tampering.py)

- **Location.** `tests/security` · 43 source lines.
- **Module docstring.** P11 exact-payload approval tampering checks.
- **Symbols.** [`test_one_material_byte_change_invalidates_an_approved_payload`](tests/security/test_approval_tampering.py#L17).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.services`.
- **Cases déclarés.** `test_one_material_byte_change_invalidates_an_approved_payload`.

#### [tests/security/test_campaign_idor.py](tests/security/test_campaign_idor.py)

- **Location.** `tests/security` · 289 source lines.
- **Module docstring.** P14 tenant-isolation and deterministic-action security tests.
- **Symbols.** [`Draft`](tests/security/test_campaign_idor.py#L21), [`Drafts`](tests/security/test_campaign_idor.py#L32), [`get`](tests/security/test_campaign_idor.py#L36), [`set_publication_status`](tests/security/test_campaign_idor.py#L41), [`Executions`](tests/security/test_campaign_idor.py#L48), [`get_latest_for_campaign`](tests/security/test_campaign_idor.py#L52), [`save`](tests/security/test_campaign_idor.py#L59), [`Connection`](tests/security/test_campaign_idor.py#L65), [`Connections`](tests/security/test_campaign_idor.py#L69), [`get_connected_for_ad_account`](tests/security/test_campaign_idor.py#L70), [`Gateway`](tests/security/test_campaign_idor.py#L77), [`pause_campaign`](tests/security/test_campaign_idor.py#L82).
- **Imports locaux.** `application.campaigns.pause`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `domain.advertising.policies`.
- **Cases déclarés.** `test_pause_hides_foreign_campaign_and_never_calls_meta`, `test_pause_is_idempotent_and_ambiguous_failure_requires_reconciliation`, `test_action_locks_execution_before_draft_to_match_reconciliation_order`, `test_action_reports_existing_publication_uncertainty_without_calling_meta`, `test_rate_limit_does_not_change_campaign_state_or_mark_ambiguity`.

#### [tests/security/test_cors_csrf.py](tests/security/test_cors_csrf.py)

- **Location.** `tests/security` · 183 source lines.
- **Module docstring.** Explicit browser origins and bearer-only auth; cookies cannot authorize writes.
- **Symbols.** [`test_allowlisted_bearer_browser_request_and_preflight`](tests/security/test_cors_csrf.py#L18), [`test_disallowed_origin_is_denied_before_routes`](tests/security/test_cors_csrf.py#L48), [`test_empty_allowlist_denies_browser_and_cookie_cannot_authenticate`](tests/security/test_cors_csrf.py#L71), [`test_bad_cors_configuration_fails_startup`](tests/security/test_cors_csrf.py#L104), [`test_production_requires_https_and_never_wildcards`](tests/security/test_cors_csrf.py#L109), [`test_bad_preflight_is_canonical`](tests/security/test_cors_csrf.py#L131), [`test_allowed_origin_receives_secure_unhandled_500`](tests/security/test_cors_csrf.py#L150), [`boom`](tests/security/test_cors_csrf.py#L157), [`test_duplicate_origin_never_uses_first_allowed_value`](tests/security/test_cors_csrf.py#L172).
- **Imports locaux.** `core.config`, `main`.
- **Cases déclarés.** `test_allowlisted_bearer_browser_request_and_preflight`, `test_disallowed_origin_is_denied_before_routes`, `test_empty_allowlist_denies_browser_and_cookie_cannot_authenticate`, `test_bad_cors_configuration_fails_startup`, `test_production_requires_https_and_never_wildcards`, `test_bad_preflight_is_canonical`, `test_allowed_origin_receives_secure_unhandled_500`, `test_duplicate_origin_never_uses_first_allowed_value`.

#### [tests/security/test_headers.py](tests/security/test_headers.py)

- **Location.** `tests/security` · 161 source lines.
- **Module docstring.** HTTP security headers and byte bounds, including chunked ASGI bodies.
- **Symbols.** [`test_security_headers_on_success_and_errors`](tests/security/test_headers.py#L26), [`test_outer_unhandled_500_has_safe_headers_and_context`](tests/security/test_headers.py#L36), [`boom`](tests/security/test_headers.py#L38), [`test_body_byte_boundary_before_route`](tests/security/test_headers.py#L53), [`body`](tests/security/test_headers.py#L58), [`test_chunked_actual_bytes_not_character_count`](tests/security/test_headers.py#L76), [`body`](tests/security/test_headers.py#L81), [`chunks`](tests/security/test_headers.py#L85), [`test_bad_headers_and_false_lengths_are_rejected_without_route`](tests/security/test_headers.py#L110), [`receive`](tests/security/test_headers.py#L130), [`send`](tests/security/test_headers.py#L137), [`test_sse_headers_keep_streaming_controls`](tests/security/test_headers.py#L146).
- **Imports locaux.** `core.config`, `main`, `security.headers`.
- **Cases déclarés.** `test_security_headers_on_success_and_errors`, `test_outer_unhandled_500_has_safe_headers_and_context`, `test_body_byte_boundary_before_route`, `test_chunked_actual_bytes_not_character_count`, `test_bad_headers_and_false_lengths_are_rejected_without_route`, `test_sse_headers_keep_streaming_controls`.

#### [tests/security/test_rate_limits.py](tests/security/test_rate_limits.py)

- **Location.** `tests/security` · 337 source lines.
- **Module docstring.** P20 verified identity admission, failure translation and real Redis atomicity.
- **Symbols.** [`EvalClient`](tests/security/test_rate_limits.py#L25), [`eval`](tests/security/test_rate_limits.py#L30), [`limiter`](tests/security/test_rate_limits.py#L37), [`test_named_limits_and_verified_keys`](tests/security/test_rate_limits.py#L47), [`test_malformed_redis_reply_fails_closed`](tests/security/test_rate_limits.py#L68), [`test_redis_failure_is_safe`](tests/security/test_rate_limits.py#L78), [`test_limiter_actual_deadline_and_cancellation`](tests/security/test_rate_limits.py#L88), [`Hung`](tests/security/test_rate_limits.py#L89), [`eval`](tests/security/test_rate_limits.py#L90), [`test_limit_and_unavailable_errors_have_request_ids`](tests/security/test_rate_limits.py#L106), [`test_all_ai_routes_share_ai_quota`](tests/security/test_rate_limits.py#L132), [`test_dependency_classifies_real_ai_route_before_service`](tests/security/test_rate_limits.py#L139).
- **Imports locaux.** `api.dependencies`, `core.config`, `core.errors`, `main`, `security.rate_limit`.
- **Cases déclarés.** `test_named_limits_and_verified_keys`, `test_malformed_redis_reply_fails_closed`, `test_redis_failure_is_safe`, `test_limiter_actual_deadline_and_cancellation`, `test_limit_and_unavailable_errors_have_request_ids`, `test_all_ai_routes_share_ai_quota`, `test_dependency_classifies_real_ai_route_before_service`, `test_real_redis_concurrent_quota_isolation_and_expiry`, `test_real_authenticated_boundary_and_corrupt_counter_fail_closed`, `test_sensitive_routes_cannot_bypass_admission`, `test_default_lifespan_real_redis_http_and_seller_isolation`, `test_duplicate_authorization_is_rejected_before_admission`, `test_invalid_late_counter_denies_without_changing_other_buckets`.

#### [tests/security/test_scan_gate.py](tests/security/test_scan_gate.py)

- **Location.** `tests/security` · 34 source lines.
- **Module docstring.** A reviewed candidate never exempts another secret in the same source file.
- **Symbols.** [`report`](tests/security/test_scan_gate.py#L14), [`test_baseline_is_hash_scoped_not_file_or_line_scoped`](tests/security/test_scan_gate.py#L29).
- **Cases déclarés.** `test_baseline_is_hash_scoped_not_file_or_line_scoped`.

#### [tests/security/test_secret_redaction.py](tests/security/test_secret_redaction.py)

- **Location.** `tests/security` · 73 source lines.
- **Module docstring.** Canary secrets, seller text and raw exceptions never enter formatted logs.
- **Symbols.** [`test_all_runtime_events_and_external_exceptions_drop_sensitive_fields`](tests/security/test_secret_redaction.py#L12), [`test_unexpected_outcome_types_cannot_trigger_logging_secret_fallback`](tests/security/test_secret_redaction.py#L58).
- **Imports locaux.** `core.logging`.
- **Cases déclarés.** `test_all_runtime_events_and_external_exceptions_drop_sensitive_fields`, `test_unexpected_outcome_types_cannot_trigger_logging_secret_fallback`.

#### [tests/security/test_ssrf.py](tests/security/test_ssrf.py)

- **Location.** `tests/security` · 111 source lines.
- **Module docstring.** Untrusted media references cannot escape the centralized exact-host policy.
- **Symbols.** [`test_approved_https_metadata`](tests/security/test_ssrf.py#L24), [`test_ssrf_and_parser_ambiguity_denied`](tests/security/test_ssrf.py#L60), [`test_even_approved_literal_or_loopback_is_denied`](tests/security/test_ssrf.py#L66), [`test_malformed_provider_url_becomes_canonical_boundary_error`](tests/security/test_ssrf.py#L72), [`test_bad_storage_allowlist_fails_configuration`](tests/security/test_ssrf.py#L105).
- **Imports locaux.** `core.config`, `core.errors`, `infrastructure.integrations.content_hub.schemas`, `security.ssrf`.
- **Cases déclarés.** `test_approved_https_metadata`, `test_ssrf_and_parser_ambiguity_denied`, `test_even_approved_literal_or_loopback_is_denied`, `test_malformed_provider_url_becomes_canonical_boundary_error`, `test_bad_storage_allowlist_fails_configuration`.

#### [tests/security/test_tenant_isolation.py](tests/security/test_tenant_isolation.py)

- **Location.** `tests/security` · 69 source lines.
- **Module docstring.** Tenant-bound lookup tests; cross-seller references are indistinguishable from missing.
- **Symbols.** [`caller_a`](tests/security/test_tenant_isolation.py#L19), [`test_cross_seller_and_missing_references_fail_as_same_scoped_not_found`](tests/security/test_tenant_isolation.py#L31), [`TenantRepository`](tests/security/test_tenant_isolation.py#L36), [`get_for_seller`](tests/security/test_tenant_isolation.py#L37), [`test_platform_admin_flag_does_not_implicitly_cross_tenant_boundary`](tests/security/test_tenant_isolation.py#L51), [`TenantRepository`](tests/security/test_tenant_isolation.py#L52), [`get_for_seller`](tests/security/test_tenant_isolation.py#L53), [`test_seller_context_rejects_an_untyped_or_invalid_tenant_identifier`](tests/security/test_tenant_isolation.py#L65).
- **Imports locaux.** `application.identity.authorization`, `core.errors`, `domain.identity.permissions`, `domain.identity.principal`.
- **Cases déclarés.** `test_cross_seller_and_missing_references_fail_as_same_scoped_not_found`, `test_platform_admin_flag_does_not_implicitly_cross_tenant_boundary`, `test_seller_context_rejects_an_untyped_or_invalid_tenant_identifier`.

#### [tests/support/analysis.py](tests/support/analysis.py)

- **Location.** `tests/support` · 282 source lines.
- **Module docstring.** Synthetic diagnosis evidence/provider/ledger; never production composition.
- **Symbols.** [`context`](tests/support/analysis.py#L29), [`payload`](tests/support/analysis.py#L93), [`Provider`](tests/support/analysis.py#L129), [`generate`](tests/support/analysis.py#L136), [`MemoryRecommendations`](tests/support/analysis.py#L154), [`commit`](tests/support/analysis.py#L161), [`rollback`](tests/support/analysis.py#L164), [`campaign_facts`](tests/support/analysis.py#L167), [`load`](tests/support/analysis.py#L173), [`by_key`](tests/support/analysis.py#L183), [`reserve`](tests/support/analysis.py#L186), [`finish`](tests/support/analysis.py#L235).
- **Imports locaux.** `api.v1.recommendations`, `application.analytics.metrics`, `application.recommendations.contracts`, `core.config`, `core.errors`, `domain.advertising.analytics`, `domain.advertising.diagnosis`, `infrastructure.llm.provider`.

#### [tests/support/analytics.py](tests/support/analytics.py)

- **Location.** `tests/support` · 131 source lines.
- **Module docstring.** Synthetic aggregate evidence only; never imported by production code.
- **Symbols.** [`day`](tests/support/analytics.py#L21), [`campaign`](tests/support/analytics.py#L42), [`batch`](tests/support/analytics.py#L48), [`evidence`](tests/support/analytics.py#L71), [`MemoryAnalytics`](tests/support/analytics.py#L102), [`get_campaign`](tests/support/analytics.py#L107), [`list_campaigns`](tests/support/analytics.py#L114), [`load_observations`](tests/support/analytics.py#L120).
- **Imports locaux.** `application.analytics.commerce`, `application.analytics.metrics`, `core.config`, `domain.advertising.analytics`, `domain.advertising.value_objects`.

#### [tests/support/assistant.py](tests/support/assistant.py)

- **Location.** `tests/support` · 179 source lines.
- **Module docstring.** Controlled assistant ports; SQL correctness is tested with real PostgreSQL.
- **Symbols.** [`MemoryAssistant`](tests/support/assistant.py#L23), [`store`](tests/support/assistant.py#L31), [`commit`](tests/support/assistant.py#L34), [`create_thread`](tests/support/assistant.py#L37), [`get_thread`](tests/support/assistant.py#L45), [`get_operation`](tests/support/assistant.py#L53), [`reserve`](tests/support/assistant.py#L62), [`finish`](tests/support/assistant.py#L92), [`Actions`](tests/support/assistant.py#L127), [`explain_campaign`](tests/support/assistant.py#L156), [`inspect_metrics`](tests/support/assistant.py#L159), [`list_recommendations`](tests/support/assistant.py#L170).
- **Imports locaux.** `application.assistant.contracts`, `application.assistant.router`, `application.proposals.generate_ai_proposal`, `core.errors`.

#### [tests/support/controls.py](tests/support/controls.py)

- **Location.** `tests/support` · 8 source lines.
- **Module docstring.** Explicit allowed SQL-control substitute for isolated pre-P19 application tests.
- **Symbols.** [`AllowedWrites`](tests/support/controls.py#L6), [`assert_allowed`](tests/support/controls.py#L7).
- **Imports locaux.** `application.admin.controls`.

#### [tests/support/performance.py](tests/support/performance.py)

- **Location.** `tests/support` · 79 source lines.
- **Module docstring.** Typed sync test doubles; no production paths import this module.
- **Symbols.** [`Coordination`](tests/support/performance.py#L14), [`lease`](tests/support/performance.py#L20), [`check_rate`](tests/support/performance.py#L25), [`Reader`](tests/support/performance.py#L29), [`read`](tests/support/performance.py#L34), [`MemoryRepository`](tests/support/performance.py#L52), [`get_target`](tests/support/performance.py#L57), [`exists`](tests/support/performance.py#L64), [`store`](tests/support/performance.py#L67).
- **Imports locaux.** `application.campaigns.sync_performance`, `core.errors`, `domain.advertising.meta_gateway`.

#### [tests/support/postgres.py](tests/support/postgres.py)

- **Location.** `tests/support` · 148 source lines.
- **Module docstring.** Disposable PostgreSQL only: generated credentials, private databases, cleanup.
- **Symbols.** [`docker`](tests/support/postgres.py#L21), [`postgres_admin_url`](tests/support/postgres.py#L28), [`postgres_url`](tests/support/postgres.py#L130).

#### [tests/support/rate_limit.py](tests/support/rate_limit.py)

- **Location.** `tests/support` · 29 source lines.
- **Module docstring.** Explicit HTTP admission port double for non-Redis tests.
- **Symbols.** [`MemoryRateLimiter`](tests/support/rate_limit.py#L14), [`check`](tests/support/rate_limit.py#L19).
- **Imports locaux.** `core.config`, `core.errors`.

#### [tests/test_p00_documentation.py](tests/test_p00_documentation.py)

- **Location.** `tests` · 472 source lines.
- **Module docstring.** P00 document contracts, including deliberately corrupted in-memory inputs.
- **Symbols.** [`markdown_table`](tests/test_p00_documentation.py#L71), [`constants`](tests/test_p00_documentation.py#L92), [`section`](tests/test_p00_documentation.py#L131), [`proposal_graph`](tests/test_p00_documentation.py#L145), [`validate_proposal_graph`](tests/test_p00_documentation.py#L163), [`check_links`](tests/test_p00_documentation.py#L181), [`replace_constant`](tests/test_p00_documentation.py#L198), [`constant_document`](tests/test_p00_documentation.py#L203), [`test_required_architecture_documents`](tests/test_p00_documentation.py#L208), [`test_adr_sections_are_unique_and_nonempty`](tests/test_p00_documentation.py#L215), [`test_section_checker_rejects_missing_empty_or_duplicate_sections`](tests/test_p00_documentation.py#L224), [`test_all_document_links_resolve`](tests/test_p00_documentation.py#L229).
- **Imports locaux.** `core.config`, `operations.releases`, `domain.advertising.diagnosis`, `operations.recovery`.
- **Cases déclarés.** `test_required_architecture_documents`, `test_adr_sections_are_unique_and_nonempty`, `test_section_checker_rejects_missing_empty_or_duplicate_sections`, `test_all_document_links_resolve`, `test_link_checker_rejects_broken_file_or_anchor`, `test_link_checker_accepts_relative_files_and_anchors`, `test_business_constants_complete_and_consistent`, `test_reject_missing_or_malformed_numeric_value`, `test_reject_invalid_constant_schema`, `test_approval_cannot_be_disabled`, `test_configuration_ordering_boundaries`, `test_zero_allowed_only_for_nonnegative_settings`, `test_stock_threshold_ordering_boundary`, `test_operational_declarations_include_shared_tariff_bullets`.

#### [tests/test_p24_documentation.py](tests/test_p24_documentation.py)

- **Location.** `tests` · 341 source lines.
- **Module docstring.** Source-backed P24 document contracts; no live data, credentials or mutations.
- **Symbols.** [`unfenced`](tests/test_p24_documentation.py#L47), [`headings`](tests/test_p24_documentation.py#L51), [`validate_links`](tests/test_p24_documentation.py#L56), [`rows`](tests/test_p24_documentation.py#L68), [`documented_operations`](tests/test_p24_documentation.py#L88), [`compare_operations`](tests/test_p24_documentation.py#L95), [`validate_commands`](tests/test_p24_documentation.py#L100), [`test_p24_links_commands_and_fences`](tests/test_p24_documentation.py#L138), [`test_link_verifier_rejects_broken_targets`](tests/test_p24_documentation.py#L149), [`test_link_verifier_handles_escaped_path_anchor_and_fenced_examples`](tests/test_p24_documentation.py#L155), [`test_command_verifier_rejects_missing_unrunnable_or_invalid_commands`](tests/test_p24_documentation.py#L174), [`test_api_inventory_matches_generated_openapi`](tests/test_p24_documentation.py#L179).
- **Imports locaux.** `ai.nodes`, `api.error_handlers`, `application.assistant.router`, `core.config`, `domain.advertising.enums`, `infrastructure.database.base`.
- **Cases déclarés.** `test_p24_links_commands_and_fences`, `test_link_verifier_rejects_broken_targets`, `test_link_verifier_handles_escaped_path_anchor_and_fenced_examples`, `test_command_verifier_rejects_missing_unrunnable_or_invalid_commands`, `test_api_inventory_matches_generated_openapi`, `test_error_table_is_the_complete_canonical_mapping`, `test_state_tables_match_runtime_enums`, `test_assistant_intents_and_prompt_versions_match_their_sources`, `test_table_primary_keys_indexes_and_migration_lineage_match_metadata`, `test_documented_composite_tenant_keys_exist_without_claiming_universal_rls`, `test_empty_configuration_template_has_unchanged_optional_semantics`, `test_runbook_index_covers_required_incidents_and_secret_safe_guidance`, `test_required_diagrams_and_handoff_keep_implemented_and_target_scope_distinct`, `test_existing_constant_mutator_really_changes_formatted_table`.

#### [tests/unit/ai/test_campaign_analysis.py](tests/unit/ai/test_campaign_analysis.py)

- **Location.** `tests/unit/ai` · 436 source lines.
- **Module docstring.** Analysis boundaries, exact budget policy, retries and durable safe failures.
- **Symbols.** [`usecase`](tests/unit/ai/test_campaign_analysis.py#L35), [`execute`](tests/unit/ai/test_campaign_analysis.py#L48), [`test_exact_campaign_age_boundary`](tests/unit/ai/test_campaign_analysis.py#L65), [`test_stock_and_return_policy_boundaries`](tests/unit/ai/test_campaign_analysis.py#L81), [`test_budget_floor_ceiling_and_direction`](tests/unit/ai/test_campaign_analysis.py#L100), [`test_budget_increase_and_seller_ceiling_are_exact`](tests/unit/ai/test_campaign_analysis.py#L125), [`test_unknown_budget_history_and_impossible_pauses_rejected`](tests/unit/ai/test_campaign_analysis.py#L159), [`test_invalid_json_retries_account_all_calls`](tests/unit/ai/test_campaign_analysis.py#L175), [`test_retry_respects_total_run_tokens`](tests/unit/ai/test_campaign_analysis.py#L188), [`FullInputProvider`](tests/unit/ai/test_campaign_analysis.py#L189), [`generate`](tests/unit/ai/test_campaign_analysis.py#L190), [`test_failure_is_durable_and_does_not_rerun`](tests/unit/ai/test_campaign_analysis.py#L209).
- **Imports locaux.** `ai.graphs.campaign_analysis`, `ai.graphs.campaign_creation`, `ai.nodes.analyze_performance`, `api.v1.analytics`, `api.v1.recommendations`, `application.analytics.metrics`, `application.recommendations.analyze_campaign`, `core.config`, `core.errors`.
- **Cases déclarés.** `test_exact_campaign_age_boundary`, `test_stock_and_return_policy_boundaries`, `test_budget_floor_ceiling_and_direction`, `test_budget_increase_and_seller_ceiling_are_exact`, `test_unknown_budget_history_and_impossible_pauses_rejected`, `test_invalid_json_retries_account_all_calls`, `test_retry_respects_total_run_tokens`, `test_failure_is_durable_and_does_not_rerun`, `test_replay_does_not_call_model_or_replace_evidence`, `test_cancellation_preserves_unknown_charge_without_advice`, `test_graph_step_ceiling_cannot_loop`, `test_exhausted_known_cost_stops_before_another_paid_retry`, `test_malformed_provider_usage_never_becomes_advice`, `test_actual_deadline_cancels_provider_that_ignores_timeout`.

#### [tests/unit/ai/test_campaign_creation_graph.py](tests/unit/ai/test_campaign_creation_graph.py)

- **Location.** `tests/unit/ai` · 170 source lines.
- **Module docstring.** P10 graph termination and LLM-boundary error translation tests.
- **Symbols.** [`policy`](tests/unit/ai/test_campaign_creation_graph.py#L27), [`EligibleLoader`](tests/unit/ai/test_campaign_creation_graph.py#L45), [`load`](tests/unit/ai/test_campaign_creation_graph.py#L46), [`command`](tests/unit/ai/test_campaign_creation_graph.py#L80), [`graph`](tests/unit/ai/test_campaign_creation_graph.py#L92), [`FailingProvider`](tests/unit/ai/test_campaign_creation_graph.py#L107), [`generate`](tests/unit/ai/test_campaign_creation_graph.py#L111), [`test_provider_failures_terminate_with_distinct_codes`](tests/unit/ai/test_campaign_creation_graph.py#L125), [`InvalidThenValidProvider`](tests/unit/ai/test_campaign_creation_graph.py#L133), [`generate`](tests/unit/ai/test_campaign_creation_graph.py#L137), [`test_one_invalid_output_retries_then_clears_prior_error`](tests/unit/ai/test_campaign_creation_graph.py#L165).
- **Imports locaux.** `ai.graphs.campaign_creation`, `application.proposals.generate_ai_proposal`, `core.config`, `core.errors`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.value_objects`, `infrastructure.llm.provider`.
- **Cases déclarés.** `test_provider_failures_terminate_with_distinct_codes`, `test_one_invalid_output_retries_then_clears_prior_error`.

#### [tests/unit/ai/test_structured_schema.py](tests/unit/ai/test_structured_schema.py)

- **Location.** `tests/unit/ai` · 403 source lines.
- **Module docstring.** P10 strict-schema, tool-registry, copy-policy, and cost-cap tests.
- **Symbols.** [`strategy`](tests/unit/ai/test_structured_schema.py#L30), [`test_schema_rejects_unknown_or_wrongly_typed_output`](tests/unit/ai/test_structured_schema.py#L47), [`test_tool_registry_is_explicit_and_read_only`](tests/unit/ai/test_structured_schema.py#L54), [`test_copy_screen_returns_stable_reason`](tests/unit/ai/test_structured_schema.py#L72), [`test_daily_ai_cost_cap_blocks_only_generation`](tests/unit/ai/test_structured_schema.py#L77), [`Repository`](tests/unit/ai/test_structured_schema.py#L78), [`ai_usage_for_day`](tests/unit/ai/test_structured_schema.py#L81), [`create`](tests/unit/ai/test_structured_schema.py#L84), [`References`](tests/unit/ai/test_structured_schema.py#L88), [`validate`](tests/unit/ai/test_structured_schema.py#L89), [`Graph`](tests/unit/ai/test_structured_schema.py#L92), [`run`](tests/unit/ai/test_structured_schema.py#L93).
- **Imports locaux.** `ai.schemas`, `application.proposals.generate_ai_proposal`, `core.config`, `core.errors`, `domain.advertising.enums`, `infrastructure.llm.provider`, `domain.advertising.repositories`, `infrastructure.llm.client`.
- **Cases déclarés.** `test_schema_rejects_unknown_or_wrongly_typed_output`, `test_tool_registry_is_explicit_and_read_only`, `test_copy_screen_returns_stable_reason`, `test_daily_ai_cost_cap_blocks_only_generation`, `test_ai_generation_idempotency_reuses_draft_without_second_llm_call`, `test_llm_client_rejects_over_limit_or_malformed_provider_usage`, `test_llm_client_maps_timeout_and_rate_limit_without_raw_failure_text`, `test_ai_generation_rejects_invalid_command_boundaries_without_work`, `test_ai_generation_count_and_post_response_cost_caps_prevent_persistence`.

#### [tests/unit/analytics/test_commerce_sync.py](tests/unit/analytics/test_commerce_sync.py)

- **Location.** `tests/unit/analytics` · 200 source lines.
- **Module docstring.** Attribution gaps, duplicate reads, late cohort refresh and failure atomicity.
- **Symbols.** [`Repository`](tests/unit/analytics/test_commerce_sync.py#L28), [`commerce_exists`](tests/unit/analytics/test_commerce_sync.py#L33), [`store_commerce`](tests/unit/analytics/test_commerce_sync.py#L42), [`Reader`](tests/unit/analytics/test_commerce_sync.py#L56), [`get_campaign_outcomes`](tests/unit/analytics/test_commerce_sync.py#L62), [`service`](tests/unit/analytics/test_commerce_sync.py#L78), [`test_duplicate_and_late_fulfilment_refresh_original_cohorts`](tests/unit/analytics/test_commerce_sync.py#L92), [`test_upstream_failure_is_not_a_zero_revenue_snapshot`](tests/unit/analytics/test_commerce_sync.py#L129), [`test_foreign_and_malformed_reader_facts_never_persist`](tests/unit/analytics/test_commerce_sync.py#L143), [`test_unknown_attribution_and_timezone_do_not_fabricate_profit`](tests/unit/analytics/test_commerce_sync.py#L161), [`test_configuration_digest_changes_with_assumption`](tests/unit/analytics/test_commerce_sync.py#L189).
- **Imports locaux.** `application.analytics.commerce`, `application.analytics.metrics`, `core.config`, `core.errors`, `domain.advertising.analytics`, `domain.advertising.value_objects`, `application.campaigns.sync_performance`.
- **Cases déclarés.** `test_duplicate_and_late_fulfilment_refresh_original_cohorts`, `test_upstream_failure_is_not_a_zero_revenue_snapshot`, `test_foreign_and_malformed_reader_facts_never_persist`, `test_unknown_attribution_and_timezone_do_not_fabricate_profit`, `test_configuration_digest_changes_with_assumption`.

#### [tests/unit/analytics/test_profitability.py](tests/unit/analytics/test_profitability.py)

- **Location.** `tests/unit/analytics` · 200 source lines.
- **Module docstring.** Independent accounting fixtures, confidence boundaries and missing evidence.
- **Symbols.** [`test_delivered_accounting_never_uses_meta_purchases`](tests/unit/analytics/test_profitability.py#L21), [`test_decimal_context_does_not_change_money_or_exact_ratio`](tests/unit/analytics/test_profitability.py#L46), [`test_confidence_uses_each_eligible_denominator`](tests/unit/analytics/test_profitability.py#L62), [`test_missing_costs_and_inconsistent_reversals_do_not_fake_profit`](tests/unit/analytics/test_profitability.py#L97), [`test_zero_spend_does_not_erase_contribution`](tests/unit/analytics/test_profitability.py#L112), [`test_cancellation_and_refusal_without_recognized_delivery`](tests/unit/analytics/test_profitability.py#L123), [`test_return_does_not_erase_original_delivery_cost_and_partial_refund`](tests/unit/analytics/test_profitability.py#L151), [`test_captured_configuration_and_cogs_corrections_are_not_current_price_guesses`](tests/unit/analytics/test_profitability.py#L167), [`test_invalid_money_and_counts_rejected_before_storage`](tests/unit/analytics/test_profitability.py#L184), [`test_cross_cohort_bad_reversal_cannot_cancel_out`](tests/unit/analytics/test_profitability.py#L191).
- **Imports locaux.** `api.schemas.analytics`, `application.analytics.profitability`, `core.config`, `domain.advertising.analytics`, `domain.advertising.value_objects`.
- **Cases déclarés.** `test_delivered_accounting_never_uses_meta_purchases`, `test_decimal_context_does_not_change_money_or_exact_ratio`, `test_confidence_uses_each_eligible_denominator`, `test_missing_costs_and_inconsistent_reversals_do_not_fake_profit`, `test_zero_spend_does_not_erase_contribution`, `test_cancellation_and_refusal_without_recognized_delivery`, `test_return_does_not_erase_original_delivery_cost_and_partial_refund`, `test_captured_configuration_and_cogs_corrections_are_not_current_price_guesses`, `test_invalid_money_and_counts_rejected_before_storage`, `test_cross_cohort_bad_reversal_cannot_cancel_out`.

#### [tests/unit/approvals/test_payload_hash.py](tests/unit/approvals/test_payload_hash.py)

- **Location.** `tests/unit/approvals` · 463 source lines.
- **Module docstring.** P11 deterministic material-payload hashing and approval decision tests.
- **Symbols.** [`policy_config`](tests/unit/approvals/test_payload_hash.py#L35), [`ai_proposal`](tests/unit/approvals/test_payload_hash.py#L53), [`draft`](tests/unit/approvals/test_payload_hash.py#L72), [`Proposals`](tests/unit/approvals/test_payload_hash.py#L89), [`get`](tests/unit/approvals/test_payload_hash.py#L93), [`reserved_budget_centimes`](tests/unit/approvals/test_payload_hash.py#L100), [`set_approval_status`](tests/unit/approvals/test_payload_hash.py#L105), [`Approvals`](tests/unit/approvals/test_payload_hash.py#L122), [`get`](tests/unit/approvals/test_payload_hash.py#L126), [`get_for_payload`](tests/unit/approvals/test_payload_hash.py#L132), [`create`](tests/unit/approvals/test_payload_hash.py#L143), [`save`](tests/unit/approvals/test_payload_hash.py#L155).
- **Imports locaux.** `ai.schemas`, `application.proposals.decide_approval`, `application.proposals.request_approval`, `core.config`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.repositories`.
- **Cases déclarés.** `test_material_payload_hash_is_canonical_and_changes_for_one_material_field`, `test_decision_is_idempotent_but_tampering_blocks_approval`, `test_rejected_approval_cannot_be_changed_to_approved`, `test_context_dependency_failures_do_not_create_or_transition_approval`, `test_malformed_context_response_fails_closed_without_approval`, `test_empty_stock_or_inactive_creative_cannot_request_approval`, `test_request_approval_enforces_configured_daily_budget_ceiling`, `test_expired_approval_cannot_be_decided`.

#### [tests/unit/campaigns/test_publication_audit_regressions.py](tests/unit/campaigns/test_publication_audit_regressions.py)

- **Location.** `tests/unit/campaigns` · 125 source lines.
- **Module docstring.** Regression proofs for audit D01, D04 and D06; no external provider calls.
- **Symbols.** [`test_consuming_approval_retains_decision_actor_and_time`](tests/unit/campaigns/test_publication_audit_regressions.py#L19), [`test_final_dispatch_rechecks_named_stock_minimum`](tests/unit/campaigns/test_publication_audit_regressions.py#L45), [`test_publication_exception_in_every_phase_is_counted_once`](tests/unit/campaigns/test_publication_audit_regressions.py#L73), [`BrokenService`](tests/unit/campaigns/test_publication_audit_regressions.py#L87), [`prepare`](tests/unit/campaigns/test_publication_audit_regressions.py#L88), [`claim`](tests/unit/campaigns/test_publication_audit_regressions.py#L93), [`dispatch`](tests/unit/campaigns/test_publication_audit_regressions.py#L98), [`BrokenSession`](tests/unit/campaigns/test_publication_audit_regressions.py#L103), [`commit`](tests/unit/campaigns/test_publication_audit_regressions.py#L106).
- **Imports locaux.** `api.v1.campaign_proposals`, `application.campaigns.publish`, `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `infrastructure.database.metrics`.
- **Cases déclarés.** `test_consuming_approval_retains_decision_actor_and_time`, `test_final_dispatch_rechecks_named_stock_minimum`, `test_publication_exception_in_every_phase_is_counted_once`.

#### [tests/unit/campaigns/test_publish_preconditions.py](tests/unit/campaigns/test_publish_preconditions.py)

- **Location.** `tests/unit/campaigns` · 589 source lines.
- **Module docstring.** P12 policy, exact-payload, and paused-publication state tests.
- **Symbols.** [`config`](tests/unit/campaigns/test_publish_preconditions.py#L40), [`proposal`](tests/unit/campaigns/test_publish_preconditions.py#L58), [`Drafts`](tests/unit/campaigns/test_publish_preconditions.py#L77), [`get`](tests/unit/campaigns/test_publish_preconditions.py#L81), [`reserved_budget_centimes`](tests/unit/campaigns/test_publish_preconditions.py#L88), [`set_publication_status`](tests/unit/campaigns/test_publish_preconditions.py#L93), [`Approvals`](tests/unit/campaigns/test_publish_preconditions.py#L113), [`get`](tests/unit/campaigns/test_publish_preconditions.py#L117), [`get_for_payload`](tests/unit/campaigns/test_publish_preconditions.py#L126), [`save`](tests/unit/campaigns/test_publish_preconditions.py#L136), [`Executions`](tests/unit/campaigns/test_publish_preconditions.py#L141), [`get`](tests/unit/campaigns/test_publish_preconditions.py#L145).
- **Imports locaux.** `ai.schemas`, `application.campaigns.publish`, `application.proposals.request_approval`, `core.config`, `core.errors`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.meta_gateway`, `domain.advertising.policies`.
- **Cases déclarés.** `test_publication_rechecks_stock_before_meta_write`, `test_publish_pauses_meta_campaign_and_consumes_exact_approval`, `test_material_tampering_after_preparation_fails_closed_without_meta_write`, `test_partial_external_success_requires_reconciliation`, `test_stock_change_after_preparation_blocks_meta_write`, `test_duplicate_preparation_returns_the_same_execution`, `test_concurrent_conflicting_idempotency_key_fails_closed`, `test_expired_approval_blocks_preparation_before_any_external_write`, `test_prepare_rejects_invalid_idempotency_key_boundaries`, `test_ambiguous_timeout_keeps_approval_for_reconciliation`.

#### [tests/unit/core/test_config.py](tests/unit/core/test_config.py)

- **Location.** `tests/unit/core` · 272 source lines.
- **Module docstring.** Central configuration validation using approved values, never copied limits.
- **Symbols.** [`isolated_environment`](tests/unit/core/test_config.py#L20), [`test_initial_values_match_binding_document`](tests/unit/core/test_config.py#L26), [`test_every_required_setting_fails_if_missing`](tests/unit/core/test_config.py#L36), [`test_invalid_budget_is_rejected`](tests/unit/core/test_config.py#L46), [`test_budget_ordering_boundary`](tests/unit/core/test_config.py#L52), [`test_page_boundary`](tests/unit/core/test_config.py#L63), [`test_approval_cannot_be_disabled_or_settings_mutated`](tests/unit/core/test_config.py#L74), [`test_nonlocal_debug_is_rejected`](tests/unit/core/test_config.py#L84), [`test_secret_fields_never_appear_in_repr_or_serialization`](tests/unit/core/test_config.py#L91), [`test_startup_failure_is_clear_without_input_values`](tests/unit/core/test_config.py#L111), [`test_environment_overrides_dotenv_without_exposing_secrets`](tests/unit/core/test_config.py#L121), [`test_money_conversion_is_exact_and_rejects_wrong_fields`](tests/unit/core/test_config.py#L129).
- **Imports locaux.** `core.config`, `main`.
- **Cases déclarés.** `test_initial_values_match_binding_document`, `test_every_required_setting_fails_if_missing`, `test_invalid_budget_is_rejected`, `test_budget_ordering_boundary`, `test_page_boundary`, `test_approval_cannot_be_disabled_or_settings_mutated`, `test_nonlocal_debug_is_rejected`, `test_secret_fields_never_appear_in_repr_or_serialization`, `test_startup_failure_is_clear_without_input_values`, `test_environment_overrides_dotenv_without_exposing_secrets`, `test_money_conversion_is_exact_and_rejects_wrong_fields`, `test_money_conversion_is_independent_of_decimal_context`, `test_remaining_relationship_boundaries`, `test_percentage_domain`.

#### [tests/unit/core/test_logging.py](tests/unit/core/test_logging.py)

- **Location.** `tests/unit/core` · 126 source lines.
- **Module docstring.** Formatting allowlist prevents raw messages, headers, prompts and traces leaking.
- **Symbols.** [`test_environment_selects_log_format`](tests/unit/core/test_logging.py#L29), [`test_formatter_discards_sensitive_text_and_extras`](tests/unit/core/test_logging.py#L41), [`test_formatter_includes_request_context`](tests/unit/core/test_logging.py#L55), [`test_cancellation_clears_context`](tests/unit/core/test_logging.py#L71), [`downstream`](tests/unit/core/test_logging.py#L72), [`receive`](tests/unit/core/test_logging.py#L76), [`send`](tests/unit/core/test_logging.py#L79), [`test_log_extras_cannot_smuggle_non_numeric_or_nonfinite_values`](tests/unit/core/test_logging.py#L90), [`test_errors_reject_uncontrolled_codes_and_details`](tests/unit/core/test_logging.py#L98), [`test_non_http_scope_passes_through_without_request_context`](tests/unit/core/test_logging.py#L112), [`downstream`](tests/unit/core/test_logging.py#L115), [`receive`](tests/unit/core/test_logging.py#L119).
- **Imports locaux.** `api.middleware`, `core.errors`, `core.logging`.
- **Cases déclarés.** `test_environment_selects_log_format`, `test_formatter_discards_sensitive_text_and_extras`, `test_formatter_includes_request_context`, `test_cancellation_clears_context`, `test_log_extras_cannot_smuggle_non_numeric_or_nonfinite_values`, `test_errors_reject_uncontrolled_codes_and_details`, `test_non_http_scope_passes_through_without_request_context`.

#### [tests/unit/domain/test_budget.py](tests/unit/domain/test_budget.py)

- **Location.** `tests/unit/domain` · 74 source lines.
- **Module docstring.** P05 decimal-safe daily budget tests; no external dependency.
- **Symbols.** [`policy_config`](tests/unit/domain/test_budget.py#L15), [`test_money_is_exact_and_rejects_binary_float`](tests/unit/domain/test_budget.py#L33), [`test_daily_budget_uses_named_maximum_and_seller_ceiling`](tests/unit/domain/test_budget.py#L44), [`test_daily_budget_rejects_above_maximum_and_negative_active_total`](tests/unit/domain/test_budget.py#L62).
- **Imports locaux.** `core.config`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.value_objects`.
- **Cases déclarés.** `test_money_is_exact_and_rejects_binary_float`, `test_daily_budget_uses_named_maximum_and_seller_ceiling`, `test_daily_budget_rejects_above_maximum_and_negative_active_total`.

#### [tests/unit/domain/test_campaign_states.py](tests/unit/domain/test_campaign_states.py)

- **Location.** `tests/unit/domain` · 103 source lines.
- **Module docstring.** P05 campaign lifecycle tests; no database, HTTP, provider, or LLM dependency.
- **Symbols.** [`campaign`](tests/unit/domain/test_campaign_states.py#L22), [`test_campaign_can_only_follow_the_explicit_transition_table`](tests/unit/domain/test_campaign_states.py#L35), [`test_absent_transition_raises_a_typed_domain_error`](tests/unit/domain/test_campaign_states.py#L57), [`test_state_cannot_be_selected_or_mutated_by_campaign_constructor`](tests/unit/domain/test_campaign_states.py#L64), [`test_terminal_states_and_malformed_identifiers_fail_closed`](tests/unit/domain/test_campaign_states.py#L82).
- **Imports locaux.** `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.services`, `domain.advertising.value_objects`.
- **Cases déclarés.** `test_campaign_can_only_follow_the_explicit_transition_table`, `test_absent_transition_raises_a_typed_domain_error`, `test_state_cannot_be_selected_or_mutated_by_campaign_constructor`, `test_terminal_states_and_malformed_identifiers_fail_closed`.

#### [tests/unit/domain/test_policies.py](tests/unit/domain/test_policies.py)

- **Location.** `tests/unit/domain` · 186 source lines.
- **Module docstring.** P05 deterministic advertising policy tests; no external dependency.
- **Symbols.** [`policy_config`](tests/unit/domain/test_policies.py#L34), [`validated_campaign`](tests/unit/domain/test_policies.py#L52), [`test_product_eligibility_returns_each_failing_machine_code`](tests/unit/domain/test_policies.py#L67), [`test_low_order_sample_is_insufficient_data_not_a_default_pass`](tests/unit/domain/test_policies.py#L89), [`test_publish_stock_cta_and_tenant_ownership_policies`](tests/unit/domain/test_policies.py#L106), [`test_approval_is_invalid_when_any_payload_byte_changes`](tests/unit/domain/test_policies.py#L122), [`test_tenant_mismatch_expired_approval_and_disallowed_cta_fail_closed`](tests/unit/domain/test_policies.py#L140), [`test_malformed_snapshot_order_count_raises_a_typed_domain_error`](tests/unit/domain/test_policies.py#L171).
- **Imports locaux.** `core.config`, `domain.advertising.entities`, `domain.advertising.enums`, `domain.advertising.policies`, `domain.advertising.services`, `domain.advertising.value_objects`.
- **Cases déclarés.** `test_product_eligibility_returns_each_failing_machine_code`, `test_low_order_sample_is_insufficient_data_not_a_default_pass`, `test_publish_stock_cta_and_tenant_ownership_policies`, `test_approval_is_invalid_when_any_payload_byte_changes`, `test_tenant_mismatch_expired_approval_and_disallowed_cta_fail_closed`, `test_malformed_snapshot_order_count_raises_a_typed_domain_error`.

#### [tests/unit/identity/test_permissions.py](tests/unit/identity/test_permissions.py)

- **Location.** `tests/unit/identity` · 113 source lines.
- **Module docstring.** Domain and application authorization tests; no HTTP or signed token parsing.
- **Symbols.** [`principal`](tests/unit/identity/test_permissions.py#L20), [`test_roles_map_to_explicit_permissions`](tests/unit/identity/test_permissions.py#L39), [`test_permission_denial_and_platform_admin_flag_do_not_create_implicit_bypass`](tests/unit/identity/test_permissions.py#L44), [`test_scoped_lookup_always_receives_verified_seller_id`](tests/unit/identity/test_permissions.py#L53), [`Repository`](tests/unit/identity/test_permissions.py#L57), [`get_for_seller`](tests/unit/identity/test_permissions.py#L58), [`test_permission_matrix`](tests/unit/identity/test_permissions.py#L81), [`test_principal_rejects_invalid_identifiers_and_identity_values`](tests/unit/identity/test_permissions.py#L101).
- **Imports locaux.** `application.identity.authorization`, `core.errors`, `domain.identity.permissions`, `domain.identity.principal`.
- **Cases déclarés.** `test_roles_map_to_explicit_permissions`, `test_permission_denial_and_platform_admin_flag_do_not_create_implicit_bypass`, `test_scoped_lookup_always_receives_verified_seller_id`, `test_permission_matrix`, `test_principal_rejects_invalid_identifiers_and_identity_values`.

#### [tests/unit/meta/test_gateway_mapping.py](tests/unit/meta/test_gateway_mapping.py)

- **Location.** `tests/unit/meta` · 175 source lines.
- **Module docstring.** P08 mapping and application tenant-boundary unit tests.
- **Symbols.** [`test_gateway_maps_validated_read_records`](tests/unit/meta/test_gateway_mapping.py#L17), [`Client`](tests/unit/meta/test_gateway_mapping.py#L18), [`list_ad_accounts`](tests/unit/meta/test_gateway_mapping.py#L19), [`test_gateway_rejects_malformed_or_mismatched_provider_records`](tests/unit/meta/test_gateway_mapping.py#L31), [`Client`](tests/unit/meta/test_gateway_mapping.py#L32), [`list_ad_accounts`](tests/unit/meta/test_gateway_mapping.py#L33), [`get_campaign_insights`](tests/unit/meta/test_gateway_mapping.py#L46), [`test_insights_requires_account_discovered_for_same_seller`](tests/unit/meta/test_gateway_mapping.py#L76), [`Connections`](tests/unit/meta/test_gateway_mapping.py#L79), [`list`](tests/unit/meta/test_gateway_mapping.py#L80), [`Gateway`](tests/unit/meta/test_gateway_mapping.py#L85), [`list_ad_accounts`](tests/unit/meta/test_gateway_mapping.py#L86).
- **Imports locaux.** `application.meta.get_campaign_insights`, `application.meta.list_ad_accounts`, `core.errors`, `domain.advertising.meta_gateway`, `infrastructure.integrations.meta.gateway`.
- **Cases déclarés.** `test_gateway_maps_validated_read_records`, `test_gateway_rejects_malformed_or_mismatched_provider_records`, `test_insights_requires_account_discovered_for_same_seller`, `test_list_accounts_requires_connected_reference`, `test_multiple_connected_references_are_aggregated_and_used_for_insights`, `test_insights_rejects_empty_identifiers_and_inverted_dates`.

#### [tests/unit/meta/test_token_vault.py](tests/unit/meta/test_token_vault.py)

- **Location.** `tests/unit/meta` · 223 source lines.
- **Module docstring.** P07 vault and OAuth-state security tests.
- **Symbols.** [`test_test_vault_returns_only_reference_and_revokes`](tests/unit/meta/test_token_vault.py#L12), [`test_oauth_state_rejects_forgery_and_expiry`](tests/unit/meta/test_token_vault.py#L21), [`test_envelope_vault_keeps_plaintext_out_of_secret_manager`](tests/unit/meta/test_token_vault.py#L32), [`Encryptor`](tests/unit/meta/test_token_vault.py#L35), [`encrypt`](tests/unit/meta/test_token_vault.py#L36), [`Manager`](tests/unit/meta/test_token_vault.py#L39), [`put`](tests/unit/meta/test_token_vault.py#L42), [`revoke`](tests/unit/meta/test_token_vault.py#L46), [`test_connection_completion_rejects_replay_and_currency_before_vault_storage`](tests/unit/meta/test_token_vault.py#L55), [`Repository`](tests/unit/meta/test_token_vault.py#L59), [`add_pending`](tests/unit/meta/test_token_vault.py#L62), [`get`](tests/unit/meta/test_token_vault.py#L65).
- **Imports locaux.** `infrastructure.crypto.token_vault`, `application.meta.connect`, `core.errors`, `application.meta.disconnect`.
- **Cases déclarés.** `test_test_vault_returns_only_reference_and_revokes`, `test_oauth_state_rejects_forgery_and_expiry`, `test_envelope_vault_keeps_plaintext_out_of_secret_manager`, `test_connection_completion_rejects_replay_and_currency_before_vault_storage`, `test_disconnect_marks_local_connection_revoked_when_vault_revocation_fails`, `test_connection_failure_after_vault_store_revokes_new_reference`, `test_oauth_state_rejects_noncanonical_signature_aliases`.

#### [tests/unit/observability/test_metric_labels.py](tests/unit/observability/test_metric_labels.py)

- **Location.** `tests/unit/observability` · 157 source lines.
- **Module docstring.** P21 finite label vocabularies, usage validation and optional central policy.
- **Symbols.** [`test_untrusted_http_inputs_and_invalid_usage_never_create_unbounded_labels`](tests/unit/observability/test_metric_labels.py#L18), [`test_metric_backend_failure_cannot_escape`](tests/unit/observability/test_metric_labels.py#L63), [`broken`](tests/unit/observability/test_metric_labels.py#L64), [`test_enabled_capabilities_require_explicit_configuration`](tests/unit/observability/test_metric_labels.py#L75), [`alert_values`](tests/unit/observability/test_metric_labels.py#L88), [`test_monitoring_templates_resolve_only_from_central_settings`](tests/unit/observability/test_metric_labels.py#L109), [`test_sampling_boundaries`](tests/unit/observability/test_metric_labels.py#L133), [`test_invalid_remote_context_is_ignored_without_exporting_untrusted_values`](tests/unit/observability/test_metric_labels.py#L154).
- **Imports locaux.** `core.config`, `core.telemetry`, `observability`, `observability.alerts`.
- **Cases déclarés.** `test_untrusted_http_inputs_and_invalid_usage_never_create_unbounded_labels`, `test_metric_backend_failure_cannot_escape`, `test_enabled_capabilities_require_explicit_configuration`, `test_monitoring_templates_resolve_only_from_central_settings`, `test_sampling_boundaries`, `test_invalid_remote_context_is_ignored_without_exporting_untrusted_values`.

#### [tests/unit/proposals/test_create_draft.py](tests/unit/proposals/test_create_draft.py)

- **Location.** `tests/unit/proposals` · 235 source lines.
- **Module docstring.** P09 unit tests for proposal validation, references, limits, and idempotency.
- **Symbols.** [`References`](tests/unit/proposals/test_create_draft.py#L29), [`validate`](tests/unit/proposals/test_create_draft.py#L34), [`Repository`](tests/unit/proposals/test_create_draft.py#L40), [`create`](tests/unit/proposals/test_create_draft.py#L46), [`by_idempotency_key`](tests/unit/proposals/test_create_draft.py#L57), [`get`](tests/unit/proposals/test_create_draft.py#L62), [`list`](tests/unit/proposals/test_create_draft.py#L65), [`limits`](tests/unit/proposals/test_create_draft.py#L72), [`command`](tests/unit/proposals/test_create_draft.py#L80), [`test_same_key_returns_same_draft_and_different_payload_conflicts`](tests/unit/proposals/test_create_draft.py#L103), [`test_budget_boundaries_use_named_settings`](tests/unit/proposals/test_create_draft.py#L131), [`test_maximum_instruction_length_from_settings_is_accepted`](tests/unit/proposals/test_create_draft.py#L143).
- **Imports locaux.** `application.proposals.create_draft`, `application.proposals.list_drafts`, `application.proposals.reference_validation`, `core.config`, `core.errors`, `domain.advertising.repositories`.
- **Cases déclarés.** `test_same_key_returns_same_draft_and_different_payload_conflicts`, `test_budget_boundaries_use_named_settings`, `test_maximum_instruction_length_from_settings_is_accepted`, `test_invalid_budget_and_instruction_boundaries_never_persist`, `test_reference_failure_prevents_persistence`, `test_reference_validator_hides_foreign_or_missing_resources`, `test_pagination_uses_named_default_and_maximum`.

#### [tests/unit/test_database.py](tests/unit/test_database.py)

- **Location.** `tests/unit` · 93 source lines.
- **Module docstring.** Database configuration and assembly contracts without external I/O.
- **Symbols.** [`test_database_url_is_required_valid_and_secret`](tests/unit/test_database.py#L30), [`test_database_limits_cannot_be_unbounded`](tests/unit/test_database.py#L48), [`test_meta_metadata_and_single_head`](tests/unit/test_database.py#L55), [`test_readiness_fails_closed_if_lifespan_is_disabled`](tests/unit/test_database.py#L78), [`test_session_dependency_fails_closed_if_lifespan_is_disabled`](tests/unit/test_database.py#L85), [`endpoint`](tests/unit/test_database.py#L86).
- **Imports locaux.** `api.dependencies`, `core.config`, `infrastructure.database.base`, `infrastructure.database.migrations`.
- **Cases déclarés.** `test_database_url_is_required_valid_and_secret`, `test_database_limits_cannot_be_unbounded`, `test_meta_metadata_and_single_head`, `test_readiness_fails_closed_if_lifespan_is_disabled`, `test_session_dependency_fails_closed_if_lifespan_is_disabled`.

#### [tests/unit/test_docker_bootstrap.py](tests/unit/test_docker_bootstrap.py)

- **Location.** `tests/unit` · 114 source lines.
- **Module docstring.** Local configuration security: preserve inputs, reject unsafe files and invalid policy.
- **Symbols.** [`checkout`](tests/unit/test_docker_bootstrap.py#L21), [`test_fresh_clone_is_complete_private_and_repeatable`](tests/unit/test_docker_bootstrap.py#L26), [`test_existing_business_values_and_special_characters_are_preserved`](tests/unit/test_docker_bootstrap.py#L61), [`test_invalid_configuration_fails_without_rewriting_inputs`](tests/unit/test_docker_bootstrap.py#L99), [`test_configuration_symlinks_are_rejected`](tests/unit/test_docker_bootstrap.py#L108).
- **Cases déclarés.** `test_fresh_clone_is_complete_private_and_repeatable`, `test_existing_business_values_and_special_characters_are_preserved`, `test_invalid_configuration_fails_without_rewriting_inputs`, `test_configuration_symlinks_are_rejected`.

#### [tests/unit/test_foundation.py](tests/unit/test_foundation.py)

- **Location.** `tests/unit` · 222 source lines.
- **Module docstring.** Exercise packaging/security configuration with isolated filesystem inputs.
- **Symbols.** [`test_git_ignore_preserves_templates_but_excludes_secrets`](tests/unit/test_foundation.py#L20), [`test_example_has_no_database_password`](tests/unit/test_foundation.py#L35), [`test_readme_setup_preserves_existing_local_env`](tests/unit/test_foundation.py#L45), [`test_locked_metadata_rejects_drift_without_rewriting_lock`](tests/unit/test_foundation.py#L58), [`compose_project`](tests/unit/test_foundation.py#L90), [`compose_config`](tests/unit/test_foundation.py#L106), [`test_compose_is_local_and_app_does_not_receive_database_credentials`](tests/unit/test_foundation.py#L135), [`test_compose_allows_dependency_only_start_without_app_configuration`](tests/unit/test_foundation.py#L155), [`test_base_compose_defers_empty_password_to_postgres_runtime`](tests/unit/test_foundation.py#L178), [`test_docker_only_development_overlay_uses_trust_without_forwarding_credentials`](tests/unit/test_foundation.py#L186).
- **Cases déclarés.** `test_git_ignore_preserves_templates_but_excludes_secrets`, `test_example_has_no_database_password`, `test_readme_setup_preserves_existing_local_env`, `test_locked_metadata_rejects_drift_without_rewriting_lock`, `test_compose_is_local_and_app_does_not_receive_database_credentials`, `test_compose_allows_dependency_only_start_without_app_configuration`, `test_base_compose_defers_empty_password_to_postgres_runtime`, `test_docker_only_development_overlay_uses_trust_without_forwarding_credentials`.

#### [tests/unit/test_imports.py](tests/unit/test_imports.py)

- **Location.** `tests/unit` · 182 source lines.
- **Module docstring.** Prove installed-package imports and minimal startup without service access.
- **Symbols.** [`test_package_imports_outside_repository`](tests/unit/test_imports.py#L16), [`test_factory_creates_independent_apps`](tests/unit/test_imports.py#L35), [`test_startup_and_openapi_expose_registered_routes`](tests/unit/test_imports.py#L43), [`test_import_does_not_connect_or_require_settings`](tests/unit/test_imports.py#L84), [`test_framework_docs_and_registered_routes_exist`](tests/unit/test_imports.py#L121), [`test_absent_business_routes_do_not_echo_untrusted_input`](tests/unit/test_imports.py#L173).
- **Imports locaux.** `core.config`, `main`.
- **Cases déclarés.** `test_package_imports_outside_repository`, `test_factory_creates_independent_apps`, `test_startup_and_openapi_expose_registered_routes`, `test_import_does_not_connect_or_require_settings`, `test_framework_docs_and_registered_routes_exist`, `test_absent_business_routes_do_not_echo_untrusted_input`.


### Frontend source and built browser cases

#### [frontend/scripts/artifact.mjs](frontend/scripts/artifact.mjs)

- **Location.** `frontend/scripts` · 97 source lines.
- **Keys f structure.** `path`, `sha256`, `bytes`.

#### [frontend/scripts/browser-live-local.mjs](frontend/scripts/browser-live-local.mjs)

- **Location.** `frontend/scripts` · 277 source lines.

#### [frontend/scripts/contracts.mjs](frontend/scripts/contracts.mjs)

- **Location.** `frontend/scripts` · 33 source lines.

#### [frontend/scripts/contracts.py](frontend/scripts/contracts.py)

- **Location.** `frontend/scripts` · 105 source lines.
- **Module docstring.** Read source contracts and construct public OpenAPI without startup/provider I/O.
- **Imports locaux.** `core.config`, `main`.

#### [frontend/scripts/release-pair.mjs](frontend/scripts/release-pair.mjs)

- **Location.** `frontend/scripts` · 53 source lines.

#### [frontend/scripts/static-context.mjs](frontend/scripts/static-context.mjs)

- **Location.** `frontend/scripts` · 19 source lines.
- **Keys f structure.** `stdio`.

#### [frontend/scripts/static-smoke.mjs](frontend/scripts/static-smoke.mjs)

- **Location.** `frontend/scripts` · 216 source lines.

#### [frontend/src/app/App.test.tsx](frontend/src/app/App.test.tsx)

- **Location.** `frontend/src/app` · 148 source lines.

#### [frontend/src/app/App.tsx](frontend/src/app/App.tsx)

- **Location.** `frontend/src/app` · 179 source lines.
- **Symbols.** [`createAppRouter`](frontend/src/app/App.tsx#L59), [`App`](frontend/src/app/App.tsx#L168).
- **Tests b smiya related.** [App.test.tsx](frontend/src/app/App.test.tsx).

#### [frontend/src/app/Overview.tsx](frontend/src/app/Overview.tsx)

- **Location.** `frontend/src/app` · 170 source lines.
- **Symbols.** [`Overview`](frontend/src/app/Overview.tsx#L10).

#### [frontend/src/app/Settings.tsx](frontend/src/app/Settings.tsx)

- **Location.** `frontend/src/app` · 137 source lines.
- **Symbols.** [`Settings`](frontend/src/app/Settings.tsx#L8).

#### [frontend/src/app/Shell.tsx](frontend/src/app/Shell.tsx)

- **Location.** `frontend/src/app` · 259 source lines.
- **Symbols.** [`Shell`](frontend/src/app/Shell.tsx#L105), [`NotFound`](frontend/src/app/Shell.tsx#L247).

#### [frontend/src/app/Unavailable.tsx](frontend/src/app/Unavailable.tsx)

- **Location.** `frontend/src/app` · 39 source lines.
- **Symbols.** [`Unavailable`](frontend/src/app/Unavailable.tsx#L4), [`AdminPlaceholder`](frontend/src/app/Unavailable.tsx#L25).

#### [frontend/src/app/context.tsx](frontend/src/app/context.tsx)

- **Location.** `frontend/src/app` · 25 source lines.
- **Symbols.** [`RuntimeContext`](frontend/src/app/context.tsx#L4), [`useRuntime`](frontend/src/app/context.tsx#L5), [`useIdentity`](frontend/src/app/context.tsx#L10), [`useScope`](frontend/src/app/context.tsx#L14), [`useDisplayLocale`](frontend/src/app/context.tsx#L21).

#### [frontend/src/app/preferences.ts](frontend/src/app/preferences.ts)

- **Location.** `frontend/src/app` · 51 source lines.
- **Symbols.** [`Preferences`](frontend/src/app/preferences.ts#L7), [`savePreferences`](frontend/src/app/preferences.ts#L20), [`usePreferences`](frontend/src/app/preferences.ts#L29), [`displayLocale`](frontend/src/app/preferences.ts#L41).

#### [frontend/src/app/runtime.ts](frontend/src/app/runtime.ts)

- **Location.** `frontend/src/app` · 79 source lines.
- **Symbols.** [`createRuntime`](frontend/src/app/runtime.ts#L23), [`Runtime`](frontend/src/app/runtime.ts#L79).

#### [frontend/src/app/styles.css](frontend/src/app/styles.css)

- **Location.** `frontend/src/app` · 2699 source lines.

#### [frontend/src/features/admin/Controls.test.tsx](frontend/src/features/admin/Controls.test.tsx)

- **Location.** `frontend/src/features/admin` · 87 source lines.

#### [frontend/src/features/admin/Controls.tsx](frontend/src/features/admin/Controls.tsx)

- **Location.** `frontend/src/features/admin` · 214 source lines.
- **Symbols.** [`controlSchema`](frontend/src/features/admin/Controls.tsx#L15), [`AdminControls`](frontend/src/features/admin/Controls.tsx#L20).
- **Tests b smiya related.** [Controls.test.tsx](frontend/src/features/admin/Controls.test.tsx).

#### [frontend/src/features/analytics/Analytics.tsx](frontend/src/features/analytics/Analytics.tsx)

- **Location.** `frontend/src/features/analytics` · 234 source lines.
- **Symbols.** [`AnalyticsIndex`](frontend/src/features/analytics/Analytics.tsx#L20), [`AnalyticsDetail`](frontend/src/features/analytics/Analytics.tsx#L147).

#### [frontend/src/features/analytics/Reporting.test.tsx](frontend/src/features/analytics/Reporting.test.tsx)

- **Location.** `frontend/src/features/analytics` · 232 source lines.

#### [frontend/src/features/analytics/Summary.tsx](frontend/src/features/analytics/Summary.tsx)

- **Location.** `frontend/src/features/analytics` · 203 source lines.
- **Symbols.** [`rawMetric`](frontend/src/features/analytics/Summary.tsx#L5), [`Provenance`](frontend/src/features/analytics/Summary.tsx#L8), [`AnalyticsSummary`](frontend/src/features/analytics/Summary.tsx#L94), [`periodLabel`](frontend/src/features/analytics/Summary.tsx#L201).

#### [frontend/src/features/analytics/Trends.tsx](frontend/src/features/analytics/Trends.tsx)

- **Location.** `frontend/src/features/analytics` · 265 source lines.
- **Symbols.** [`Series`](frontend/src/features/analytics/Trends.tsx#L14), [`segments`](frontend/src/features/analytics/Trends.tsx#L19), [`DailyTrends`](frontend/src/features/analytics/Trends.tsx#L160).

#### [frontend/src/features/analytics/contracts.ts](frontend/src/features/analytics/contracts.ts)

- **Location.** `frontend/src/features/analytics` · 69 source lines.
- **Symbols.** [`analyticsSchema`](frontend/src/features/analytics/contracts.ts#L9), [`analyticsListSchema`](frontend/src/features/analytics/contracts.ts#L61), [`analyticsDailySchema`](frontend/src/features/analytics/contracts.ts#L65), [`Analytics`](frontend/src/features/analytics/contracts.ts#L69).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/analytics/queries.ts](frontend/src/features/analytics/queries.ts)

- **Location.** `frontend/src/features/analytics` · 52 source lines.
- **Symbols.** [`useAnalytics`](frontend/src/features/analytics/queries.ts#L5), [`useSummary`](frontend/src/features/analytics/queries.ts#L19), [`useDaily`](frontend/src/features/analytics/queries.ts#L33).

#### [frontend/src/features/analytics/semantics.test.ts](frontend/src/features/analytics/semantics.test.ts)

- **Location.** `frontend/src/features/analytics` · 84 source lines.

#### [frontend/src/features/assistant/Assistant.test.tsx](frontend/src/features/assistant/Assistant.test.tsx)

- **Location.** `frontend/src/features/assistant` · 246 source lines.

#### [frontend/src/features/assistant/Assistant.tsx](frontend/src/features/assistant/Assistant.tsx)

- **Location.** `frontend/src/features/assistant` · 674 source lines.
- **Symbols.** [`Assistant`](frontend/src/features/assistant/Assistant.tsx#L142).
- **Tests b smiya related.** [Assistant.test.tsx](frontend/src/features/assistant/Assistant.test.tsx).

#### [frontend/src/features/assistant/Results.tsx](frontend/src/features/assistant/Results.tsx)

- **Location.** `frontend/src/features/assistant` · 136 source lines.
- **Symbols.** [`AssistantResult`](frontend/src/features/assistant/Results.tsx#L7).

#### [frontend/src/features/assistant/StoredOperation.tsx](frontend/src/features/assistant/StoredOperation.tsx)

- **Location.** `frontend/src/features/assistant` · 71 source lines.
- **Symbols.** [`StoredOperation`](frontend/src/features/assistant/StoredOperation.tsx#L8).

#### [frontend/src/features/assistant/api.ts](frontend/src/features/assistant/api.ts)

- **Location.** `frontend/src/features/assistant` · 30 source lines.
- **Symbols.** [`AssistantApi`](frontend/src/features/assistant/api.ts#L5).

#### [frontend/src/features/assistant/contracts.test.ts](frontend/src/features/assistant/contracts.test.ts)

- **Location.** `frontend/src/features/assistant` · 103 source lines.

#### [frontend/src/features/assistant/contracts.ts](frontend/src/features/assistant/contracts.ts)

- **Location.** `frontend/src/features/assistant` · 185 source lines.
- **Symbols.** [`intents`](frontend/src/features/assistant/contracts.ts#L10), [`intentSchema`](frontend/src/features/assistant/contracts.ts#L16), [`proposalInput`](frontend/src/features/assistant/contracts.ts#L17), [`messageBody`](frontend/src/features/assistant/contracts.ts#L27), [`MessageBody`](frontend/src/features/assistant/contracts.ts#L42), [`Intent`](frontend/src/features/assistant/contracts.ts#L43), [`operationStatus`](frontend/src/features/assistant/contracts.ts#L44), [`threadSchema`](frontend/src/features/assistant/contracts.ts#L46), [`threadViewSchema`](frontend/src/features/assistant/contracts.ts#L47), [`resultEnvelope`](frontend/src/features/assistant/contracts.ts#L59), [`operationSchema`](frontend/src/features/assistant/contracts.ts#L66), [`AssistantOperation`](frontend/src/features/assistant/contracts.ts#L84).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/assistant/policy.ts](frontend/src/features/assistant/policy.ts)

- **Location.** `frontend/src/features/assistant` · 10 source lines.
- **Symbols.** [`assistantTransport`](frontend/src/features/assistant/policy.ts#L2).

#### [frontend/src/features/assistant/sse.test.ts](frontend/src/features/assistant/sse.test.ts)

- **Location.** `frontend/src/features/assistant` · 69 source lines.

#### [frontend/src/features/assistant/sse.ts](frontend/src/features/assistant/sse.ts)

- **Location.** `frontend/src/features/assistant` · 94 source lines.
- **Symbols.** [`ParserLimits`](frontend/src/features/assistant/sse.ts#L3), [`SseFrame`](frontend/src/features/assistant/sse.ts#L8), [`SseParser`](frontend/src/features/assistant/sse.ts#L14).
- **Tests b smiya related.** [sse.test.ts](frontend/src/features/assistant/sse.test.ts).

#### [frontend/src/features/assistant/workspace.test.ts](frontend/src/features/assistant/workspace.test.ts)

- **Location.** `frontend/src/features/assistant` · 304 source lines.

#### [frontend/src/features/assistant/workspace.ts](frontend/src/features/assistant/workspace.ts)

- **Location.** `frontend/src/features/assistant` · 318 source lines.
- **Symbols.** [`Attempt`](frontend/src/features/assistant/workspace.ts#L17), [`AssistantWorkspace`](frontend/src/features/assistant/workspace.ts#L42).
- **Tests b smiya related.** [workspace.test.ts](frontend/src/features/assistant/workspace.test.ts), [workspace.test.ts](frontend/src/features/proposals/workspace.test.ts).

#### [frontend/src/features/auth/Gate.tsx](frontend/src/features/auth/Gate.tsx)

- **Location.** `frontend/src/features/auth` · 101 source lines.
- **Symbols.** [`IdentityGate`](frontend/src/features/auth/Gate.tsx#L8), [`SessionState`](frontend/src/features/auth/Gate.tsx#L48).

#### [frontend/src/features/auth/host.ts](frontend/src/features/auth/host.ts)

- **Location.** `frontend/src/features/auth` · 59 source lines.
- **Symbols.** [`permissionSchema`](frontend/src/features/auth/host.ts#L4), [`Permission`](frontend/src/features/auth/host.ts#L5), [`sessionSchema`](frontend/src/features/auth/host.ts#L7), [`HostSession`](frontend/src/features/auth/host.ts#L18), [`HostIdentityAdapter`](frontend/src/features/auth/host.ts#L19), [`resolveHost`](frontend/src/features/auth/host.ts#L42), [`capabilities`](frontend/src/features/auth/host.ts#L57).

#### [frontend/src/features/auth/route-access.ts](frontend/src/features/auth/route-access.ts)

- **Location.** `frontend/src/features/auth` · 156 source lines.
- **Symbols.** [`RouteAccess`](frontend/src/features/auth/route-access.ts#L2), [`routeAccess`](frontend/src/features/auth/route-access.ts#L10).

#### [frontend/src/features/auth/store.test.ts](frontend/src/features/auth/store.test.ts)

- **Location.** `frontend/src/features/auth` · 95 source lines.

#### [frontend/src/features/auth/store.ts](frontend/src/features/auth/store.ts)

- **Location.** `frontend/src/features/auth` · 91 source lines.
- **Symbols.** [`IdentitySnapshot`](frontend/src/features/auth/store.ts#L9), [`IdentityStore`](frontend/src/features/auth/store.ts#L15).
- **Tests b smiya related.** [store.test.ts](frontend/src/features/auth/store.test.ts).

#### [frontend/src/features/campaigns/CampaignTable.tsx](frontend/src/features/campaigns/CampaignTable.tsx)

- **Location.** `frontend/src/features/campaigns` · 61 source lines.
- **Symbols.** [`CampaignTable`](frontend/src/features/campaigns/CampaignTable.tsx#L7).

#### [frontend/src/features/campaigns/Campaigns.tsx](frontend/src/features/campaigns/Campaigns.tsx)

- **Location.** `frontend/src/features/campaigns` · 169 source lines.
- **Symbols.** [`Campaigns`](frontend/src/features/campaigns/Campaigns.tsx#L20), [`CampaignDetail`](frontend/src/features/campaigns/Campaigns.tsx#L79).

#### [frontend/src/features/campaigns/Controls.tsx](frontend/src/features/campaigns/Controls.tsx)

- **Location.** `frontend/src/features/campaigns` · 141 source lines.
- **Symbols.** [`CampaignControls`](frontend/src/features/campaigns/Controls.tsx#L5).
- **Tests b smiya related.** [Controls.test.tsx](frontend/src/features/admin/Controls.test.tsx).

#### [frontend/src/features/campaigns/Filters.tsx](frontend/src/features/campaigns/Filters.tsx)

- **Location.** `frontend/src/features/campaigns` · 140 source lines.
- **Symbols.** [`readCampaignFilters`](frontend/src/features/campaigns/Filters.tsx#L11), [`CampaignFilters`](frontend/src/features/campaigns/Filters.tsx#L19).

#### [frontend/src/features/campaigns/api.ts](frontend/src/features/campaigns/api.ts)

- **Location.** `frontend/src/features/campaigns` · 118 source lines.
- **Symbols.** [`MonitoringApi`](frontend/src/features/campaigns/api.ts#L24).

#### [frontend/src/features/campaigns/contracts.ts](frontend/src/features/campaigns/contracts.ts)

- **Location.** `frontend/src/features/campaigns` · 27 source lines.
- **Symbols.** [`campaignPageSchema`](frontend/src/features/campaigns/contracts.ts#L3), [`campaignFiltersSchema`](frontend/src/features/campaigns/contracts.ts#L7), [`actionSchema`](frontend/src/features/campaigns/contracts.ts#L21), [`CampaignFilters`](frontend/src/features/campaigns/contracts.ts#L26), [`StatusAction`](frontend/src/features/campaigns/contracts.ts#L27).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/campaigns/monitoring.test.ts](frontend/src/features/campaigns/monitoring.test.ts)

- **Location.** `frontend/src/features/campaigns` · 258 source lines.

#### [frontend/src/features/campaigns/operations.ts](frontend/src/features/campaigns/operations.ts)

- **Location.** `frontend/src/features/campaigns` · 167 source lines.
- **Symbols.** [`MonitoringReadiness`](frontend/src/features/campaigns/operations.ts#L9), [`monitoringReadiness`](frontend/src/features/campaigns/operations.ts#L13), [`analysisKey`](frontend/src/features/campaigns/operations.ts#L25), [`MonitoringOperations`](frontend/src/features/campaigns/operations.ts#L28).

#### [frontend/src/features/campaigns/queries.ts](frontend/src/features/campaigns/queries.ts)

- **Location.** `frontend/src/features/campaigns` · 30 source lines.
- **Symbols.** [`useCampaigns`](frontend/src/features/campaigns/queries.ts#L5), [`useCampaign`](frontend/src/features/campaigns/queries.ts#L20).

#### [frontend/src/features/catalog/Preparation.tsx](frontend/src/features/catalog/Preparation.tsx)

- **Location.** `frontend/src/features/catalog` · 66 source lines.
- **Symbols.** [`Preparation`](frontend/src/features/catalog/Preparation.tsx#L6).

#### [frontend/src/features/catalog/Selectors.tsx](frontend/src/features/catalog/Selectors.tsx)

- **Location.** `frontend/src/features/catalog` · 202 source lines.
- **Symbols.** [`CatalogSelectors`](frontend/src/features/catalog/Selectors.tsx#L14), [`MediaPreview`](frontend/src/features/catalog/Selectors.tsx#L181).

#### [frontend/src/features/catalog/contracts.ts](frontend/src/features/catalog/contracts.ts)

- **Location.** `frontend/src/features/catalog` · 36 source lines.
- **Symbols.** [`productSchema`](frontend/src/features/catalog/contracts.ts#L2), [`creativeSchema`](frontend/src/features/catalog/contracts.ts#L9), [`ProductSummary`](frontend/src/features/catalog/contracts.ts#L16), [`CreativeSummary`](frontend/src/features/catalog/contracts.ts#L17), [`CatalogSelectors`](frontend/src/features/catalog/contracts.ts#L18), [`approvedMediaUrl`](frontend/src/features/catalog/contracts.ts#L23).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/meta/Connections.tsx](frontend/src/features/meta/Connections.tsx)

- **Location.** `frontend/src/features/meta` · 329 source lines.
- **Symbols.** [`Connections`](frontend/src/features/meta/Connections.tsx#L20).

#### [frontend/src/features/meta/queries.ts](frontend/src/features/meta/queries.ts)

- **Location.** `frontend/src/features/meta` · 26 source lines.
- **Symbols.** [`useConnections`](frontend/src/features/meta/queries.ts#L5), [`useAdAccounts`](frontend/src/features/meta/queries.ts#L16).

#### [frontend/src/features/notifications/NotificationBell.tsx](frontend/src/features/notifications/NotificationBell.tsx)

- **Location.** `frontend/src/features/notifications` · 17 source lines.
- **Symbols.** [`NotificationBell`](frontend/src/features/notifications/NotificationBell.tsx#L4).

#### [frontend/src/features/notifications/Notifications.test.tsx](frontend/src/features/notifications/Notifications.test.tsx)

- **Location.** `frontend/src/features/notifications` · 137 source lines.

#### [frontend/src/features/notifications/Notifications.tsx](frontend/src/features/notifications/Notifications.tsx)

- **Location.** `frontend/src/features/notifications` · 177 source lines.
- **Symbols.** [`Notifications`](frontend/src/features/notifications/Notifications.tsx#L20).
- **Tests b smiya related.** [Notifications.test.tsx](frontend/src/features/notifications/Notifications.test.tsx).

#### [frontend/src/features/notifications/contracts.ts](frontend/src/features/notifications/contracts.ts)

- **Location.** `frontend/src/features/notifications` · 31 source lines.
- **Symbols.** [`notificationSchema`](frontend/src/features/notifications/contracts.ts#L3), [`notificationPage`](frontend/src/features/notifications/contracts.ts#L18), [`Notification`](frontend/src/features/notifications/contracts.ts#L22), [`notificationTarget`](frontend/src/features/notifications/contracts.ts#L24).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/notifications/queries.ts](frontend/src/features/notifications/queries.ts)

- **Location.** `frontend/src/features/notifications` · 31 source lines.
- **Symbols.** [`notificationPolicy`](frontend/src/features/notifications/queries.ts#L7), [`useNotifications`](frontend/src/features/notifications/queries.ts#L8).

#### [frontend/src/features/proposals/Proposals.test.tsx](frontend/src/features/proposals/Proposals.test.tsx)

- **Location.** `frontend/src/features/proposals` · 159 source lines.

#### [frontend/src/features/proposals/Proposals.tsx](frontend/src/features/proposals/Proposals.tsx)

- **Location.** `frontend/src/features/proposals` · 114 source lines.
- **Symbols.** [`Proposals`](frontend/src/features/proposals/Proposals.tsx#L15).
- **Tests b smiya related.** [Proposals.test.tsx](frontend/src/features/proposals/Proposals.test.tsx).

#### [frontend/src/features/proposals/Review.tsx](frontend/src/features/proposals/Review.tsx)

- **Location.** `frontend/src/features/proposals` · 571 source lines.
- **Symbols.** [`ProposalReview`](frontend/src/features/proposals/Review.tsx#L197).

#### [frontend/src/features/proposals/Wizard.tsx](frontend/src/features/proposals/Wizard.tsx)

- **Location.** `frontend/src/features/proposals` · 403 source lines.
- **Symbols.** [`Wizard`](frontend/src/features/proposals/Wizard.tsx#L28).

#### [frontend/src/features/proposals/api.ts](frontend/src/features/proposals/api.ts)

- **Location.** `frontend/src/features/proposals` · 101 source lines.
- **Symbols.** [`ProposalApi`](frontend/src/features/proposals/api.ts#L19).

#### [frontend/src/features/proposals/contracts.ts](frontend/src/features/proposals/contracts.ts)

- **Location.** `frontend/src/features/proposals` · 129 source lines.
- **Symbols.** [`objective`](frontend/src/features/proposals/contracts.ts#L3), [`draftStatus`](frontend/src/features/proposals/contracts.ts#L6), [`proposalSchema`](frontend/src/features/proposals/contracts.ts#L17), [`generateBody`](frontend/src/features/proposals/contracts.ts#L30), [`manualBody`](frontend/src/features/proposals/contracts.ts#L41), [`aiProposal`](frontend/src/features/proposals/contracts.ts#L51), [`generatedSchema`](frontend/src/features/proposals/contracts.ts#L67), [`approvalSchema`](frontend/src/features/proposals/contracts.ts#L87), [`executionSchema`](frontend/src/features/proposals/contracts.ts#L99), [`Proposal`](frontend/src/features/proposals/contracts.ts#L113), [`GeneratedProposal`](frontend/src/features/proposals/contracts.ts#L114), [`Approval`](frontend/src/features/proposals/contracts.ts#L115).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/features/proposals/hooks.ts](frontend/src/features/proposals/hooks.ts)

- **Location.** `frontend/src/features/proposals` · 27 source lines.
- **Symbols.** [`useWorkspace`](frontend/src/features/proposals/hooks.ts#L5), [`useProposal`](frontend/src/features/proposals/hooks.ts#L9), [`useProposals`](frontend/src/features/proposals/hooks.ts#L20).

#### [frontend/src/features/proposals/workspace.test.ts](frontend/src/features/proposals/workspace.test.ts)

- **Location.** `frontend/src/features/proposals` · 356 source lines.

#### [frontend/src/features/proposals/workspace.ts](frontend/src/features/proposals/workspace.ts)

- **Location.** `frontend/src/features/proposals` · 326 source lines.
- **Symbols.** [`ProposalReadiness`](frontend/src/features/proposals/workspace.ts#L14), [`releaseReadiness`](frontend/src/features/proposals/workspace.ts#L19), [`WizardInput`](frontend/src/features/proposals/workspace.ts#L23), [`emptyInput`](frontend/src/features/proposals/workspace.ts#L32), [`Operation`](frontend/src/features/proposals/workspace.ts#L39), [`Review`](frontend/src/features/proposals/workspace.ts#L45), [`unknownOutcome`](frontend/src/features/proposals/workspace.ts#L63), [`ProposalWorkspace`](frontend/src/features/proposals/workspace.ts#L76).
- **Tests b smiya related.** [workspace.test.ts](frontend/src/features/assistant/workspace.test.ts), [workspace.test.ts](frontend/src/features/proposals/workspace.test.ts).

#### [frontend/src/features/recommendations/Recommendations.tsx](frontend/src/features/recommendations/Recommendations.tsx)

- **Location.** `frontend/src/features/recommendations` · 321 source lines.
- **Symbols.** [`DiagnosisCard`](frontend/src/features/recommendations/Recommendations.tsx#L19), [`Recommendations`](frontend/src/features/recommendations/Recommendations.tsx#L173).

#### [frontend/src/features/recommendations/contracts.ts](frontend/src/features/recommendations/contracts.ts)

- **Location.** `frontend/src/features/recommendations` · 95 source lines.
- **Symbols.** [`evidenceSchema`](frontend/src/features/recommendations/contracts.ts#L15), [`diagnosisSchema`](frontend/src/features/recommendations/contracts.ts#L44), [`analysisSchema`](frontend/src/features/recommendations/contracts.ts#L70), [`recommendationsSchema`](frontend/src/features/recommendations/contracts.ts#L91), [`AnalysisRun`](frontend/src/features/recommendations/contracts.ts#L95).
- **Tests b smiya related.** [contracts.test.ts](frontend/src/features/assistant/contracts.test.ts).

#### [frontend/src/main.tsx](frontend/src/main.tsx)

- **Location.** `frontend/src` · 48 source lines.

#### [frontend/src/shared/api/client.test.ts](frontend/src/shared/api/client.test.ts)

- **Location.** `frontend/src/shared/api` · 209 source lines.

#### [frontend/src/shared/api/client.ts](frontend/src/shared/api/client.ts)

- **Location.** `frontend/src/shared/api` · 247 source lines.
- **Symbols.** [`transportPolicy`](frontend/src/shared/api/client.ts#L5), [`apiOrigin`](frontend/src/shared/api/client.ts#L6), [`safeJson`](frontend/src/shared/api/client.ts#L21), [`StreamOptions`](frontend/src/shared/api/client.ts#L41), [`ApiClient`](frontend/src/shared/api/client.ts#L50).
- **Tests b smiya related.** [client.test.ts](frontend/src/shared/api/client.test.ts).

#### [frontend/src/shared/api/errors.ts](frontend/src/shared/api/errors.ts)

- **Location.** `frontend/src/shared/api` · 72 source lines.
- **Symbols.** [`errorEnvelope`](frontend/src/shared/api/errors.ts#L2), [`ErrorCode`](frontend/src/shared/api/errors.ts#L15), [`ApiError`](frontend/src/shared/api/errors.ts#L49), [`readRetry`](frontend/src/shared/api/errors.ts#L60).

#### [frontend/src/shared/api/generated.ts](frontend/src/shared/api/generated.ts)

- **Location.** `frontend/src/shared/api` · 2340 source lines.
- **Symbols.** [`paths`](frontend/src/shared/api/generated.ts#L6), [`webhooks`](frontend/src/shared/api/generated.ts#L503), [`components`](frontend/src/shared/api/generated.ts#L504), [`operations`](frontend/src/shared/api/generated.ts#L1381).

#### [frontend/src/shared/api/schemas.ts](frontend/src/shared/api/schemas.ts)

- **Location.** `frontend/src/shared/api` · 70 source lines.
- **Symbols.** [`uuid`](frontend/src/shared/api/schemas.ts#L3), [`connectionSchema`](frontend/src/shared/api/schemas.ts#L5), [`accountSchema`](frontend/src/shared/api/schemas.ts#L12), [`campaignStatus`](frontend/src/shared/api/schemas.ts#L18), [`campaignSchema`](frontend/src/shared/api/schemas.ts#L29), [`metricSchema`](frontend/src/shared/api/schemas.ts#L41), [`Connection`](frontend/src/shared/api/schemas.ts#L67), [`AdAccount`](frontend/src/shared/api/schemas.ts#L68), [`Campaign`](frontend/src/shared/api/schemas.ts#L69), [`Metric`](frontend/src/shared/api/schemas.ts#L70).

#### [frontend/src/shared/api/validation-policy.ts](frontend/src/shared/api/validation-policy.ts)

- **Location.** `frontend/src/shared/api` · 6 source lines.

#### [frontend/src/shared/ui/CursorControls.tsx](frontend/src/shared/ui/CursorControls.tsx)

- **Location.** `frontend/src/shared/ui` · 73 source lines.
- **Symbols.** [`useCursor`](frontend/src/shared/ui/CursorControls.tsx#L3), [`CursorControls`](frontend/src/shared/ui/CursorControls.tsx#L38).

#### [frontend/src/shared/ui/NetworkNotice.tsx](frontend/src/shared/ui/NetworkNotice.tsx)

- **Location.** `frontend/src/shared/ui` · 15 source lines.
- **Symbols.** [`NetworkNotice`](frontend/src/shared/ui/NetworkNotice.tsx#L4).

#### [frontend/src/shared/ui/ReportingPeriod.tsx](frontend/src/shared/ui/ReportingPeriod.tsx)

- **Location.** `frontend/src/shared/ui` · 48 source lines.
- **Symbols.** [`useReportingPeriod`](frontend/src/shared/ui/ReportingPeriod.tsx#L4), [`ReportingPeriod`](frontend/src/shared/ui/ReportingPeriod.tsx#L17).

#### [frontend/src/shared/ui/brand.tsx](frontend/src/shared/ui/brand.tsx)

- **Location.** `frontend/src/shared/ui` · 23 source lines.
- **Symbols.** [`BrandMark`](frontend/src/shared/ui/brand.tsx#L1), [`StudioArtwork`](frontend/src/shared/ui/brand.tsx#L10).

#### [frontend/src/shared/ui/components.tsx](frontend/src/shared/ui/components.tsx)

- **Location.** `frontend/src/shared/ui` · 302 source lines.
- **Symbols.** [`PageHeader`](frontend/src/shared/ui/components.tsx#L11), [`EmptyState`](frontend/src/shared/ui/components.tsx#L33), [`PermissionDenied`](frontend/src/shared/ui/components.tsx#L57), [`ErrorState`](frontend/src/shared/ui/components.tsx#L75), [`Notice`](frontend/src/shared/ui/components.tsx#L100), [`PageSkeleton`](frontend/src/shared/ui/components.tsx#L121), [`StatusBadge`](frontend/src/shared/ui/components.tsx#L145), [`MoneyValue`](frontend/src/shared/ui/components.tsx#L163), [`MetricValue`](frontend/src/shared/ui/components.tsx#L167), [`ConfirmDialog`](frontend/src/shared/ui/components.tsx#L188), [`Field`](frontend/src/shared/ui/components.tsx#L234), [`Pagination`](frontend/src/shared/ui/components.tsx#L264).

#### [frontend/src/shared/ui/dates.ts](frontend/src/shared/ui/dates.ts)

- **Location.** `frontend/src/shared/ui` · 38 source lines.
- **Symbols.** [`utcDay`](frontend/src/shared/ui/dates.ts#L2), [`ReportingRange`](frontend/src/shared/ui/dates.ts#L9), [`todayUtc`](frontend/src/shared/ui/dates.ts#L13), [`nextUtcDay`](frontend/src/shared/ui/dates.ts#L16), [`reportingRange`](frontend/src/shared/ui/dates.ts#L22), [`previousUtcDay`](frontend/src/shared/ui/dates.ts#L27), [`utcInstant`](frontend/src/shared/ui/dates.ts#L33).

#### [frontend/src/shared/ui/format.test.ts](frontend/src/shared/ui/format.test.ts)

- **Location.** `frontend/src/shared/ui` · 36 source lines.

#### [frontend/src/shared/ui/format.ts](frontend/src/shared/ui/format.ts)

- **Location.** `frontend/src/shared/ui` · 40 source lines.
- **Symbols.** [`parseBudget`](frontend/src/shared/ui/format.ts#L1), [`formatMoney`](frontend/src/shared/ui/format.ts#L9), [`formatDate`](frontend/src/shared/ui/format.ts#L33), [`shortId`](frontend/src/shared/ui/format.ts#L38).
- **Tests b smiya related.** [format.test.ts](frontend/src/shared/ui/format.test.ts).

#### [frontend/src/shared/ui/metrics.ts](frontend/src/shared/ui/metrics.ts)

- **Location.** `frontend/src/shared/ui` · 30 source lines.
- **Symbols.** [`formatDecimal`](frontend/src/shared/ui/metrics.ts#L4), [`metricDisplay`](frontend/src/shared/ui/metrics.ts#L20).

#### [frontend/src/shared/ui/visibility.ts](frontend/src/shared/ui/visibility.ts)

- **Location.** `frontend/src/shared/ui` · 8 source lines.
- **Symbols.** [`usePageVisible`](frontend/src/shared/ui/visibility.ts#L6).

#### [frontend/src/test/assistantData.ts](frontend/src/test/assistantData.ts)

- **Location.** `frontend/src/test` · 113 source lines.
- **Symbols.** [`threadId`](frontend/src/test/assistantData.ts#L5), [`operationId`](frontend/src/test/assistantData.ts#L6), [`notificationId`](frontend/src/test/assistantData.ts#L7), [`nextNotificationId`](frontend/src/test/assistantData.ts#L8), [`thread`](frontend/src/test/assistantData.ts#L9), [`proposal`](frontend/src/test/assistantData.ts#L14), [`bodies`](frontend/src/test/assistantData.ts#L22), [`result`](frontend/src/test/assistantData.ts#L41), [`frame`](frontend/src/test/assistantData.ts#L84), [`stream`](frontend/src/test/assistantData.ts#L87), [`receipt`](frontend/src/test/assistantData.ts#L95), [`notification`](frontend/src/test/assistantData.ts#L106).

#### [frontend/src/test/fixtures.ts](frontend/src/test/fixtures.ts)

- **Location.** `frontend/src/test` · 50 source lines.
- **Symbols.** [`sellerA`](frontend/src/test/fixtures.ts#L3), [`sellerB`](frontend/src/test/fixtures.ts#L4), [`connectionId`](frontend/src/test/fixtures.ts#L5), [`requestId`](frontend/src/test/fixtures.ts#L6), [`session`](frontend/src/test/fixtures.ts#L7), [`testHost`](frontend/src/test/fixtures.ts#L18), [`connection`](frontend/src/test/fixtures.ts#L38), [`account`](frontend/src/test/fixtures.ts#L45).

#### [frontend/src/test/monitoringData.ts](frontend/src/test/monitoringData.ts)

- **Location.** `frontend/src/test` · 195 source lines.
- **Symbols.** [`campaignId`](frontend/src/test/monitoringData.ts#L5), [`secondId`](frontend/src/test/monitoringData.ts#L6), [`productId`](frontend/src/test/monitoringData.ts#L7), [`runId`](frontend/src/test/monitoringData.ts#L8), [`windowRange`](frontend/src/test/monitoringData.ts#L9), [`campaign`](frontend/src/test/monitoringData.ts#L10), [`report`](frontend/src/test/monitoringData.ts#L22), [`daily`](frontend/src/test/monitoringData.ts#L116), [`run`](frontend/src/test/monitoringData.ts#L135).

#### [frontend/src/test/monitoringFixtures.ts](frontend/src/test/monitoringFixtures.ts)

- **Location.** `frontend/src/test` · 95 source lines.
- **Symbols.** [`monitoringHost`](frontend/src/test/monitoringFixtures.ts#L8), [`Call`](frontend/src/test/monitoringFixtures.ts#L11), [`monitoringFixture`](frontend/src/test/monitoringFixtures.ts#L17).

#### [frontend/src/test/proposalFixtures.ts](frontend/src/test/proposalFixtures.ts)

- **Location.** `frontend/src/test` · 229 source lines.
- **Symbols.** [`draftId`](frontend/src/test/proposalFixtures.ts#L12), [`productId`](frontend/src/test/proposalFixtures.ts#L13), [`creativeId`](frontend/src/test/proposalFixtures.ts#L14), [`input`](frontend/src/test/proposalFixtures.ts#L15), [`generated`](frontend/src/test/proposalFixtures.ts#L24), [`approval`](frontend/src/test/proposalFixtures.ts#L56), [`execution`](frontend/src/test/proposalFixtures.ts#L68), [`baseOf`](frontend/src/test/proposalFixtures.ts#L82), [`base`](frontend/src/test/proposalFixtures.ts#L110), [`headers`](frontend/src/test/proposalFixtures.ts#L111), [`apiFailure`](frontend/src/test/proposalFixtures.ts#L112), [`workflow`](frontend/src/test/proposalFixtures.ts#L118).

#### [frontend/src/test/server.ts](frontend/src/test/server.ts)

- **Location.** `frontend/src/test` · 13 source lines.
- **Symbols.** [`server`](frontend/src/test/server.ts#L4).

#### [frontend/src/test/setup.ts](frontend/src/test/setup.ts)

- **Location.** `frontend/src/test` · 12 source lines.

#### [frontend/tests/acceptance.spec.ts](frontend/tests/acceptance.spec.ts)

- **Location.** `frontend/tests` · 523 source lines.

#### [frontend/tests/assistant.spec.ts](frontend/tests/assistant.spec.ts)

- **Location.** `frontend/tests` · 288 source lines.

#### [frontend/tests/foundation.spec.ts](frontend/tests/foundation.spec.ts)

- **Location.** `frontend/tests` · 280 source lines.

#### [frontend/tests/harness/main.tsx](frontend/tests/harness/main.tsx)

- **Location.** `frontend/tests/harness` · 17 source lines.

#### [frontend/tests/monitoring.spec.ts](frontend/tests/monitoring.spec.ts)

- **Location.** `frontend/tests` · 278 source lines.

#### [frontend/tests/proposals.spec.ts](frontend/tests/proposals.spec.ts)

- **Location.** `frontend/tests` · 293 source lines.


### Infrastructure and build

#### [.dockerignore](.dockerignore)

- **Location.** `.` · 16 source lines.

#### [.github/actionlint.yaml](.github/actionlint.yaml)

- **Location.** `.github` · 3 source lines.
- **Keys f structure.** `labels`.

#### [.github/workflows/ci.yml](.github/workflows/ci.yml)

- **Location.** `.github/workflows` · 168 source lines.
- **Keys f structure.** `pull_request`, `push`, `contents`, `group`, `cancel-in-progress`, `checks`, `image`, `publish`.

#### [.github/workflows/deploy-production.yml](.github/workflows/deploy-production.yml)

- **Location.** `.github/workflows` · 75 source lines.
- **Keys f structure.** `workflow_dispatch`, `contents`, `actions`, `packages`, `deployments`, `id-token`, `attestations`, `group`, `cancel-in-progress`, `deploy`.

#### [.github/workflows/deploy-staging.yml](.github/workflows/deploy-staging.yml)

- **Location.** `.github/workflows` · 75 source lines.
- **Keys f structure.** `workflow_dispatch`, `contents`, `actions`, `packages`, `deployments`, `id-token`, `attestations`, `group`, `cancel-in-progress`, `deploy`.

#### [.github/workflows/frontend-ci.yml](.github/workflows/frontend-ci.yml)

- **Location.** `.github/workflows` · 129 source lines.
- **Keys f structure.** `pull_request`, `push`, `contents`, `group`, `cancel-in-progress`, `acceptance`.

#### [Dockerfile](Dockerfile)

- **Location.** `.` · 31 source lines.

#### [Dockerfile.dev](Dockerfile.dev)

- **Location.** `.` · 39 source lines.

#### [Dockerfile.dev.dockerignore](Dockerfile.dev.dockerignore)

- **Location.** `.` · 34 source lines.

#### [alembic.ini](alembic.ini)

- **Location.** `.` · 5 source lines.

#### [artifacts/backend-validation/20261010-qa/compose.sanitized.yml](artifacts/backend-validation/20261010-qa/compose.sanitized.yml)

- **Location.** `artifacts/backend-validation/20261010-qa` · 470 source lines.
- **Keys f structure.** `postgres`, `redis`, `simulator`, `app`, `worker`, `beat`, `qa_pg`.

#### [artifacts/backend-validation/20261010-qa/monitoring/alerts.yml](artifacts/backend-validation/20261010-qa/monitoring/alerts.yml)

- **Location.** `artifacts/backend-validation/20261010-qa/monitoring` · 95 source lines.

#### [artifacts/backend-validation/20261010-qa/monitoring/evaluation.yml](artifacts/backend-validation/20261010-qa/monitoring/evaluation.yml)

- **Location.** `artifacts/backend-validation/20261010-qa/monitoring` · 20 source lines.
- **Keys f structure.** `input_series`, `interval`.

#### [artifacts/backend-validation/20261010-qa/monitoring/prometheus.yml](artifacts/backend-validation/20261010-qa/monitoring/prometheus.yml)

- **Location.** `artifacts/backend-validation/20261010-qa/monitoring` · 16 source lines.
- **Keys f structure.** `scrape_interval`, `scrape_timeout`, `evaluation_interval`.

#### [artifacts/backend-validation/20261010T012515Z/compose.sanitized.yml](artifacts/backend-validation/20261010T012515Z/compose.sanitized.yml)

- **Location.** `artifacts/backend-validation/20261010T012515Z` · 470 source lines.
- **Keys f structure.** `postgres`, `redis`, `simulator`, `app`, `worker`, `beat`, `qa_pg`.

#### [artifacts/backend-validation/20261010T012515Z/monitoring/alerts.yml](artifacts/backend-validation/20261010T012515Z/monitoring/alerts.yml)

- **Location.** `artifacts/backend-validation/20261010T012515Z/monitoring` · 95 source lines.

#### [artifacts/backend-validation/20261010T012515Z/monitoring/evaluation.yml](artifacts/backend-validation/20261010T012515Z/monitoring/evaluation.yml)

- **Location.** `artifacts/backend-validation/20261010T012515Z/monitoring` · 20 source lines.
- **Keys f structure.** `input_series`, `interval`.

#### [artifacts/backend-validation/20261010T012515Z/monitoring/prometheus.yml](artifacts/backend-validation/20261010T012515Z/monitoring/prometheus.yml)

- **Location.** `artifacts/backend-validation/20261010T012515Z/monitoring` · 16 source lines.
- **Keys f structure.** `scrape_interval`, `scrape_timeout`, `evaluation_interval`.

#### [docker-compose.bootstrap.yml](docker-compose.bootstrap.yml)

- **Location.** `.` · 8 source lines.
- **Keys f structure.** `bootstrap`.

#### [docker-compose.dev.yml](docker-compose.dev.yml)

- **Location.** `.` · 82 source lines.
- **Keys f structure.** `postgres`, `app`, `worker`, `beat`, `postgres_dev_data`.

#### [docker-compose.integrations.local.yml](docker-compose.integrations.local.yml)

- **Location.** `.` · 33 source lines.
- **Keys f structure.** `CORS_ALLOW_ORIGINS`, `IDENTITY_JWT_ISSUER`, `IDENTITY_JWT_AUDIENCE`, `IDENTITY_JWT_HS256_SECRET`, `META_OAUTH_STATE_SIGNING_SECRET`, `META_OAUTH_STATE_TTL_SECONDS`, `CATALOG_SERVICE_BASE_URL`, `INVENTORY_SERVICE_BASE_URL`, `ORDERS_SERVICE_BASE_URL`, `CONTENT_HUB_SERVICE_BASE_URL`.

#### [docker-compose.local.yml](docker-compose.local.yml)

- **Location.** `.` · 203 source lines.
- **Keys f structure.** `image`, `build`, `env_file`, `read_only`, `tmpfs`, `cap_drop`, `security_opt`, `networks`, `healthcheck`, `postgres`.

#### [docker-compose.production.yml](docker-compose.production.yml)

- **Location.** `.` · 50 source lines.
- **Keys f structure.** `app`, `worker`, `beat`.

#### [docker-compose.yml](docker-compose.yml)

- **Location.** `.` · 174 source lines.
- **Keys f structure.** `postgres`, `redis`, `app`, `worker`, `beat`, `postgres_data`.

#### [docs/report/internship-report/build.sh](docs/report/internship-report/build.sh)

- **Location.** `docs/report/internship-report` · 16 source lines.

#### [docs/report/internship-report/tools/validate.py](docs/report/internship-report/tools/validate.py)

- **Location.** `docs/report/internship-report/tools` · 127 source lines.
- **Module docstring.** Offline document checks; no application/provider calls or remote rendering.
- **Symbols.** [`require`](docs/report/internship-report/tools/validate.py#L13), [`main`](docs/report/internship-report/tools/validate.py#L18).

#### [frontend/.dockerignore](frontend/.dockerignore)

- **Location.** `frontend` · 18 source lines.

#### [frontend/Dockerfile](frontend/Dockerfile)

- **Location.** `frontend` · 9 source lines.

#### [frontend/Dockerfile.production](frontend/Dockerfile.production)

- **Location.** `frontend` · 20 source lines.

#### [frontend/Dockerfile.production.dockerignore](frontend/Dockerfile.production.dockerignore)

- **Location.** `frontend` · 11 source lines.

#### [frontend/deployment/compose.frontend.yml](frontend/deployment/compose.frontend.yml)

- **Location.** `frontend/deployment` · 20 source lines.
- **Keys f structure.** `frontend`, `backend`.

#### [frontend/deployment/proxy.conf](frontend/deployment/proxy.conf)

- **Location.** `frontend/deployment` · 11 source lines.

#### [frontend/deployment/security-headers.conf](frontend/deployment/security-headers.conf)

- **Location.** `frontend/deployment` · 6 source lines.

#### [frontend/deployment/start.sh](frontend/deployment/start.sh)

- **Location.** `frontend/deployment` · 22 source lines.

#### [frontend/docker-compose.integrations.local.yml](frontend/docker-compose.integrations.local.yml)

- **Location.** `frontend` · 33 source lines.
- **Keys f structure.** `CORS_ALLOW_ORIGINS`, `IDENTITY_JWT_ISSUER`, `IDENTITY_JWT_AUDIENCE`, `IDENTITY_JWT_HS256_SECRET`, `META_OAUTH_STATE_SIGNING_SECRET`, `META_OAUTH_STATE_TTL_SECONDS`, `CATALOG_SERVICE_BASE_URL`, `INVENTORY_SERVICE_BASE_URL`, `ORDERS_SERVICE_BASE_URL`, `CONTENT_HUB_SERVICE_BASE_URL`.

#### [frontend/eslint.config.js](frontend/eslint.config.js)

- **Location.** `frontend` · 25 source lines.

#### [frontend/playwright.config.ts](frontend/playwright.config.ts)

- **Location.** `frontend` · 43 source lines.

#### [frontend/vite.config.ts](frontend/vite.config.ts)

- **Location.** `frontend` · 15 source lines.

#### [frontend/vite.harness.config.ts](frontend/vite.harness.config.ts)

- **Location.** `frontend` · 11 source lines.

#### [monitoring/alerts.yml](monitoring/alerts.yml)

- **Location.** `monitoring` · 95 source lines.

#### [monitoring/prometheus.yml](monitoring/prometheus.yml)

- **Location.** `monitoring` · 16 source lines.
- **Keys f structure.** `scrape_interval`, `scrape_timeout`, `evaluation_interval`.

#### [pyproject.toml](pyproject.toml)

- **Location.** `.` · 82 source lines.

#### [scripts/create_backup.py](scripts/create_backup.py)

- **Location.** `scripts` · 8 source lines.
- **Module docstring.** Protected recovery entrypoint; see operations.recovery_cli.
- **Imports locaux.** `operations.recovery_cli`.

#### [scripts/deploy.py](scripts/deploy.py)

- **Location.** `scripts` · 73 source lines.
- **Module docstring.** Atomic release-receipt writer; deployment remains gated on trusted verification.
- **Symbols.** [`DockerHost`](scripts/deploy.py#L17), [`record_success`](scripts/deploy.py#L28), [`main`](scripts/deploy.py#L59).
- **Imports locaux.** `core.config`, `operations.releases`.

#### [scripts/dev-compose.sh](scripts/dev-compose.sh)

- **Location.** `scripts` · 13 source lines.

#### [scripts/dev-up.sh](scripts/dev-up.sh)

- **Location.** `scripts` · 11 source lines.

#### [scripts/docker/bootstrap.py](scripts/docker/bootstrap.py)

- **Location.** `scripts/docker` · 216 source lines.
- **Module docstring.** Local-only private configuration bootstrap; never rotates existing credentials.
- **Symbols.** [`BootstrapError`](scripts/docker/bootstrap.py#L19), [`dotenv_quote`](scripts/docker/bootstrap.py#L23), [`read_values`](scripts/docker/bootstrap.py#L29), [`private_write`](scripts/docker/bootstrap.py#L46), [`bootstrap`](scripts/docker/bootstrap.py#L60).
- **Imports locaux.** `core.config`.

#### [scripts/docker/worker_probe.py](scripts/docker/worker_probe.py)

- **Location.** `scripts/docker` · 27 source lines.
- **Module docstring.** Local-only, nonce-keyed queue receipt.
- **Symbols.** [`local_worker_probe`](scripts/docker/worker_probe.py#L15).
- **Imports locaux.** `core.config`, `infrastructure.redis.client`.

#### [scripts/security_check.py](scripts/security_check.py)

- **Location.** `scripts` · 144 source lines.
- **Module docstring.** Fail-closed source-secret and all-lock-groups dependency gate; no baseline writes.
- **Symbols.** [`fingerprints`](scripts/security_check.py#L14), [`main`](scripts/security_check.py#L22).

#### [scripts/verification/local_stack.py](scripts/verification/local_stack.py)

- **Location.** `scripts/verification` · 325 source lines.
- **Module docstring.** Destructive outage checks ONLY in a newly created disposable audit Compose project.
- **Symbols.** [`main`](scripts/verification/local_stack.py#L27), [`run`](scripts/verification/local_stack.py#L38), [`dc`](scripts/verification/local_stack.py#L94), [`token`](scripts/verification/local_stack.py#L146), [`encode`](scripts/verification/local_stack.py#L147), [`request`](scripts/verification/local_stack.py#L178).

#### [scripts/verify_restore.py](scripts/verify_restore.py)

- **Location.** `scripts` · 8 source lines.
- **Module docstring.** Protected recovery entrypoint; see operations.recovery_cli.
- **Imports locaux.** `operations.recovery_cli`.


### Doc inventory

#### [BUSINESS_CONSTANTS.md](BUSINESS_CONSTANTS.md)

- **L9raya.** 345 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** BUSINESS_CONSTANTS.md — Binding Numeric Limits (single source of truth) · Configuration status and ownership · 1. Currency and money · 2. Budget policy (enforced deterministically in P05, revalidated in P12)

#### [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)

- **L9raya.** 48 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** PROJECT_CONTEXT.md — Binding Context (single source of truth) · Binding companions

#### [README.md](README.md)

- **L9raya.** 220 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate AI Marketing Assistant · Read the project · Clone, dependencies and configuration · Existing protected local Docker stack

#### [artifacts/backend-validation/20261010-qa/BACKEND_VALIDATION_REPORT.md](artifacts/backend-validation/20261010-qa/BACKEND_VALIDATION_REPORT.md)

- **L9raya.** 114 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 backend validation · Executed evidence and counts · Runtime and substitutions · P00–P21 outcome

#### [artifacts/backend-validation/20261010-qa/TRACEABILITY_MATRIX.md](artifacts/backend-validation/20261010-qa/TRACEABILITY_MATRIX.md)

- **L9raya.** 3257 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 requirement traceability

#### [artifacts/backend-validation/20261010T012515Z/BACKEND_VALIDATION_REPORT.md](artifacts/backend-validation/20261010T012515Z/BACKEND_VALIDATION_REPORT.md)

- **L9raya.** 56 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Backend evidence summary

#### [artifacts/backend-validation/20261010T012515Z/TRACEABILITY_MATRIX.md](artifacts/backend-validation/20261010T012515Z/TRACEABILITY_MATRIX.md)

- **L9raya.** 3257 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 requirement traceability

#### [docs/GUIDE_ENTRETIEN_SOUTENANCE_FR.md](docs/GUIDE_ENTRETIEN_SOUTENANCE_FR.md)

- **L9raya.** 859 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Préparer son entretien et sa soutenance — Maroc Affiliate AI Marketing Assistant · 1. Le message principal à retenir · 2. Présentation en 30 secondes · 3. Présentation en deux minutes

#### [docs/MANUAL_SETUP_CHECKLIST.md](docs/MANUAL_SETUP_CHECKLIST.md)

- **L9raya.** 193 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Checklist manuelle — démarrage et intégrations · 1. Corriger le blocage actuel du lanceur · 2. Démarrer les services locaux · 3. Ce que Docker prépare déjà

#### [docs/PARCOURS_LECTURE_PROJET_FR.md](docs/PARCOURS_LECTURE_PROJET_FR.md)

- **L9raya.** 320 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Comprendre le projet en profondeur : ordre de lecture et vidéos · Vue rapide de l'ordre · 1. Comprendre le besoin avant les frameworks · 2. Comprendre l'architecture et le domaine

#### [docs/PROJECT_DEFENSE_MASTER_EN.md](docs/PROJECT_DEFENSE_MASTER_EN.md)

- **L9raya.** 1263 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate — understand, explain and defend the project · Contents · 1. How to use this handbook and interpret evidence · 2. Presenting the project to different audiences

#### [docs/PROJECT_DEFENSE_MASTER_FR.md](docs/PROJECT_DEFENSE_MASTER_FR.md)

- **L9raya.** 1263 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate — comprendre, expliquer et défendre le projet · Sommaire · 1. Comment utiliser ce manuel et interpréter les preuves · 2. Présenter le projet à différents publics

#### [docs/adr/ADR-001-modular-monolith.md](docs/adr/ADR-001-modular-monolith.md)

- **L9raya.** 31 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-001: Start with a FastAPI modular monolith · Document responsibility · Context · Decision

#### [docs/adr/ADR-002-postgresql.md](docs/adr/ADR-002-postgresql.md)

- **L9raya.** 35 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-002: PostgreSQL is the local authoritative store · Document responsibility · Context · Decision

#### [docs/adr/ADR-003-langgraph-state-machine.md](docs/adr/ADR-003-langgraph-state-machine.md)

- **L9raya.** 35 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-003: Use LangGraph as a controlled state machine · Document responsibility · Context · Decision

#### [docs/adr/ADR-004-celery-before-temporal.md](docs/adr/ADR-004-celery-before-temporal.md)

- **L9raya.** 33 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-004: Use Celery and Redis before considering Temporal · Document responsibility · Context · Decision

#### [docs/adr/ADR-005-meta-gateway-abstraction.md](docs/adr/ADR-005-meta-gateway-abstraction.md)

- **L9raya.** 35 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-005: Hide Meta and MCP transport details behind MetaAdsGateway · Document responsibility · Context · Decision

#### [docs/adr/ADR-006-human-approval.md](docs/adr/ADR-006-human-approval.md)

- **L9raya.** 36 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-006: Require exact-payload human approval for external mutations · Document responsibility · Context · Decision

#### [docs/adr/ADR-007-no-vector-db-mvp.md](docs/adr/ADR-007-no-vector-db-mvp.md)

- **L9raya.** 31 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** ADR-007: Do not add RAG or a vector database to the MVP · Document responsibility · Context · Decision

#### [docs/ai/evaluation.md](docs/ai/evaluation.md)

- **L9raya.** 102 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** AI evaluation and acceptance · Document responsibility · Existing evaluation inventory · Run the available checks

#### [docs/ai/prompt-management.md](docs/ai/prompt-management.md)

- **L9raya.** 106 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** AI prompt management · Document responsibility · Current prompt assets · Authorized context before generation

#### [docs/ai/tool-permissions.md](docs/ai/tool-permissions.md)

- **L9raya.** 99 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** AI tool permissions and human authority · Document responsibility · Identity, capability and ownership are separate · Actual assistant intent allowlist

#### [docs/api/conventions.md](docs/api/conventions.md)

- **L9raya.** 200 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** API conventions · Document responsibility · Versions and identity · Operation inventory

#### [docs/architecture/campaign-state-machine.md](docs/architecture/campaign-state-machine.md)

- **L9raya.** 21 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Campaign state machine · Document responsibility

#### [docs/architecture/domain-glossary.md](docs/architecture/domain-glossary.md)

- **L9raya.** 42 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Domain glossary · Document responsibility

#### [docs/architecture/non-functional-requirements.md](docs/architecture/non-functional-requirements.md)

- **L9raya.** 173 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Non-functional requirements · Document responsibility · Targets and verification · Configuration boundaries

#### [docs/architecture/overview.md](docs/architecture/overview.md)

- **L9raya.** 296 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Architecture and requirements · Document responsibility · Product scope and priorities · Actors and use cases

#### [docs/architecture/p00-validation.md](docs/architecture/p00-validation.md)

- **L9raya.** 99 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00 testing and validation · Document responsibility · Commands and evidence · Tests and negative evidence

#### [docs/architecture/p01-validation.md](docs/architecture/p01-validation.md)

- **L9raya.** 81 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P01 testing and validation · Evidence · Findings and fixes · Test-category applicability

#### [docs/architecture/p02-validation.md](docs/architecture/p02-validation.md)

- **L9raya.** 116 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P02 testing and validation · Verification evidence · Acceptance criteria · Edge-case assessment

#### [docs/architecture/p03-validation.md](docs/architecture/p03-validation.md)

- **L9raya.** 88 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P03 testing and validation · Evidence · Findings resolved during testing · Alembic hid its own safe diagnostic

#### [docs/architecture/p04-validation.md](docs/architecture/p04-validation.md)

- **L9raya.** 63 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P04 testing and validation · Evidence · Findings resolved during testing · Malformed identity-adapter output

#### [docs/architecture/p15-validation.md](docs/architecture/p15-validation.md)

- **L9raya.** 88 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P15 testing and validation — 2026-10-02 · Defects reproduced and repaired · Acceptance and failure evidence · Exact verification results

#### [docs/architecture/p16-orders-analytics-contract.md](docs/architecture/p16-orders-analytics-contract.md)

- **L9raya.** 76 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P16 Orders aggregate contract · Request · Response schema · Semantics the Orders owner must establish

#### [docs/architecture/p16-validation.md](docs/architecture/p16-validation.md)

- **L9raya.** 75 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P16 validation — commerce-aware profitability analytics · Acceptance evidence · Architecture, persistence and performance review · Security and observability review

#### [docs/architecture/p17-validation.md](docs/architecture/p17-validation.md)

- **L9raya.** 58 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Acceptance evidence · Architecture, persistence and performance · Conditional test cases · Deployment limit

#### [docs/architecture/p18-validation.md](docs/architecture/p18-validation.md)

- **L9raya.** 63 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Acceptance evidence · Architecture and reliability · Edge cases and applicability · Deployment prerequisites and limits

#### [docs/architecture/p19-validation.md](docs/architecture/p19-validation.md)

- **L9raya.** 79 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Acceptance evidence · Implementation and architecture review · Failure, boundary and applicability review · Verification results

#### [docs/architecture/p20-validation.md](docs/architecture/p20-validation.md)

- **L9raya.** 132 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P20 testing and validation review · Evidence · Proven defects and focused fixes · Applicability and review decisions

#### [docs/architecture/p21-validation.md](docs/architecture/p21-validation.md)

- **L9raya.** 15 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P21 validation checkpoint

#### [docs/architecture/p22-validation.md](docs/architecture/p22-validation.md)

- **L9raya.** 199 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P22 delivery testing and validation · Implemented behavior · Measured local evidence · Measured-check results

#### [docs/architecture/p23-validation.md](docs/architecture/p23-validation.md)

- **L9raya.** 205 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P23 — Recovery validation record · Verified implementation · Measured local evidence · Adversarial coverage and applicability

#### [docs/architecture/production-readiness.md](docs/architecture/production-readiness.md)

- **L9raya.** 359 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Production readiness and developer handoff · Document responsibility · Readiness decision · Implemented scope versus future work

#### [docs/architecture/profitability.md](docs/architecture/profitability.md)

- **L9raya.** 81 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Commerce-aware profitability · Document responsibility · Authoritative formula and labels · Source facts and attribution

#### [docs/architecture/request-lifecycles.md](docs/architecture/request-lifecycles.md)

- **L9raya.** 225 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Request lifecycles and implemented state · Document responsibility · Common HTTP and worker boundary · Proposal flow

#### [docs/database/schema.md](docs/database/schema.md)

- **L9raya.** 174 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** PostgreSQL schema and persistence · Document responsibility · Authority and storage · Durable table inventory

#### [docs/deployment/deployment.md](docs/deployment/deployment.md)

- **L9raya.** 171 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Delivery contract: Docker host and protected GitHub environments · Release flow · Provisioning checklist · Critical sandbox executable

#### [docs/deployment/migrations.md](docs/deployment/migrations.md)

- **L9raya.** 75 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Backward-compatible database release strategy · Expand, migrate, contract · Required compatibility review · Failure handling

#### [docs/deployment/rollback.md](docs/deployment/rollback.md)

- **L9raya.** 61 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Application-image rollback without automatic database downgrade · Operator procedure

#### [docs/docker-development.md](docs/docker-development.md)

- **L9raya.** 128 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Start the backend with one command · What the command actually does · Networking and data · Everyday commands

#### [docs/frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md](docs/frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md)

- **L9raya.** 433 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate frontend — five implementation prompts matched to the backend · How to use this document · Shared brief — mandatory in every phase · Scope and source of truth

#### [docs/frontend/creative-design-direction.md](docs/frontend/creative-design-direction.md)

- **L9raya.** 110 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Atlas Studio — creative direction for Maroc Affiliate · The identity · Visual tokens · Typography

#### [docs/frontend/frontend-prompt-review.md](docs/frontend/frontend-prompt-review.md)

- **L9raya.** 58 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Review of the five frontend prompts · Verdict · Scope and evidence · Changes the prompts need

#### [docs/learning/DOCKER-local-stack-and-live-setup.md](docs/learning/DOCKER-local-stack-and-live-setup.md)

- **L9raya.** 70 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Learning: Docker startup and real integration readiness · Why a healthy container is only one part of readiness · The startup dependency graph · Configuration has three responsibilities

#### [docs/learning/F02-proposals-approvals-publication.md](docs/learning/F02-proposals-approvals-publication.md)

- **L9raya.** 339 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** F02 learning guide — proposals, exact review, approvals and gated publication · 1. What F02 delivers · 2. The business journey and the distinct records · 3. Source files and ownership

#### [docs/learning/F03-campaigns-analytics-diagnosis.md](docs/learning/F03-campaigns-analytics-diagnosis.md)

- **L9raya.** 310 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** F03 learning guide — campaigns, truthful analytics and advisory diagnosis · 1. What F03 delivers · 2. The three evidence gates · 3. File map and responsibilities

#### [docs/learning/F04-assistant-notifications-admin.md](docs/learning/F04-assistant-notifications-admin.md)

- **L9raya.** 401 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** F04 learning guide — assistant, notifications and restricted administration · 1. What F04 delivers · 2. Engineering success and live integration are separate · 3. File map and architectural responsibilities

#### [docs/learning/F05-browser-acceptance-static-deployment.md](docs/learning/F05-browser-acceptance-static-deployment.md)

- **L9raya.** 218 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** F05 learning guide — browser acceptance, static delivery and honest PFE evidence · 1. What F05 delivers · 2. Three tracks explain the result · 3. How F01–F05 fit together

#### [docs/learning/MANUAL_WALKTHROUGH.md](docs/learning/MANUAL_WALKTHROUGH.md)

- **L9raya.** 372 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Real Manual Walkthrough — From Docker to an Observed Campaign · 1. Prepare the repository and shell · 2. Start the local Docker stack · 3. Apply and inspect database migrations

#### [docs/learning/P00-architecture-requirements.md](docs/learning/P00-architecture-requirements.md)

- **L9raya.** 217 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00 — Architecture, Requirements, Glossary, and Decisions · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P01-project-foundation.md](docs/learning/P01-project-foundation.md)

- **L9raya.** 647 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P01 — Repository Foundation and Python Quality Toolchain · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P02-configuration-logging-errors.md](docs/learning/P02-configuration-logging-errors.md)

- **L9raya.** 521 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P02 — Configuration, Logging, Request Context, Errors and Health · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P03-postgresql-persistence.md](docs/learning/P03-postgresql-persistence.md)

- **L9raya.** 457 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P03 — PostgreSQL Persistence Foundation · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P04-identity-tenant-authorization.md](docs/learning/P04-identity-tenant-authorization.md)

- **L9raya.** 212 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P04 — Identity, Seller Scope, and Authorization · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P05-advertising-domain.md](docs/learning/P05-advertising-domain.md)

- **L9raya.** 234 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P05 — Advertising Domain Model, Policies, and Campaign Lifecycle · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P06-read-only-core-adapters.md](docs/learning/P06-read-only-core-adapters.md)

- **L9raya.** 231 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P06 — Read-Only Core-Service Adapters and Product Context · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P07-meta-connection-lifecycle.md](docs/learning/P07-meta-connection-lifecycle.md)

- **L9raya.** 342 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P07 — Meta connections, OAuth state, and protected credentials · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P08-meta-read-gateway.md](docs/learning/P08-meta-read-gateway.md)

- **L9raya.** 300 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P08 — The Meta gateway, typed reads, and integration contracts · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P09-campaign-proposals.md](docs/learning/P09-campaign-proposals.md)

- **L9raya.** 290 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P09 — Campaign drafts, REST APIs, and creation idempotency · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P10-ai-campaign-proposals.md](docs/learning/P10-ai-campaign-proposals.md)

- **L9raya.** 293 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P10 — Bounded LangGraph proposals and structured AI output · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P11-exact-payload-approvals.md](docs/learning/P11-exact-payload-approvals.md)

- **L9raya.** 302 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P11 — Human decisions, payload hashes, and versioned approval · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P12-idempotent-campaign-publication.md](docs/learning/P12-idempotent-campaign-publication.md)

- **L9raya.** 304 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P12 — Durable execution and idempotent paused publication · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P13-external-mutation-reconciliation.md](docs/learning/P13-external-mutation-reconciliation.md)

- **L9raya.** 245 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P13 — Recovering Uncertain Meta Mutations · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P14-campaign-management-api.md](docs/learning/P14-campaign-management-api.md)

- **L9raya.** 263 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P14 — Seller Campaign Views, Pause, and Resume · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P15-background-performance-sync.md](docs/learning/P15-background-performance-sync.md)

- **L9raya.** 404 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P15 — Redis, Celery, and scheduled performance synchronization · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P16-commerce-profitability-analytics.md](docs/learning/P16-commerce-profitability-analytics.md)

- **L9raya.** 536 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P16 — Performance snapshots and commerce-aware profitability analytics · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P17-campaign-diagnosis-recommendations.md](docs/learning/P17-campaign-diagnosis-recommendations.md)

- **L9raya.** 415 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P17 — AI campaign diagnosis and evidence-based recommendations · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P18-assistant-threads-sse.md](docs/learning/P18-assistant-threads-sse.md)

- **L9raya.** 362 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P18 — Seller Assistant Threads and SSE · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P19-audit-admin-notifications.md](docs/learning/P19-audit-admin-notifications.md)

- **L9raya.** 557 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P19 — Immutable Audit, Emergency Write Control and Dashboard Notifications · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P20-security-hardening.md](docs/learning/P20-security-hardening.md)

- **L9raya.** 557 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P20 — HTTP Security Hardening and Supply Chain Checks · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P21-observability.md](docs/learning/P21-observability.md)

- **L9raya.** 495 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P21 — Tracing, operational metrics, scrubbed errors and actionable alerts · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P22-production-delivery.md](docs/learning/P22-production-delivery.md)

- **L9raya.** 436 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P22 — Docker-host delivery, verified promotion, migrations and rollback · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/P23-backup-restore-recovery.md](docs/learning/P23-backup-restore-recovery.md)

- **L9raya.** 424 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P23 — Backups, real restore verification and safe recovery · 1. What We Built · 2. Objectives of This Phase · 3. Files Created

#### [docs/learning/PROJECT_GUIDE.md](docs/learning/PROJECT_GUIDE.md)

- **L9raya.** 305 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Understanding the Maroc Affiliate AI Marketing Assistant · The product and the business problem · How to read the prompt system · Sources of truth

#### [docs/learning/PROMPT_ROADMAP.md](docs/learning/PROMPT_ROADMAP.md)

- **L9raya.** 211 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Reading the Remaining Prompts and Whole-System Gates · What every phase prompt is asking for · P16 — Commerce-aware profitability analytics · P17 — Evidence-based AI diagnosis

#### [docs/learning/README.md](docs/learning/README.md)

- **L9raya.** 82 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Learning Documentation — P00 to P23 and the Full Project Roadmap · Read the chapters in order · How to study a chapter · Where to go for a specific topic

#### [docs/manual-backend-curl.md](docs/manual-backend-curl.md)

- **L9raya.** 469 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Real backend verification with curl · Choose the checks that can run now · Start the backend · Authenticate curl

#### [docs/manual-integrations.md](docs/manual-integrations.md)

- **L9raya.** 121 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** What you must supply manually · Local infrastructure: no manual passwords or host services · Identity: existing active settings · Commerce: existing active settings, plus composition

#### [docs/manual-live-setup.md](docs/manual-live-setup.md)

- **L9raya.** 211 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Set up the complete real backend, step by step · 1. Open the existing configuration · 2. Obtain the actual Maroc Affiliate service contracts · 3. Configure commerce with the supplied real values

#### [docs/qa/BACKEND_CURL_GUIDE_VALIDATION.md](docs/qa/BACKEND_CURL_GUIDE_VALIDATION.md)

- **L9raya.** 100 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Live validation of the backend curl guide · What worked · Actual outage and restoration checks · Blocked workflows

#### [docs/qa/DOCKER_LOCAL_VALIDATION.md](docs/qa/DOCKER_LOCAL_VALIDATION.md)

- **L9raya.** 80 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Docker local validation — 2026-10-11 · Executed environment and scope · Service receipt · Executed quality and automated checks

#### [docs/qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md](docs/qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md)

- **L9raya.** 143 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 real backend manual checklist · One-command replay · Start a fresh stack for manual inspection · Importable manual collection

#### [docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md](docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md)

- **L9raya.** 114 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 backend validation · Executed evidence and counts · Runtime and substitutions · P00–P21 outcome

#### [docs/qa/P00_P21_TRACEABILITY_MATRIX.md](docs/qa/P00_P21_TRACEABILITY_MATRIX.md)

- **L9raya.** 3257 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P00–P21 requirement traceability

#### [docs/report/ALL_ARCHITECTURE_DIAGRAMS.md](docs/report/ALL_ARCHITECTURE_DIAGRAMS.md)

- **L9raya.** 695 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Tous les schémas d’architecture du rapport — Maroc Affiliate · Procédure commune · Liste des figures à ajouter · 1. Architecture globale du système

#### [docs/report/OVERLEAF_GUIDE_FR.md](docs/report/OVERLEAF_GUIDE_FR.md)

- **L9raya.** 81 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Rapport complet dans Overleaf — mode d’emploi · Option 1 — Copier-coller un seul fichier · Option 2 — Importer tout le projet modulaire · Informations à compléter

#### [docs/report/PROJECT_UNDERSTANDING.md](docs/report/PROJECT_UNDERSTANDING.md)

- **L9raya.** 668 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Project Understanding Document — Maroc Affiliate AI Marketing Assistant · Contents · Inspection method and boundaries · A. Project overview

#### [docs/report/internship-report/BUILD_STATUS.md](docs/report/internship-report/BUILD_STATUS.md)

- **L9raya.** 54 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Build and delivery status · Completed · Compilation · Deliberate manual completion

#### [docs/report/internship-report/README.md](docs/report/internship-report/README.md)

- **L9raya.** 53 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate — English LaTeX internship report · Personal information · Compile · Or:

#### [docs/report/internship-report/SOURCE_EVIDENCE.md](docs/report/internship-report/SOURCE_EVIDENCE.md)

- **L9raya.** 8 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Source and evidence

#### [docs/report/internship-report/diagrams/README.md](docs/report/internship-report/diagrams/README.md)

- **L9raya.** 248 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Native Eraser diagram package · Logical System Architecture and External Boundaries · Backend Responsibilities and Adapter Boundaries · Authorized Proposal Generation with Bounded Exits

#### [docs/report/internship-report/figures/architecture/README.md](docs/report/internship-report/figures/architecture/README.md)

- **L9raya.** 6 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Eraser exports

#### [docs/runbooks/alert-response.md](docs/runbooks/alert-response.md)

- **L9raya.** 128 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P21 alert response · Publish failures · Reconciliation backlog · Meta rate limits

#### [docs/runbooks/database-backup.md](docs/runbooks/database-backup.md)

- **L9raya.** 147 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** PostgreSQL backups and retention · Owner and prerequisites · Configure managed recovery before launch · Suggested retention tiers

#### [docs/runbooks/database-restore.md](docs/runbooks/database-restore.md)

- **L9raya.** 168 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** PostgreSQL restore verification and incident recovery · Owner, prerequisites and objective clock · Exact isolated verification · Supply these reviewed private-inventory values; no target DB URL is accepted.

#### [docs/runbooks/incident-index.md](docs/runbooks/incident-index.md)

- **L9raya.** 107 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Incident response index · Document responsibility · First response and evidence · Incident map

#### [docs/runbooks/meta-ambiguous-write.md](docs/runbooks/meta-ambiguous-write.md)

- **L9raya.** 15 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Meta ambiguous-write recovery

#### [docs/runbooks/meta-outage.md](docs/runbooks/meta-outage.md)

- **L9raya.** 90 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Meta outage, degradation and recovery · Owner and prerequisites · Expected behavior · Exact operator sequence

#### [docs/runbooks/redis-loss.md](docs/runbooks/redis-loss.md)

- **L9raya.** 87 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Redis loss and rebuilding ephemeral work · Owner and prerequisites · Recoverable facts and lost state · Exact recovery sequence

#### [docs/security/security-controls.md](docs/security/security-controls.md)

- **L9raya.** 162 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P20 security controls and operating checks · Admission order and limits · Central configuration · Browser authentication and response headers

#### [docs/security/threat-model.md](docs/security/threat-model.md)

- **L9raya.** 72 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P20 threat model · Assets and boundaries · Threats, controls and residual exposure · Production assumptions and open responsibilities

#### [docs/verification/API_CONTRACT_MATRIX.md](docs/verification/API_CONTRACT_MATRIX.md)

- **L9raya.** 49 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** API / frontend traceability matrix · Transport and semantic invariants

#### [docs/verification/AUDIT_CHANGES.md](docs/verification/AUDIT_CHANGES.md)

- **L9raya.** 53 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Audit changes and manual reproduction · Product fixes accumulated in the audit · Local tooling and documentation · Safe manual verification

#### [docs/verification/BACKEND_TEST_RESULTS.md](docs/verification/BACKEND_TEST_RESULTS.md)

- **L9raya.** 43 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Backend validation results · Repeatable commands

#### [docs/verification/CONTINUATION_HANDOFF.md](docs/verification/CONTINUATION_HANDOFF.md)

- **L9raya.** 246 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Continuation handoff — Maroc Affiliate AI Marketing Assistant · New continuation checkpoint — 2026-10-20 · 1. Mission and safety rules · 2. Read these sources first

#### [docs/verification/FRONTEND_TEST_RESULTS.md](docs/verification/FRONTEND_TEST_RESULTS.md)

- **L9raya.** 29 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Frontend validation results · Commands

#### [docs/verification/PRODUCTION_GAPS.md](docs/verification/PRODUCTION_GAPS.md)

- **L9raya.** 36 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Prioritized defects and required contracts · Proposed canonical independent review contract — requires product/security review · Proposed shared AI accounting contract — engineering design · Proposed mutation recovery contract — requires review

#### [docs/verification/PRODUCTION_READINESS_REPORT.md](docs/verification/PRODUCTION_READINESS_REPORT.md)

- **L9raya.** 44 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Full-stack verification — current release decision · Decisions · Reproduction and evidence

#### [docs/verification/REAL_INTEGRATION_RESULTS.md](docs/verification/REAL_INTEGRATION_RESULTS.md)

- **L9raya.** 25 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Real integration versus test evidence · Required external handoffs

#### [docs/verification/RELEASE_AND_ROLLBACK_PLAN.md](docs/verification/RELEASE_AND_ROLLBACK_PLAN.md)

- **L9raya.** 27 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Release and rollback proposal — not executable approval · Rollback rules

#### [docs/verification/ROUTE_AUDIT.md](docs/verification/ROUTE_AUDIT.md)

- **L9raya.** 38 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Frontend route audit · Route matrix · Proof and limitations

#### [docs/verification/SECURITY_AND_OPERATIONS.md](docs/verification/SECURITY_AND_OPERATIONS.md)

- **L9raya.** 26 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Security and operational acceptance · Executed security checks · Operations

#### [frontend/README.md](frontend/README.md)

- **L9raya.** 102 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Maroc Affiliate frontend · F01–F05 · Prerequisites and exact install · Public configuration and local start · Frontend directory; do not overwrite an existing local configuration.

#### [frontend/docs/PFE_DEMO.md](frontend/docs/PFE_DEMO.md)

- **L9raya.** 70 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** PFE demonstration — Atlas Studio and honest evidence · 1. Product and boundaries — 30 seconds · 2. LIVE / local — 60 seconds · 3. SIMULATED / isolated — 90 seconds

#### [frontend/docs/backend-contract-map.md](frontend/docs/backend-contract-map.md)

- **L9raya.** 141 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Backend contract map — F01–F05 · Health and Meta connections · Proposals, approvals and publication · Campaigns, analytics and recommendations

#### [frontend/docs/backend-gaps.md](frontend/docs/backend-gaps.md)

- **L9raya.** 74 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Backend and host gaps — F01–F05 · F02 contract requirements and safe behavior · F03 reporting, operations and diagnosis prerequisites · Later backend curl setup — 2026-10-11

#### [frontend/docs/design-system.md](frontend/docs/design-system.md)

- **L9raya.** 86 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Atlas Studio design system · implemented F01–F05 · Central tokens · Components and meaning · Layout and interaction

#### [frontend/docs/frontend-readiness.md](frontend/docs/frontend-readiness.md)

- **L9raya.** 185 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Frontend readiness — F01–F05 · Frontend automated acceptance: PASS · Real browser-to-backend: partial PASS · Feature scorecard

#### [frontend/docs/host-integration.md](frontend/docs/host-integration.md)

- **L9raya.** 65 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Trusted platform integration contract · Identity adapter · Meta authorization handoff · Product and creative selectors

#### [frontend/docs/learning/F01-foundation.md](frontend/docs/learning/F01-foundation.md)

- **L9raya.** 109 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** F01 learning guide — frontend foundation and Atlas Studio · 1. What this phase accomplishes · 2. The business journey behind the screens · 3. Browser, host and backend responsibilities

#### [frontend/docs/manual-verification.md](frontend/docs/manual-verification.md)

- **L9raya.** 63 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Manual browser acceptance — F01–F05 · Prepare and observe safely · Actual browser checklist · Keyboard/mobile/visual pass

#### [frontend/docs/static-deployment.md](frontend/docs/static-deployment.md)

- **L9raya.** 90 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Static frontend delivery and paired rollback — F05 · Current release gate · Separate image and public configuration · Frontend directory; build once, then test these bytes.

#### [monitoring/grafana/README.md](monitoring/grafana/README.md)

- **L9raya.** 57 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** P21 dashboard and SLO views

#### [src/marketing_ai/ai/prompts/campaign_analysis.md](src/marketing_ai/ai/prompts/campaign_analysis.md)

- **L9raya.** 22 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Campaign diagnosis prompt — p17-campaign-analysis-v1

#### [src/marketing_ai/ai/prompts/campaign_strategy.md](src/marketing_ai/ai/prompts/campaign_strategy.md)

- **L9raya.** 5 lines. Dated docs kayb9aw evidence f wa9thom.
- **Chapters.** Text without detected headings.

<a id="chap-annexe-b"></a>

## Annexe B. HTTP matrix dérivée du source

API routers registered in [router.py](src/marketing_ai/api/v1/router.py). Source-level schema types/permission dependencies derived below. Feature status from chapters 08/10/22. Code branches, if any, supplement declared success statuses. Authenticated routes also apply verified scope and rate controls, cross-tenant results stay scoped. `/internal/metrics` config condition non-openapi. Routes built-in docs/OpenAPI also separate.

### GET `/api/v1/admin/meta-write-control`

- **Handler.** [`get_control`](src/marketing_ai/api/v1/admin.py#L48).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** require_platform_admin.
- **Composition.** require_platform_admin, get_admin_controls.
- **Sortie.** `ControlOut`, declared `200 (default)`. Stored OpenAPI codes: 200.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### PUT `/api/v1/admin/meta-write-control`

- **Handler.** [`set_control`](src/marketing_ai/api/v1/admin.py#L56).
- **Entrée.** `body: ControlBody`
- **Authority.** require_platform_admin.
- **Composition.** require_platform_admin, get_admin_controls, get_session.
- **Sortie.** `ControlOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/analytics/campaigns`

- **Handler.** [`list_analytics`](src/marketing_ai/api/v1/analytics.py#L83).
- **Entrée.** `query: Annotated[AnalyticsListQuery, Query()]`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_analytics_list_service.
- **Sortie.** `AnalyticsListOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/analytics/campaigns/{campaign_id}`

- **Handler.** [`get_analytics`](src/marketing_ai/api/v1/analytics.py#L104).
- **Entrée.** `campaign_id: UUID`, `query: Annotated[AnalyticsRangeQuery, Query()]`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_analytics_service.
- **Sortie.** `AnalyticsOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/analytics/campaigns/{campaign_id}/daily`

- **Handler.** [`get_daily_analytics`](src/marketing_ai/api/v1/analytics.py#L123).
- **Entrée.** `campaign_id: UUID`, `query: Annotated[AnalyticsDailyQuery, Query()]`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_analytics_daily_service.
- **Sortie.** `AnalyticsDailyOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/assistant/threads`

- **Handler.** [`create_thread`](src/marketing_ai/api/v1/assistant.py#L289).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** ADS_READ.
- **Composition.** get_authenticated_principal, get_thread_service.
- **Sortie.** `dict[str, object]`, declared `201`. Stored OpenAPI codes: 201.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/assistant/threads/{thread_id}`

- **Handler.** [`get_thread`](src/marketing_ai/api/v1/assistant.py#L300).
- **Entrée.** `thread_id: UUID`
- **Authority.** ADS_READ.
- **Composition.** get_authenticated_principal, get_thread_service.
- **Sortie.** `ThreadView`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}`

- **Handler.** [`get_operation`](src/marketing_ai/api/v1/assistant.py#L314).
- **Entrée.** `thread_id: UUID`, `operation_id: UUID`
- **Authority.** ADS_READ.
- **Composition.** get_authenticated_principal, get_thread_service.
- **Sortie.** `AssistantOperation`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/assistant/threads/{thread_id}/messages`

- **Handler.** [`send_message`](src/marketing_ai/api/v1/assistant.py#L332).
- **Entrée.** `thread_id: UUID`, `body: SendMessageBody`, `idempotency_key: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_READ, intent-specific authorization.
- **Composition.** get_authenticated_principal, get_assistant_sender.
- **Sortie.** `StreamingResponse`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaign-proposals`

- **Handler.** [`create`](src/marketing_ai/api/v1/campaign_proposals.py#L329).
- **Entrée.** `body: CreateCampaignProposalBody`, `idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, create_service, get_session.
- **Sortie.** `CampaignProposalOut`, declared `status.HTTP_201_CREATED`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaign-proposals/generate`

- **Handler.** [`generate`](src/marketing_ai/api/v1/campaign_proposals.py#L352).
- **Entrée.** `body: GenerateAiCampaignProposalBody`, `idempotency_key: Annotated[str | None, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_ai_generate_service, get_session.
- **Sortie.** `AiCampaignProposalOut`, declared `status.HTTP_201_CREATED`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaign-proposals/{draft_id}/approvals`

- **Handler.** [`request_approval`](src/marketing_ai/api/v1/campaign_proposals.py#L377).
- **Entrée.** `draft_id: UUID`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_authenticated_principal, request_approval_service, get_session.
- **Sortie.** `ApprovalOut`, declared `status.HTTP_201_CREATED`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision`

- **Handler.** [`decide_approval`](src/marketing_ai/api/v1/campaign_proposals.py#L404).
- **Entrée.** `draft_id: UUID`, `approval_id: UUID`, `body: ApprovalDecisionBody`
- **Authority.** ADS_APPROVE.
- **Composition.** get_seller_context, get_authenticated_principal, decide_approval_service, get_session.
- **Sortie.** `ApprovalOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaign-proposals/{draft_id}/publish`

- **Handler.** [`publish`](src/marketing_ai/api/v1/campaign_proposals.py#L436).
- **Entrée.** `draft_id: UUID`, `idempotency_key: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_authenticated_principal, publish_service, get_session.
- **Sortie.** `CampaignExecutionOut`, declared `status.HTTP_201_CREATED`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/campaign-proposals/{draft_id}`

- **Handler.** [`get`](src/marketing_ai/api/v1/campaign_proposals.py#L488).
- **Entrée.** `draft_id: UUID`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_service.
- **Sortie.** `CampaignProposalOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/campaign-proposals`

- **Handler.** [`list`](src/marketing_ai/api/v1/campaign_proposals.py#L498).
- **Entrée.** `after: UUID | None`, `limit: int | None`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, list_service.
- **Sortie.** `tuple[CampaignProposalOut, ...]`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/campaigns`

- **Handler.** [`list_campaigns`](src/marketing_ai/api/v1/campaigns.py#L202).
- **Entrée.** `status_filter: Annotated[CampaignBusinessStatus | None, Query(alias='status')]`, `product_id: UUID | None`, `ad_account_id: Annotated[str | None, Query(min_length=1, max_length=255)]`, `created_from: datetime | None`, `created_to: datetime | None`, `cursor: UUID | None`, `limit: int | None`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_list_campaigns_service.
- **Sortie.** `CampaignListOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/campaigns/{campaign_id}`

- **Handler.** [`get_campaign`](src/marketing_ai/api/v1/campaigns.py#L231).
- **Entrée.** `campaign_id: UUID`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_campaign_service.
- **Sortie.** `CampaignOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaigns/{campaign_id}/pause`

- **Handler.** [`pause_campaign`](src/marketing_ai/api/v1/campaigns.py#L268).
- **Entrée.** `campaign_id: UUID`, `idempotency_key: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_authenticated_principal, get_pause_campaign_service, get_session, get_campaign_action_rate_limiter.
- **Sortie.** `CampaignActionOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaigns/{campaign_id}/resume`

- **Handler.** [`resume_campaign`](src/marketing_ai/api/v1/campaigns.py#L292).
- **Entrée.** `campaign_id: UUID`, `idempotency_key: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_authenticated_principal, get_resume_campaign_service, get_session, get_campaign_action_rate_limiter.
- **Sortie.** `CampaignActionOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/health/live`

- **Handler.** [`live`](src/marketing_ai/api/v1/health.py#L24).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** public probe.
- **Composition.** direct handler.
- **Sortie.** `HealthResponse`, declared `200 (default)`. Stored OpenAPI codes: 200.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/health/ready`

- **Handler.** [`ready`](src/marketing_ai/api/v1/health.py#L47).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** public probe.
- **Composition.** get_readiness_probes.
- **Sortie.** `HealthResponse`, declared `200 (default)`. Stored OpenAPI codes: 200.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/meta/connections/start`

- **Handler.** [`start`](src/marketing_ai/api/v1/meta_connections.py#L124).
- **Entrée.** `body: StartBody`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_connect_service, get_session.
- **Sortie.** `dict[str, str]`, declared `status.HTTP_201_CREATED`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/meta/connections`

- **Handler.** [`list_connections`](src/marketing_ai/api/v1/meta_connections.py#L142).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_list_service.
- **Sortie.** `tuple[ConnectionOut, ...]`, declared `200 (default)`. Stored OpenAPI codes: 200.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### DELETE `/meta/connections/{connection_id}`

- **Handler.** [`disconnect`](src/marketing_ai/api/v1/meta_connections.py#L151).
- **Entrée.** `connection_id: UUID`
- **Authority.** ADS_MANAGE.
- **Composition.** get_seller_context, get_disconnect_service, get_session.
- **Sortie.** `None`, declared `status.HTTP_204_NO_CONTENT`. Stored OpenAPI codes: 204, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/meta/connections/ad-accounts`

- **Handler.** [`list_ad_accounts`](src/marketing_ai/api/v1/meta_connections.py#L166).
- **Entrée.** No body schema on handler. Read path/query declared in decorator/handler.
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_ad_accounts_service.
- **Sortie.** `tuple[MetaAdAccount, ...]`, declared `200 (default)`. Stored OpenAPI codes: 200.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights`

- **Handler.** [`get_campaign_insights`](src/marketing_ai/api/v1/meta_connections.py#L175).
- **Entrée.** `external_account_id: str`, `external_campaign_id: str`, `date_start: date`, `date_end: date`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_campaign_insights_service.
- **Sortie.** `MetaCampaignInsights`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/notifications`

- **Handler.** [`list_notifications`](src/marketing_ai/api/v1/notifications.py#L66).
- **Entrée.** `cursor: UUID | None`, `limit: int | None`, `unread_only: bool`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_notifications, get_session.
- **Sortie.** `NotificationListOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/notifications/{notification_id}/read`

- **Handler.** [`read_notification`](src/marketing_ai/api/v1/notifications.py#L89).
- **Entrée.** `notification_id: UUID`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_notifications, get_session.
- **Sortie.** `NotificationOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### POST `/api/v1/campaigns/{campaign_id}/analyze`

- **Handler.** [`analyze`](src/marketing_ai/api/v1/recommendations.py#L146).
- **Entrée.** `campaign_id: UUID`, `body: AnalyzeCampaignBody`, `idempotency_key: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=255)]`
- **Authority.** ADS_MANAGE, ADS_READ.
- **Composition.** get_seller_context, get_authenticated_principal, get_analysis_service.
- **Sortie.** `AnalysisRunOut`, declared `201`. Stored OpenAPI codes: 201, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### GET `/api/v1/campaigns/{campaign_id}/recommendations`

- **Handler.** [`list_recommendations`](src/marketing_ai/api/v1/recommendations.py#L175).
- **Entrée.** `campaign_id: UUID`, `query: Annotated[RecommendationQuery, Query()]`
- **Authority.** ADS_READ.
- **Composition.** get_seller_context, get_recommendation_list_service.
- **Sortie.** `RecommendationListOut`, declared `200 (default)`. Stored OpenAPI codes: 200, 422.
- **Verification.** Check transport errors and dynamic branch f handler. [API conventions](docs/api/conventions.md).

### Frontend route source

- [`/dashboard`](frontend/src/app/App.tsx#L64) — navigation path f React; backend authorization separate.
- [`/settings`](frontend/src/app/App.tsx#L65) — navigation path f React; backend authorization separate.
- [`/connections`](frontend/src/app/App.tsx#L67) — navigation path f React; backend authorization separate.
- [`/campaigns`](frontend/src/app/App.tsx#L75) — navigation path f React; backend authorization separate.
- [`/campaigns/new`](frontend/src/app/App.tsx#L83) — navigation path f React; backend authorization separate.
- [`/campaigns/:campaignId`](frontend/src/app/App.tsx#L91) — navigation path f React; backend authorization separate.
- [`/proposals/:draftId`](frontend/src/app/App.tsx#L99) — navigation path f React; backend authorization separate.
- [`/proposals`](frontend/src/app/App.tsx#L107) — navigation path f React; backend authorization separate.
- [`/proposals/:draftId/approval`](frontend/src/app/App.tsx#L115) — navigation path f React; backend authorization separate.
- [`/proposals/:draftId/publication`](frontend/src/app/App.tsx#L123) — navigation path f React; backend authorization separate.
- [`/analytics`](frontend/src/app/App.tsx#L131) — navigation path f React; backend authorization separate.
- [`/analytics/:campaignId`](frontend/src/app/App.tsx#L139) — navigation path f React; backend authorization separate.
- [`/assistant/:threadId?`](frontend/src/app/App.tsx#L147) — navigation path f React; backend authorization separate.
- [`/notifications`](frontend/src/app/App.tsx#L155) — navigation path f React; backend authorization separate.
- [`/admin`](frontend/src/app/App.tsx#L162) — navigation path f React; backend authorization separate.
- [`*`](frontend/src/app/App.tsx#L163) — navigation path f React; backend authorization separate.

<a id="chap-annexe-c"></a>

## Annexe C. Code excerpts, claim ledger w validation

### Composition root and cleanup

[src/marketing_ai/main.py:28–64](src/marketing_ai/main.py#L28). Extrait réel du worktree.
~~~python
)
from marketing_ai.security.rate_limit import RateLimiter, RedisRateLimiter, UnavailableRateLimiter


def create_app(
    settings: Settings | None = None,
    *,
    readiness_probes: tuple[ReadinessProbe, ...] = (),
    rate_limiter: RateLimiter | None = None,
    telemetry: Telemetry | None = None,
) -> FastAPI:
    configuration = settings if settings is not None else load_settings()
    if "postgresql" in {probe.name for probe in readiness_probes} or len(
        {probe.name for probe in readiness_probes}
    ) != len(readiness_probes):
        raise ValueError("Readiness probe names must be unique")

    if configuration.REDIS_URL:
        from marketing_ai.core.config import ConfigurationError

        redis_url(configuration)
        if configuration.REDIS_SOCKET_TIMEOUT_SECONDS is None:
            raise ConfigurationError("REDIS_SOCKET_TIMEOUT_SECONDS: required for Redis integration")
        if "redis" in {probe.name for probe in readiness_probes}:
            raise ValueError("Readiness probe names must be unique")

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(environment=configuration.ENVIRONMENT, level=configuration.LOG_LEVEL)
        logger = logging.getLogger(__name__)
        logger.info("service_started")
        app.state.telemetry = telemetry or configure_telemetry(configuration)
        redis_client = create_redis_client(configuration) if configuration.REDIS_URL else None
        app.state.rate_limiter = rate_limiter or (
            RedisRateLimiter(
                client=redis_client,
                authenticated_per_minute=configuration.RATE_LIMIT_AUTHENTICATED_PER_MINUTE,
~~~

**Qra l-effect.** Settings factory assigns process wiring. Lifespan creates ephemeral admission and durable database separately. Misconfiguration can stop startup; missing Redis optional limiter remains unavailable.

### Digest and exact material

[src/marketing_ai/domain/advertising/policies.py:293–310](src/marketing_ai/domain/advertising/policies.py#L293). Extrait réel du worktree.
~~~python
def canonical_execution_payload(payload: Mapping[str, object]) -> bytes:
    """Encode the complete material execution payload deterministically for approval."""
    if not isinstance(payload, Mapping):
        raise DomainError(
            DomainErrorCode.INVALID_VALUE_OBJECT, "Execution payload must be a mapping"
        )
    canonical = _canonical_value(payload)
    return json.dumps(
        canonical,
        allow_nan=False,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def execution_payload_hash(payload: Mapping[str, object]) -> PayloadHash:
    return PayloadHash.from_canonical_bytes(canonical_execution_payload(payload))
~~~

**Qra l-effect.** Canonical sorted JSON and explicit serialization shape normalize same information before hashing. Hash equality proves material identity; status, permission and time are independent invariants.

### Generation cost boundary

[src/marketing_ai/application/proposals/generate_ai_proposal.py:112–158](src/marketing_ai/application/proposals/generate_ai_proposal.py#L112). Extrait réel du worktree.
~~~python
        digest = _digest(command)
        if command.idempotency_key is not None:
            existing = await self._repository.by_idempotency_key(
                seller_id=seller_id, key=command.idempotency_key
            )
            if existing is not None:
                if existing.payload_digest == digest:
                    return CampaignProposalCreation(draft=existing, created=False)
                raise ApplicationError(ErrorCode.STATE_CONFLICT)
        count, spent = await self._repository.ai_usage_for_day(seller_id=seller_id, now=now)
        if count >= self._limits.maximum_proposals_per_day:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if spent >= self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        await self._references.validate(
            seller_id=seller_id,
            product_id=command.product_id,
            creative_id=command.creative_id,
            ad_account_id=command.ad_account_id,
        )
        state = await self._graph.run(
            _GraphCommand(
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                objective=command.objective,
                daily_budget_centimes=command.daily_budget_centimes,
                locations=command.locations,
                instructions=command.instructions,
            )
        )
        error_code = state.get("error_code")
        if error_code is not None:
            raise ApplicationError(ErrorCode(error_code))
        proposal, response = state.get("proposal"), state.get("response")
        if not isinstance(proposal, CampaignProposal) or not isinstance(response, LlmResponse):
            raise ApplicationError(ErrorCode.INVALID_AI_OUTPUT)
        if spent + response.estimated_cost_centimes > self._limits.maximum_cost_centimes_per_day:
            raise ApplicationError(ErrorCode.AI_BUDGET_EXCEEDED)
        result = await self._repository.create(
            NewCampaignProposal(
                draft_id=uuid4(),
                seller_id=seller_id,
                product_id=command.product_id,
                creative_id=command.creative_id,
                ad_account_id=command.ad_account_id,
                goal=proposal.objective.value,
~~~

**Qra l-effect.** Read-then-spend race and lost accounting if graph error escapes. Scope and replay checked before remote model under current use case. Shared ledger is proposed.

### LangGraph conditional routing

[src/marketing_ai/ai/graphs/campaign_creation.py:89–113](src/marketing_ai/ai/graphs/campaign_creation.py#L89). Extrait réel du worktree.
~~~python
        graph.add_edge(START, "load_context")

        def after_load_context(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "strategy"

        def after_strategy(state: CampaignCreationState) -> str:
            return END if state.get("error_code") is not None else "validate"

        def after_validation(state: CampaignCreationState) -> str:
            if (
                state.get("error_code") == ErrorCode.INVALID_AI_OUTPUT.value
                and state.get("attempt", 0) <= limits.max_structured_output_retries
            ):
                return "strategy"
            return END if state.get("error_code") is not None else "approval"

        graph.add_conditional_edges(
            "load_context", after_load_context, {"strategy": "strategy", END: END}
        )
        graph.add_conditional_edges("strategy", after_strategy, {"validate": "validate", END: END})
        graph.add_conditional_edges(
            "validate", after_validation, {"strategy": "strategy", "approval": "approval", END: END}
        )
        graph.add_edge("approval", END)
        self._graph = graph.compile()
~~~

**Qra l-effect.** Conditional edges stop early or run validation and bounded repair. compile has no checkpointer, so boundary node does not natively pause.

### Approval consumption provenance

[src/marketing_ai/domain/advertising/entities.py:228–246](src/marketing_ai/domain/advertising/entities.py#L228). Extrait réel du worktree.
~~~python
        object.__setattr__(decided, "decided_at", decided_at)
        return decided

    def _approved_by(self, approver_id: UUID) -> "ApprovalRequest":
        return self._decide(approver_id=approver_id, approved=True, decided_at=self.requested_at)

    def _consume(self) -> "ApprovalRequest":
        if self.status is not ApprovalStatus.APPROVED:
            raise DomainError(
                DomainErrorCode.INVALID_APPROVAL, "Only granted approvals may be consumed"
            )
        consumed = replace(self)
        # dataclasses.replace rebuilds init=False fields from their defaults.
        # The durable consumed decision must retain its original actor and time.
        object.__setattr__(consumed, "status", ApprovalStatus.CONSUMED)
        object.__setattr__(consumed, "decided_by", self.decided_by)
        object.__setattr__(consumed, "decided_at", self.decided_at)
        return consumed

~~~

**Qra l-effect.** Transition frozen dataclass; copied decided_by/decided_at survive consumed state. Historical D01 occurred when metadata was lost.

### Publication transaction boundaries

[src/marketing_ai/api/v1/campaign_proposals.py:448–484](src/marketing_ai/api/v1/campaign_proposals.py#L448). Extrait réel du worktree.
~~~python
    try:
        preparation = await service.prepare(
            seller_id=context.seller_id,
            actor_id=principal.user_id,
            draft_id=draft_id,
            idempotency_key=idempotency_key,
            now=now,
        )
        await session.commit()
        if not preparation.created:
            response.status_code = status.HTTP_200_OK
            output = execution_output(preparation.execution)
            outcome = "replayed"
            return output
        claim = await service.claim(
            seller_id=context.seller_id, execution_id=preparation.execution.execution_id, now=now
        )
        await session.commit()
        if not claim.claimed:
            response.status_code = status.HTTP_202_ACCEPTED
            output = execution_output(claim.execution)
            outcome = "already_claimed"
            return output
        result = await service.dispatch(
            seller_id=context.seller_id, execution_id=claim.execution.execution_id, now=now
        )
        await session.commit()
        result_status = getattr(getattr(result, "status"), "value", getattr(result, "status"))
        if result_status != "PUBLISHED":
            response.status_code = status.HTTP_202_ACCEPTED
        output = execution_output(result)
        outcome = str(result_status).lower()
        return output
    finally:
        # One observation per request, including claim/dispatch/final-commit failures.
        # This metric never turns an unknown external result into a safe write retry.
        PUBLICATION_ATTEMPTS.labels(outcome).inc()
~~~

**Qra l-effect.** Commit durable prepare then claim, branch replay without dispatch. Commit after result; counter runs even when exception interrupts. Boundary last commit preserves ambiguity.

### Final dispatch eligibility

[src/marketing_ai/application/campaigns/publish.py:332–355](src/marketing_ai/application/campaigns/publish.py#L332). Extrait réel du worktree.
~~~python
    async def _revalidate_for_write(
        self, *, seller_id: UUID, draft: PublicationDraft, approval_id: UUID, now: datetime
    ) -> tuple[PayloadHash, ApprovalRequest, str]:
        if draft.status != "EXECUTING":
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        approval = await self._approvals.get(seller_id=seller_id, approval_id=approval_id)
        if approval is None:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        payload_hash = await self._policy.validate(
            seller_id=seller_id, draft=cast(CampaignProposalRecord, draft)
        )
        approval = self._validate_approval(
            draft=draft, approval=approval, payload_hash=payload_hash, now=now
        )
        if draft.version != approval.proposal_version + 3:
            raise ApplicationError(ErrorCode.STATE_CONFLICT)
        connection = await self._connections.get_connected_for_ad_account(
            seller_id=seller_id, external_account_id=draft.ad_account_id, now=now
        )
        credential_reference = None if connection is None else connection.credential_reference
        if not credential_reference:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        return payload_hash, approval, credential_reference

~~~

**Qra l-effect.** Fresh context and named thresholds constrain dispatch. Observe same material and new stock separately.

### Scoped Meta wire shape

[src/marketing_ai/infrastructure/integrations/meta/mcp_client.py:139–149](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139). Extrait réel du worktree.
~~~python
                response = await self._http_client.post(
                    self._config.base_url + "/tools/call",
                    json={"tool": tool, "arguments": dict(arguments)},
                    headers={
                        "Accept": "application/json",
                        "Authorization": f"Bearer {token}",
                        **outbound_headers(),
                    },
                    timeout=self._config.timeout_seconds,
                    follow_redirects=False,
                )
~~~

**Qra l-effect.** Adapter resolves credential rather than embedding about it in model prompt. Fixed tool name and typed arguments map to custom HTTP body.

### Diagnosis reserve before call

[src/marketing_ai/application/recommendations/analyze_campaign.py:96–132](src/marketing_ai/application/recommendations/analyze_campaign.py#L96). Extrait réel du worktree.
~~~python
        run, created = await self.repository.reserve(
            seller_id=seller_id,
            campaign_id=campaign_id,
            actor_id=actor_id,
            key=idempotency_key,
            digest=digest,
            evidence_digest=context.digest(),
            evidence_snapshot={
                "date_start": context.date_start,
                "date_end": context.date_end,
                "as_of": context.as_of.isoformat(),
                "evidence": list(context.canonical_evidence()),
                "provenance": list(context.provenance),
            },
            now=now,
            limits=self.limits,
            prompt_version=PROMPT_VERSION,
        )
        await self.transaction.commit()  # Reserve before any model call, releasing SQL locks.
        if not created:
            return self.replay(run, digest, now), False
        logger.info("campaign_analysis_reserved")
        try:
            result = await self.graph.run(
                context, reserved_cost_centimes=run.reserved_cost_centimes
            )
            current = await self.repository.campaign_facts(
                seller_id=seller_id, campaign_id=campaign_id
            )
            failure = result.error_code
            if failure is None and result.diagnosis is None:
                failure = ErrorCode.INVALID_AI_OUTPUT
            if current is None or current.fingerprint != context.campaign.fingerprint:
                failure = ErrorCode.STATE_CONFLICT
            cost = run.reserved_cost_centimes if result.uncertain_cost else result.cost_centimes
            final = await self.repository.finish(
                run=run,
~~~

**Qra l-effect.** Binding authoritative evidence digest and SQL reservation before billed model invocation. Usage settlement after; cross-entrypoint oversight still open.

### Assistant reserve before task

[src/marketing_ai/application/assistant/send_message.py:65–97](src/marketing_ai/application/assistant/send_message.py#L65). Extrait réel du worktree.
~~~python
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        digest = hashlib.sha256(str(thread_id).encode() + encoded).hexdigest()
        async with self.store() as unit:
            operation, created = await unit.repository.reserve(
                seller_id=principal.seller_id,
                thread_id=thread_id,
                actor_id=principal.user_id,
                key=key,
                digest=digest,
                intent=command.intent.value,
                text=command.text,
                input_units=len(encoded),
                now=now,
                limits=self.limits,
            )
            await unit.transaction.commit()
        if not created:
            # A durable RUNNING receipt is observed, never automatically redispatched.
            return operation, None
        if command.proposal is not None:
            command = replace(
                command,
                proposal=replace(
                    command.proposal,
                    instructions=command.text,
                    idempotency_key=f"assistant:{operation.operation_id}",
                ),
            )
        LOGGER.info("assistant_run_started")
        task = asyncio.create_task(self._execute(principal, operation, command, now))
        self.tasks.add(task)
        task.add_done_callback(self._task_finished)
        return operation, task
~~~

**Qra l-effect.** Receipt commit first, same-key replay can return without task, new task tracked. Crash window tracked in incident exercises.

### Identity epoch invalidation

[frontend/src/app/runtime.ts:47–57](frontend/src/app/runtime.ts#L47). Extrait réel du worktree.
~~~typescript
  let epoch = identity.getSnapshot().epoch;
  const stopIsolation = identity.subscribe(() => {
    if (epoch !== identity.getSnapshot().epoch) {
      epoch = identity.getSnapshot().epoch;
      api.abortAll();
      proposals.clear();
      monitoring.clear();
      assistant.clear();
      query.clear();
    }
  });
~~~

**Qra l-effect.** Clear workspace and query cache when identity changes. Aborts and epoch together protect late results.

### SQL tenant composite key

[src/marketing_ai/infrastructure/database/models/assistant.py:80–94](src/marketing_ai/infrastructure/database/models/assistant.py#L80). Extrait réel du worktree.
~~~python
    __table_args__ = (
        ForeignKeyConstraint(
            ["seller_id", "thread_id", "operation_id"],
            [
                "assistant_operations.seller_id",
                "assistant_operations.thread_id",
                "assistant_operations.operation_id",
            ],
            ondelete="CASCADE",
        ),
        UniqueConstraint("operation_id", "role", name="assistant_operation_role"),
        CheckConstraint("role IN ('user', 'assistant')", name="assistant_message_role"),
        Index(
            "ix_assistant_messages_owned_time", "seller_id", "thread_id", "created_at", "message_id"
        ),
~~~

**Qra l-effect.** Composite relationship constrains operation reference across seller/thread and uniqueness prevents duplicate role messages.

### Regression invariant

[tests/unit/campaigns/test_publication_audit_regressions.py:19–41](tests/unit/campaigns/test_publication_audit_regressions.py#L19). Extrait réel du worktree.
~~~python
def test_consuming_approval_retains_decision_actor_and_time(settings: Settings) -> None:
    _, approval = approved_fixture(settings)
    consumed = approval._consume()
    assert consumed.status is ApprovalStatus.CONSUMED
    assert consumed.decided_by == approval.decided_by
    assert consumed.decided_at == approval.decided_at
    assert approval.status is ApprovalStatus.APPROVED
    assert approval.requested_by is not None
    restored = ApprovalRequest.from_persistence(
        approval_id=consumed.approval_id,
        seller_id=consumed.seller_id,
        campaign_id=consumed.campaign_id,
        payload_hash=consumed.payload_hash,
        requested_at=consumed.requested_at,
        expires_at=consumed.expires_at,
        requested_by=approval.requested_by,
        proposal_version=consumed.proposal_version,
        status=consumed.status,
        decided_by=consumed.decided_by,
        decided_at=consumed.decided_at,
    )
    assert restored == consumed

~~~

**Qra l-effect.** Unit fixture checks provenance preservation and reconstructable persisted record. This is a narrower guarantee than live publication recovery.

### Analyse bloc par bloc — l-blueprint li kaymchi m3a l-extraits

#### Composition. 3lach factory + lifespan?

9ra `create_app` men signature. `settings` optionnel bach test y9der yinjecti typed config deja validée. `readiness_probes` kayziid checks m7dodin, smiyathom khas unique bach dependency ma tban b status contradictory. Ila settings ma t3tawch, `load_settings` kayresolve env/config w validator before construction. Had l-failure kayw9ef startup 9bel route taccepti traffic.

Inside lifespan, l-order important. Logger kayconfigure context d process. Redis client kaycompose if URL exists. Test can inject limiter en mémoire, normal process uses `RedisRateLimiter` or unavailable implementation. Database instance kaycreate engine/pool. Readiness calls DB connection check later. If prove SQL reachable, still `alembic current` may differ from head. Health 200 alone may not establish schema compatibility.

`configured_integrations` f runtime file hiya phase dyal construction HTTP, readers, optional provider and secret-resolver facilities. `yield` transitions ready to handle requests. F cleanup, tasks have work before resource closure: otherwise reserve could be persisted while result-write uses closed DB session. Trace values and resource states f [main.py](src/marketing_ai/main.py#L28), dependency configuration f [integrations](src/marketing_ai/runtime/integrations.py#L63).

#### P06. Input → trust conversion

`get_context` kayaccepti three UUIDs from upstream authorized intent. F `asyncio.gather`, all four coroutines scheduled together. Data arrives asynchronous, returned tuple keeps argument order. With default gather exception behavior, first exception propagates to caller, other awaitables may finish, so do not claim a cancellation guarantee. Reads are safe separated. Code creates no eligibility result when required facts unavailable.

Check returned scope for every resource; if any seller mismatch resource-not-found. For Catalog/Inventory/Orders product check, a same-tenant incorrect product is invalid upstream. Check creative ID separately. Final `ProductAdvertisingContext` frozen-style data contract carries associations no credentials. O(1) checks with exactly four readers, actual network latency depends on slowest input and failure policy. Alternatives: sequential lookup for authorization first when services contract so requires; batching only if owned API provides aggregate semantics. [product_context.py](src/marketing_ai/application/context/product_context.py#L132).

#### P10. Separate the replay digest and approval digest

`GenerateAiProposal.execute` validates command and UTC time. `_digest` serializes user intent to detect changed requests on same key. Later approval hash moves over **concrete generated material**. Same user intent may produce new copy in a separately generated draft, so approval can't reuse the request digest as authority. `by_idempotency_key` before usage/graph lets valid duplicate return current record without more work.

Read count/spend from successful draft table. It neither reserves a row nor persists started attempt. Passing comparison means spend observed at time of read. After reference validator, typed graph command only carries approved inputs. Node branch error raised before draft is inserted. A second spent+response cost comparison is local, not transaction-wide aggregate. Insert persistence unique conflict avoids two accepted same-key rows but post-call race can still have billed duplicates. The difference between idempotent **storage** and idempotent **effects** is interview-critical.

For cost experiment write timeline `spent=800; cap=1000; estimated=150` for two synthetic jobs. Each sees 800, accepts 150 and checks 950, combined 1100. Numbers example only, actual policy `BUSINESS_CONSTANTS.md`. The fix ledger reserve against available amount before wait, then durable settlement per attempt and every metered entry point. Verification needs row-level contention and failure injection, not adding cap compare to prompt.

#### P11/P12. Invariant per commit

`RequestApproval.execute` receives scope, actor, draft and moment. Request uses a versioned full material payload computed/validated from data; `ProposalApprovalPolicy.validate` fetches actual context/stock and budget rules. A draft version v becomes v+1 on pending request, row records v. `DecideApproval.execute` checks pending row, draft v+1, same seller/material and hard time validity, then actor/time recorded and draft v+2. Replaying reads must prove the persisted state corresponds.

`PublishCampaign.prepare` checks known key/intent and material approved. It creates one durable execution record and idempotency mapping and is committed by HTTP handler. `claim` transitions eligible local execution to one dispatcher; the commit releases SQL claim locks and the transition becomes externally observable. If API worker stops here, operator has enough state to investigate but cannot know from state alone if provider call began.

`dispatch` verifies local expected execution and material, link and policy. The dispatched draft version must equal approval.proposal_version + 3. Refresh minimum stock, uses seller-wide budget check and write barrier. Build typed gateway request for initially paused provider. Organization of partial data matters: don't discard valid created IDs if a later ad step fails. Final transaction records result/approval consumption/decision audit as composed. Response serialization after commit can fail and client see error despite success. Recovery same key observes result. A final commit actually failing can leave durable EXECUTING; provider lookup precedes retry. [PublishCampaign](src/marketing_ai/application/campaigns/publish.py#L118), [HTTP commits](src/marketing_ai/api/v1/campaign_proposals.py#L448).

#### P17. Evidence bounds recommendation

`AnalyzeCampaign.execute` validates owned campaign and analysis window, builds digest over campaign/dates/prompt version. Existing same-key replay distinguishes state. Load metrics and deterministic facts, then `reserve` writes scoped evidence snapshot. Commit releases SQL coordination lock before provider invocation. Graph validates minimal evidence; insufficient data can produce deterministic result. Structure invalid is repairable within limits, semantic grounding rejection separate. Post-call fingerprint compares current campaign identity/state evidence before saving. Usage results can be settled even when diagnosis is rejected. Cancellation path tries conservative full allowance with shielded finish. SQL outage still limits ability to persist.

Interpretation drill: if reservation succeeded and latest fact changes during inference, the attempted charge and useful advice are different facts. Return state conflict on changed authority/evidence, preserve observed usage. Ambiguous cost requires retained reservation. This particular implementation covers diagnosis, not all generation admissions. [analyze_campaign.py](src/marketing_ai/application/recommendations/analyze_campaign.py#L53).

#### P18. Receipt and frame parser

`SendMessage.prepare` passes principal/command to intent router auth. Serializes typed parameters with deterministic JSON plus thread ID before SHA-256. Limits include text char count, encoded input units; do not compare those units with a modeled tokenizer one-to-one. Scoped repository reserve commits in its own unit before scheduling. If replay, no task. New start_proposal gets delegated stable key derived from operation ID, avoiding a fresh random intent. Task registry allows orderly shutdown tracking. Terminal write in store allows recovery independent of socket.

API frames contain event name, ID and JSON envelope. HTTP header operation ID lets client correlate. Types include status, result variants, error and done. Streams with status 200 may have error + done FAILED. Frontend parser decodes binary chunks, frame line grouping and header/event invariants. A single chunk may contain multiple events, or UTF-8 split across chunks. Completion/replay state read requires same seller and thread. `asyncio.shield` for observing work during client abandonment is not crash recovery. Need explicit stale operation policy when process lost. [send_message.py](src/marketing_ai/application/assistant/send_message.py#L44), [SSE api](src/marketing_ai/api/v1/assistant.py#L216), [parser](frontend/src/features/assistant/sse.ts#L14).

#### Value and state class view

~~~mermaid
classDiagram
  class CampaignDraft {
    draft_id
    seller_id
    status
    version
  }
  class ApprovalRequest {
    approval_id
    payload_hash
    expires_at
    decided_by
  }
  class CampaignExecution {
    execution_id
    status
    external_status
  }
  class PayloadHash
  class Money
  class DailyBudget
  CampaignDraft --> ApprovalRequest : reviewed material
  ApprovalRequest --> PayloadHash : exact digest
  CampaignExecution --> ApprovalRequest : authorization
  DailyBudget --> Money : exact amount
~~~

Diagram dyal relations conceptuelles men `entities.py` w `value_objects.py`, no inheritance claim. Draft carries seller intent, approval independently binds exact digest, execution carries resulting effect. Budget typed amount supports deterministic policy. State change audit needs distinguish who initiated and who approved.

#### Route-specific test evidence to navigate

| Invariant | Anchor | Chno kayprove / ma kayprovech |
|---|---|---|
| Consume approval retaining actor/time | [unit regression](tests/unit/campaigns/test_publication_audit_regressions.py#L19) | reconstruction data; not hosted write |
| Recheck named stock boundary | [unit regression](tests/unit/campaigns/test_publication_audit_regressions.py#L43) | boundary and gateway call count in fixture |
| No unscoped campaign ID access | [tenant security](tests/security/test_campaign_idor.py) | API security scenario, check injected fixtures |
| Refuse altered approval material | [tampering regression](tests/security/test_approval_tampering.py) | deterministic expected binding, keeps paid writes out of test |
| Reconcile observed effect | [recovery tests](tests/integration/campaigns/test_reconciliation.py) | test-specific real SQL/controlled provider, confirm marker |
| Select compatible revision | [snapshot repository](tests/integration/analytics/test_snapshot_repository.py) | exercise persisted facts rather than summing old buckets |
| Bound assistant parser | [SSE test](frontend/src/features/assistant/sse.test.ts) | simulated frames and validation |
| Prove route-specific UI under missing host | [browser](frontend/tests/acceptance.spec.ts#L367) | current source assertion, historical runs dated |
| Inspect DB recovery implementation | [DR tests](tests/dr) | look at actual isolation, no proof of hosted provider PITR |

### Claim ledger

| Claim | Phase | Source | Evidence kind | Status |
|---|---|---|---|---|
| seller problem and system authority | P00 | [seller problem and system authority](PROJECT_CONTEXT.md#L1) | binding brief | DOCUMENTED ONLY for full intended behavior |
| calculate_profitability and exact centimes | P05/P16 | [calculate_profitability and exact centimes](src/marketing_ai/domain/advertising/analytics.py#L139) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| ProductAdvertisingContextService.get_context | P06 | [ProductAdvertisingContextService.get_context](src/marketing_ai/application/context/product_context.py#L132) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| RequestApproval.execute with versioned material | P11 | [RequestApproval.execute with versioned material](src/marketing_ai/application/proposals/request_approval.py#L178) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| publish prepare/claim/dispatch and local commits | P12 | [publish prepare/claim/dispatch and local commits](src/marketing_ai/api/v1/campaign_proposals.py#L436) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| HmacSha256IdentityVerifier and principal claims | P04 | [HmacSha256IdentityVerifier and principal claims](src/marketing_ai/core/security.py#L89) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| CreateDraft.execute and base intent | P09 | [CreateDraft.execute and base intent](src/marketing_ai/application/proposals/create_draft.py#L127) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| create_app and lifespan | P02/P03 | [create_app and lifespan](src/marketing_ai/main.py#L28) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| configured readiness probes | P02/P15 | [configured readiness probes](src/marketing_ai/api/v1/health.py#L46) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| physical foreign keys and tenant query guard | P03/P19 | [physical foreign keys and tenant query guard](docs/database/schema.md#L58) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| RedisRateLimiter | P20 | [RedisRateLimiter](src/marketing_ai/security/rate_limit.py#L60) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| Alembic lineage and application tables | P03–P19 | [Alembic lineage and application tables](migrations/versions/0011_create_audit_notifications.py#L12) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| async commerce context coordination | P06 | [async commerce context coordination](src/marketing_ai/application/context/product_context.py#L132) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| Celery delivery settings and Beat composition | P15 | [Celery delivery settings and Beat composition](src/marketing_ai/workers/celery_app.py#L81) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| CampaignCreationGraph nodes and bounds | P10 | [CampaignCreationGraph nodes and bounds](src/marketing_ai/ai/graphs/campaign_creation.py#L61) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| typed bridge call and credential resolver | P08 | [typed bridge call and credential resolver](src/marketing_ai/infrastructure/integrations/meta/mcp_client.py#L139) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| ConnectMeta lifecycle and state | P07 | [ConnectMeta lifecycle and state](src/marketing_ai/application/meta/connect.py#L30) | source and route absence | PARTIALLY IMPLEMENTED browser lifecycle |
| SendMessage.prepare and durable receipt | P18 | [SendMessage.prepare and durable receipt](src/marketing_ai/application/assistant/send_message.py#L44) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| registered canonical error mapping | P02 | [registered canonical error mapping](src/marketing_ai/api/error_handlers.py#L124) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| runtime readiness and in-memory workspaces | F02 | [runtime readiness and in-memory workspaces](frontend/src/features/proposals/workspace.ts#L19) | source and dated UI fixtures | PARTIALLY IMPLEMENTED live |
| summarize and compatible observations | P16 | [summarize and compatible observations](src/marketing_ai/application/analytics/metrics.py#L168) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| platform authorization and write control | P19 | [platform authorization and write control](src/marketing_ai/application/admin/controls.py#L56) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| deploy_release and staging release phases | P22 | [deploy_release and staging release phases](src/marketing_ai/operations/deploy.py#L21) | source and declared workflow | PARTIALLY IMPLEMENTED acceptance |
| ReconcileCampaign.execute and lookup | P13 | [ReconcileCampaign.execute and lookup](src/marketing_ai/application/campaigns/reconcile.py#L143) | source and test inventory | PARTIALLY IMPLEMENTED wiring |
| generation usage admission before provider | P10 | [generation usage admission before provider](src/marketing_ai/application/proposals/generate_ai_proposal.py#L122) | source plus dated fixture overrun | PARTIALLY IMPLEMENTED |
| SecurityMiddleware and transport guard | P20 | [SecurityMiddleware and transport guard](src/marketing_ai/security/headers.py#L34) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| AnalyzeCampaign.execute and durable reservation | P17 | [AnalyzeCampaign.execute and durable reservation](src/marketing_ai/application/recommendations/analyze_campaign.py#L53) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| safe attributes and span export | P21 | [safe attributes and span export](src/marketing_ai/core/telemetry.py#L157) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| focused D01/D04/D06 regression | P12/P21 | [focused D01/D04/D06 regression](tests/unit/campaigns/test_publication_audit_regressions.py#L18) | worktree source or source-linked schema | IMPLEMENTED scoped mechanism |
| capture_backup and aligned snapshot | P23 | [capture_backup and aligned snapshot](src/marketing_ai/operations/recovery.py#L441) | source plus dated isolated drill | PARTIALLY IMPLEMENTED live |

Each source line resolves against the dirty worktree at base caef04cf1e5594144823e13b5da6b9c429a76cce on 6 Dec 2026. Conclusions on production acceptance remain UNVERIFIED or BLOCKED where proof is missing.

### Current executed commands

| Command from project root | Exit | Evidence |
|---|---:|---|
| `.venv/bin/python -B /tmp/maroc-masterclass/audit.py` | 0 | 599 first-party text/manifest files opened and hashed. 316 Python ASTs parsed. 135 Markdown documents inventoried. |
| `env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/unit/campaigns/test_publication_audit_regressions.py` | 0 | 10 passed. Fixture-only D01/D04/D06. |
| `timeout 20s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/unit/campaigns` | 0 | 22 passed, includes prior 10. Unitary selection, fake gateway. |
| `env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/unit/campaigns tests/ai_evals` | 130 | Interrupted broad focused attempt. No aggregate pass claim. |
| `timeout 25s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/ai_evals/test_campaign_proposal_eval.py` | 124 | Timed out in this environment. No evaluation PASS claim. |
| `timeout 25s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/unit/campaigns tests/ai_evals/test_campaign_analysis_eval.py` | 124 | 22 progress dots then timeout, full selected suite incomplete. |
| `timeout 12s ... pytest -vv ... tests/ai_evals/test_campaign_proposal_eval.py --maxfail=1` | 124 | First fixture normal_product did not terminate within deadline. |
| `timeout 12s ... pytest ... -o faulthandler_timeout=4 tests/ai_evals/test_campaign_proposal_eval.py -k normal_product` | 124 | Stack sample showed asyncio loop waiting. Root cause unverified. |
| `timeout 15s env LANGSMITH_TRACING=false LANGCHAIN_TRACING_V2=false ... pytest ... tests/ai_evals/test_campaign_proposal_eval.py` | 124 | Tracing disabled in this invocation; deadline still exceeded. |

Wassa3na inventory b parse w selected manual traces. No fresh full frontend/browser, real DB/Redis/container, hosted identity, live payment/model/Meta/staging validation was run. Dated evidence in [backend](docs/verification/BACKEND_TEST_RESULTS.md), [frontend](docs/verification/FRONTEND_TEST_RESULTS.md), [readiness](docs/verification/PRODUCTION_READINESS_REPORT.md) and [original rejected report](docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md). D02/D03 retained open based on source/historical reproduction. D05 has dated local infrastructure proof; current unit tests here do not reproduce an outage.

### Exclusions w coverage limits

First-party excluded paths with different format include migrations/script.py.mako (Alembic template), scripts/docker/local-defaults.env (environment-format defaults), .gitignore (inventory control) and .secrets.baseline (scanner data). Browser snapshots, reports/compiled artifacts and raw evidence payloads are evidence artifacts, not executable source. Only environment key names and selected public approved policy are used.

Paths discovered via Git tracked + nonignored untracked; root scripts available untracked, line anchors may shift. All 599 selected text inputs had a structural read. A manual semantic review was focused on traced modules and selected docs, so the inventory is not a claim of line-by-line review of each file. 576 selected fingerprints matched the October report manifest. Prompt library available in Downloads, architecture and dependency graph reviewed; detailed future prompts not treated as implementation evidence. Secret .env files, .docker-local, dependency/cache directories, generated/binary artifacts and raw evidence bundles were out of scope.
