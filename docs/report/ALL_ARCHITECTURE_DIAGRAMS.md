# Tous les schémas d’architecture du rapport — Maroc Affiliate

Ce fichier regroupe les **huit sources Eraser complètes**, leurs explications et les noms d’images attendus par le rapport LaTeX. Le rapport place déjà les huit figures : il suffit d’ajouter les exports.

**État réel :** sources rédigées et reliées au code ; aucun rendu/export Eraser n’a été exécuté ici. La validation de structure hors ligne ne remplace pas une vérification dans le moteur Eraser. Les cadres « Eraser figure export pending » restent visibles tant que les images ne sont pas ajoutées.

## Procédure commune

1. Ouvrir Eraser et créer un diagramme **Diagram as Code** du type indiqué dans la section.
2. Copier tout le bloc de code correspondant ci-dessous. Ces blocs sont le corps du DSL, sans l’en-tête de type du fichier `.eraserdiagram`.
3. Vérifier le rendu, les libellés, les flèches et la lisibilité. Le grand ERD peut nécessiter une mise en page plus haute.
4. Exporter uniquement le diagramme/canvas en PDF, ou en PNG si cette option convient à votre compte. Le rapport accepte ces deux formats, avec priorité au PDF.
5. Dans Overleaf, créer `figures/architecture/` et déposer le fichier sous le nom exact indiqué. Conserver les underscores, sans espaces et sans changer le nom de base.
6. Recompiler. Le cadre provisoire correspondant est automatiquement remplacé ; ne pas ajouter une seconde figure avec le même label.

