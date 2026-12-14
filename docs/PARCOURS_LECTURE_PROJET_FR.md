# Comprendre le projet en profondeur : ordre de lecture et vidéos

Parcours préparé le 20 octobre 2026 pour le dépôt actuel. Suivre les étapes dans l'ordre. Les chemins sont relatifs à la racine du projet ; ouvrir le premier fichier d'une étape avant les suivants.

**Méthode : une notion → une vidéo si nécessaire → le code → un test → une explication personnelle.** Pour chaque fichier, identifier ses entrées, sa sortie, ses dépendances, l'autorité qu'il utilise et ses erreurs possibles. Les vidéos servent à comprendre les concepts ; les versions et contrats du dépôt restent la référence d'implémentation.

## Vue rapide de l'ordre

```text
Métier et état réel
  → architecture et règles du domaine
  → démarrage et API
  → identité et isolation vendeur
  → SQL et premier cas d'usage
  → contexte commercial
  → LangGraph et fournisseur LLM
  → Meta / pont MCP / OAuth
  → approbation et publication
  → réconciliation
  → Redis / Celery
  → rentabilité et diagnostic
  → assistant / SSE
  → frontend
  → sécurité / exploitation
```

## 1. Comprendre le besoin avant les frameworks

Lire :

1. [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md).
2. [BUSINESS_CONSTANTS.md](../BUSINESS_CONSTANTS.md).
3. [Guide général](learning/PROJECT_GUIDE.md), pour l'orientation ; confronter les affirmations historiques au point suivant.
4. [État actuel et preuves](verification/PRODUCTION_READINESS_REPORT.md), puis [blocages](verification/PRODUCTION_GAPS.md).

À comprendre : vendeurs, paiement à la livraison, différence entre conversion Meta et vente livrée, frontières de propriété des données et nécessité d'une décision humaine.

Validation : expliquer en deux minutes le problème métier, les utilisateurs, la valeur visée et ce qui manque encore. Aucun visionnage préalable n'est nécessaire ici : il faut apprendre le métier propre à cette application.

## 2. Comprendre l'architecture et le domaine

Lire :

1. [Architecture](architecture/overview.md) : intention et séparation des responsabilités ; certains tableaux sont historiques.
2. [Cycle des requêtes](architecture/request-lifecycles.md) : suivre les flux et tenir compte des réparations plus récentes dans le rapport actuel.
3. [Value objects](../src/marketing_ai/domain/advertising/value_objects.py).
4. [Entités](../src/marketing_ai/domain/advertising/entities.py).
5. [Enums](../src/marketing_ai/domain/advertising/enums.py).
6. [Politiques](../src/marketing_ai/domain/advertising/policies.py).
7. [Services du domaine](../src/marketing_ai/domain/advertising/services.py).

