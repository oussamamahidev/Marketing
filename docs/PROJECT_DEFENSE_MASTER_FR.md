# Maroc Affiliate — comprendre, expliquer et défendre le projet

Version française autonome — 20 octobre 2026. Version équivalente : [English](PROJECT_DEFENSE_MASTER_EN.md).

Ce manuel réunit le contexte, les mécanismes, les compromis, des exemples, des incidents et une banque de questions. Il couvre les familles de questions pertinentes ; personne ne peut garantir toutes les questions possibles d'un entretien. Les réponses à la première personne sont des modèles à adapter à tes contributions personnelles réellement démontrables.

### Sommaire

- [1. Comment utiliser ce manuel et interpréter les preuves](#1-comment-utiliser-ce-manuel-et-interpréter-les-preuves)
- [2. Présenter le projet à différents publics](#2-présenter-le-projet-à-différents-publics)
- [3. Métier : ce que nous optimisons réellement](#3-métier--ce-que-nous-optimisons-réellement)
- [4. Périmètre des phases et limites actuelles](#4-périmètre-des-phases-et-limites-actuelles)
- [5. Stack : rôle, alternative et compromis](#5-stack--rôle-alternative-et-compromis)
- [6. Architecture : dépendances de code et topologie de processus](#6-architecture--dépendances-de-code-et-topologie-de-processus)
- [7. Démarrage et configuration](#7-démarrage-et-configuration)
- [8. Une requête complète et ses frontières de confiance](#8-une-requête-complète-et-ses-frontières-de-confiance)
- [9. Identité, RBAC, ownership et contexte](#9-identité-rbac-ownership-et-contexte)
- [10. Données SQL : pourquoi plusieurs objets ?](#10-données-sql--pourquoi-plusieurs-objets-)
- [11. Exemple fil rouge : de la sélection à la génération](#11-exemple-fil-rouge--de-la-sélection-à-la-génération)
- [12. LangGraph en profondeur](#12-langgraph-en-profondeur)
- [13. Fournisseur LLM, qualité et sécurité des prompts](#13-fournisseur-llm-qualité-et-sécurité-des-prompts)
- [14. MCP : protocole, pont réel et intégration à terminer](#14-mcp--protocole-pont-réel-et-intégration-à-terminer)
- [15. OAuth et gestion des secrets](#15-oauth-et-gestion-des-secrets)
- [16. Approbation exacte et publication](#16-approbation-exacte-et-publication)
- [17. Idempotence, réconciliation et concurrence](#17-idempotence-réconciliation-et-concurrence)
- [18. Coût IA : le défaut et la correction à concevoir](#18-coût-ia--le-défaut-et-la-correction-à-concevoir)
- [19. Celery, Redis, leases et backpressure](#19-celery-redis-leases-et-backpressure)
- [20. Analytics : cohorte, temps et arithmétique](#20-analytics--cohorte-temps-et-arithmétique)
- [21. Diagnostic et limites de causalité](#21-diagnostic-et-limites-de-causalité)
- [22. Assistant, POST SSE et reprise client](#22-assistant-post-sse-et-reprise-client)
- [23. Frontend : état, identité et vérité de présentation](#23-frontend--état-identité-et-vérité-de-présentation)
- [24. Audit, notifications et contrôle global](#24-audit-notifications-et-contrôle-global)
- [25. Menaces et défenses](#25-menaces-et-défenses)
- [26. Performance, system design et dimensionnement](#26-performance-system-design-et-dimensionnement)
- [27. Observabilité et incidents](#27-observabilité-et-incidents)
- [28. Docker, livraison, migrations et reprise après sinistre](#28-docker-livraison-migrations-et-reprise-après-sinistre)
- [29. Tests et preuves datées](#29-tests-et-preuves-datées)
- [30. Incidents concrets à raconter en entretien](#30-incidents-concrets-à-raconter-en-entretien)
- [31. Démonstration et contribution personnelle](#31-démonstration-et-contribution-personnelle)
- [32. Banque de questions et réponses](#32-banque-de-questions-et-réponses)
- [33. Exercices de défense et grille d'évaluation](#33-exercices-de-défense-et-grille-dévaluation)
- [34. Lecture et ressources](#34-lecture-et-ressources)
- [35. Index du corpus et traçabilité](#35-index-du-corpus-et-traçabilité)

## 1. Comment utiliser ce manuel et interpréter les preuves

Première lecture : sections 2 à 8, puis 11 à 17. Deuxième lecture : données, calculs, sécurité, frontend et exploitation. Troisième lecture : questions et exercices sans regarder les réponses. Pour maîtriser une notion, expliquer son besoin, son mécanisme, son risque et une preuve.

Le corpus initial comporte 105 fichiers Markdown dans `docs/`, avec environ 504 000 mots, dont une matrice historique de 3 247 entrées représentant une grande partie du volume. L'analyse du corpus, de ses thèmes et de ses contradictions a été rapprochée des sources importantes. L'annexe inventorie tous ces documents. Ce manuel est une synthèse technique structurée, pas une reproduction ligne par ligne de ce corpus. Les images de concept, les JSON et les logs sont des supports de preuve, pas des descriptions d'implémentation automatiquement vraies.

La hiérarchie utile est : contexte et constantes approuvées pour l'intention ; code et schémas actuels pour le comportement ; tests effectivement exécutés pour la preuve ; rapports datés pour l'historique. Un ancien chapitre peut annoncer une fonctionnalité prévue ou des commandes absentes. Toute description de déploiement, approbation ou réconciliation doit respecter les limites actuelles ci-dessous.

Vocabulaire de preuve : **LOCAL RÉEL** = vrais processus/HTTP/SQL/Redis locaux ; **SIMULÉ** = identité ou fournisseur de test ; **IMPLÉMENTÉ** = code présent sans nécessairement une intégration opérationnelle ; **REQUIS** = invariant cible ; **BLOQUÉ** = prérequis absent ou garantie non acceptée. Ces catégories peuvent coexister dans un même parcours.

## 2. Présenter le projet à différents publics

### En trente secondes

> Maroc Affiliate AI Marketing Assistant aide un vendeur à préparer une campagne Meta à partir d'un produit, d'un créatif et de données commerciales autorisées. L'IA propose un contenu structuré ; le serveur vérifie les règles et sépare la proposition de la décision humaine. Le reporting rapproche la dépense publicitaire des commandes livrées, annulations et retours, ce qui est important pour le paiement à la livraison.

### En deux minutes

> Le problème est double : préparer une campagne à partir de données dispersées, et éviter de confondre conversion publicitaire et vente réellement livrée. Mon application structure le parcours de préparation et rend les contrôles explicites : stock, marge, compte autorisé, budget et approbation.
>
> Le backend FastAPI est organisé en monolithe modulaire. Le domaine définit les règles, les cas d'usage coordonnent les actions et les adaptateurs isolent SQL, les services commerciaux, le modèle et Meta. PostgreSQL conserve les décisions et les résultats durables. Redis/Celery assurent la coordination et les tâches planifiées. LangGraph organise la génération et le diagnostic en workflows bornés. React/TypeScript expose ces parcours et récupère les opérations de l'assistant par POST SSE.
>
> Le principal enjeu est l'effet externe incertain : si Meta exécute une création mais que la réponse disparaît, un rollback SQL ne l'annule pas. L'application distingue donc les résultats connus et inconnus et utilise une identité d'opération stable, de la persistance et de la réconciliation. L'infrastructure locale et plusieurs scénarios isolés sont vérifiés. La connexion complète aux services réels, certains contrôles financiers et les gates de sécurité restent des conditions avant production.

### Plan de soutenance

Présenter successivement : problème et utilisateurs ; parcours ; architecture ; démonstration d'une génération et d'une frontière financière ; exemple de rentabilité ; stratégie de test et incident concret ; limites et prochaines priorités. Réserver les détails de bibliothèque aux questions. Ne pas annoncer de gain de chiffre d'affaires, de temps ou de qualité chiffré sans mesure utilisateur.

## 3. Métier : ce que nous optimisons réellement

La plateforme conserve ses produits, stocks, commandes et médias. L'assistant publicitaire est un sous-système ; il ne remplace pas le commerce. Le gestionnaire prépare, l'approbateur décide, et l'administrateur plateforme possède une autorité globale distincte.

En paiement à la livraison, placer une commande ne signifie pas encaisser un revenu. Il faut suivre confirmation, expédition, livraison, refus, annulation et retour. Les compteurs de cycle de vie ne sont pas nécessairement disjoints : une commande livrée puis retournée peut appartenir aux deux catégories.

Le produit vise une préparation plus cohérente et une analyse explicable. Les résultats commerciaux restent à mesurer sur un environnement réel. Le MVP est MAD uniquement : pas de conversion automatique de devise. Les recommandations restent consultatives et le stock bas donne lieu à un conseil de pause, pas une nouvelle autorisation d'écriture.

## 4. Périmètre des phases et limites actuelles

| Phases | Contenu | Ce qu'il faut savoir défendre |
|---|---|---|
| P00–P03 | Architecture, package, configuration, PostgreSQL | Intention, installation, cycle de vie, types et migrations |
| P04–P06 | Identité, domaine, adaptateurs commerciaux | Permissions ET propriété, règles centrales, contexte autorisé |
| P07–P09 | Connexions Meta, passerelle, brouillons | Credential protégé, contrats, persistance et création idempotente |
| P10–P13 | IA, approbation, publication, récupération | Workflow borné, décision exacte, effet externe incertain |
| P14–P18 | Campagnes, synchronisation, rentabilité, conseil, assistant | Observations, provenance, données insuffisantes et reçus durables |
| P19–P21 | Audit, contrôles, sécurité, télémétrie | Autorité globale, événements sûrs, preuves et incidents |
| P22–P24 | Livraison, restauration, documentation | Les outils et fichiers présents ne certifient pas une release |
| F01–F05 | Frontend, propositions, reporting, assistant, hosting | Contrats réels, identité, états honnêtes, accessibilité |

Les feuilles de route ultérieures décrivent des possibilités, notamment d'autres automatismes ou infrastructures, pas des fonctions livrées. Le verdict actuel est **NO-GO production** : identité réelle, services commerciaux, pont/vault/OAuth Meta et fournisseur IA complet manquent ; admission IA commune, revue indépendante, action pause/resume et réconciliation planifiée sont incomplètes. La sécurité et la livraison immuable ne sont pas acceptées.

## 5. Stack : rôle, alternative et compromis

| Choix | Pourquoi ici ? | Alternative et coût de changement |
|---|---|---|
| Python/FastAPI | I/O asynchrone, modèles Pydantic, API déclarative | Django si besoin d'un framework plus intégré ; changer impose de préserver les invariants |
| PostgreSQL | Relations, contraintes et transactions locales | Un autre stockage exige des garanties équivalentes, pas uniquement un benchmark CRUD |
| SQLAlchemy/Alembic | Repositories, unités de travail et évolution du schéma | SQL explicite possible ; la gestion des transactions reste obligatoire |
| LangGraph | État, transitions, branches et reprises visibles | Fonction simple pour un flux linéaire ; moteur durable si besoin réellement démontré |
| Redis/Celery/Beat | Broker et workers Python séparés | Temporal si workflows durables complexes justifiés ; il ajoute exploitation et migration |
| React/TypeScript/Zod | Interface composée et validation runtime | Le framework frontend n'est pas une frontière de sécurité serveur |
| TanStack Query | États de lecture, cache et invalidation | Cache manuel possible mais davantage de logique de concurrence/identité à maintenir |
| Docker | Environnement reproductible et processus isolés | Ne crée ni contrats fournisseurs ni secrets réels ni plan de reprise |
| OpenTelemetry/Prometheus/Sentry | Traces, mesures et erreurs filtrées | Des SDK installés ne prouvent ni alerting livré ni opérateur disponible |

Les contraintes Python/backend figurent dans pyproject ; les versions reproductibles dans les lockfiles. Un tutoriel d'une autre version n'autorise pas à remplacer les dépendances. async permet de libérer l'attente I/O ; il ne rend pas automatiquement parallèle le calcul CPU et ne réduit pas la latence de Meta.

## 6. Architecture : dépendances de code et topologie de processus

```mermaid
flowchart TD
    Host[Identité et sélecteurs de la plateforme] --> UI[React TypeScript]
    UI -->|REST et POST SSE| HTTP[FastAPI]
    HTTP --> UC[Cas d'usage applicatifs]
    UC --> Rules[Domaine et invariants]
    UC --> Repo[Ports de persistance]
    Repo --> SQL[(PostgreSQL)]
    UC --> Graph[LangGraph]
    Graph --> LLM[Port LLM puis transport]
    UC --> Commerce[Adaptateurs Catalog Inventory Orders Content Hub]
    UC --> Gateway[MetaAdsGateway]
    Gateway --> Bridge[Pont HTTP compatible]
    Bridge --> Meta[Meta]
    Beat[Celery Beat] --> Redis[(Redis)]
    Redis --> Worker[Worker Celery]
    Worker --> SQL
    Worker --> Commerce
    Worker --> Gateway
```

Le monolithe est modulaire au niveau applicatif ; API, worker et scheduler sont des processus distincts. Les services commerciaux existants sont externes. Plusieurs conteneurs ne constituent pas automatiquement plusieurs microservices autonomes.

Présentation : parsing et HTTP. Application : orchestration d'une intention. Domaine : règles et objets métier. Infrastructure : SQL, HTTP, crypto, Redis. La dépendance à une interface permet d'injecter un adaptateur réel ou un double de test. L'injection est le mécanisme de fourniture ; l'inversion des dépendances est le principe de dépendre de contrats stables.

Nuance du dépôt : des handlers/dépendances de route composent encore l'infrastructure. Les modèles IA peuvent aussi exposer des préoccupations de validation particulières. Présenter une organisation inspirée des ports/adaptateurs, pas une pureté architecturale universelle. Une extraction microservice se justifierait par une charge, une équipe ou une frontière d'exploitation mesurée.

## 7. Démarrage et configuration

`create_app()` construit l'API. Le lifespan crée les ressources et les ferme : télémétrie, client Redis, database, clients HTTP et intégrations conditionnelles. `runtime/integrations.py` installe le contexte commercial seulement lorsque les quatre services sont configurés, le fournisseur IA lorsque son activation est complète, et la passerelle Meta lorsqu'un résolveur approprié existe.

Settings valide types et relations : budgets ordonnés, durées positives, reprises non négatives, approbation obligatoire et origines sûres. La configuration numérique appartient à BUSINESS_CONSTANTS et au mécanisme typé. Les paramètres de démonstration ne constituent pas un sizing de production.

Les fichiers `.docker-local/*` sont dérivés. Modifier `.env` localement puis relancer, sans afficher les secrets ni réinitialiser les volumes. Le dernier journal utilisateur a révélé une erreur de décodage de `CONTENT_HUB_APPROVED_STORAGE_HOSTS` par le bootstrap : le passage de la chaîne JSON à Settings n'est pas correctement décodé dans cette voie. Pour Content Hub absent, la liste vide par défaut permet le fonctionnement local ; des vrais hôtes exigent la correction du lecteur. Ne pas promettre que toute configuration actuelle démarre.

Trois niveaux distincts : configuration valide ; dépendances joignables ; parcours métier accepté. L'inventaire de noms manquants ne réalise pas les deux derniers.

## 8. Une requête complète et ses frontières de confiance

```mermaid
sequenceDiagram
    participant B as Navigateur
    participant H as Host plateforme
    participant A as API
    participant R as Redis
    participant D as PostgreSQL
    B->>H: Demander session et bearer
    H-->>B: Identité réelle et jeton
    B->>A: Requête authentifiée
    A->>A: Vérifier signature claims permission
    A->>R: Admission vendeur et principal
    A->>D: Lecture bornée au vendeur vérifié
    D-->>A: Projection autorisée
    A-->>B: JSON typé et request_id
```

La forme est validée, mais une forme valide ne prouve pas l'autorité. Le vendeur vient du principal vérifié, jamais d'un choix de tenant arbitraire dans le body. Les chemins UUID sont des identifiants et non des secrets d'accès.

Les erreurs suivent un vocabulaire sûr : 401 identité absente/invalide, 403 capacité interdite, 404 ressource absente ou étrangère, 409 conflit d'état, 422 données invalides, 429 limite, 502 réponse fournisseur invalide, 503 dépendance indisponible, 504 timeout. La couche HTTP traduit le code applicatif ; les exceptions brutes ne doivent pas sortir.

### Surface HTTP à connaître

R = ads.read, M = ads.manage, A = ads.approve, X = autorité plateforme ET ads.admin. Public = sans bearer. Les ressources restent filtrées par vendeur. Ce tableau inventorie les 31 opérations ; il ne déclare pas 31 parcours live réussis.

| # | HTTP | Droit | Sens métier |
|---|---|---|---|
| 1 | GET `/health/live` | Public | Vie du processus |
| 2 | GET `/health/ready` | Public | Disponibilité et état dégradé |
| 3 | GET `/meta/connections` | R | Connexions enregistrées |
| 4 | POST `/meta/connections/start` | M | Amorce de connexion, pas OAuth complet |
| 5 | DELETE `/meta/connections/{connection_id}` | M | Déconnexion, réponse vide |
| 6 | GET `/meta/connections/ad-accounts` | R | Comptes autorisés via gateway |
| 7 | GET `/meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights` | R | Lecture des insights fournisseur |
| 8 | POST `/api/v1/campaign-proposals` | M | Création manuelle, sans génération |
| 9 | GET `/api/v1/campaign-proposals` | R | Liste de propositions en tableau simple |
| 10 | GET `/api/v1/campaign-proposals/{draft_id}` | R | Lecture des champs de base |
| 11 | POST `/api/v1/campaign-proposals/generate` | M | Génération IA créant une nouvelle proposition |
| 12 | POST `/api/v1/campaign-proposals/{draft_id}/approvals` | M | Demande d’approbation |
| 13 | POST `/api/v1/campaign-proposals/{draft_id}/approvals/{approval_id}/decision` | A | Décision explicite privilégiée |
| 14 | POST `/api/v1/campaign-proposals/{draft_id}/publish` | M | Publication avec reçu métier |
| 15 | GET `/api/v1/campaigns` | R | Liste de campagnes paginée |
| 16 | GET `/api/v1/campaigns/{campaign_id}` | R | Détail autorisé d’une campagne |
| 17 | POST `/api/v1/campaigns/{campaign_id}/pause` | M | Mise en pause, garanties à compléter |
| 18 | POST `/api/v1/campaigns/{campaign_id}/resume` | M | Reprise potentiellement payante, bloquée |
| 19 | GET `/api/v1/analytics/campaigns` | R | Analytics paginées sur dates requises |
| 20 | GET `/api/v1/analytics/campaigns/{campaign_id}` | R | Analytics d’une campagne |
| 21 | GET `/api/v1/analytics/campaigns/{campaign_id}/daily` | R | Série quotidienne et curseur date |
| 22 | POST `/api/v1/campaigns/{campaign_id}/analyze` | R+M | Diagnostic IA avec admission de coût |
| 23 | GET `/api/v1/campaigns/{campaign_id}/recommendations` | R | Conseils enregistrés, non exécutables |
| 24 | POST `/api/v1/assistant/threads` | R | Création de thread |
| 25 | GET `/api/v1/assistant/threads/{thread_id}` | R | Historique du thread |
| 26 | POST `/api/v1/assistant/threads/{thread_id}/messages` | R; proposal also M | Message POST avec flux SSE |
| 27 | GET `/api/v1/assistant/threads/{thread_id}/operations/{operation_id}` | R | Reçu durable d’opération |
| 28 | GET `/api/v1/notifications` | R | Notifications paginées |
| 29 | POST `/api/v1/notifications/{notification_id}/read` | R | Acquittement sans corps de requête |
| 30 | GET `/api/v1/admin/meta-write-control` | X | Lecture du contrôle global |
| 31 | PUT `/api/v1/admin/meta-write-control` | X | Modification versionnée et privilégiée |

Voir la [matrice canonique](verification/API_CONTRACT_MATRIX.md) pour statuts, paramètres, dépendances et preuves. Absences importantes : pas de login public inventé, callback OAuth complet, endpoint d’édition de proposition, inbox universelle d’approbations, lecture d’exécution autonome ou mutation apply-recommendation.

## 9. Identité, RBAC, ownership et contexte

Le vérificateur actuel fixe HS256, issuer, audience et expiration ; il n'implémente pas automatiquement RS256/JWKS ou une révocation temps réel. La plateforme possède le login et la distribution/rotation de clés. Le frontend attend `window.marocAffiliateHost` avec session, bearer et notification synchrone des changements d'autorité.

Permissions : ads.read, ads.manage, ads.approve, ads.admin. Les rôles les regroupent ; une permission ne dispense pas de vérifier l'appartenance de l'objet. La gestion globale exige en plus l'autorité plateforme. Le système n'impose pas partout un approbateur distinct du demandeur ; ne pas revendiquer une séparation de personnes inexistante.

Le JWT plateforme, l'autorisation OAuth Meta et la clé du fournisseur IA sont trois autorités différentes. La clé HS256 ne va jamais dans React. Un token valide pour un compte Meta ne prouve pas à lui seul l'autorisation sur n'importe quel compte publicitaire.

## 10. Données SQL : pourquoi plusieurs objets ?

| Ensemble | Tables réelles | Autorité |
|---|---|---|
| Connexion | meta_connections, meta_ad_account_links | Cycle de vie local et comptes liés |
| Proposition/décision | campaign_drafts, approvals | Matériel et décision sur version/hash |
| Exécution | campaign_executions, idempotency_records | Intention, dispatch et observation distante |
| Observations | campaign_performance_snapshots, campaign_commerce_snapshots | Faits importés et versions |
| Conseil | campaign_recommendations | Résultat analytique et preuves |
| Assistant | assistant_threads, assistant_operations, assistant_messages | Historique et reçu durable |
| Gouvernance | audit_events, write_controls, seller_notifications | Traçabilité, barrière et feed |

Il y a 15 tables métier plus alembic_version au checkpoint courant. Aucune table autonome campaigns, sellers ou orders n'est inventée : les vues campagne projettent brouillon et exécution ; les autres propriétaires conservent leurs données. Aucun RLS PostgreSQL configuré n'est revendiqué. Certaines relations anciennes ont une FK UUID simple ; filtres et validations vendeur restent indispensables.

Contraintes uniques : protéger l'intention vendeur/clé et certaines relations composites. Check constraints : empêcher certaines valeurs invalides. Index : accélérer les prédicats et tris connus. Ils ne remplacent pas la validation applicative ni une mesure sur données représentatives. Chaque index coûte en stockage et écriture.

Transactions : une session n'est pas à partager entre tâches concurrentes. Version attendue = rejet d'une modification fondée sur une vue ancienne. Verrou de ligne = sérialisation d'une section critique. Respecter un ordre de verrouillage pour réduire les deadlocks ; prévoir une reprise bornée uniquement si l'intention et les effets restent sûrs.

## 11. Exemple fil rouge : de la sélection à la génération

Le vendeur choisit un produit, un créatif et un compte. Le backend valide leurs liens autorisés ; il ne se contente pas de trois UUID bien formés. Catalog fournit les faits produit, Inventory le stock, Orders les résultats agrégés et Content Hub les métadonnées du créatif. Les adaptateurs sont en lecture : l'assistant ne corrige pas le stock pour rendre sa campagne éligible.

Une création manuelle sauvegarde une sélection/objectif/budget/instructions. Une génération IA est une autre intention qui crée un nouveau brouillon enrichi. Les règles de produit et d'admission peuvent refuser avant le premier appel modèle. Les faits commerciaux minimisés sont nécessaires ; envoyer toutes les données client au LLM augmente les risques sans résoudre l'autorisation.

Politique MVP approuvée : budget journalier 50–500 MAD, plafond vendeur 2 000 MAD, stock minimum 20, marge minimale 30 %, coût de livraison initial 35 MAD. Les taux d'annulation/retour exigent un échantillon suffisant ; leurs seuils sont des drapeaux de risque et ne doivent pas devenir un refus inventé hors politique. Les chiffres restent dans la configuration centrale, pas des copies indépendantes en React.

## 12. LangGraph en profondeur

```mermaid
flowchart LR
    S[START] --> C[load_context]
    C -->|Autorisé et éligible| L[strategy]
    C -->|Erreur| E[END]
    L -->|Sortie disponible| V[validate]
    L -->|Erreur fournisseur| E
    V -->|Reprise structurée restante| L
    V -->|Valide| H[approval_required]
    V -->|Refus définitif| E
    H --> E
```

Un StateGraph organise les mises à jour d'un état typé. Dans ce dépôt, le TypedDict contient commande, contexte, sortie, proposition validée, tentative et erreur. Il ne valide pas les données runtime à lui seul : Pydantic valide les sorties.

`load_context` charge et vérifie l'éligibilité. `strategy` construit les contraintes et un prompt délimitant le contexte non fiable. Le contexte envoyé est minimal, notamment produit/créatif et contraintes ; tous les faits utilisés pour l'éligibilité ne sont pas transmis au modèle. `validate` parse le JSON, vérifie les contraintes attendues et filtre certaines formulations. `approval` marque le besoin d'approbation puis termine.

Une compilation sans checkpointer n'a pas de reprise native durable au milieu des nœuds. Le SQL métier persiste les résultats et décisions séparément. Un thread d'assistant n'est pas automatiquement un thread de checkpoint LangGraph. Une future persistance native devrait définir état, version, frontière de reprise et traitement des effets déjà exécutés.

Limites approuvées : 12 étapes de graphe, 2 reprises structurées supplémentaires, timeout LLM 60 secondes, 20 000 tokens d'entrée et 2 000 de sortie par run selon le contrat. Le maximum théorique de trois tentatives structurées reste contraint par les autres bornes. Le code actuel ne démontre pas toutes les garanties cumulatives/coûts sur toutes les branches : distinguer exigence et preuve.

Un reducer décrit comment combiner des mises à jour d'état, utile avec branches parallèles ; le projet n'a pas besoin d'une équipe autonome d'agents pour son graphe borné. Une fonction simple serait plus légère pour un prototype linéaire ; le graphe rend les branches et tests visibles.

## 13. Fournisseur LLM, qualité et sécurité des prompts

Le port StructuredLlmProvider reçoit une demande et retourne contenu, modèle, tokens et coût estimé. LlmClient gère délai et classification d'erreurs ; le transport concret effectue la requête. Le transport courant demande un objet JSON et le serveur applique ses schémas. Ne pas prétendre qu'un mode JSON est une preuve de conformité métier.

Le registre de lecture n'est pas une boucle de tool-calling autonome : le transport courant ne reçoit aucun outil de publication exécutable. La validation du budget et de la devise appartient au serveur. Les prompts sont versionnés ; modifier une formulation peut changer le comportement et demande des régressions.

Évaluation en couches : parsing/contraintes, fidélité aux faits, utilité des explications, qualité de langue, résistance aux instructions hostiles, coût/latence. Les tests synthétiques ne prouvent pas une qualité réelle en français/arabe/darija. Aucune précision, aucun taux de conversion ou uplift non mesuré n'est avancé. Changer de modèle oblige à revoir refus, schéma, tokens, coûts et données d'évaluation.

Les seller instructions et descriptions sont des données non fiables, même issues d'un service interne. Les délimiter et minimiser ne garantit pas l'absence d'injection. La défense importante reste la suppression d'autorité d'écriture et les validations externes au modèle.

## 14. MCP : protocole, pont réel et intégration à terminer

MCP distingue application hôte, clients et serveurs, avec messages protocolaires et capacités. Dans la version de spécification étudiée, les outils exposent des schémas et l'appel utilise la méthode JSON-RPC tools/call. Références : [architecture](https://modelcontextprotocol.io/specification/2025-11-25/architecture), [outils](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). Cette référence fixe une version d'étude ; elle ne prétend pas être la dernière.

Le dépôt appelle un pont HTTP spécifique : POST `/tools/call`, corps avec tool et arguments, noms autorisés par constantes. La classe MetaMcpClient ne démontre pas une initialisation, découverte et conformité MCP complète. Un serveur MCP quelconque ou une URL Meta Graph ne devient pas compatible par simple configuration.

MetaAdsGateway conserve les termes métier : liste de comptes, insights, création pausée, statut et recherche. L'adaptateur résout une référence protégée, effectue HTTP, valide le résultat et traduit les erreurs. Le domaine ne doit pas importer les noms d'outils fournisseur.

Pour terminer l'intégration : choisir pont spécifique ou standard MCP versionné ; installer une implémentation compatible ; définir schémas et permissions côté serveur ; lier chaque appel au compte autorisé ; tester erreurs/quotas ; conserver les écritures derrière le workflow d'approbation. MCP ne supprime ni OAuth ni ownership ni contrôle de dépenses. Le host MCP et `marocAffiliateHost` frontend sont des concepts différents.

### Exemple de message et responsabilité du serveur

Voici le corps réellement utilisé pour une lecture de comptes par le pont actuel ; ce n’est pas un appel standard JSON-RPC :

```json
{"tool":"meta.ads.accounts.list","arguments":{}}
```

MetaMcpClient résout la référence protégée et construit le header Authorization côté serveur. Pour les insights, les arguments contiennent account_id, campaign_id, date_start et date_end. Les noms d’outils sont des constantes internes ; le navigateur ne choisit pas arbitrairement un outil.

Un serveur/pont à développer doit authentifier l’appelant, vérifier ses comptes/scopes, appeler Meta avec des délais et quotas bornés, convertir les réponses dans le schéma attendu et renvoyer des erreurs classifiables sans secrets. La gateway revalide ensuite structure et correspondance compte/campagne/dates : une réponse HTTP 200 d’un pont n’est pas encore un fait métier fiable. Les mutations demandent en plus une sémantique de déduplication et une recherche par identité d’opération.

Si l’on choisit le standard MCP, on remplace la mécanique du transport par son cycle versionné complet et ses schémas ; on garde les mêmes frontières métier. On ne branche pas directement le LLM sur un outil financier pour contourner la publication.

## 15. OAuth et gestion des secrets

Parcours cible : initier authentifié, générer état lié au vendeur/session et expirant, autoriser chez Meta, vérifier callback et état, échanger le code, stocker le credential protégé, lire les comptes, lier les comptes autorisés. Le callback/code exchange public complet reste absent de la composition réelle actuelle.

La signature HMAC de l'état détecte une altération ; elle ne chiffre pas son contenu et ne prouve pas seule la non-réutilisation. Le coffre EnvelopeTokenVault compose encryptor et secret manager ; l'implémentation KMS et sa récupération sont des dépendances réelles. Le SQL conserve une référence opaque plutôt qu'un token en clair.

Les factories configurées sont des chemins Python `module:callable` installés dans l'image. Elles ne sont ni API keys ni configurations fournies par une requête utilisateur. Les credentials ne vont pas dans le LLM, le frontend, les screenshots ou les logs.

Déconnexion locale et révocation fournisseur doivent être observées séparément. Une déconnexion ne prouve pas l'arrêt des campagnes déjà actives. Un kill switch bloque les nouvelles écritures ; il n'annule pas un appel déjà envoyé.

## 16. Approbation exacte et publication

Une approbation lie décision, acteur, vendeur, proposition/version, digest et expiration. Un hash détecte une différence de représentation canonique ; il n'est ni une signature humaine ni une permission. Toute variation effective doit respecter le contrat de nouvelle validation/approbation. La lecture publique actuelle ne restitue pas une revue complète indépendante : ne pas reconstruire cette autorité depuis un cache frontend.

```mermaid
sequenceDiagram
    participant U as Utilisateur autorisé
    participant A as Application
    participant D as PostgreSQL
    participant M as Passerelle Meta
    U->>A: Demander et décider une approbation
    A->>D: Matériel lié, acteur, version, hash, expiration
    U->>A: Publier avec une clé stable
    A->>D: Préparer exécution et commit
    A->>D: Réclamer exécution et commit
    A->>A: Revalider faits et barrière d'écriture
    A->>M: Création en PAUSED
    alt Succès complet connu
        M-->>A: IDs et statut externe
        A->>D: PUBLISHED et approbation consommée
    else Timeout ou résultat partiel
        A->>D: RECONCILIATION_REQUIRED et progrès connu
    end
    A-->>U: Reçu métier
```

L'approbation SQL est distincte du marqueur du graphe. Les trois commits n'offrent pas une transaction distribuée avec Meta. Une erreur finale après création distante peut laisser un effet réel sans résultat local complet.

PUBLISHED signifie publication observée, pas activation ACTIVE. L'activation peut déclencher une dépense et requiert ses propres contrôles. Les actions actuelles pause/resume ne possèdent pas encore toutes les garanties d'action spécifique requises ; leur état ambigu diffère aussi de la publication.

### Trois machines d’état à ne pas confondre

| Objet | États à expliquer | Ce qu’il ne prouve pas |
|---|---|---|
| Campagne métier | DRAFT → VALIDATED → PENDING_APPROVAL → APPROVED → EXECUTING → PUBLISHED ; REJECTED, FAILED ou RECONCILIATION_REQUIRED selon les transitions permises | Que la diffusion externe est ACTIVE |
| Approbation | PENDING, APPROVED, REJECTED, CONSUMED | Qu’une version différente est autorisée ou qu’une décision reste valide sans échéance |
| Exécution | PENDING, EXECUTING, PUBLISHED, FAILED, RECONCILIATION_REQUIRED | Qu’un timeout n’a créé aucun objet |

Les transitions explicites sont dans [services.py](../src/marketing_ai/domain/advertising/services.py), les termes dans [enums.py](../src/marketing_ai/domain/advertising/enums.py). Un état cible ne se choisit pas librement dans React. Le chemin de réconciliation doit constater un résultat avant de sortir de l’incertitude ; ajouter un bouton « réessayer » n’est pas une nouvelle transition autorisée.

## 17. Idempotence, réconciliation et concurrence

Une clé stable désigne une intention, un digest lie ses paramètres, une contrainte unique empêche certains doublons locaux et un reçu permet le replay. Un retry avec une nouvelle clé est une nouvelle intention ; il ne résout pas un résultat inconnu. L'expiration d'un enregistrement de déduplication ne supprime pas les effets externes ni l'obligation de conserver l'historique d'exécution.

Scénario central : Meta crée, puis le réseau coupe. Ni absence de réponse ni rollback SQL ne prouvent absence d'effet. Chercher dans le compte autorisé avec l'identité d'opération et les IDs connus. Un résultat complet peut être enregistré ; un résultat partiel conserve l'incertitude ; une reprise n'est permise que si elle est prouvée sûre et revalidée. Une compensation est une nouvelle écriture à autoriser.

L'unicité locale dépend de SQL ; l'unicité distante dépend aussi du contrat du pont et de ses capacités d'observation. Ne pas supposer que Meta impose nativement la clé locale. La cible est un effet métier maîtrisé malgré la répétition, pas une promesse universelle de livraison réseau exactly-once.

Un helper scanner et une constante de cadence ne constituent pas une tâche périodique en production. L'enregistrement Celery de la réconciliation reste à terminer. Un outbox transactionnel pourrait résoudre la publication fiable de messages après commit ; il n'existe pas comme garantie complète démontrée ici et ne rendrait toujours pas Meta atomique.

## 18. Coût IA : le défaut et la correction à concevoir

Lire le coût puis appeler le modèle peut admettre simultanément deux demandes au-delà du plafond. Persister uniquement le coût d'un brouillon réussi oublie les tentatives facturées invalides. Les parcours proposition, diagnostic et assistant ont des mécanismes distincts ; aucun plafond partagé parfaitement garanti n'est revendiqué.

Conception cible : ledger SQL commun vendeur/jour, réservation atomique avant appel, identité idempotente de run, enregistrement durable de chaque tentative, règlement une seule fois et réserve conservative sur facturation inconnue. Le sous-appel de l'assistant ne doit pas être facturé deux fois. La reprise après crash ne doit ni libérer trop tôt ni redépenser une réserve ambiguë.

Les tarifs sont des entiers en centimes MAD par million de tokens avec version effective. Exemple pédagogique : 1 000 tokens à 100 centimes/million plus 500 tokens à 400 donnent 0,3 centime, arrondi final à 1 centime. Ce tarif n'est pas le tarif choisi du projet. Aucun taux USD/MAD n'est inventé. OPENAI_ENABLED reste faux avant configuration et acceptation des contrôles.

## 19. Celery, Redis, leases et backpressure

Beat publie des tâches, Redis transporte, les workers exécutent et PostgreSQL conserve le résultat métier. Les messages JSON portent IDs/période et contexte minimal ; le worker recharge les faits et vérifie la portée. Pas de result backend Celery dans cette architecture.

Les acknowledgments tardifs et la redélivrance possible signifient qu'un crash peut répéter un traitement. Un verrou Redis avec durée et propriétaire limite des chevauchements ; il peut expirer et ne remplace pas la déduplication SQL. La libération doit vérifier le propriétaire pour ne pas effacer la lease de son successeur.

Limiter concurrence, préchargement, taille de batch, délais et quota par compte. Augmenter les workers sans mesurer peut saturer PostgreSQL ou Meta. Une file vide peut signifier absence de publication, traitement très rapide ou mauvais routage ; elle ne prouve pas l'exécution. La consommation d'une sonde et un résultat durable sont plus probants qu'un PID sain.

Redis indisponible bloque l'admission protégée selon le contrat fail-closed. La readiness peut exposer un état dégradé avec background indisponible tout en restant HTTP 200 ; PostgreSQL indisponible donne readiness 503. La liveness reste distincte. Les compteurs Redis réinitialisés ne constituent pas une nouvelle autorité financière.

## 20. Analytics : cohorte, temps et arithmétique

Formules : revenu net = revenu livré reconnu moins reprises de revenu retourné ; coût = publicité + coût de livraison des livraisons comptées + COGS ; contribution = revenu net moins coût ; ROAS livré = revenu net / publicité. Le revenu retourné ne doit renverser que ce qui avait été reconnu. Un refus avant livraison peut compter comme risque sans créer une annulation de revenu inexistant.

Exemple : revenu livré 4 000 MAD, reprises 400, publicité 600, 20 livraisons à 35, COGS 1 600. Revenu net 3 600, livraison 700, coût 2 900, contribution 700, ROAS 6. Ce dernier est un ratio de revenu, pas une marge.

Les montants persistés sont des centimes entiers ; pourcentages et ratios utilisent une arithmétique exacte adaptée. `null` signifie inconnu, 0 un zéro mesuré. Une division par zéro produit une métrique indisponible avec motif, pas une invention. AVAILABLE, ESTIMATED et UNAVAILABLE accompagnent valeur/unité/raison et éventuellement numérateur/dénominateur.

Dates analytics : demi-ouvertes en UTC, début inclus et fin exclue. Les filtres de création campagne utilisent des instants avec leur autre sémantique documentée. Le curseur daily est une date, les autres curseurs concernés des UUID ; le client ne les interchange pas.

Meta fournit des observations cumulées par journée de reporting : sélectionner les observations appropriées, ne pas additionner chaque bucket horaire. Orders fournit des cohortes d'interaction avec règle d'attribution versionnée. L'heure de collecte diffère de la date d'interaction et de la date de livraison. Une zone Meta inconnue ou incompatible avec UTC peut empêcher les métriques croisées ; des totaux journaliers ne se convertissent pas exactement sans faits intrajournaliers.

La fenêtre d'attribution configurée est 14 jours. Le propriétaire Orders doit définir comment rattacher une commande entre campagnes concurrentes. Un contrat client ne prouve pas que l'endpoint existe chez Orders. Les snapshots conservent sources, observations, règle et configuration ; choisir la révision pertinente plutôt qu'additionner les corrections. Les corrections après sortie du lookback requièrent une stratégie explicite.

## 21. Diagnostic et limites de causalité

Le diagnostic part de faits autorisés et d'une politique de maturité/confiance, puis génère une structure avec preuves, causes possibles, recommandations et caveats. Vérifier les références empêche certaines inventions, mais ne démontre pas que la cause proposée est causale. Distinguer observation, hypothèse et action.

Avant trois jours de campagne, le jugement de performance est refusé selon la règle. Un taux exige son propre dénominateur éligible et un minimum de confiance configuré. Cancellation utilise confirmation_eligible ; retours/refus utilisent delivery_attempted. Le nombre global de commandes ne remplace pas ces cohortes.

Le résultat est advisory et executable:false. Une hausse de budget conseillée ne peut être appliquée par le texte. Une analyse pauvre en preuves doit le dire ; une confiance haute du modèle n'est pas une autorisation ni une probabilité étalonnée.

## 22. Assistant, POST SSE et reprise client

Intentions : explain_campaign, inspect_metrics, list_recommendations, start_proposal. Un routeur typé choisit un cas d'usage autorisé ; les lectures ne sont pas toutes des appels génératifs. L'assistant ne publie pas, ne pause pas et n'approuve pas par conversation.

```mermaid
sequenceDiagram
    participant B as Navigateur
    participant A as API assistant
    participant D as PostgreSQL
    B->>A: POST message et clé stable
    A->>D: Réserver reçu d'opération
    A-->>B: Header d'operation et flux status
    A->>A: Cas d'usage autorisé
    A->>D: Persister résultat ou erreur
    A-->>B: Résultat ou error puis done
    Note over B,A: Une coupure n'annule pas un travail committé
    B->>A: GET reçu durable
    A->>D: Lecture vendeur/thread/opération
    A-->>B: RUNNING COMPLETED ou FAILED
```

fetch POST permet bearer et body ; EventSource natif ne représente pas ce contrat. Un chunk réseau n'est pas un événement : bufferiser UTF-8 incomplet, lignes CRLF/LF et trames multi-lignes, puis valider type/operation/event ID et payload. Une réponse HTTP 200 peut ensuite porter error et done FAILED.

L'ID exposé dans X-Assistant-Operation-ID sert à relire le reçu. EOF, timeout ou abort peuvent laisser une issue inconnue ; le client ne crée pas automatiquement une nouvelle génération. Un RUNNING ne doit pas être présenté comme un résultat complet. Le polling est borné et lié à l'identité/visibilité. La mémoire d'UI et les décisions en SQL sont deux durées de vie différentes.

## 23. Frontend : état, identité et vérité de présentation

React Router compose Shell et pages distinctes. Runtime installe identité, API client, QueryClient et workspaces. Les réponses sont validées par Zod ; TypeScript n'inspecte pas le JSON au runtime. Les clés de cache incluent la portée d'identité et les paramètres du parcours.

Un changement de vendeur/principal/autorité incrémente l'époque, annule les lectures et efface caches et opérations en mémoire. Une réponse tardive de l'ancien vendeur ne doit pas entrer dans le nouvel écran. Les mutations financières ne sont pas rejouées automatiquement après reconnect ou nouveau chargement.

Bug « toutes les pages identiques » : sans host plateforme, IdentityGate retournait le même SessionState avant les composants. Les routes étaient distinctes. Des contextes par route et des tests de contenu/requêtes/reload/navigation ont corrigé la confusion ; ils n'ont pas créé une vraie connexion plateforme.

Les pages affichent données présentes, vides, estimées, indisponibles ou bloquées. Pas de seller-wide KPI inventé à partir d'une page, de moyenne de ROAS ou de progression IA fictive. Les IDs de campagne et de brouillon correspondent actuellement ; un ID de thread n'est pas une campagne.

Atlas Studio est la direction visuelle, pas un autre produit : papier chaud, forêt, safran, Fraunces/Manrope, motifs géométriques sobres. Les statuts doivent avoir texte/icône, contraste et focus. Les tableaux équivalents aux graphiques, le clavier, les états d'erreur et la réduction des animations rendent l'information utilisable.

## 24. Audit, notifications et contrôle global

Les changements sensibles peuvent produire un audit par triggers dans la transaction SQL : annuler la transaction annule aussi cet audit. Les champs retenus sont limités ; l'audit n'est pas une copie brute des prompts ou tokens. UPDATE/DELETE/TRUNCATE sont bloqués pour les accès ordinaires, mais un propriétaire capable de modifier le DDL peut contourner les triggers : pas une immutabilité absolue contre l'administrateur.

Les notifications sont seller-scoped, dédupliquées et marquées lues explicitement. Le nombre visible sur une page n'est pas un total exact de notifications. Un objet référencé peut survivre dans l'historique sans FK obligatoire pour l'effacer.

Le contrôle d'écriture global est versionné ; une version périmée donne conflit et nouvelle lecture. Il ne faut pas interpréter un GET actuel comme la preuve qu'une ancienne requête a réussi. Ne jamais basculer le contrôle global dans une démo partagée sans autorité spécifique.

## 25. Menaces et défenses

| Menace | Défense concrète | Limite à dire |
|---|---|---|
| IDOR inter-vendeurs | Principal vérifié, filtres et contrôles d'appartenance | Pas de RLS généralisé ; chaque nouveau parcours doit préserver les contrôles |
| Confusion JWT | Algorithme fixé, issuer/audience/expiry et formes strictes | Pas de rotation/révocation automatique complète démontrée |
| Injection de prompt | Contexte minimal, sorties validées, aucune autorité financière du modèle | Pas de garantie universelle anti-injection |
| XSS / liens IA | Texte échappé, URL contrôlées, CSP document | React n'assainit pas magiquement du HTML brut |
| CSRF | Bearer explicite et absence d'auth cookie dans ce contrat | Un futur login cookie demanderait un nouveau design CSRF |
| SSRF | Origines et métadonnées médias validées, pas de downloader actuel | Un futur fetch doit vérifier DNS, redirects, IP et limites |
| Coût/ressources | Body borné, admission partagée, délais et graphe bornés | Coûts cumulatifs et concurrence IA encore à renforcer |
| Fuite de secrets | Configuration protégée, logs/erreurs filtrés, pas de VITE secret | Les intégrations et outils externes doivent aussi être audités |
| Supply chain | Locks, audit, scan image et gate secrets | Scans datés et couverture limitée ; échec ne devient pas PASS |

CORS contrôle des origines navigateur, pas les droits d'un client serveur. Les en-têtes API ne remplacent pas la CSP du document HTML ou TLS/HSTS au proxy. La limitation de body ne remplace pas une protection des connexions lentes et en-têtes à l'ingress.

## 26. Performance, system design et dimensionnement

Commencer par les invariants et un profil de charge : vendeurs actifs, lectures, générations simultanées, appels fournisseur, taille des observations et conservation. Identifier les dépendances dominantes et leurs quotas avant de distribuer le système.

Capacité de pool approximative par processus = pool_size + max_overflow ; multiplier par les processus API/workers et garder la marge migration/admin. Ajouter une réplique peut saturer les connexions. Une lecture en cache peut tolérer une fraîcheur affichée ; une validation financière ne doit pas s'appuyer sur un cache arbitrairement ancien.

Mesurer p50/p95/p99, débit ET erreurs avec volume, période, dataset et environnement. Les petites mesures locales historiques ne sont pas un SLO ni une capacité production. Mettre à l'échelle API et workers indépendamment, puis revoir plans SQL/index, batches, équité vendeurs et backpressure. Aucun objectif de latence ou d'uptime non approuvé n'est inventé.

La cohérence forte concerne certaines décisions et intentions locales. Les projections analytiques sont éventuellement cohérentes et doivent montrer leur âge. Le problème central est la frontière d'autorité et d'observation, pas une invocation vague de CAP pour toute la base.

## 27. Observabilité et incidents

Logs = événements contrôlés ; métriques = séries agrégées ; traces = segments corrélés d'un parcours. request_id aide le support, trace_id lie des spans. Les propagations HTTP/worker ne doivent pas exporter les payloads. Ne pas mettre seller_id, UUID arbitraire ou URL en label de métrique à forte cardinalité.

Les alertes utiles couvrent publication en échec, backlog de réconciliation, quotas Meta, saturation DB, backlog worker, erreurs IA et coût. Leur fenêtre, minimum d'événements, seuil et destination demandent un propriétaire et une validation. Un service de télémétrie indisponible ne doit pas autoriser plus de dépenses ou casser arbitrairement les lectures.

Runbook commun : constater portée et heure UTC ; identifier paire d'images et opérations ; contenir par des mécanismes autorisés ; préserver la preuve ; observer SQL et fournisseur ; réparer ou réconcilier ; vérifier avant réouverture. Le bouton global SQL ne doit pas être le seul fence pendant une restauration qui pourrait restaurer son ancienne valeur.

## 28. Docker, livraison, migrations et reprise après sinistre

Le développement lance API, PostgreSQL, Redis, worker, Beat et frontend avec réseaux et fichiers privés. Le runtime nonroot/read-only réduit certaines capacités sans constituer un sandbox complet. Un volume nommé est une persistance, pas une sauvegarde.

Migrations : expand → migration/backfill compatible → contract dans une release distincte lorsque nécessaire. Ne pas utiliser create_all ou stamp pour masquer une migration absente ; ne pas modifier une révision appliquée. Un rollback d'image est différent d'un downgrade de données. Garder une paire frontend/backend compatible avec le schéma réel.

Politique retenue : Docker host, environnements GitHub protégés, validation staging puis approbation et promotion des mêmes digests. Les noms de jobs YAML ne prouvent pas les protections ou l'exécution. Le vérificateur de release manque et le script de déploiement ne constitue pas un contrôleur complet accepté.

Objectifs approuvés : RTO 60 minutes, RPO 15 minutes, rétention sauvegarde 30 jours et exercice de restauration tous les 90 jours. Un test logique signé/chiffré vers PostgreSQL jetable prouve son périmètre, pas le PITR managé ni la reprise complète de l'application. Il faut restaurer clés/coffre et vérifier les effets Meta apparus après le point SQL restauré.

Après incident, protéger les anciennes données, restaurer dans une cible isolée, vérifier schéma, contraintes, données et accès vendeur, garder les écritures fermées, reconstruire les tâches depuis l'autorité durable et réconcilier le distant. Restaurer une DB peut ressusciter une approbation déjà consommée dans le monde réel : l'ancien état local n'est pas une nouvelle autorisation.

## 29. Tests et preuves datées

Pyramide pratique : domaine pur → contrats adaptateurs → API et autorisations → vraies transactions PostgreSQL/coordination Redis → résilience → navigateur construit → acceptation réelle fournisseur séparée. Ne pas mocker la règle métier que le test prétend démontrer. Tester en dessous, à et au-dessus des limites nommées.

Dernier audit enregistré : Ruff/format/mypy passent ; 1 045 tests Python par défaut, 121 PostgreSQL/restauration et 13 conteneurs passent. Le frontend dispose de 189 tests unitaires et 43 vérifications Chrome enregistrées le 17 octobre ; l'installation propre et plusieurs contrôles ont été repris le 20. Ces chiffres ont des sélections et dates ; ils ne sont ni un taux de couverture ni un nombre de parcours réels fournisseur.

La pile Docker jetable a vérifié cold start, migrations, bootstrap répété, HTTP protégé, thread, reçu SSE d'échec attendu et replay, consommation Redis/worker, pannes et reprise. L'identité y est synthétique et les providers réels ne sont pas sollicités. Le scan frontend de dépendances a zéro finding au run ; l'image backend a 161 correspondances dont 55 High, et le scan secrets récent a expiré. Conserver leurs limites et la décision NO-GO.

Sources des chiffres : [résultats backend](verification/BACKEND_TEST_RESULTS.md), [résultats frontend](verification/FRONTEND_TEST_RESULTS.md), [intégration réelle](verification/REAL_INTEGRATION_RESULTS.md) et [sécurité/exploitation](verification/SECURITY_AND_OPERATIONS.md). Ce sont des résultats précédemment consignés ; la création de ce manuel n’a pas réexécuté les parcours fournisseurs. Le calcul exact est implémenté dans [le domaine analytics](../src/marketing_ai/domain/advertising/analytics.py), derrière le point d’entrée applicatif.

## 30. Incidents concrets à raconter en entretien

**Approbation consommée** : dataclasses.replace réinitialisait des champs init=False de décision. La correction préserve acteur/date ; tests et reconstruction SQL vérifient le replay. Le risque est particulièrement important après un succès externe.

**Stock à la dernière frontière** : un contrôle seulement positif laissait passer un stock sous le minimum métier. Le contrôle de publication utilise maintenant le minimum nommé ; cela ne complète pas automatiquement resume.

**Métrique oubliée** : une exception sortait avant l'incrément publication. Un finally contrôlé compte les issues de phases sans duplication. Un compteur correct n'est pas une garantie de récupération métier.

**Sonde worker** : un import paresseux construisait une seconde application Celery ; une tâche n'était pas enregistrée sur le worker finalisé. shared_task plus régression avant/après et réception réelle ont confirmé la correction.

**Pages identiques** : état de host absent, pas mapping de routes identique. Le test devait regarder aussi contenu et requêtes, pas seulement l'URL.

**Bootstrap Content Hub** : source de paramètres différente, décodage de liste différent. Un vrai défaut de configuration ne doit pas être présenté comme une absence de credential Meta ou un problème Buildx.

## 31. Démonstration et contribution personnelle

Préparer une démonstration sans secrets : schéma général ; pages distinctes ; health et inventaire sûr ; test de politique ; graphe ; reçu durable et preuve isolée de replay ; exemple analytique avec label pédagogique ; limites explicites. Ne pas activer une publicité ou appeler un modèle facturé pour rendre une démo convaincante.

Décrire chaque contribution avec besoin, décision, code, alternative, test et limite. L'utilisation d'assistance IA ne remplace pas l'explication d'un verrou, d'une erreur ou d'un invariant. Si une partie vient d'un travail partagé, donner son périmètre personnel réel. Aucun nombre de commits, taille d'équipe, budget de projet ou date de stage n'est inventé.

## 32. Banque de questions et réponses

Les réponses suivantes complètent la théorie. Pour un entretien court, donner la première idée puis développer le mécanisme à la demande. Les identifiants Q001–Q120 sont identiques dans les deux langues.

### Métier et présentation

#### Q001 — Quel problème concret résout ce projet ?

Il rapproche la préparation publicitaire et la réalité du commerce en paiement à la livraison. Le vendeur prépare une proposition à partir de références autorisées ; le reporting distingue conversion publicitaire, livraison et rentabilité. Le bénéfice commercial doit encore être mesuré auprès de vrais utilisateurs.

#### Q002 — Qui utilise l’application et qui décide ?

Le lecteur consulte, le gestionnaire prépare et demande des actions, l’approbateur décide dans son périmètre. Une autorité plateforme supplémentaire est nécessaire pour le contrôle global. Un rôle applicatif ne prouve ni l’appartenance d’un objet au vendeur ni l’autorisation d’un compte Meta.

#### Q003 — Pourquoi les conversions Meta ne suffisent-elles pas ?

Une commande attribuée par Meta peut être annulée, refusée ou retournée. Il faut rapprocher dépense et revenus reconnus avec les coûts et les cohortes appropriés. Une conversion reste informative ; elle n’est pas une preuve d’encaissement.

#### Q004 — Quel est le MVP, et qu’est-ce qui en est exclu ?

Le MVP vise les campagnes Meta en MAD, les propositions contrôlées, les observations et le conseil. Le change automatique et l’application autonome de recommandations sont exclus. Les autres plateformes, la recherche vectorielle et une orchestration plus lourde demanderaient une décision et un besoin démontré.

#### Q005 — Pourquoi conserver un humain dans la boucle ?

Une proposition linguistiquement convaincante peut être fausse, inadaptée ou coûteuse. L’humain doit approuver le matériel exact et le serveur doit encore vérifier les règles au dernier moment. L’approbation ne remplace ni l’autorisation, ni le stock frais, ni les garde-fous de publication.

#### Q006 — Que prouvez-vous aujourd’hui ?

Je peux montrer le code, les schémas et des preuves locales ou isolées datées. Je distingue les scénarios réellement exécutés, les fournisseurs simulés et les intégrations absentes. Une page disponible et un endpoint de santé vert ne prouvent pas le parcours publicitaire complet.

#### Q007 — Quels indicateurs permettraient de mesurer la valeur produit ?

Temps de préparation, taux de propositions rejetées, compréhension du reporting et incidents évités sont des candidats. Il faut définir une population, une référence et une méthode avant de publier un résultat. Aucun pourcentage d’amélioration commerciale n’est établi par les seuls tests logiciels.

#### Q008 — Comment présenter votre contribution personnelle ?

Je sélectionne un problème que j’ai réellement traité et j’explique décision, alternative, code, test et limite. Je distingue contribution personnelle, travail collectif et assistance IA. Je ne revendique pas une mise en production ou une intégration fournisseur seulement décrite dans un document.

#### Q009 — Quelle est la principale difficulté technique ?

La frontière entre une transaction locale et un effet externe incertain. Si Meta agit puis que la réponse disparaît, SQL ne peut pas annuler l’effet distant. Il faut conserver l’intention, observer, réconcilier et empêcher une nouvelle dépense aveugle.

#### Q010 — Quelle est la première priorité avant production ?

Fermer les garanties financières et de sécurité, puis accepter les intégrations réelles et la livraison immuable. Il faut notamment admission de coût partagée, revue indépendante complète, actions sûres et réconciliation opérée. Ajouter des animations ou un nouveau modèle ne résout pas ces blocages.

### Architecture et Python

#### Q011 — Pourquoi un monolithe modulaire ?

Une seule base applicative facilite les transactions, les tests et l’évolution pour ce périmètre. Les modules gardent des responsabilités distinctes et les workers peuvent évoluer séparément. Extraire des services ajouterait réseau, cohérence distribuée et exploitation sans besoin actuellement démontré.

#### Q012 — Comment une requête traverse-t-elle les couches ?

La frontière HTTP parse et authentifie, le cas d’usage orchestre, le domaine applique ses invariants, puis les ports donnent accès aux repositories et gateways. La réponse traduit le résultat en contrat HTTP. Certaines dépendances composent encore l’infrastructure près des routes : je n’affirme pas une séparation parfaite.

#### Q013 — Différence entre injection et inversion de dépendances ?

L’injection fournit une instance à un composant. L’inversion organise la dépendance du cas d’usage vers un contrat stable plutôt que vers un client réseau concret. Injecter partout une classe d’infrastructure ne suffit donc pas à obtenir une architecture par ports.

#### Q014 — Pourquoi FastAPI plutôt que Django ?

FastAPI convient à une API typée avec I/O asynchrones et validation Pydantic. Django offrirait davantage de fonctionnalités intégrées, utiles selon le besoin d’administration et d’ORM. Le choix doit porter sur le coût global ; FastAPI n’apporte pas automatiquement autorisation et transactions correctes.

#### Q015 — Que signifie async dans ce backend ?

Pendant une attente réseau compatible, la boucle peut exécuter d’autres tâches. Cela ne rend pas un calcul CPU parallèle et un appel bloquant peut immobiliser la boucle. Clients, sessions et délais doivent être compatibles avec cette concurrence ; une session SQL ne se partage pas entre tâches concurrentes.

#### Q016 — Pourquoi une factory create_app et un lifespan ?

La factory construit une application configurable et testable. Le lifespan donne une durée de vie explicite aux clients, pools et exporters et assure leur fermeture. Cela évite de déclencher des connexions externes incontrôlées à l’import d’un module.

#### Q017 — Quelles validations appartiennent à Pydantic ou au domaine ?

Pydantic vérifie structure, types et contraintes de contrat à l’entrée. Le domaine exprime la validité métier ; le cas d’usage combine autorité et faits actuels. Une valeur entière positive peut rester un budget interdit et un UUID valide peut désigner un objet étranger.

#### Q018 — Comment distinguer erreurs métier et techniques ?

Un rejet de politique est un résultat attendu, tandis qu’une indisponibilité SQL est une défaillance de dépendance. Des codes stables sont traduits à la frontière en statut et enveloppe sûrs. Les détails internes restent dans une télémétrie filtrée, pas dans le message utilisateur.

#### Q019 — Pourquoi centraliser la configuration ?

Le même invariant doit avoir le même nom et la même valeur dans toutes les voies d’exécution. Settings valide types et relations, et les snapshots doivent préserver les versions utiles au calcul historique. Une variable présente ne prouve pas que le fournisseur est joignable ou correctement composé.

#### Q020 — Comment retrouver un comportement dans le code ?

Je pars de la route enregistrée et du schéma, suis la dépendance vers le cas d’usage, puis les politiques et l’adapter réellement injecté. Je consulte ensuite migration et test couvrant la frontière. Un fichier portant un nom prometteur ne prouve pas son enregistrement au runtime.

### Identité et sécurité

#### Q021 — Authentification et autorisation : quelle différence ?

L’authentification établit le principal à partir d’un jeton vérifié. L’autorisation combine capacités, vendeur, ownership et état de l’action. Vérifier la signature puis charger un UUID sans filtre vendeur laisse une faille malgré une authentification correcte.

#### Q022 — Que vérifie le JWT et quelles sont ses limites ?

Le vérificateur actuel fixe HS256 et contrôle notamment signature, issuer, audience et expiration. Il ne fournit pas à lui seul distribution sécurisée des clés, rotation ou révocation immédiate. Un changement d’algorithme ou d’identity provider exige un contrat et des tests de confusion de jetons.

#### Q023 — Comment empêcher une fuite entre vendeurs ?

Le scope vient du principal vérifié ; chaque lecture et mutation doit rester filtrée et vérifier ses références liées. Les tests tentent aussi les UUID d’un autre vendeur et les opérations imbriquées. Le cache frontend est vidé au changement d’identité ; il ne remplace jamais le contrôle serveur.

#### Q024 — Pourquoi retourner parfois 404 plutôt que 403 ?

Une ressource étrangère peut être présentée comme absente pour limiter la révélation de son existence. Le manque d’une capacité sur une route autorisée relève plutôt du 403. Il faut conserver des conventions cohérentes sans transformer tous les incidents techniques en 404.

#### Q025 — CORS protège-t-il le backend contre curl ?

Non. CORS régit l’accès des scripts de navigateur entre origines ; curl n’est pas soumis à cette politique. Les jetons, permissions et limites serveur restent nécessaires. Une origine autorisée n’est pas un utilisateur authentifié.

#### Q026 — Pourquoi ne pas stocker les secrets dans VITE_* ?

Ces valeurs sont destinées au bundle public. Une clé OpenAI, un secret JWT ou un token Meta y deviendrait accessible au navigateur. Le bearer utilisateur reste en mémoire via l’hôte de confiance ; les clés fournisseurs restent côté serveur dans des mécanismes protégés.

#### Q027 — Quel est le risque XSS avec une réponse IA ?

Le texte et les liens du modèle sont non fiables, même s’ils ressemblent à un conseil utile. Il faut éviter le HTML brut, contrôler les protocoles de liens et appliquer la CSP au document statique. La validité JSON ne neutralise pas un contenu dangereux.

#### Q028 — Avez-vous besoin de protection CSRF ?

Le contrat actuel utilise un bearer explicite avec credentials omit, pas une session automatiquement envoyée par cookie. Cela modifie l’exposition CSRF, mais ne supprime ni XSS ni vol de jeton. Ajouter un login cookie imposerait de réévaluer CSRF, SameSite et les origines.

#### Q029 — Comment traitez-vous prompt injection et SSRF ?

Le contenu vendeur et fournisseur reste non fiable ; le modèle ne reçoit pas d’autorité financière et ses sorties sont contrôlées. Pour SSRF, les origines et métadonnées média sont contraintes. Un futur téléchargement serveur nécessiterait aussi validation DNS/IP, redirections et bornes de lecture.

#### Q030 — Un contrôle global désactivé arrête-t-il les annonces ?

Non : bloquer les nouvelles écritures ne suspend pas automatiquement les campagnes déjà actives chez Meta. La réponse incident doit distinguer admission locale et état distant, avec une procédure autorisée. Seul un administrateur plateforme possédant aussi ads.admin peut modifier ce contrôle.

### PostgreSQL et concurrence

#### Q031 — Pourquoi PostgreSQL plutôt qu’une base documentaire ?

Les relations entre vendeur, proposition, décision et exécution demandent transactions et contraintes locales explicites. JSON conserve les parties structurées évolutives sans abandonner les clés et index relationnels. Ce choix ne rend pas les effets Meta transactionnels avec SQL.

#### Q032 — Pourquoi séparer proposition, approbation et exécution ?

Ce sont trois faits différents : matériel proposé, décision humaine et tentative avec résultat externe. Les fusionner rend ambigu le sens d’un statut et la preuve d’une autorisation consommée. Les séparer permet de conserver version, hash, acteur et résultat sans réécrire l’histoire.

#### Q033 — Où sont les produits, vendeurs et commandes ?

Ils appartiennent aux services de la plateforme. Cette base garde références, états publicitaires et observations nécessaires ; elle n’invente pas un second système de commandes. La disponibilité du contrat client Orders ne prouve pas que son endpoint est fourni en production.

#### Q034 — Quelle garantie donne une transaction SQL ?

Elle rend atomiques les écritures locales de son périmètre et fournit l’isolation configurée. Elle ne couvre pas un appel réseau externe ni une publication Redis hors transaction. Il faut préciser les commits et ne jamais promettre un rollback distribué implicite.

#### Q035 — Verrou optimiste ou pessimiste ?

Une version attendue rejette une modification fondée sur un état ancien ; un verrou de ligne sérialise une section critique. Les deux peuvent coexister selon le cas d’usage. Il faut limiter la durée du verrou et garder un ordre cohérent pour réduire contention et deadlocks.

#### Q036 — Pourquoi une contrainte unique si le code vérifie déjà ?

Deux requêtes concurrentes peuvent toutes deux voir une absence avant insertion. La contrainte arbitre au point d’écriture, là où une simple lecture ne suffit pas. Le code doit ensuite traduire le conflit ou restituer le reçu existant sans masquer une autre erreur SQL.

#### Q037 — Quel index ajouteriez-vous et comment le justifier ?

Je pars d’un filtre et d’un tri réellement coûteux, par exemple vendeur puis ordre de pagination, et j’examine EXPLAIN sur un jeu représentatif. Je vérifie aussi sélectivité, pagination et écritures. Ajouter systématiquement des index à toutes les colonnes augmente coût et maintenance.

#### Q038 — Pourquoi des centimes entiers ?

Ils évitent les erreurs de représentation binaire de montants décimaux. Les ratios utilisent une arithmétique exacte et un arrondi défini, puis les contrats exposent l’unité. Une multiplication ou conversion doit aussi respecter bornes et convention d’arrondi ; entier ne signifie pas calcul automatiquement juste.

#### Q039 — RLS et clés étrangères suffisent-elles à isoler les tenants ?

Il n’y a pas de RLS générale configurée ici. Certaines relations anciennes utilisent un UUID simple ; le filtrage vendeur et la validation applicative restent essentiels. Une clé étrangère garantit une référence, pas nécessairement l’identité du vendeur si celui-ci n’en fait pas partie.

#### Q040 — Comment migrer et revenir à une ancienne version ?

J’utilise une évolution compatible : ajout, migration/backfill puis retrait ultérieur. Le rollback d’image doit rester compatible avec le schéma et les données déjà écrites. Une descente destructive ou un stamp ne constitue pas un plan de reprise sûr.

### LangGraph et modèles

#### Q041 — Pourquoi LangGraph plutôt qu’un seul appel LLM ?

Le besoin contient collecte autorisée, génération, validation, branches et terminaison. Un graphe rend ces transitions visibles et testables ; un simple appel aurait moins de structure. LangGraph ne donne ni autorisation métier ni comptabilité financière automatiquement.

#### Q042 — Quel état circule dans le graphe ?

La commande, le contexte, la sortie brute, la proposition validée, le numéro de tentative et l’erreur circulent dans un TypedDict. Les nœuds produisent des mises à jour et les transitions choisissent la suite. TypedDict guide le typage statique ; Pydantic assure les validations de données à l’exécution.

#### Q043 — Comment le graphe s’arrête-t-il ?

Il possède des sorties explicites et des bornes de pas, de délai et de tentatives. Une sortie invalide peut repasser par la génération dans la limite configurée ; un dépassement final est un échec. Un retry ne doit pas effacer le coût ou la preuve d’une tentative déjà facturée.

#### Q044 — Le nœud approval attend-il une décision humaine ?

Dans ce graphe, il marque approval_required puis termine. Il ne met pas en œuvre un interrupt durable avec checkpointer. La décision humaine est un parcours SQL/API distinct ; prétendre que LangGraph attend et reprend nativement ici serait inexact.

#### Q045 — JSON mode garantit-il une bonne proposition ?

Il aide à produire un objet JSON, pas à garantir vérité, éligibilité ou conformité du texte. Il faut parsing, schéma, contraintes attendues et règles déterministes. Une proposition structurellement valide peut encore être refusée pour budget, droits ou faits absents.

#### Q046 — Quelles informations donnez-vous au modèle ?

Seulement les faits autorisés et nécessaires au parcours, avec instructions et contraintes séparées du contenu non fiable. Le prompt actuel contient notamment produit, créatif et contraintes de proposition ; tous les faits de commerce ne lui sont pas transmis. Les politiques serveur restent applicables indépendamment du prompt.

#### Q047 — Comment évaluer un changement de prompt ou de modèle ?

Je versionne prompt et contrat, puis compare structure, contraintes, grounding, refus, langues, coût et latence sur un jeu documenté. Les cas hostiles et données insuffisantes font partie du jeu. Il faut une acceptation réelle pour juger qualité linguistique et métier, pas seulement des doubles déterministes.

#### Q048 — Pourquoi pas de base vectorielle ?

Le MVP dépend surtout de faits structurés et de références autorisées déjà accessibles. Une base vectorielle ajouterait ingestion, fraîcheur et filtrage multi-tenant sans besoin établi. Elle deviendrait pertinente pour une recherche sémantique documentée, sans remplacer les politiques ni l’ownership.

#### Q049 — Un score de confiance IA est-il une probabilité fiable ?

Pas sans calibration et évaluation adaptées. La confiance doit être accompagnée d’évidence, de taille de cohorte et de limites. Une hypothèse plausible reste une hypothèse, et aucune valeur de confiance ne donne une permission d’écrire chez Meta.

#### Q050 — Comment garantir le plafond quotidien de coût ?

Le plafond exige une admission atomique commune, une réservation avant appel, un relevé par tentative et une liquidation idempotente. La lecture préalable d’un total puis l’appel expose une course et les échecs facturés doivent être comptés. Cette garantie partagée reste un travail ouvert ici.

### MCP, OAuth et connexions

#### Q051 — Qu’est-ce que MCP ?

C’est un protocole pour relier hôtes, clients et serveurs exposant des capacités comme des outils. Les messages, schémas et négociations ont un contrat versionné. Appeler une route HTTP nommée tools/call ne suffit pas à prouver une implémentation complète du standard.

#### Q052 — Votre adaptateur implémente-t-il tout MCP ?

Non : le code inspecté envoie un corps tool/arguments à un pont HTTP avec des noms autorisés. Il ne démontre pas tout le cycle standard d’initialisation, découverte et négociation JSON-RPC. Je le présente comme un pont compatible avec ce contrat précis, à vérifier avec son fournisseur.

#### Q053 — Comment connecter un vrai serveur MCP ?

Il faut d’abord comparer transport, version, authentification, schémas et erreurs avec le client existant. Ensuite, adapter le transport sous MetaAdsGateway ou fournir un pont compatible et exécuter les tests de contrat. Une URL seule ne résout ni la résolution du token ni l’autorisation de compte.

#### Q054 — Pourquoi MetaAdsGateway plutôt que des appels dispersés ?

Le port exprime les opérations métier et concentre la traduction fournisseur, les erreurs et les doubles de test. Le domaine ne dépend pas de JSON-RPC ou d’un endpoint Meta particulier. Cette abstraction n’est utile que si l’adapter réellement composé respecte son contrat.

#### Q055 — Le modèle peut-il appeler les outils de publication ?

Le transport LLM actuel ne reçoit pas d’outils exécutables de publication. La publication appartient à un cas d’usage autorisé séparé. Un registre descriptif de lectures ne prouve pas une boucle autonome de tool calling et ne doit pas être présenté comme telle.

#### Q056 — JWT plateforme, OAuth Meta et clé OpenAI : quelle relation ?

Le JWT établit les droits utilisateur dans cette application. OAuth délègue une autorité Meta avec scopes et compte, tandis que la clé OpenAI autorise un fournisseur facturé. Aucun de ces secrets ne remplace les deux autres ni le contrôle serveur sur le vendeur.

#### Q057 — Que fait réellement connections/start ?

Il amorce le cycle local et retourne notamment état signé et identifiant de connexion. Cela ne prouve ni redirection complète, ni échange de code, ni liaison finale de compte. Le callback/handoff de confiance doit encore être fourni et accepté.

#### Q058 — Pourquoi signer l’état OAuth ?

La signature lie des informations de contexte et permet de détecter leur modification ; l’expiration limite leur durée d’utilisation. Signer n’est pas chiffrer et ne masque pas la charge utile. Il faut aussi vérifier session, vendeur et comportement de replay dans le cycle complet.

#### Q059 — Comment fonctionne l’encryption par enveloppe ?

Une clé de données chiffre le secret et une clé protégée chiffre ou protège cette clé de données. L’application conserve une référence et les métadonnées nécessaires, pas un token en clair dans ses sorties. Le projet possède l’abstraction de vault ; un KMS réel et son exploitation ne sont pas prouvés.

#### Q060 — Comment gérer révocation et rotation ?

Il faut traiter séparément état local, référence du secret et validité distante, avec procédure de rotation et vérification d’échec. Une suppression locale ne prouve pas automatiquement toute révocation distante. Les journaux ne doivent conserver ni token remplacé ni contenu sensible d’une erreur fournisseur.

### Décisions financières et reprise

#### Q061 — Pourquoi approuver un hash et une version ?

Ils lient la décision à un contenu précis et empêchent d’utiliser une décision sur une proposition modifiée. Il faut aussi préserver acteur, échéance et consommation. Un hash sans matériel complet accessible à l’approbateur ne suffit pas à une revue indépendante éclairée.

#### Q062 — Pourquoi la revue indépendante reste-t-elle bloquée ?

Le GET de proposition retourne des champs de base et la réponse d’approbation des métadonnées, pas tout le snapshot canonique nécessaire. La mémoire du navigateur ayant généré le contenu n’est pas une autorité serveur durable. Il faut un contrat de lecture autorisé complet et ses tests avant de débloquer la décision.

#### Q063 — L’approbation dispense-t-elle de revalider au publish ?

Non : stock, budget disponible, droits, état du compte et contrôle global peuvent changer après la décision. Le publish doit vérifier des faits suffisamment frais et la correspondance au snapshot. Une décision expirée ou consommée ne devient pas réutilisable après un simple retry client.

#### Q064 — PUBLISHED signifie-t-il ACTIVE ?

Non. PUBLISHED décrit le résultat du parcours de création ; les objets externes commencent normalement en pause. ACTIVE signifie une diffusion potentiellement payante. Le frontend doit afficher les deux dimensions et ne jamais déduire activation d’un code 201.

#### Q065 — Quelle différence entre idempotence et retry ?

Le retry répète une tentative ; l’idempotence encadre l’effet de répétitions correspondant à la même intention. Une clé stable et un digest permettent restitution ou rejet d’un contenu différent. Le fournisseur doit aussi permettre observation ou déduplication ; une contrainte locale ne garantit pas son comportement.

#### Q066 — Que faire après un timeout Meta ?

Je classe le résultat comme incertain s’il a pu être appliqué. Je conserve la même identité, observe le compte autorisé et les objets connus, puis réconcilie. Je ne relance pas aveuglément avec une nouvelle clé et je ne considère pas un rollback SQL comme une annulation Meta.

#### Q067 — Que faire si Meta réussit mais que le commit final échoue ?

L’intention durable antérieure et les identifiants disponibles doivent permettre la recherche et la reconstruction du résultat. La preuve distante doit être validée dans le bon périmètre avant de clôturer. Ce scénario exige un test de crash ; un succès heureux ne prouve pas cette reprise.

#### Q068 — Pouvez-vous promettre exactly once ?

Pas universellement entre SQL, broker et Meta. Les messages peuvent être redélivrés et les réponses perdues. Je défends des effets métier contrôlés par identité durable, contraintes, observation et réconciliation, en explicitant les garanties réelles du fournisseur.

#### Q069 — Une compensation est-elle un rollback ?

C’est une nouvelle opération externe, susceptible d’échouer ou d’avoir un coût et qui exige son autorisation. Supprimer ou mettre en pause un objet n’efface pas son histoire. La reprise doit d’abord déterminer ce qui existe et suivre une politique explicite.

#### Q070 — Pourquoi pause et resume ont-ils encore des limites ?

Leur parcours ne démontre pas toutes les garanties spécifiques d’approbation fraîche, d’éligibilité et de reçu durable d’action. Resume peut engager des dépenses même si une publication ancienne était approuvée. Les tests d’interface ou un handler existant ne suffisent pas à lever ce blocage.

### Workers et systèmes distribués

#### Q071 — Quels rôles ont Redis, Celery et Beat ?

Redis transporte les messages et coordonne certains compteurs et leases ; Celery exécute les tâches ; Beat publie la planification. PostgreSQL conserve l’autorité métier durable. Un message livré n’est pas nécessairement une observation métier validée et persistée.

#### Q072 — Pourquoi séparer la tâche de la requête HTTP ?

La synchronisation périodique doit survivre à la durée d’une requête et avoir sa propre concurrence et ses délais. Cela limite aussi la contention entre lecture interactive et tâches longues. Mais une queue ajoute redélivrance, supervision et retard à gérer.

#### Q073 — Pourquoi un worker peut-il exécuter deux fois ?

Avec acknowledgement tardif, une interruption avant acquittement peut provoquer redélivrance. Une lease expirée peut aussi permettre un successeur pendant qu’un ancien processus continue. La tâche doit donc être sûre face aux répétitions, avec contraintes et vérifications durables.

#### Q074 — Pourquoi une lease Redis n’est-elle pas un verrou absolu ?

Elle a une durée et peut être perdue alors que le processus reste vivant. Son renouvellement et sa libération doivent vérifier le propriétaire. Pour une garantie plus forte, une opération critique peut nécessiter des jetons de fencing et une validation par le détenteur de l’autorité durable.

#### Q075 — Pourquoi borner concurrence et prefetch ?

Une forte concurrence peut saturer les pools SQL, consommer la quota Meta et retenir trop de travail par worker. Prefetch et batch size doivent suivre les coûts et délais mesurés. Ajouter des workers sans capacité fournisseur crée davantage d’échecs, pas davantage de débit utile.

#### Q076 — Comment fonctionnent les limites de requêtes ?

Les admissions utilisent des buckets Redis par vendeur et principal sur la minute UTC, avec une limite supplémentaire pour les voies IA. Une minute fixe permet une rafale autour d’une frontière de fenêtre. En cas de Redis absent, les routes protégées échouent fermées au lieu d’utiliser un compteur local divergent.

#### Q077 — Un worker sain et une queue vide prouvent-ils le sync ?

Non : rien n’a peut-être été publié, une route peut être incorrecte ou la tâche peut échouer rapidement. Je cherche une preuve de consommation et un résultat SQL avec provenance et période. Le test de probe doit utiliser le même enregistrement de tâche que le worker réellement finalisé.

#### Q078 — Comment reconstruire après une perte Redis ?

Je conserve PostgreSQL comme autorité et reconstruis seulement le travail déductible de ses états durables. Les compteurs et leases perdus ne doivent pas autoriser une nouvelle dépense incertaine. Toute opération externe ambiguë doit être réconciliée avant sa répétition.

#### Q079 — Outbox : quel problème résout-elle et est-elle présente ?

Une outbox transactionnelle permet de committer l’intention métier et le message à publier dans la même transaction locale. Un relais publie ensuite avec déduplication adaptée. Cette garantie complète n’est pas établie ici ; même ajoutée, elle ne rendrait pas Meta atomique avec SQL.

#### Q080 — Pourquoi Celery et pas Temporal ?

Celery répond au besoin de tâches Python et de synchronisation périodique avec une infrastructure plus simple. Temporal serait à considérer pour des workflows durables complexes justifiant exploitation et migration. Il ne remplacerait pas les règles d’autorité ni l’idempotence des activités externes.

### Analytics et diagnostic

#### Q081 — Comment calculez-vous la rentabilité ?

Revenu net = revenu livré reconnu moins annulations comptables des retours ; coût = publicité + livraisons comptées × coût configuré + COGS. La contribution est leur différence et le ROAS livré est revenu net / dépense publicitaire. Il faut préciser cohorte, période et provenance.

#### Q082 — Un ROAS élevé garantit-il un bénéfice ?

Non : il compare revenus et publicité seulement. COGS, livraison et retours peuvent rendre la contribution négative malgré un ROAS élevé. Le seuil de rentabilité dépend donc de la marge et des coûts du produit, pas d’un seuil universel choisi arbitrairement.

#### Q083 — Pourquoi distinguer zéro et null ?

Zéro est une mesure connue ; null peut signifier manque de données ou métrique impossible. Le statut, la raison et l’unité expliquent cette différence. Remplacer null par zéro ferait paraître rentable ou en échec un objet dont on ignore simplement les faits.

#### Q084 — Pourquoi ne pas additionner les snapshots horaires ?

Les observations Meta peuvent être cumulatives pour une même journée de reporting. Les additionner compte plusieurs fois la même dépense. Il faut choisir la bonne observation par jour et gérer séparément les révisions des cohortes commerce.

#### Q085 — Date d’interaction, livraison et observation : quelle différence ?

L’interaction rattache la cohorte publicitaire ; la livraison appartient au cycle de commande ; l’observation indique quand la source a produit ses faits. Un même ordre peut évoluer entre observations. Il faut préserver ces axes plutôt que présenter tout comme la date du graphique.

#### Q086 — Comment traitez-vous les fuseaux horaires ?

L’API analytics utilise des bornes UTC semi-ouvertes. Une journée Meta dans un autre fuseau ne se redivise pas exactement avec un simple total quotidien. Si les sources ne sont pas alignables, la métrique croisée devient indisponible avec sa raison, plutôt qu’une conversion inventée.

#### Q087 — Comment gérer retours et refus sans double décompte ?

Un retour peut renverser du revenu déjà reconnu ; un refus avant livraison ne renverse pas un revenu inexistant. La livraison initialement effectuée reste un coût lorsqu’elle a réellement eu lieu. Les définitions de compteurs doivent venir du propriétaire Orders et conserver leurs cohortes.

#### Q088 — Peut-on moyenner les ROAS des campagnes ?

La moyenne arithmétique des ratios donne un poids égal à des dépenses différentes. Si les périmètres sont compatibles, on calcule somme des revenus / somme des dépenses. Une seule page paginée ne fournit pas nécessairement le total vendeur ; le frontend ne doit pas le prétendre.

#### Q089 — Pourquoi une taille minimale de cohorte ?

Une proportion sur très peu d’événements est instable. La règle doit porter sur le dénominateur éligible de chaque taux, pas sur un compteur global pratique. Le minimum configuré est un garde-fou métier, pas une preuve universelle de significativité statistique.

#### Q090 — Comment distinguer diagnostic et preuve causale ?

Le diagnostic associe observations, hypothèses, références et limites ; plusieurs causes peuvent expliquer la même variation. Une preuve causale demanderait une méthode expérimentale ou observationnelle adaptée. Le modèle ne peut transformer une corrélation en permission de modifier le budget.

### Frontend et assistant SSE

#### Q091 — Pourquoi toutes les pages semblaient-elles identiques ?

Le garde d’identité renvoyait le même état de session avant de rendre les enfants lorsque l’hôte plateforme manquait. Les routes elles-mêmes étaient distinctes. Le correctif contextualise ce blocage par route et les tests vérifient contenu et requêtes, sans inventer un login réel.

#### Q092 — Comment éviter un cache du vendeur A chez B ?

Les clés incluent l’identité pertinente et les paramètres ; un changement d’autorité invalide l’epoch, annule les lectures et vide les espaces mémoire. Les réponses tardives et streams doivent vérifier cet epoch. Une annulation réseau seule ne suffit pas si une réponse est déjà en cours de traitement.

#### Q093 — Pourquoi TypeScript et Zod ?

TypeScript contrôle les usages compilés mais ne valide pas le JSON reçu. Zod vérifie ce contrat à la frontière et permet un état d’erreur honnête. Il faut gérer explicitement incompatibilité de schéma et indisponibilité sans fabriquer de données de remplacement.

#### Q094 — Pourquoi POST SSE plutôt que WebSocket ?

Le besoin est une commande authentifiée suivie d’événements serveur, pas un canal bidirectionnel permanent. Fetch permet bearer, corps et clé ; EventSource natif ne correspond pas à ce contrat POST. WebSocket ajouterait un protocole et une exploitation non justifiés par ce besoin.

#### Q095 — Pourquoi un chunk réseau n’est-il pas un événement SSE ?

Il peut couper un caractère UTF-8, une ligne ou un frame, ou contenir plusieurs événements. Le parser doit décoder progressivement, conserver les restes et gérer LF/CRLF et data multiligne. Ensuite seulement il valide types, identifiants et charge utile.

#### Q096 — HTTP 200 signifie-t-il succès de l’assistant ?

Non : il peut confirmer l’ouverture du flux, suivi d’un événement error et done FAILED. Le statut métier et le reçu durable font autorité pour l’opération. Le frontend ne doit pas afficher un succès uniquement parce que fetch a reçu 200.

#### Q097 — Que se passe-t-il si l’utilisateur ferme le flux ?

Il cesse d’écouter ; cela n’annule pas automatiquement le travail serveur déjà engagé. Le client conserve l’identifiant d’opération et consulte le reçu si nécessaire. Rejouer avec une nouvelle clé pourrait créer une nouvelle génération et un nouveau coût.

#### Q098 — Pourquoi ne pas activer optimistement une campagne ?

L’action peut échouer, rester incertaine ou nécessiter réconciliation. Afficher ACTIVE avant preuve serait trompeur et dangereux financièrement. Le client montre l’état transitoire, conserve l’identité et recharge l’état autorisé au lieu d’interpréter un simple clic comme un effet.

#### Q099 — Quels sont les quatre intents de l’assistant ?

explain_campaign, inspect_metrics, list_recommendations et start_proposal. Ils routent vers des cas d’usage autorisés avec leurs corps exacts ; certains lisent des données sans appel LLM. Aucun n’autorise publication, approbation ou pause par simple texte.

#### Q100 — Qu’est-ce qu’une interface honnête et accessible ici ?

Elle sépare vide, inconnu, estimé, refusé et indisponible et affiche unités, période et fraîcheur. Les états ne reposent pas uniquement sur la couleur et les actions sont accessibles au clavier. Une table alternative aux graphiques et un focus visible rendent les informations défendables et utilisables.

### Tests et exploitation

#### Q101 — Que prouvent les différents niveaux de test ?

Une politique unitaire prouve un cas local ; un test SQL réel vérifie contraintes et transactions ; le navigateur prouve un parcours dans son environnement. Un fournisseur simulé reste simulé même dans un E2E. Les comptes de tests verts ne sont pas une preuve globale de sécurité ou de production.

#### Q102 — Comment tester une règle numérique ?

Je référence la constante nommée et vérifie sous la borne, à la borne et au-dessus, avec unités correctes. Je couvre aussi l’état, le vendeur et le chemin d’exécution concernés. Copier le littéral approuvé dans chaque test masquerait un changement incohérent de configuration.

#### Q103 — Quels scénarios de crash sont indispensables ?

Succès distant puis perte de réponse, succès distant puis échec du commit, commit local puis perte d’accusé client, double requête et worker redélivré. Il faut vérifier reçu, consommation d’approbation et absence de nouvel effet injustifié. Chaque scénario doit préciser ce qui est réel et simulé.

#### Q104 — Comment tester sans dépenser d’argent ni altérer des annonces ?

J’utilise une base jetable, une identité isolée et des doubles de gateway explicitement réservés aux tests. Les vrais checks locaux peuvent vérifier SQL, HTTP et SSE sans appeler les fournisseurs. La preuve d’intégration live reste bloquée tant que ses prérequis et son autorisation ne sont pas réunis.

#### Q105 — Liveness et readiness : quelle différence ?

Liveness dit que le processus répond ; readiness évalue certaines dépendances pour servir. Ici SQL indisponible donne 503, tandis que Redis peut produire 200 avec état dégradé et background indisponible. Les routes protégées restent fermées si admission Redis impossible ; aucun probe ne valide tous les fournisseurs.

#### Q106 — Logs, métriques et traces : que mettez-vous dans chacun ?

Les logs gardent événements structurés et codes sûrs ; les métriques agrègent volume, délai et échec ; les traces relient les frontières d’une requête. Je ne mets pas de token, prompt brut ou identifiant à forte cardinalité dans les labels. Un request_id aide à relier une erreur sans exposer sa charge utile.

#### Q107 — Comment réagir à un backlog de réconciliation ?

Je vérifie âge, périmètre, cause fournisseur et état durable, puis l’existence réelle du scanner planifié. Le confinement exige les contrôles autorisés et ne doit pas supprimer les preuves. Relancer en masse des écritures inconnues pour vider une queue serait une mauvaise correction.

#### Q108 — Un volume Docker est-il une sauvegarde ?

Non : suppression, corruption ou perte de l’hôte peuvent emporter les données. Une sauvegarde doit être protégée et restaurée sur une cible indépendante, avec clés disponibles et résultat vérifié. Le restore SQL local ne démontre pas à lui seul PITR managé et reprise de tous les services.

#### Q109 — RTO et RPO : pouvez-vous les expliquer avec ce projet ?

RTO limite le délai de rétablissement ; RPO borne la perte de données acceptable dans le temps. Les objectifs approuvés sont 60 et 15 minutes respectivement, pas des résultats déjà garantis. Il faut mesurer restauration, clés, migrations, services et réconciliation des effets Meta postérieurs au point restauré.

#### Q110 — Comment livrer et revenir en arrière sans fausse promesse ?

Le choix est un hôte Docker avec environnements GitHub protégés et promotion manuelle des mêmes digests après staging et revue. Il faut paire frontend/backend, schéma compatible, smoke tests et procédure de rollback acceptée. Des fichiers YAML et un script incomplet ne prouvent pas qu’une release a été déployée.

### Questions difficiles de jury et system design

#### Q111 — Comment dimensionner pour dix fois plus d’utilisateurs ?

Je mesure charge par parcours et dépendances dominantes avant de choisir une architecture. Je borne concurrence, pools SQL et quota fournisseur, puis mesure files, latences et erreurs. L’ordre de grandeur des connexions est processus × (pool + overflow), avec marge pour migrations et exploitation.

#### Q112 — Quand passeriez-vous aux microservices ?

Quand des besoins mesurés de scaling, ownership ou isolation de panne justifient leurs coûts. Il faudrait définir contrats, données propriétaires, observabilité et cohérence des événements. Un nombre élevé de conteneurs ou une préférence esthétique ne suffit pas.

#### Q113 — Comment présenter CAP sans généralité trompeuse ?

Je décris d’abord la partition et l’opération : une admission financière peut refuser de progresser si son autorité est inaccessible, tandis qu’un rapport tolère une observation ancienne explicitée. La cohérence locale SQL et la fraîcheur d’une projection sont différentes. Une étiquette unique pour toute l’application cache ces compromis.

#### Q114 — Quel bug concret pouvez-vous défendre en profondeur ?

Le remplacement d’une dataclass remettait à zéro des champs init=False de consommation d’approbation. Je montre pourquoi ces champs échappaient à la reconstruction, la conservation explicite et le test de replay après commit SQL. La conséquence potentielle concernait la réutilisation d’une décision après effet distant.

#### Q115 — Que manque-t-il pour que toutes les fonctionnalités marchent ?

Contrats et accès réels pour identité, commerce, Meta/OAuth/vault et fournisseur IA, puis acceptation des garde-fous encore ouverts. Certaines dépendances exigent aussi du code de composition, pas seulement des variables. Je donne pour chaque blocage propriétaire, preuve attendue et commande de retest.

#### Q116 — Pourquoi tant de NO-GO si beaucoup de tests passent ?

Les tests vérifient des périmètres précis et n’annulent pas une garantie financière absente ou un fournisseur non accepté. Le verdict production combine sécurité, intégrations, exploitation et autorisation humaine. Il est plus solide de montrer une limite exacte que d’appeler production un prototype local vert.

#### Q117 — Comment prioriseriez-vous les prochaines semaines ?

D’abord garanties financières et isolation, puis intégrations propriétaires et contrats de revue, réconciliation planifiée et acceptation opérationnelle. Ensuite scans, artefacts reproductibles et parcours navigateur réels. Je lie chaque priorité à un risque, un propriétaire et une preuve de fermeture, sans inventer un délai de fournisseur.

#### Q118 — Comment convaincre le jury sans démonstration live Meta ?

Je montre un parcours sûr et étiqueté, l’architecture, un calcul exact et un scénario de panne avec preuve durable. Je sépare la simulation des vrais processus et explique les accès externes manquants. Une démo reproductible et honnête vaut mieux qu’une activation publicitaire improvisée.

#### Q119 — Quelles réponses faut-il éviter absolument ?

Éviter « exactement une fois garanti », « MCP complet », « LangGraph attend durablement l’humain », « tous les coûts sont atomiques » ou « prêt production » sans preuve correspondante. Corriger en décrivant mécanisme réel, frontière et travail restant. Ne pas inventer de contribution personnelle ou de gain commercial.

#### Q120 — Que faire si vous ne connaissez pas la réponse ?

Je précise ce que je sais, la partie non vérifiée et la méthode pour trancher : source, schéma, test ou mesure. Je peux proposer une hypothèse en la nommant et expliquer son risque. Reconnaître une inconnue et savoir la vérifier démontre davantage d’ingénierie qu’une certitude inventée.

## 33. Exercices de défense et grille d'évaluation

1. Dessiner une génération et marquer autorité, confiance et coût de chaque flèche.
2. Dessiner la publication et entourer tous les commits et le dispatch externe.
3. Simuler deux générations concurrentes avec le même restant de budget et expliquer la réservation cible.
4. Simuler Meta réussi/commit raté, puis restaurer une DB antérieure : quelles preuves manquent ?
5. Calculer revenu, contribution et ROAS ; refaire avec COGS inconnu et zone Meta incompatible.
6. Suivre une trame SSE coupée au milieu d'un caractère UTF-8 et une réponse arrivée après changement de vendeur.
7. Diagnostiquer une file vide, un worker healthy et aucune observation SQL.
8. Décrire un rollback compatible sans effacer les preuves ni rejouer une écriture inconnue.

Auto-évaluation : peux-tu nommer le propriétaire du fait, le fichier, l'invariant, la panne, le test et la limite ? Si un de ces éléments manque, reprendre la section avant de mémoriser une formulation. Une réponse précise sur une limite est préférable à une garantie inventée.

## 34. Lecture et ressources

Ordre : contexte/constantes → domaine → startup → identité → un brouillon jusqu'à SQL → contexte commercial → graphe/LLM → gateway/coffre → approbation/publication → récupération → worker/analytics → SSE/frontend → sécurité/livraison. Le parcours détaillé est dans [le guide de lecture](PARCOURS_LECTURE_PROJET_FR.md), avec vidéos identifiées.

Sources techniques complémentaires : [LangGraph](https://docs.langchain.com/oss/python/langgraph/graph-api), [persistance](https://docs.langchain.com/oss/python/langgraph/persistence), [SQLAlchemy](https://docs.sqlalchemy.org/en/20/), [Celery](https://docs.celeryq.dev/en/stable/getting-started/first-steps-with-celery.html). Ces liens ne modifient pas les versions du projet.

### Parcours du code : savoir ouvrir le bon fichier

| Sujet | Premier fichier, puis second | Question à résoudre dans le code |
|---|---|---|
| Métier et limites | [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) → [BUSINESS_CONSTANTS.md](../BUSINESS_CONSTANTS.md) | Quelles règles sont approuvées et qui possède les données ? |
| Domaine | [entities.py](../src/marketing_ai/domain/advertising/entities.py) → [policies.py](../src/marketing_ai/domain/advertising/policies.py) | Quels états et invariants existent sans HTTP ni SQL ? |
| Composition | [main.py](../src/marketing_ai/main.py) → [integrations.py](../src/marketing_ai/runtime/integrations.py) | Qui construit les dépendances et qui les ferme ? |
| Configuration | [config.py](../src/marketing_ai/core/config.py) → [bootstrap.py](../scripts/docker/bootstrap.py) | Pourquoi une même valeur peut-elle échouer selon sa source ? |
| Autorité | [security.py](../src/marketing_ai/core/security.py) → [authorization.py](../src/marketing_ai/application/identity/authorization.py) | Où le principal et l’ownership deviennent-ils obligatoires ? |
| HTTP | [router.py](../src/marketing_ai/api/v1/router.py) → [error_handlers.py](../src/marketing_ai/api/error_handlers.py) | Quelles routes sont vraiment enregistrées et quels codes sortent ? |
| Sessions SQL | [session.py](../src/marketing_ai/infrastructure/database/session.py) → [schema.md](database/schema.md) | Qui possède la transaction et quelles contraintes persistent ? |
| Contexte | [product_context.py](../src/marketing_ai/application/context/product_context.py) → [reference_validation.py](../src/marketing_ai/application/proposals/reference_validation.py) | Quelles références et quels faits sont autorisés ? |
| Graphe | [campaign_creation.py](../src/marketing_ai/ai/graphs/campaign_creation.py) → [strategy.py](../src/marketing_ai/ai/nodes/strategy.py) | Où branche-t-on, facture-t-on et termine-t-on ? |
| LLM | [provider.py](../src/marketing_ai/infrastructure/llm/provider.py) → [openai_transport.py](../src/marketing_ai/infrastructure/llm/openai_transport.py) | Quel contrat est indépendant du fournisseur et quel HTTP est réel ? |
| Meta et secrets | [mcp_client.py](../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py) → [token_vault.py](../src/marketing_ai/infrastructure/crypto/token_vault.py) | Quel message traverse le pont et d’où vient le token ? |
| Approbation | [request_approval.py](../src/marketing_ai/application/proposals/request_approval.py) → [decide_approval.py](../src/marketing_ai/application/proposals/decide_approval.py) | Quel contenu et quelle autorité la décision lie-t-elle ? |
| Effet externe | [publish.py](../src/marketing_ai/application/campaigns/publish.py) → [reconcile.py](../src/marketing_ai/application/campaigns/reconcile.py) | Quels commits entourent le dispatch et que devient l’incertitude ? |
| Persistance d’exécution | [executions.py](../src/marketing_ai/infrastructure/database/repositories/executions.py) → [idempotency.py](../src/marketing_ai/infrastructure/database/repositories/idempotency.py) | Comment concurrence, clé et reçu sont-ils arbitrés ? |
| Workers | [celery_app.py](../src/marketing_ai/workers/celery_app.py) → [campaign_sync.py](../src/marketing_ai/workers/campaign_sync.py) | Quelles tâches sont enregistrées, planifiées et effectivement exécutées ? |
| Calculs | [profitability.py](../src/marketing_ai/application/analytics/profitability.py) → [commerce.py](../src/marketing_ai/application/analytics/commerce.py) | Quels faits, dénominateurs et versions produisent une métrique ? |
| Diagnostic | [campaign_analysis.py](../src/marketing_ai/ai/graphs/campaign_analysis.py) → [analyze_campaign.py](../src/marketing_ai/application/recommendations/analyze_campaign.py) | Quelle évidence et quelle admission encadrent le conseil ? |
| Assistant | [send_message.py](../src/marketing_ai/application/assistant/send_message.py) → [assistant.py](../src/marketing_ai/api/v1/assistant.py) | Où se trouvent reçu SQL, événements et issue métier ? |
| Identité navigateur | [host.ts](../frontend/src/features/auth/host.ts) → [store.ts](../frontend/src/features/auth/store.ts) | Comment une réponse de l’ancien vendeur devient-elle inutilisable ? |
| Routes et réseau UI | [App.tsx](../frontend/src/app/App.tsx) → [client.ts](../frontend/src/shared/api/client.ts) | Quel composant et quelle requête correspondent à chaque route ? |
| Flux navigateur | [sse.ts](../frontend/src/features/assistant/sse.ts) → [sse.test.ts](../frontend/src/features/assistant/sse.test.ts) | Comment un caractère coupé et un EOF sont-ils traités ? |
| Livraison | [Dockerfile](../Dockerfile) → [deployment.md](deployment/deployment.md) | Quel artefact a été testé et qui autorise sa promotion ? |

### Petit lexique bilingue des notions à expliquer

| Notion | Sens dans ce projet |
|---|---|
| Invariant | Propriété qui doit rester vraie à toutes les transitions autorisées. |
| Port / adapter | Contrat stable / implémentation qui traduit une technologie externe. |
| Principal / tenant | Identité vérifiée / périmètre vendeur auquel une ressource appartient. |
| Snapshot / provenance | État observé ou matériel figé / origine, temps et version des faits. |
| Idempotency / replay | Effet contrôlé d’une répétition / restitution d’un résultat lié à la même intention. |
| Reconciliation | Observation et rapprochement de l’intention locale et de l’effet distant. |
| Lease / fencing | Droit temporaire de coordination / rejet d’un détenteur périmé par l’autorité. |
| Optimistic version / row lock | Rejet d’une version ancienne / sérialisation d’une section critique SQL. |
| Outbox / eventual consistency | Intention de message transactionnelle / convergence différée des observations. |
| Grounding / hallucination | Rattachement à des faits vérifiables / affirmation non soutenue ou inventée. |
| Checkpoint / receipt | État de reprise d’un moteur / preuve métier durable d’une opération ; ils ne sont pas équivalents. |
| Cohort / attribution | Population définie / règle attribuant les faits à une interaction ou campagne. |
| RTO / RPO | Objectif de délai de reprise / objectif de perte temporelle maximale. |
| Digest / encryption | Empreinte pour comparaison / protection de confidentialité avec clés. |
| SLO / evidence | Objectif mesurable accepté / observation réellement obtenue dans un périmètre daté. |
| Backpressure / cardinality | Régulation de l’admission face à la capacité / nombre de séries de labels distinctes. |

### Préparation en sept séances

| Séance | Travail concret | Résultat attendu |
|---|---|---|
| 1 | Métier, périmètre, architecture, Q001–Q020 | Pitch de deux minutes et dessin des frontières |
| 2 | Identité, schéma, transactions, Q021–Q040 | Trajet d’un UUID étranger et d’une course SQL |
| 3 | Graphe, LLM, MCP, OAuth, Q041–Q060 | Dessin distinguant protocole, pont et autorité |
| 4 | Approbation, publish, reprise, workers, Q061–Q080 | Explication de chaque commit et du timeout ambigu |
| 5 | Calculs, diagnostic, UI, SSE, Q081–Q100 | Calcul à la main et reprise après EOF |
| 6 | Tests, incidents, livraison, Q101–Q120 | Une preuve par garantie et une limite par sujet |
| 7 | Soutenance enregistrée, questions sans notes | Réponses personnelles, courtes puis approfondies |

Pour une soutenance de dix minutes : besoin et utilisateurs (1 min), démonstration sûre (2 min), architecture (2 min), décision financière et panne (2 min), rentabilité (1 min), preuves/limites/suite (2 min). C’est un canevas pédagogique, pas une contrainte du jury. Préparer les schémas en local pour rester capable d’expliquer sans réseau.

## 35. Index du corpus et traçabilité

L'index ci-dessous est un inventaire du corpus initial, pas une déclaration que chacun de ses anciens verdicts reste valide. Les validations récentes et le code ont priorité sur les descriptions historiques. Les deux nouveaux manuels ne sont pas inclus dans le compte initial.

### Guides transversaux et procédures manuelles (7)

- [GUIDE_ENTRETIEN_SOUTENANCE_FR.md](GUIDE_ENTRETIEN_SOUTENANCE_FR.md) — Préparer son entretien et sa soutenance — Maroc Affiliate AI Marketing Assistant.
- [MANUAL_SETUP_CHECKLIST.md](MANUAL_SETUP_CHECKLIST.md) — Checklist manuelle — démarrage et intégrations.
- [PARCOURS_LECTURE_PROJET_FR.md](PARCOURS_LECTURE_PROJET_FR.md) — Comprendre le projet en profondeur : ordre de lecture et vidéos.
- [docker-development.md](docker-development.md) — Start the backend with one command.
- [manual-backend-curl.md](manual-backend-curl.md) — Real backend verification with curl.
- [manual-integrations.md](manual-integrations.md) — What you must supply manually.
- [manual-live-setup.md](manual-live-setup.md) — Set up the complete real backend, step by step.

### Décisions d’architecture (7)

- [adr/ADR-001-modular-monolith.md](adr/ADR-001-modular-monolith.md) — ADR-001: Start with a FastAPI modular monolith.
- [adr/ADR-002-postgresql.md](adr/ADR-002-postgresql.md) — ADR-002: PostgreSQL is the local authoritative store.
- [adr/ADR-003-langgraph-state-machine.md](adr/ADR-003-langgraph-state-machine.md) — ADR-003: Use LangGraph as a controlled state machine.
- [adr/ADR-004-celery-before-temporal.md](adr/ADR-004-celery-before-temporal.md) — ADR-004: Use Celery and Redis before considering Temporal.
- [adr/ADR-005-meta-gateway-abstraction.md](adr/ADR-005-meta-gateway-abstraction.md) — ADR-005: Hide Meta and MCP transport details behind MetaAdsGateway.
- [adr/ADR-006-human-approval.md](adr/ADR-006-human-approval.md) — ADR-006: Require exact-payload human approval for external mutations.
- [adr/ADR-007-no-vector-db-mvp.md](adr/ADR-007-no-vector-db-mvp.md) — ADR-007: Do not add RAG or a vector database to the MVP.

### Gouvernance IA (3)

- [ai/evaluation.md](ai/evaluation.md) — AI evaluation and acceptance.
- [ai/prompt-management.md](ai/prompt-management.md) — AI prompt management.
- [ai/tool-permissions.md](ai/tool-permissions.md) — AI tool permissions and human authority.

### Contrats API (1)

- [api/conventions.md](api/conventions.md) — API conventions.

### Architecture, métier et validations historiques (22)

- [architecture/campaign-state-machine.md](architecture/campaign-state-machine.md) — Campaign state machine.
- [architecture/domain-glossary.md](architecture/domain-glossary.md) — Domain glossary.
- [architecture/non-functional-requirements.md](architecture/non-functional-requirements.md) — Non-functional requirements.
- [architecture/overview.md](architecture/overview.md) — Architecture and requirements.
- [architecture/p00-validation.md](architecture/p00-validation.md) — P00 testing and validation.
- [architecture/p01-validation.md](architecture/p01-validation.md) — P01 testing and validation.
- [architecture/p02-validation.md](architecture/p02-validation.md) — P02 testing and validation.
- [architecture/p03-validation.md](architecture/p03-validation.md) — P03 testing and validation.
- [architecture/p04-validation.md](architecture/p04-validation.md) — P04 testing and validation.
- [architecture/p15-validation.md](architecture/p15-validation.md) — P15 testing and validation — 2026-10-02.
- [architecture/p16-orders-analytics-contract.md](architecture/p16-orders-analytics-contract.md) — P16 Orders aggregate contract.
- [architecture/p16-validation.md](architecture/p16-validation.md) — P16 validation — commerce-aware profitability analytics.
- [architecture/p17-validation.md](architecture/p17-validation.md) — p17-validation.
- [architecture/p18-validation.md](architecture/p18-validation.md) — p18-validation.
- [architecture/p19-validation.md](architecture/p19-validation.md) — p19-validation.
- [architecture/p20-validation.md](architecture/p20-validation.md) — P20 testing and validation review.
- [architecture/p21-validation.md](architecture/p21-validation.md) — P21 validation checkpoint.
- [architecture/p22-validation.md](architecture/p22-validation.md) — P22 delivery testing and validation.
- [architecture/p23-validation.md](architecture/p23-validation.md) — P23 — Recovery validation record.
- [architecture/production-readiness.md](architecture/production-readiness.md) — Production readiness and developer handoff.
- [architecture/profitability.md](architecture/profitability.md) — Commerce-aware profitability.
- [architecture/request-lifecycles.md](architecture/request-lifecycles.md) — Request lifecycles and implemented state.

### Schéma SQL (1)

- [database/schema.md](database/schema.md) — PostgreSQL schema and persistence.

### Livraison et migrations (3)

- [deployment/deployment.md](deployment/deployment.md) — Delivery contract: Docker host and protected GitHub environments.
- [deployment/migrations.md](deployment/migrations.md) — Backward-compatible database release strategy.
- [deployment/rollback.md](deployment/rollback.md) — Application-image rollback without automatic database downgrade.

### Spécifications et direction frontend (3)

- [frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md](frontend/Maroc_Affiliate_Frontend_5_Prompts_Reviewed.md) — Maroc Affiliate frontend — five implementation prompts matched to the backend.
- [frontend/creative-design-direction.md](frontend/creative-design-direction.md) — Atlas Studio — creative direction for Maroc Affiliate.
- [frontend/frontend-prompt-review.md](frontend/frontend-prompt-review.md) — Review of the five frontend prompts.

### Chapitres pédagogiques (33)

- [learning/DOCKER-local-stack-and-live-setup.md](learning/DOCKER-local-stack-and-live-setup.md) — Learning: Docker startup and real integration readiness.
- [learning/F02-proposals-approvals-publication.md](learning/F02-proposals-approvals-publication.md) — F02 learning guide — proposals, exact review, approvals and gated publication.
- [learning/F03-campaigns-analytics-diagnosis.md](learning/F03-campaigns-analytics-diagnosis.md) — F03 learning guide — campaigns, truthful analytics and advisory diagnosis.
- [learning/F04-assistant-notifications-admin.md](learning/F04-assistant-notifications-admin.md) — F04 learning guide — assistant, notifications and restricted administration.
- [learning/F05-browser-acceptance-static-deployment.md](learning/F05-browser-acceptance-static-deployment.md) — F05 learning guide — browser acceptance, static delivery and honest PFE evidence.
- [learning/MANUAL_WALKTHROUGH.md](learning/MANUAL_WALKTHROUGH.md) — Real Manual Walkthrough — From Docker to an Observed Campaign.
- [learning/P00-architecture-requirements.md](learning/P00-architecture-requirements.md) — P00 — Architecture, Requirements, Glossary, and Decisions.
- [learning/P01-project-foundation.md](learning/P01-project-foundation.md) — P01 — Repository Foundation and Python Quality Toolchain.
- [learning/P02-configuration-logging-errors.md](learning/P02-configuration-logging-errors.md) — P02 — Configuration, Logging, Request Context, Errors and Health.
- [learning/P03-postgresql-persistence.md](learning/P03-postgresql-persistence.md) — P03 — PostgreSQL Persistence Foundation.
- [learning/P04-identity-tenant-authorization.md](learning/P04-identity-tenant-authorization.md) — P04 — Identity, Seller Scope, and Authorization.
- [learning/P05-advertising-domain.md](learning/P05-advertising-domain.md) — P05 — Advertising Domain Model, Policies, and Campaign Lifecycle.
- [learning/P06-read-only-core-adapters.md](learning/P06-read-only-core-adapters.md) — P06 — Read-Only Core-Service Adapters and Product Context.
- [learning/P07-meta-connection-lifecycle.md](learning/P07-meta-connection-lifecycle.md) — P07 — Meta connections, OAuth state, and protected credentials.
- [learning/P08-meta-read-gateway.md](learning/P08-meta-read-gateway.md) — P08 — The Meta gateway, typed reads, and integration contracts.
- [learning/P09-campaign-proposals.md](learning/P09-campaign-proposals.md) — P09 — Campaign drafts, REST APIs, and creation idempotency.
- [learning/P10-ai-campaign-proposals.md](learning/P10-ai-campaign-proposals.md) — P10 — Bounded LangGraph proposals and structured AI output.
- [learning/P11-exact-payload-approvals.md](learning/P11-exact-payload-approvals.md) — P11 — Human decisions, payload hashes, and versioned approval.
- [learning/P12-idempotent-campaign-publication.md](learning/P12-idempotent-campaign-publication.md) — P12 — Durable execution and idempotent paused publication.
- [learning/P13-external-mutation-reconciliation.md](learning/P13-external-mutation-reconciliation.md) — P13 — Recovering Uncertain Meta Mutations.
- [learning/P14-campaign-management-api.md](learning/P14-campaign-management-api.md) — P14 — Seller Campaign Views, Pause, and Resume.
- [learning/P15-background-performance-sync.md](learning/P15-background-performance-sync.md) — P15 — Redis, Celery, and scheduled performance synchronization.
- [learning/P16-commerce-profitability-analytics.md](learning/P16-commerce-profitability-analytics.md) — P16 — Performance snapshots and commerce-aware profitability analytics.
- [learning/P17-campaign-diagnosis-recommendations.md](learning/P17-campaign-diagnosis-recommendations.md) — P17 — AI campaign diagnosis and evidence-based recommendations.
- [learning/P18-assistant-threads-sse.md](learning/P18-assistant-threads-sse.md) — P18 — Seller Assistant Threads and SSE.
- [learning/P19-audit-admin-notifications.md](learning/P19-audit-admin-notifications.md) — P19 — Immutable Audit, Emergency Write Control and Dashboard Notifications.
- [learning/P20-security-hardening.md](learning/P20-security-hardening.md) — P20 — HTTP Security Hardening and Supply Chain Checks.
- [learning/P21-observability.md](learning/P21-observability.md) — P21 — Tracing, operational metrics, scrubbed errors and actionable alerts.
- [learning/P22-production-delivery.md](learning/P22-production-delivery.md) — P22 — Docker-host delivery, verified promotion, migrations and rollback.
- [learning/P23-backup-restore-recovery.md](learning/P23-backup-restore-recovery.md) — P23 — Backups, real restore verification and safe recovery.
- [learning/PROJECT_GUIDE.md](learning/PROJECT_GUIDE.md) — Understanding the Maroc Affiliate AI Marketing Assistant.
- [learning/PROMPT_ROADMAP.md](learning/PROMPT_ROADMAP.md) — Reading the Remaining Prompts and Whole-System Gates.
- [learning/README.md](learning/README.md) — Learning Documentation — P00 to P23 and the Full Project Roadmap.

### QA et traçabilité historique (5)

- [qa/BACKEND_CURL_GUIDE_VALIDATION.md](qa/BACKEND_CURL_GUIDE_VALIDATION.md) — Live validation of the backend curl guide.
- [qa/DOCKER_LOCAL_VALIDATION.md](qa/DOCKER_LOCAL_VALIDATION.md) — Docker local validation — 2026-10-11.
- [qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md](qa/P00_P21_BACKEND_MANUAL_CHECKLIST.md) — P00–P21 real backend manual checklist.
- [qa/P00_P21_BACKEND_VALIDATION_REPORT.md](qa/P00_P21_BACKEND_VALIDATION_REPORT.md) — P00–P21 backend validation.
- [qa/P00_P21_TRACEABILITY_MATRIX.md](qa/P00_P21_TRACEABILITY_MATRIX.md) — P00–P21 requirement traceability.

### Procédures d’incident (7)

- [runbooks/alert-response.md](runbooks/alert-response.md) — P21 alert response.
- [runbooks/database-backup.md](runbooks/database-backup.md) — PostgreSQL backups and retention.
- [runbooks/database-restore.md](runbooks/database-restore.md) — PostgreSQL restore verification and incident recovery.
- [runbooks/incident-index.md](runbooks/incident-index.md) — Incident response index.
- [runbooks/meta-ambiguous-write.md](runbooks/meta-ambiguous-write.md) — Meta ambiguous-write recovery.
- [runbooks/meta-outage.md](runbooks/meta-outage.md) — Meta outage, degradation and recovery.
- [runbooks/redis-loss.md](runbooks/redis-loss.md) — Redis loss and rebuilding ephemeral work.

### Sécurité (2)

- [security/security-controls.md](security/security-controls.md) — P20 security controls and operating checks.
- [security/threat-model.md](security/threat-model.md) — P20 threat model.

### Audit et preuves actuelles (11)

- [verification/API_CONTRACT_MATRIX.md](verification/API_CONTRACT_MATRIX.md) — API / frontend traceability matrix.
- [verification/AUDIT_CHANGES.md](verification/AUDIT_CHANGES.md) — Audit changes and manual reproduction.
- [verification/BACKEND_TEST_RESULTS.md](verification/BACKEND_TEST_RESULTS.md) — Backend validation results.
- [verification/CONTINUATION_HANDOFF.md](verification/CONTINUATION_HANDOFF.md) — Continuation handoff — Maroc Affiliate AI Marketing Assistant.
- [verification/FRONTEND_TEST_RESULTS.md](verification/FRONTEND_TEST_RESULTS.md) — Frontend validation results.
- [verification/PRODUCTION_GAPS.md](verification/PRODUCTION_GAPS.md) — Prioritized defects and required contracts.
- [verification/PRODUCTION_READINESS_REPORT.md](verification/PRODUCTION_READINESS_REPORT.md) — Full-stack verification — current release decision.
- [verification/REAL_INTEGRATION_RESULTS.md](verification/REAL_INTEGRATION_RESULTS.md) — Real integration versus test evidence.
- [verification/RELEASE_AND_ROLLBACK_PLAN.md](verification/RELEASE_AND_ROLLBACK_PLAN.md) — Release and rollback proposal — not executable approval.
- [verification/ROUTE_AUDIT.md](verification/ROUTE_AUDIT.md) — Frontend route audit.
- [verification/SECURITY_AND_OPERATIONS.md](verification/SECURITY_AND_OPERATIONS.md) — Security and operational acceptance.