Le menu d’export et les formats sont documentés dans la [documentation officielle Eraser](https://docs.eraser.io/export). Certaines options, dont l’export PDF, dépendent du plan. Les fichiers `.eraserdiagram` originaux conservent un en-tête de type ; les blocs ci-dessous l’omettent volontairement pour le collage dans l’éditeur web.

## Liste des figures à ajouter

| Vue | Type Eraser | Export attendu dans `figures/architecture/` | Emplacement |
|---|---|---|---|
| Architecture globale du système | `cloud-architecture-diagram` | `system_architecture.pdf` ou `system_architecture.png` | Chapter 3, Section 3.2 |
| Architecture interne du backend | `cloud-architecture-diagram` | `backend_architecture.pdf` ou `backend_architecture.png` | Chapter 3, Section 3.3 |
| Workflow de création d’une proposition avec LangGraph | `flow-chart` | `proposal_workflow.pdf` ou `proposal_workflow.png` | Chapter 2, Section 2.7; discussed in Chapter 4.6 |
| Séquence d’approbation, publication et réconciliation | `sequence-diagram` | `publication_sequence.pdf` ou `publication_sequence.png` | Chapter 3, Section 3.10; discussed in Chapter 4.6 |
| Modèle de données et relations SQL | `entity-relationship-diagram` | `database_erd.pdf` ou `database_erd.png` | Chapter 3, Section 3.7 |
| Architecture de déploiement Docker local | `cloud-architecture-diagram` | `deployment_architecture.pdf` ou `deployment_architecture.png` | Chapter 3, Section 3.10; discussed in Chapter 4.9 |
| Acteurs, permissions et fonctionnalités | `flow-chart` | `actor_capabilities.pdf` ou `actor_capabilities.png` | Chapter 2, Section 2.7 |
| Assistant, POST SSE et récupération durable | `sequence-diagram` | `assistant_sequence.pdf` ou `assistant_sequence.png` | Chapter 4, Section 4.6 |

## 1. Architecture globale du système

**Rôle :** Présenter les acteurs, le navigateur, le monolithe FastAPI, PostgreSQL, Redis, les processus Celery et les services externes.

**À expliquer au jury :** Le projet est un monolithe modulaire : une base de code, plusieurs processus d’exécution. PostgreSQL conserve les décisions durables ; Redis coordonne les files, les limites et les verrous temporaires. Les services métier, le fournisseur de modèle et Meta restent des dépendances externes.

**Limite à connaître :** La présence d’un bloc externe décrit un contrat d’intégration. Elle ne prouve pas une connexion réelle ou une acceptation en production.

**Type à sélectionner :** `cloud-architecture-diagram`. **Nom d’export :** `system_architecture.pdf` ou `system_architecture.png`. **Emplacement :** Chapter 3, Section 3.2.

**Source originale :** [system_architecture.eraserdiagram](internship-report/diagrams/eraser/system_architecture.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
direction right
colorMode pastel
styleMode plain
typeface clean

Seller [icon: user, color: blue]
PlatformHost [label: "Trusted platform identity and selectors", color: orange]
Browser [label: "React / TypeScript browser", icon: monitor, color: blue]

Application [label: "Advertising modular monolith", color: green] {
  Api [label: "FastAPI REST and POST SSE", icon: server]
  Graph [label: "Bounded LangGraph workflows"]
  Gateway [label: "MetaAdsGateway and adapters"]
  Worker [label: "Celery worker"]
  Beat [label: "Celery Beat"]
}
Durable [label: "Local authority", color: green] {
  Postgres [label: "PostgreSQL decisions and observations", icon: database]
}
Coordination [color: blue] {
  Redis [label: "Redis broker / admission / leases", icon: database]
}
External [label: "External contracts: real acceptance incomplete", color: orange] {
  Commerce [label: "Catalog / Inventory / Orders / Content Hub"]
  Llm [label: "Configured LLM provider"]
  Vault [label: "Protected vault / credential resolver"]
  Bridge [label: "Compatible custom HTTP tool bridge"]
  Meta [label: "Meta advertising API"]
}

Seller > Browser: User actions
Browser > PlatformHost: Session bearer and authorized selectors
Browser > Api: Bearer REST / authenticated POST SSE
Api > Postgres: Scoped SQL transactions
Api > Redis: Shared admission
Api > Commerce: Authorized read-only HTTP
Api > Graph: Typed generation or diagnosis
Graph > Llm: Bounded structured request
Api > Gateway: Authorized use case
Gateway > Vault: Protected credential reference
Gateway > Bridge: HTTP tool and arguments
Bridge > Meta: Provider requests
Beat --> Redis: Scheduled JSON dispatch
Redis --> Worker: Task delivery
Worker > Postgres: Reload targets and persist observations
Worker > Redis: Leases and provider quota
Worker > Gateway: Performance reads
Worker > Commerce: Orders aggregate reads
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/system_architecture.pdf (or .png)
% Existing figure label: fig:system
Figure~\ref{fig:system}
```

## 2. Architecture interne du backend

**Rôle :** Expliquer le chemin HTTP → cas d’usage → règles métier → ports et adaptateurs → stockage ou fournisseur.

**À expliquer au jury :** Les routes contrôlent le contrat HTTP et composent les dépendances. Les cas d’usage orchestrent les opérations ; les politiques appliquent les règles déterministes ; les adaptateurs traduisent les échanges avec SQL, les services métier et Meta.

**Limite à connaître :** Le code conserve certaines dépendances concrètes et un contrat LLM dans l’infrastructure. Présenter une séparation modulaire réelle, sans prétendre à une Clean Architecture parfaitement indépendante.

**Type à sélectionner :** `cloud-architecture-diagram`. **Nom d’export :** `backend_architecture.pdf` ou `backend_architecture.png`. **Emplacement :** Chapter 3, Section 3.3.

**Source originale :** [backend_architecture.eraserdiagram](internship-report/diagrams/eraser/backend_architecture.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
direction down
colorMode pastel
styleMode plain
typeface clean

Presentation [label: "Presentation and composition", color: blue] {
  Http [label: "Registered v1 / Meta / health routes"]
  Guards [label: "Identity permissions Redis admission"]
  Schemas [label: "Pydantic bodies and projections"]
}
Application [label: "Application", color: green] {
  UseCases [label: "Draft approval publication analytics assistant"]
  Context [label: "Required read-only commerce context"]
  Workflow [label: "Bounded LangGraph orchestration"]
}
Domain [label: "Domain and domain ports", color: green] {
  Rules [label: "Values policies money and state"]
  RepoPort [label: "Repository contracts"]
  MetaPort [label: "MetaAdsGateway protocol"]
}
Infrastructure [color: orange] {
  SqlRepo [label: "SQLAlchemy repositories and sessions"]
  CommerceAdapter [label: "Validated HTTP commerce clients"]
  MetaAdapter [label: "Bridge reads and mutation adapter"]
  LlmContract [label: "LLM contract owned in infrastructure"]
  LlmTransport [label: "Concrete model HTTP transport"]
  RedisAdapter [label: "Admission broker and leases"]
}
Postgres [icon: database, color: green]
Providers [label: "Configured external services", color: orange]

Http > Guards: Request authority
Http > Schemas: Parse and validate
Http > UseCases: Typed command
UseCases > Rules: Deterministic policy
UseCases > RepoPort: Persistence operation
UseCases > MetaPort: Authorized provider operation
UseCases > Context: Required facts
UseCases > Workflow: Generation or diagnosis
Context > CommerceAdapter: Reader protocols
Workflow > LlmContract: Actual imported provider contract
LlmTransport > LlmContract: Implements
SqlRepo > RepoPort: Implements
MetaAdapter > MetaPort: Implements
Http --> SqlRepo: Actual concrete composition
Http --> Workflow: Actual workflow composition
Guards > RedisAdapter: Shared admission
SqlRepo > Postgres: Scoped SQL
CommerceAdapter > Providers: Read-only HTTP
LlmTransport > Providers: Bounded model HTTP
MetaAdapter > Providers: Fixed bridge tools
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/backend_architecture.pdf (or .png)
% Existing figure label: fig:backend
Figure~\ref{fig:backend}
```

## 3. Workflow de création d’une proposition avec LangGraph

**Rôle :** Montrer les contrôles d’accès, la récupération du contexte autorisé, les étapes du graphe, les sorties structurées, les échecs et la persistance d’un nouveau brouillon.

**À expliquer au jury :** LangGraph organise un workflow borné. Le modèle produit une proposition structurée ; les validations déterministes restent autoritaires. Le graphe termine sur un marqueur d’approbation : l’approbation humaine est ensuite traitée par des endpoints et des enregistrements SQL distincts.

**Limite à connaître :** Ce graphe n’est pas compilé avec un checkpointer durable. Le contrôle actuel de consommation de génération n’est pas un registre atomique complet de toutes les tentatives facturées.

**Type à sélectionner :** `flow-chart`. **Nom d’export :** `proposal_workflow.pdf` ou `proposal_workflow.png`. **Emplacement :** Chapter 2, Section 2.7; discussed in Chapter 4.6.

**Source originale :** [proposal_workflow.eraserdiagram](internship-report/diagrams/eraser/proposal_workflow.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
direction down
colorMode pastel
styleMode plain
typeface clean

Start [shape: oval, label: "Authorized manager selects product creative and account", color: blue]
Request [label: "POST generate with stable key and exact input"]
Authority [shape: diamond, label: "Bearer permissions and Redis admission?", color: blue]
Existing [shape: diamond, label: "Existing matching key and digest?"]
Replay [label: "Return existing draft receipt"]
Usage [label: "Read successful daily usage; shared atomic ledger incomplete", color: orange]
Context [label: "Load four required seller-scoped contexts"]
Policy [shape: diamond, label: "References and eligibility valid?", color: green]
Strategy [label: "Bounded strategy node calls model"]
Validate [shape: diamond, label: "Structured and material validation valid?"]
Retry [shape: diamond, label: "Structured retries and graph bounds remain?"]
Marker [label: "Mark approval_required and terminate graph"]
Persist [label: "Post-check and persist NEW unpublished AI draft"]
Response [shape: oval, label: "Typed generated proposal response", color: green]
Failure [shape: oval, label: "Canonical error; no publication authority", color: red]

Start > Request
Request > Authority
Authority > Existing: Yes
Authority > Failure: No
Existing > Replay: Matching existing intent
Existing > Usage: No existing intent
Existing > Failure: Existing key changed payload
Replay > Response
Usage > Context: Within current admission checks
Usage > Failure: Limit reached
Context > Policy: Required facts retrieved
Context > Failure: Missing or invalid source facts
Policy > Strategy: Eligible
Policy > Failure: Rejected
Strategy > Validate: Provider output
Strategy > Failure: Timeout or provider failure
Validate > Marker: Valid
Validate > Retry: Invalid output
Retry > Strategy: Yes
Retry > Failure: No
Marker > Persist
Persist > Response: Stored
Persist > Failure: Rejected or persistence failure
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/proposal_workflow.pdf (or .png)
% Existing figure label: fig:generation
Figure~\ref{fig:generation}
```

## 4. Séquence d’approbation, publication et réconciliation

**Rôle :** Distinguer la décision humaine, les commits SQL, l’appel externe et le résultat potentiellement inconnu.

**À expliquer au jury :** La publication prépare une intention durable, réserve l’exécution, puis appelle Meta hors transaction SQL. Elle conserve le résultat ensuite. Une réponse perdue peut laisser un résultat ambigu : il faut réconcilier avant une nouvelle écriture. PUBLISHED signifie que les objets existent ; ils sont normalement créés PAUSED.

**Limite à connaître :** Il n’existe pas de transaction distribuée atomique entre PostgreSQL et Meta. La revue indépendante complète et l’acceptation de l’intégration réelle restent des gates distinctes.

**Type à sélectionner :** `sequence-diagram`. **Nom d’export :** `publication_sequence.pdf` ou `publication_sequence.png`. **Emplacement :** Chapter 3, Section 3.10; discussed in Chapter 4.6.

**Source originale :** [publication_sequence.eraserdiagram](internship-report/diagrams/eraser/publication_sequence.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
colorMode pastel
styleMode plain
typeface clean
autoNumber on

User [label: "Authorized manager / approver", color: blue]
Api [label: "HTTP boundary", color: blue]
UseCase [label: "Approval / publication use cases", color: green]
Sql [label: "PostgreSQL", color: green]
Facts [label: "Authorized context and account", color: orange]
Gateway [label: "Meta gateway / bridge", color: orange]

// Source-level mechanics. Canonical independent public review remains blocked.
User > Api: Request approval for persisted material
Api > UseCase: RequestApproval
UseCase > Facts: Revalidate references stock and budget
UseCase > Sql: Bind version hash requester expiry
Api > Sql: Commit approval request
User > Api: Explicit privileged APPROVE or REJECT
Api > UseCase: DecideApproval
UseCase > Sql: Lock request validate version expiry and hash
UseCase > Sql: Persist actor time decision and draft version
Api > Sql: Commit decision
User > Api: Bodyless publish with original stable key
Api > UseCase: Prepare publication
UseCase > Sql: Lock draft and bind durable execution / key
Api > Sql: Commit A
Api > UseCase: Claim pending execution
UseCase > Sql: Set EXECUTING under row lock
Api > Sql: Commit B
Api > UseCase: Dispatch
UseCase > Facts: Fresh approval stock budget currency and account checks
UseCase > Sql: Consult authoritative write barrier
UseCase > Gateway: Create composite campaign in PAUSED state
alt [label: "Complete paused observation"] {
  Gateway > UseCase: Validated complete external IDs
  UseCase > Sql: PUBLISHED and consumed approval
}
else [label: "Timeout or incomplete observation"] {
  Gateway > UseCase: Unknown outcome or partial IDs
  UseCase > Sql: RECONCILIATION_REQUIRED and known progress
}
Api > Sql: Commit C; failure can preserve local uncertainty
Api > User: Execution projection 201 / 200 / 202
// No automatic new-key write. Scoped observation precedes safe recovery.
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/publication_sequence.pdf (or .png)
% Existing figure label: fig:publication
Figure~\ref{fig:publication}
```

## 5. Modèle de données et relations SQL

**Rôle :** Présenter les quinze tables applicatives, leurs clés et les relations réellement présentes dans les modèles et migrations.

**À expliquer au jury :** Les brouillons, approbations, exécutions et clés d’idempotence portent les décisions financières. Les snapshots et recommandations portent les observations. Les tables assistant conservent threads, opérations et messages ; audit, contrôles et notifications couvrent les opérations transversales.

**Limite à connaître :** Le diagramme ne crée pas de tables locales de vendeurs, commandes ou produits qui appartiennent à d’autres services. Certaines relations utilisent des clés composites tenant ; cela ne signifie pas que toute l’isolation repose sur des clés composites ou sur PostgreSQL RLS.

**Type à sélectionner :** `entity-relationship-diagram`. **Nom d’export :** `database_erd.pdf` ou `database_erd.png`. **Emplacement :** Chapter 3, Section 3.7.

**Source originale :** [database_erd.eraserdiagram](internship-report/diagrams/eraser/database_erd.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
colorMode pastel
styleMode plain
typeface clean
notation crows-feet

meta_connections [color: orange] {
  connection_id uuid pk
  seller_id uuid
  status string
  credential_reference string nullable_unique
  oauth_state_digest string nullable_unique
  expires_at timestamp nullable
}
meta_ad_account_links [color: orange] {
  link_id uuid pk
  connection_id uuid fk
  seller_id uuid
  external_account_id string
  currency string
  is_active boolean
}
campaign_drafts [color: blue] {
  draft_id uuid pk
  seller_id uuid composite_unique
  product_id uuid external_reference
  creative_id uuid external_reference
  ad_account_id string
  budget_centimes integer
  status string
  version integer
  payload_digest string
  idempotency_key string nullable
  ai_proposal json nullable
}
approvals [color: green] {
  approval_id uuid pk
  seller_id uuid
  draft_id uuid fk
  requested_by uuid
  proposal_version integer
  payload_hash string
  status string
  expires_at timestamp
  decided_by uuid nullable
}
campaign_executions [color: green] {
  execution_id uuid pk
  seller_id uuid composite_unique
  draft_id uuid fk
  approval_id uuid fk
  idempotency_key string
  payload_hash string
  status string
  external_campaign_id string nullable
  external_ad_id string nullable
}
idempotency_records [color: green] {
  record_id uuid pk
  seller_id uuid
  key string
  execution_id uuid fk_unique
  payload_hash string
  expires_at timestamp
}
campaign_performance_snapshots [color: orange] {
  snapshot_id uuid pk
  seller_id uuid composite_fk
  campaign_id uuid composite_fk
  time_bucket timestamp
  observed_at timestamp
  date_start date
  date_end date
  spend_centimes bigint
  reporting_timezone string nullable
}
campaign_commerce_snapshots [color: orange] {
  snapshot_id uuid pk
  seller_id uuid composite_fk
  campaign_id uuid composite_fk
  cohort_date date
  time_bucket timestamp
  observed_at timestamp
  attribution_rule_version string nullable
  configuration_version string
  delivered_revenue_centimes bigint nullable
  returned_revenue_centimes bigint nullable
  cogs_centimes bigint nullable
}
campaign_recommendations [color: orange] {
  run_id uuid pk
  seller_id uuid composite_fk
  campaign_id uuid composite_fk
  idempotency_key string
  evidence_snapshot jsonb
  reserved_cost_centimes bigint
  cost_centimes bigint
  status string
  diagnosis jsonb nullable
}
assistant_threads [color: blue] {
  thread_id uuid pk
  seller_id uuid composite_unique
  created_at timestamp
  expires_at timestamp
}
assistant_operations [color: blue] {
  operation_id uuid pk
  seller_id uuid composite_fk
  thread_id uuid composite_fk
  idempotency_key string
  request_digest string
  intent string
  status string
  result jsonb nullable
  failure_code string nullable
}
assistant_messages [color: blue] {
  message_id uuid pk
  seller_id uuid composite_fk
  thread_id uuid composite_fk
  operation_id uuid composite_fk
  role string
  text text
}
audit_events [color: gray] {
  event_id uuid pk
  seller_id uuid nullable
  actor_id uuid nullable
  action string
  object_id uuid nullable
  before jsonb
  after jsonb
  occurred_at timestamp
}
write_controls [color: gray] {
  control_id string pk
  disabled boolean
  version integer
  updated_at timestamp
}
seller_notifications [color: gray] {
  notification_id uuid pk
  seller_id uuid
  dedupe_key string
  kind string
  object_id uuid
  read_at timestamp nullable
}

meta_ad_account_links.connection_id > meta_connections.connection_id
approvals.draft_id > campaign_drafts.draft_id
campaign_executions.draft_id > campaign_drafts.draft_id
campaign_executions.approval_id > approvals.approval_id
idempotency_records.execution_id - campaign_executions.execution_id
// Single entity edge represents each composite FK, not independent column FKs.
campaign_performance_snapshots > campaign_drafts
campaign_commerce_snapshots > campaign_drafts
campaign_recommendations > campaign_drafts
assistant_operations > assistant_threads
assistant_messages > assistant_operations
// Unique seller/key, account and snapshot identities are documented in the register.
// Audit/notification object UUIDs are logical references, not fabricated SQL FKs.
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/database_erd.pdf (or .png)
% Existing figure label: fig:erd
Figure~\ref{fig:erd}
```

## 6. Architecture de déploiement Docker local

**Rôle :** Montrer les services réels du Compose local, leurs dépendances de démarrage, le réseau et les volumes.

**À expliquer au jury :** Docker lance la migration, l’API, PostgreSQL, Redis, le worker et le scheduler ; le frontend local utilise Vite lorsqu’il est lancé. Le navigateur appelle l’API. L’environnement local sert à vérifier la composition ; la promotion de production suit un processus séparé.

**Limite à connaître :** Ce schéma ne représente pas un cloud déjà déployé. La politique cible est une promotion manuelle d’un digest validé en staging vers un hôte Docker, avec environnement GitHub protégé et revue humaine.

**Type à sélectionner :** `cloud-architecture-diagram`. **Nom d’export :** `deployment_architecture.pdf` ou `deployment_architecture.png`. **Emplacement :** Chapter 3, Section 3.10; discussed in Chapter 4.9.

**Source originale :** [deployment_architecture.eraserdiagram](internship-report/diagrams/eraser/deployment_architecture.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
direction right
colorMode pastel
styleMode plain
typeface clean

Browser [icon: monitor, label: "Seller browser", color: blue]
Host [label: "Actual platform host required", color: orange]

LocalStack [label: "Actual local Docker Compose topology", color: green] {
  Frontend [label: "Optional Vite frontend :5173", color: blue]
  BackendRuntime [label: "Same backend runtime image", color: green] {
    Api [label: "FastAPI :8000"]
    Migration [label: "One-shot Alembic migration"]
    Worker [label: "Celery prefork worker"]
    Beat [label: "Single Celery Beat"]
  }
  DataNetwork [label: "Private data network; no DB/broker host ports", color: blue] {
    Postgres [label: "PostgreSQL 17", icon: database]
    Redis [label: "Redis 7.4 ephemeral broker / coordination", icon: database]
  }
  PgVolume [label: "Named PostgreSQL data volume"]
  BeatVolume [label: "Named Beat scheduler state"]
}
Providers [label: "Configured outbound commerce / model / Meta contracts", color: orange]

Browser > Frontend: Loopback development HTTP
Browser > Api: Direct bearer REST / POST SSE
Browser > Host: Trusted session and selectors
Migration > Postgres: Upgrade schema
Migration --> Api: Successful completion gates startup
Migration --> Worker: Successful completion gates startup
Migration --> Beat: Successful completion gates startup
Api > Postgres: SQL
Api > Redis: Admission
Worker > Postgres: Durable observations
Worker > Redis: Consume and coordinate
Beat --> Redis: Scheduled JSON messages
Postgres > PgVolume: Persistence
Beat > BeatVolume: Scheduler state
Api > Providers: Configured outbound adapters
Worker > Providers: Performance and commerce reads
// Production Compose and Nginx hosting are separately prepared targets.
// No deployed cloud, managed database or accepted production promotion is claimed.
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/deployment_architecture.pdf (or .png)
% Existing figure label: fig:deployment
Figure~\ref{fig:deployment}
```

## 7. Acteurs, permissions et fonctionnalités

**Rôle :** Expliquer qui peut lire, gérer, approuver et administrer, en conservant le périmètre vendeur.

**À expliquer au jury :** L’identité vient d’un hôte de confiance. Les capacités déterminent les actions possibles ; le seller_id délimite les ressources. Une administration globale exige à la fois l’autorité de plateforme et ads.admin.

**Limite à connaître :** Il s’agit d’une vue acteurs–capacités, pas d’un diagramme UML exhaustif de cas d’utilisation. Une permission et une intégration techniquement composée ne suffisent pas à lever les gates d’acceptation financière.

**Type à sélectionner :** `flow-chart`. **Nom d’export :** `actor_capabilities.pdf` ou `actor_capabilities.png`. **Emplacement :** Chapter 2, Section 2.7.

**Source originale :** [actor_capabilities.eraserdiagram](internship-report/diagrams/eraser/actor_capabilities.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
direction right
colorMode pastel
styleMode plain
typeface clean

Viewer [label: "Seller viewer", shape: oval, color: blue]
Manager [label: "Seller manager", shape: oval, color: blue]
Approver [label: "Authorized approver", shape: oval, color: blue]
PlatformAdmin [label: "Platform admin AND ads.admin", shape: oval, color: orange]
Read [label: "Campaigns analytics advice and notifications", color: green]
Prepare [label: "Select authorized references and prepare draft", color: green]
Generate [label: "Bounded generation; production gate closed", color: orange]
Decision [label: "Version/hash/expiry-bound decision; full review contract missing", color: orange]
Publish [label: "Paused publication and recovery; live acceptance blocked", color: orange]
Control [label: "Versioned global Meta write barrier", color: green]
Assistant [label: "Four typed assistant intents", color: green]

Viewer > Read: ads.read and seller scope
Viewer > Assistant: ads.read; proposal intent also manage
Manager > Prepare: ads.manage and ownership
Manager > Generate: Required composition and cost acceptance
Manager > Publish: Explicit approval and execution safeguards
Approver > Decision: ads.approve and ownership
PlatformAdmin > Control: Both authorities required
// Capability view, not a claim of complete UML use-case notation or live readiness.
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/actor_capabilities.pdf (or .png)
% Existing figure label: fig:actors
Figure~\ref{fig:actors}
```

## 8. Assistant, POST SSE et récupération durable

**Rôle :** Montrer l’enregistrement d’une opération avant traitement, les événements SSE et la reprise d’observation par GET.

**À expliquer au jury :** Le navigateur envoie un POST authentifié et lit le flux avec fetch. Une opération durable permet de retrouver le résultat après déconnexion. L’exécution applicative utilise asyncio ; la réception d’un statut HTTP 200 de streaming ne prouve pas la réussite métier.

**Limite à connaître :** Les quatre intentions sont explain_campaign, inspect_metrics, list_recommendations et start_proposal. L’assistant n’autorise pas une publication ou une approbation financière en langage libre ; l’arrêt de lecture ne signifie pas forcément l’arrêt du travail serveur.

**Type à sélectionner :** `sequence-diagram`. **Nom d’export :** `assistant_sequence.pdf` ou `assistant_sequence.png`. **Emplacement :** Chapter 4, Section 4.6.

**Source originale :** [assistant_sequence.eraserdiagram](internship-report/diagrams/eraser/assistant_sequence.eraserdiagram).

**Code complet à coller dans le diagramme Eraser :**

```text
colorMode pastel
styleMode plain
typeface clean
autoNumber on

Browser [color: blue]
Api [label: "Assistant HTTP", color: blue]
Sender [label: "SendMessage / asyncio task", color: green]
Sql [label: "PostgreSQL", color: green]
Actions [label: "Typed application actions", color: green]

Browser > Api: POST message bearer body and stable key
Api > Sender: Authorize four-intent command
Sender > Sql: Reserve scoped RUNNING receipt and user message
Sender > Sql: Commit receipt
Api --> Browser: HTTP 200 operation header and status event
par [label: "Application work"] {
  Sender > Actions: Execute exactly one allowed use case for new receipt
  Actions > Sender: Typed result or classified failure
  Sender > Sql: Persist COMPLETED or FAILED outcome
  Sender > Sql: Commit result
}
and [label: "Transport / recovery observation"] {
  opt [label: "Connection remains open"] {
    Api --> Browser: After stored receipt: typed result or error
    Api --> Browser: done with persisted business status
  }
  opt [label: "EOF timeout abort or navigation"] {
    Browser > Api: GET existing durable operation identity
    Api > Sql: Scoped receipt lookup
    Sql > Api: RUNNING or final stored outcome
    Api > Browser: Authoritative receipt
  }
}
// Browser abort stops listening, not necessarily committed work.
// Replaying a RUNNING receipt never automatically starts a second task.
```

**Correspondance LaTeX déjà présente :**

```latex
% Upload: figures/architecture/assistant_sequence.pdf (or .png)
% Existing figure label: fig:assistant
Figure~\ref{fig:assistant}
```

## Contrôles avant remise

- [ ] Les huit cadres provisoires ont été remplacés par les bons schémas.
- [ ] Tous les textes restent lisibles dans le PDF final, y compris les attributs de l’ERD.
- [ ] Les figures et la liste des figures correspondent aux mêmes titres.
- [ ] Aucune capture ne contient de secret, de jeton, de données personnelles ou de faux résultat d’intégration.
- [ ] Les flèches, relations et commentaires ont été relus après rendu dans Eraser.
- [ ] Les sources éditables sont conservées avec le rapport.
- [ ] Les gates d’intégration et les limites décrites correspondent toujours à la version de code présentée.

Ces huit vues couvrent le système, les modules, les acteurs, les données, deux workflows critiques et le déploiement local. Elles ne remplacent pas les explications techniques des quatre chapitres et ne constituent pas une preuve d’acceptation de production.