Vidéo : [Dependency Inversion — ArjanCodes](https://www.youtube.com/watch?v=Kv5jhbSkqLE). Complément : [Dependency Inversion vs Dependency Injection](https://www.youtube.com/watch?v=2ejbLVkCndI). Rechercher dans le projet qui définit les interfaces et qui construit leurs implémentations.

Test à lire : [test_policies.py](../tests/unit/domain/test_policies.py).

Validation : expliquer pourquoi une règle de stock appartient au domaine, tandis que le client HTTP fournisseur appartient à l'infrastructure. Identifier une règle qui n'utilise ni FastAPI ni SQL.

## 3. Comprendre comment l'application démarre

Lire :

1. [pyproject.toml](../pyproject.toml), puis les dépendances exactes utiles dans `uv.lock`.
2. [main.py](../src/marketing_ai/main.py).
3. [config.py](../src/marketing_ai/core/config.py) : modèle Settings, types et validateurs.
4. [integrations.py](../src/marketing_ai/runtime/integrations.py).
5. [router.py](../src/marketing_ai/api/v1/router.py).
6. [health.py](../src/marketing_ai/api/v1/health.py).

Vidéo : [FastAPI Course for Beginners](https://www.youtube.com/watch?v=tLKKmouUams). Commencer par routes, modèles, dépendances et réponses. Revenir au dépôt après ces notions ; ce cours ne décrit pas exactement son architecture ni ses versions.

Validation : dessiner les ressources ouvertes dans le lifespan et fermées à l'arrêt. Expliquer pourquoi une API peut répondre à health sans disposer d'une intégration Meta complète. Lire aussi le corps de readiness : un état dégradé n'est pas une simple équivalence 200 = tout fonctionne.

## 4. Comprendre l'identité et le multi-tenant

Lire :

1. [Principal](../src/marketing_ai/domain/identity/principal.py).
2. [Permissions et rôles](../src/marketing_ai/domain/identity/permissions.py).
3. [Vérificateur de jeton](../src/marketing_ai/core/security.py).
4. [Autorisation](../src/marketing_ai/application/identity/authorization.py).
5. [Dépendances FastAPI](../src/marketing_ai/api/dependencies.py).
6. [Contrat du host frontend](../frontend/src/features/auth/host.ts).

Complément local : [P04 identité et autorisation](learning/P04-identity-tenant-authorization.md). Les sections d'authentification du cours FastAPI précédent donnent les bases ; le projet consomme une identité plateforme au lieu d'inventer son propre login.

Validation : expliquer d'où vient seller_id, la différence entre 401/403/404, et pourquoi une permission de gestion ne permet pas de lire le vendeur voisin. Distinguer JWT plateforme et OAuth Meta.

## 5. Comprendre PostgreSQL et un premier parcours simple

Lire, dans cet ordre :

1. [Base ORM](../src/marketing_ai/infrastructure/database/base.py).
2. [Engine et sessions](../src/marketing_ai/infrastructure/database/session.py).
3. [Modèle de brouillon](../src/marketing_ai/infrastructure/database/models/campaigns.py).
4. [Contrat repository](../src/marketing_ai/domain/advertising/repositories.py).
5. [Repository SQL de brouillons](../src/marketing_ai/infrastructure/database/repositories/campaign_drafts.py).
6. [Cas d'usage create_draft.py](../src/marketing_ai/application/proposals/create_draft.py).
7. [API campaign_proposals.py](../src/marketing_ai/api/v1/campaign_proposals.py) : commencer uniquement par la création manuelle.
8. `migrations/env.py` et une migration simple du dossier `migrations/versions/`.

Vidéo : [TUTORIAL: SQLAlchemy 2.0 — Mike Bayer](https://www.youtube.com/watch?v=Uym2DHnUEno).

Test à lire : [test_create_draft.py](../tests/unit/proposals/test_create_draft.py), puis [test_campaign_draft_repository.py](../tests/integration/proposals/test_campaign_draft_repository.py).

Validation : suivre un POST manuel depuis la validation jusqu'au commit. Identifier les contraintes uniques, le filtre vendeur et l'emplacement des responsabilités. Un brouillon manuel ne crée pas à lui seul une campagne Meta complète.

## 6. Comprendre les données que l'IA a le droit d'utiliser

Lire :

1. [Contexte produit applicatif](../src/marketing_ai/application/context/product_context.py).
2. [Validation des références](../src/marketing_ai/application/proposals/reference_validation.py).
3. Les `client.py` de `infrastructure/integrations/catalog/`, `inventory/`, `orders/`, puis `content_hub/` sous `src/marketing_ai/`.
4. Les schémas des mêmes adaptateurs, après leurs clients.

Complément : [P06 adaptateurs en lecture](learning/P06-read-only-core-adapters.md).

Tests : [contrat Catalog](../tests/contract/internal/test_catalog_contract.py), puis [contrat Content Hub](../tests/contract/internal/test_content_hub_contract.py).

Validation : distinguer fait autorisé, instruction utilisateur et sortie du modèle. Identifier ce qui est vérifié par les règles avant d'appeler le modèle. Les URL et secrets de service ne doivent pas être ajoutés au contexte du prompt.

## 7. Comprendre LangGraph et la génération

Commencer par la [présentation officielle du cours LangGraph sur YouTube](https://www.youtube.com/watch?v=29XE10U6ooc), puis suivre les leçons **Simple Graph**, **Router**, **State Schema** et **State Reducers** dans le [cours officiel Introduction to LangGraph](https://academy.langchain.com/courses/intro-to-langgraph). Le lien YouTube est une présentation du cours, pas le cours complet. Les exercices du cours se font dans un environnement séparé du dépôt.

Lire :

1. [État du graphe](../src/marketing_ai/ai/state.py).
2. [Schémas de proposition](../src/marketing_ai/ai/schemas.py).
3. [Graphe de création](../src/marketing_ai/ai/graphs/campaign_creation.py).
4. [load_context.py](../src/marketing_ai/ai/nodes/load_context.py).
5. [strategy.py](../src/marketing_ai/ai/nodes/strategy.py), puis [prompt système](../src/marketing_ai/ai/prompts/campaign_strategy.md).
6. [validate_proposal.py](../src/marketing_ai/ai/nodes/validate_proposal.py).
7. [approval.py](../src/marketing_ai/ai/nodes/approval.py).
8. [Cas d'usage de génération](../src/marketing_ai/application/proposals/generate_ai_proposal.py).

Test : [test_campaign_creation_graph.py](../tests/unit/ai/test_campaign_creation_graph.py), puis [évaluation de propositions](../tests/ai_evals/test_campaign_proposal_eval.py).

Validation : redessiner les nœuds et les branches d'erreur sans regarder le code. Expliquer ce qui est dans State, ce qui est persisté après le graphe et quand une nouvelle tentative est autorisée. Le nœud approval marque un besoin de décision ; il ne réalise pas une décision humaine et n'est pas un interrupt/checkpoint natif.

## 8. Comprendre la connexion au fournisseur LLM

Lire :

1. [provider.py](../src/marketing_ai/infrastructure/llm/provider.py).
2. [client.py](../src/marketing_ai/infrastructure/llm/client.py).
3. [Transport concret](../src/marketing_ai/infrastructure/llm/openai_transport.py).
4. Revenir à [runtime/integrations.py](../src/marketing_ai/runtime/integrations.py) pour la composition.

Validation : suivre prompt → transport → JSON → validation → proposition. Identifier timeout, usage tokens, métadonnées de modèle et calcul du coût. Distinguer demande de JSON et garantie de conformité métier. Le transport courant n'expose pas d'outil de publication au LLM.

Relire les défauts d'admission concurrente et de tentatives échouées dans [les blocages actuels](verification/PRODUCTION_GAPS.md). Un compteur de coût après appel n'est pas une réservation transactionnelle avant appel.

## 9. Comprendre Meta, MCP, OAuth et le coffre

Vidéo : [The Model Context Protocol — Anthropic](https://www.youtube.com/watch?v=CQywdSdi5iA). Regarder les composants et le problème d'intégration résolu, puis revenir au contrat exact du dépôt.

Lire :

1. [Interface MetaAdsGateway](../src/marketing_ai/domain/advertising/meta_gateway.py).
2. [gateway.py](../src/marketing_ai/infrastructure/integrations/meta/gateway.py).
3. [mcp_client.py](../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py).
4. [schemas.py](../src/marketing_ai/infrastructure/integrations/meta/schemas.py).
5. [mutations.py](../src/marketing_ai/infrastructure/integrations/meta/mutations.py).
6. [token_vault.py](../src/marketing_ai/infrastructure/crypto/token_vault.py).
7. [Connexion](../src/marketing_ai/application/meta/connect.py), puis [déconnexion](../src/marketing_ai/application/meta/disconnect.py).

Tests : [contrat gateway](../tests/contract/meta/test_meta_gateway_contract.py) et [contrat publication](../tests/contract/meta/test_meta_publish_contract.py).

Validation : expliquer le parcours référence de credential → résolveur → pont → Meta. Distinguer le pont HTTP spécifique `/tools/call` du protocole MCP standard complet. Distinguer la signature de l'état OAuth du chiffrement du token. Identifier les parties OAuth/coffre réelles encore manquantes.

## 10. Comprendre approbation et publication : parcours critique

Lire :

1. [Demande d'approbation](../src/marketing_ai/application/proposals/request_approval.py).
2. [Décision](../src/marketing_ai/application/proposals/decide_approval.py).
3. [Modèle approval](../src/marketing_ai/infrastructure/database/models/approvals.py).
4. [Repository approval](../src/marketing_ai/infrastructure/database/repositories/approvals.py).
5. [Publication](../src/marketing_ai/application/campaigns/publish.py) : une méthode à la fois.
6. [Modèle execution](../src/marketing_ai/infrastructure/database/models/executions.py), puis [repository execution](../src/marketing_ai/infrastructure/database/repositories/executions.py).
7. [Repository idempotence](../src/marketing_ai/infrastructure/database/repositories/idempotency.py).
8. Revenir au handler publish dans [campaign_proposals.py](../src/marketing_ai/api/v1/campaign_proposals.py).

Compléments : [P11](learning/P11-exact-payload-approvals.md), [P12](learning/P12-idempotent-campaign-publication.md). Appliquer les statuts actuels du rapport aux constats historiques.

Tests à lire : [hash et approbation](../tests/unit/approvals/test_payload_hash.py), [régressions publication](../tests/unit/campaigns/test_publication_audit_regressions.py), [idempotence réelle SQL](../tests/integration/campaigns/test_publish_idempotency.py).

Validation : numéroter les commits SQL et entourer l'appel réseau. Expliquer ce que protègent le hash, la version, l'expiration, la clé d'idempotence et le verrou. Savoir pourquoi PUBLISHED n'est pas ACTIVE et pourquoi la lecture publique actuelle ne suffit pas à une revue indépendante complète.

## 11. Comprendre la réconciliation et les effets inconnus

Lire :

1. [reconcile.py](../src/marketing_ai/application/campaigns/reconcile.py).
2. [Repository de réconciliation](../src/marketing_ai/infrastructure/database/repositories/reconciliation.py).
3. [Helpers worker](../src/marketing_ai/workers/reconciliation.py).
4. [Action pause](../src/marketing_ai/application/campaigns/pause.py), puis [resume](../src/marketing_ai/application/campaigns/resume.py).

Tests : [timeout après création](../tests/resilience/test_meta_timeout_after_create.py) et [deux workers](../tests/resilience/test_double_worker.py).

Validation : raconter « Meta a créé, puis la connexion a été coupée » et montrer comment on cherche l'effet sans nouvelle création aveugle. Vérifier ce qui est seulement un helper et ce qui est réellement enregistré dans Celery. Ne pas confondre un mécanisme prévu avec un traitement périodique actif.

## 12. Comprendre Redis, Celery et la synchronisation

Vidéo : [Professional Task Queues in Python with Celery, RabbitMQ & Redis](https://www.youtube.com/watch?v=0gtdUkEzzn4). Retenir producteur, broker et worker ; le projet utilise Redis comme broker et PostgreSQL pour les résultats métier, sans result backend Celery. RabbitMQ dans la vidéo ne fait pas partie du projet.

Lire :

1. [celery_app.py](../src/marketing_ai/workers/celery_app.py).
2. [campaign_sync.py](../src/marketing_ai/workers/campaign_sync.py).
3. [sync_performance.py](../src/marketing_ai/application/campaigns/sync_performance.py).
4. [Client Redis](../src/marketing_ai/infrastructure/redis/client.py), puis [locks.py](../src/marketing_ai/infrastructure/redis/locks.py).
5. [Repository observations](../src/marketing_ai/infrastructure/database/repositories/performance.py).

Test : [coordination Redis réelle](../tests/integration/workers/test_redis_coordination.py).

Validation : tracer Beat → broker → worker → fournisseur → snapshot. Expliquer lease, expiration, doublon et reprise. Expliquer pourquoi des observations cumulatives Meta ne doivent pas être additionnées comme des dépenses indépendantes.

## 13. Comprendre la rentabilité et le diagnostic IA

Lire :

1. [Calculs du domaine](../src/marketing_ai/domain/advertising/analytics.py).
2. [metrics.py](../src/marketing_ai/application/analytics/metrics.py), puis [profitability.py](../src/marketing_ai/application/analytics/profitability.py).
3. [Repository analytics](../src/marketing_ai/infrastructure/database/repositories/analytics.py).
4. [API analytics](../src/marketing_ai/api/v1/analytics.py).
5. [Politique diagnostic](../src/marketing_ai/domain/advertising/diagnosis.py).
6. [Cas d'usage analyse](../src/marketing_ai/application/recommendations/analyze_campaign.py).
7. [Graphe diagnostic](../src/marketing_ai/ai/graphs/campaign_analysis.py), puis [schémas et preuves](../src/marketing_ai/ai/analysis_schemas.py).

Tests : [profitabilité](../tests/unit/analytics/test_profitability.py), puis [évaluation diagnostic](../tests/ai_evals/test_campaign_analysis_eval.py).

Validation : calculer un exemple à la main, expliquer null contre zéro, ratio contre pourcentage, contribution contre ROAS et observation contre attribution. Montrer comment l'analyse indique des données insuffisantes au lieu d'inventer une certitude.

## 14. Comprendre l'assistant et SSE

Lire :

1. [Contrats applicatifs](../src/marketing_ai/application/assistant/contracts.py).
2. [Router des intentions](../src/marketing_ai/application/assistant/router.py).
3. [send_message.py](../src/marketing_ai/application/assistant/send_message.py).
4. [Repository assistant](../src/marketing_ai/infrastructure/database/repositories/assistant.py).
5. [API assistant](../src/marketing_ai/api/v1/assistant.py).
6. [Parseur SSE navigateur](../frontend/src/features/assistant/sse.ts).
7. [workspace.ts](../frontend/src/features/assistant/workspace.ts).

Tests : [API SSE](../tests/api/test_assistant_sse.py), puis [parseur frontend](../frontend/src/features/assistant/sse.test.ts).

Validation : lister les quatre intentions et distinguer lecture métier, génération et action financière interdite. Expliquer pourquoi on utilise fetch POST, pourquoi un HTTP 200 peut terminer en FAILED et comment on relit un reçu après coupure du flux.

## 15. Comprendre le frontend de bout en bout

Lire :

1. [package.json](../frontend/package.json).
2. [main.tsx](../frontend/src/main.tsx).
3. [runtime.ts](../frontend/src/app/runtime.ts).
4. [App.tsx](../frontend/src/app/App.tsx), puis [Shell.tsx](../frontend/src/app/Shell.tsx).
5. [host.ts](../frontend/src/features/auth/host.ts), [store.ts](../frontend/src/features/auth/store.ts), puis [Gate.tsx](../frontend/src/features/auth/Gate.tsx).
6. [Client partagé](../frontend/src/shared/api/client.ts).
7. [Campagnes](../frontend/src/features/campaigns/Campaigns.tsx), puis ses [queries](../frontend/src/features/campaigns/queries.ts), [API](../frontend/src/features/campaigns/api.ts) et [contrats](../frontend/src/features/campaigns/contracts.ts).
8. [Wizard](../frontend/src/features/proposals/Wizard.tsx), puis [Review](../frontend/src/features/proposals/Review.tsx) et [workspace](../frontend/src/features/proposals/workspace.ts).
9. Revenir ensuite aux pages analytics, assistant et notifications.

Complément vidéo en français : [formation React de Grafikart](https://grafikart.fr/formations/react). C'est une formation vidéo sur le site de l'auteur, en complément des liens YouTube du parcours.

Tests : [acceptance.spec.ts](../frontend/tests/acceptance.spec.ts) et [store.test.ts](../frontend/src/features/auth/store.test.ts).

Validation : suivre un clic jusqu'au cache/API, puis refaire mentalement le parcours lors d'un changement de vendeur. Expliquer pourquoi les routes peuvent afficher une configuration bloquée sans que le routeur soit incorrect.

## 16. Comprendre sécurité, audit, configuration et exploitation

Lire :

1. [Rate limiting](../src/marketing_ai/security/rate_limit.py).
2. [Headers et limite de body](../src/marketing_ai/security/headers.py).
3. [Erreurs API](../src/marketing_ai/api/error_handlers.py).
4. [Barrière d'écriture](../src/marketing_ai/application/admin/controls.py).
5. [Audit](../src/marketing_ai/application/audit/service.py).
6. [Télémétrie](../src/marketing_ai/core/telemetry.py).
7. [Dockerfile](../Dockerfile), [Compose local](../docker-compose.local.yml), [lanceur](../scripts/dev-up.sh), puis [bootstrap](../scripts/docker/bootstrap.py).
8. [Rapport sécurité](verification/SECURITY_AND_OPERATIONS.md) et [plan de release/rollback](verification/RELEASE_AND_ROLLBACK_PLAN.md).

Vidéo : [Docker Crash Course for Absolute Beginners](https://www.youtube.com/watch?v=pg19Z8LL06w). Complément français : [Docker chez Grafikart](https://grafikart.fr/tutoriels/docker), avec des ressources anciennes à utiliser pour les concepts, pas pour recopier les commandes d'exploitation.

Validation : distinguer secret injecté, configuration publique, log et métrique ; expliquer la perte d'état Redis, les limites d'un healthcheck, les vulnérabilités observées et les conditions d'une promotion d'image. Ne pas ouvrir le vrai `.env` pendant une démonstration ou un partage d'écran.

## Le parcours minimum si l'entretien approche

Lire d'abord ces dix ensembles :

1. PROJECT_CONTEXT et BUSINESS_CONSTANTS.
2. Rapport actuel et blocages.
3. main.py et runtime/integrations.py.
4. domain/advertising/policies.py et entities.py.
5. api/dependencies.py et permissions.py.
6. create_draft.py, son repository SQL et son test.
7. Graphe de création, strategy et validate_proposal.
8. Interface MetaAdsGateway, mcp_client et coffre.
9. request_approval, decide_approval, publish et reconcile.
10. Frontend App/runtime/client/host, puis ton [guide d'entretien](GUIDE_ENTRETIEN_SOUTENANCE_FR.md).

Ensuite compléter les étapes restantes pour maîtriser tous les parcours. Lire seulement le graphe ou regarder un cours d'agents ne donne pas la maîtrise des transactions et autorités de ce projet.

## Exercices transversaux après lecture

- Dessiner une génération autorisée et annoter tous les points où le système peut refuser.
- Dessiner une publication et marquer chaque commit et chaque effet externe.
- Montrer comment une même clé est rejouée sans une nouvelle intention financière.
- Expliquer un timeout après création et la différence entre échec connu et effet inconnu.
- Faire un calcul de rentabilité à la main et retrouver la fonction qui le réalise.
- Suivre un changement de vendeur dans le frontend et le filtrage du même vendeur côté SQL.
- Nommer un composant réellement opérationnel, un composant testé avec fixtures et une intégration encore absente.

## Références : utilisation et vérification

Liens recherchés le 20 octobre 2026. Les références YouTube ci-dessus pointent vers des vidéos identifiées par leurs titres/pages ou résultats publics ; leur lecteur n'est pas toujours accessible à l'outil de consultation. Aucune vidéo complète n'a été visionnée dans cet audit, et les durées, sous-titres et compatibilités de code ne sont pas garantis. Les vidéos principales sont en anglais ; les ressources Grafikart ajoutées sont en français. Les exemples de tutoriels s'étudient séparément : ne pas remplacer les lockfiles du projet ni activer des appels facturés pour suivre une vidéo.

Pour les comportements actuels des bibliothèques, compléter avec [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api), [persistance LangGraph](https://docs.langchain.com/oss/python/langgraph/persistence), [spécification des outils MCP étudiée](https://modelcontextprotocol.io/specification/2025-11-25/server/tools), [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/) et [premiers pas Celery](https://docs.celeryq.dev/en/stable/getting-started/first-steps-with-celery.html).
