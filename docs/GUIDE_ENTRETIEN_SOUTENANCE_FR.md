# Préparer son entretien et sa soutenance — Maroc Affiliate AI Marketing Assistant

Guide vérifié le 20 octobre 2026 contre le code du dépôt. Les réponses à la première personne sont des formulations à adapter à ton travail personnel. Présente uniquement les contributions que tu peux expliquer et démontrer. Les résultats de tests sont datés ; ne les présente pas comme des mesures de production.

## 1. Le message principal à retenir

> Mon projet est un assistant marketing intégré à Maroc Affiliate. Il prépare des propositions de campagnes Meta à partir de données commerciales autorisées et aide à analyser leur performance. L'IA produit une suggestion structurée. Le backend conserve la responsabilité des règles métier, des autorisations et des actions financières. Une approbation humaine explicite sépare la proposition de la publication.

Trois idées doivent rester compréhensibles même pour un jury non spécialiste : mieux préparer les campagnes, mesurer les résultats commerciaux réellement livrés, et contrôler les risques liés à l'automatisation.

## 2. Présentation en 30 secondes

> Je travaille sur un assistant marketing IA pour les vendeurs de Maroc Affiliate. Le vendeur sélectionne un produit et un créatif, puis le système prépare une proposition publicitaire Meta. La proposition est contrôlée par des règles déterministes et soumise à une décision humaine. L'application rapproche aussi les dépenses publicitaires des commandes livrées, annulations et retours. Techniquement, j'utilise un backend FastAPI organisé en monolithe modulaire, PostgreSQL, Redis/Celery, LangGraph et un frontend React/TypeScript.

## 3. Présentation en deux minutes

> Le contexte est celui d'une plateforme de commerce avec paiement à la livraison. Une conversion publicitaire ne signifie pas forcément une vente encaissée : la commande peut être annulée ou retournée. Le besoin est donc d'aider le vendeur à créer des campagnes cohérentes avec son stock, sa marge et ses créatifs, puis à comprendre la performance à partir des résultats commerciaux réels.
>
> L'application possède deux grands parcours. Le premier prépare une proposition : récupération du contexte autorisé, contrôle d'éligibilité, génération structurée par le modèle, validation et demande d'approbation. La publication est une opération distincte qui doit vérifier à nouveau les conditions avant un appel externe. Le second parcours synchronise les observations publicitaires et commerciales pour calculer les métriques et fournir un diagnostic argumenté.
>
> Le backend est un monolithe modulaire FastAPI. Les cas d'usage coordonnent le domaine et les interfaces de persistance ou d'intégration. PostgreSQL conserve les décisions et résultats durables ; Redis et Celery prennent en charge la coordination et les traitements planifiés. LangGraph organise les étapes de génération et de diagnostic. Le frontend React consomme les API et les opérations SSE de l'assistant.
>
> Le point technique le plus important est la maîtrise des effets externes : un timeout ne prouve pas qu'une campagne n'a pas été créée. Je distingue donc les résultats connus des résultats ambigus, avec idempotence et réconciliation. La version actuelle a une infrastructure locale et des parcours isolés vérifiés ; les intégrations réelles et plusieurs garanties financières restent des prérequis explicites avant une mise en production.

## 4. Plan d'une présentation de dix minutes

| Temps indicatif | Sujet | Message |
|---|---|---|
| 1 minute | Contexte et problème | Les commandes livrées comptent davantage que la conversion déclarée |
| 1 minute | Utilisateurs et parcours | Vendeur, approbateur, administrateur plateforme |
| 2 minutes | Architecture | Responsabilités claires, persistance et intégrations |
| 2 minutes | LangGraph et connexion Meta | Orchestration bornée et passerelle contrôlée |
| 2 minutes | Sécurité et fiabilité | Isolation vendeur, approbation exacte, ambiguïté réseau |
| 1 minute | Démonstration | Distinguer local réel, fixture et fonctionnalité bloquée |
| 1 minute | Résultats et perspectives | Preuves disponibles et priorités restantes |

Ces durées sont des conseils de présentation, pas des paramètres de l'application.

## 5. Contexte métier et valeur du projet

### Quel problème résout-il ?

Le vendeur rassemble aujourd'hui des informations dispersées : produit, disponibilité, marge, visuel, compte publicitaire et commandes. Une génération de texte seule ne vérifie ni l'appartenance des ressources ni leur éligibilité commerciale.

L'assistant vise à réduire cette préparation manuelle, structurer les propositions et rendre visibles les raisons d'un refus ou d'une recommandation. Le gain de temps et l'amélioration du retour commercial restent des hypothèses à mesurer avec de vrais utilisateurs ; aucune amélioration chiffrée de chiffre d'affaires n'est démontrée.

### Pourquoi le paiement à la livraison change-t-il l'analyse ?

Une commande enregistrée peut ne jamais être confirmée ou livrée. Les dépenses publicitaires sont cependant réelles. Le projet utilise donc les résultats des commandes comme référence commerciale et conserve les conversions Meta comme une information complémentaire.

Réponse à retenir :

> Je ne confonds pas une intention d'achat avec un revenu livré. La rentabilité dépend aussi des retours, du coût des produits et de la livraison.

### Quels sont les acteurs ?

- Le vendeur ou gestionnaire prépare et consulte ses campagnes.
- L'approbateur prend une décision explicite sur une proposition déterminée.
- L'administrateur plateforme possède un contrôle global restreint des écritures Meta.
- Les services Catalog, Inventory, Orders et Content Hub restent les sources des faits commerciaux.
- Meta reste la source de l'état publicitaire externe ; le fournisseur LLM génère du contenu.

### Exemple de rentabilité à expliquer au tableau

Exemple pédagogique, distinct d'une campagne réellement exécutée :

```text
Revenu livré reconnu             4 000 MAD
Revenu retourné à déduire          400 MAD
Dépense publicitaire              600 MAD
Commandes livrées                   20
Coût de livraison par commande      35 MAD
Coût des produits               1 600 MAD

Revenu net = 4 000 - 400 = 3 600 MAD
Livraison = 20 × 35 = 700 MAD
Coût total = 600 + 700 + 1 600 = 2 900 MAD
Contribution = 3 600 - 2 900 = 700 MAD
ROAS livré = 3 600 / 600 = 6
```

Un ROAS de 6 n'est pas un bénéfice de 6 MAD par MAD : il rapporte du revenu net à la dépense publicitaire. La contribution retranche d'autres coûts. Le coût de livraison de 35 MAD est une hypothèse MVP configurable, pas une moyenne opérationnelle mesurée.

Source : [règles métier centrales](../BUSINESS_CONSTANTS.md), [calculs de rentabilité](../src/marketing_ai/domain/advertising/analytics.py).

## 6. Technologies : le rôle et la justification

| Technologie | Rôle dans ce dépôt | Réponse à « pourquoi ? » | Limite ou compromis |
|---|---|---|---|
| Python | Backend, domaine, orchestration IA | Écosystème IA et contrats typés | async ne rend pas le calcul CPU parallèle |
| FastAPI | Routes HTTP, dépendances, OpenAPI | Validation et API explicites | La logique métier doit rester hors des handlers autant que possible |
| Pydantic | Configuration, requêtes, réponses et sorties IA | Rejeter les données invalides aux frontières | Une structure valide peut rester factuellement fausse |
| PostgreSQL | Propositions, approbations, exécutions, observations | Transactions, contraintes, concurrence | Aucun commit SQL n'annule un appel Meta déjà effectué |
| SQLAlchemy async | Sessions et repositories | Accès SQL structuré et non bloquant pour l'I/O | Le pool et les transactions doivent être bornés |
| Alembic | Évolution du schéma | Migrations traçables et testables | Un downgrade n'est pas une stratégie universelle de rollback |
| Redis | Broker Celery, quotas et coordination éphémère | Partage entre plusieurs processus | Le redémarrage peut perdre un état éphémère ; pas source de vérité financière |
| Celery | Exécution de tâches hors requête HTTP | Workers séparés, reprises et limites | Livraison répétée possible ; tâches à rendre idempotentes |
| Celery Beat | Planification | Déclencher synchronisation et rétention | Un scheduler actif ne prouve pas le succès du traitement |
| LangGraph | Génération et diagnostic par étapes | État et branches explicites | Persistance durable à configurer explicitement si souhaitée |
| Interface LLM | Séparer le modèle du métier | Tester avec un fournisseur simulé, remplacer un transport | Tous les modèles n'ont pas la même qualité ni le même contrat |
| React + TypeScript | Interface vendeur | Composants et contrats explicites | Les permissions frontend ne remplacent jamais celles de l'API |
| React Router | Navigation | Séparer listes, détails, préparation et analyse | Une garde commune peut masquer les pages si le host est absent |
| TanStack Query | Lectures et cache client | États de chargement, invalidation, pagination | Cache à isoler et purger lors d'un changement d'identité |
| Zod | Validation des réponses côté navigateur | Ne pas faire confiance aux types TypeScript seuls | Un type compile-time ne valide pas du JSON reçu |
| Docker Compose | API, SQL, Redis, worker, scheduler, frontend local | Démarrage reproductible avec réseaux explicites | N'apporte ni données métier, ni comptes externes, ni validation production |
| OpenTelemetry | Traces de requêtes et tâches | Suivre les traversées de composants | Export et métadonnées à protéger |
| Prometheus / Sentry | Métriques / remontée d'erreurs | Observer erreurs, latences, files et incidents | Leur présence dans le code ne prouve pas l'exploitation opérationnelle |
| Pytest / Playwright / Vitest | Tests backend, navigateur et frontend | Tester à plusieurs niveaux | Les fixtures ne prouvent pas une intégration réelle |

Versions de référence : Python 3.14, SQLAlchemy 2.x, LangGraph 1.x selon les contraintes du projet ; versions exactes installées dans `uv.lock`. Les versions frontend sont fixées dans `frontend/package.json` et son lockfile. Préfère expliquer les responsabilités plutôt que réciter des numéros.

## 7. Architecture : réponse courte puis explication

Réponse courte :

> J'ai retenu un monolithe modulaire avec une séparation présentation, application, domaine et infrastructure. Il permet de conserver des transactions locales simples tout en isolant les dépendances externes derrière des interfaces.

### Vue générale

```mermaid
flowchart TD
    Host[Plateforme Maroc Affiliate et identité] --> UI[Frontend React]
    UI -->|HTTPS REST et POST SSE| API[FastAPI]
    API --> UC[Cas d'usage applicatifs]
    UC --> Rules[Domaine et politiques déterministes]
    UC --> DB[(PostgreSQL)]
    UC --> Graph[LangGraph]
    Graph --> LLM[Interface LLM puis fournisseur]
    UC --> Commerce[Adaptateurs Catalog Inventory Orders Content Hub]
    UC --> Gateway[MetaAdsGateway]
    Gateway --> Bridge[Pont HTTP compatible avec le contrat du dépôt]
    Bridge --> Meta[Meta Graph API]
    API --> Redis[(Redis)]
    Beat[Celery Beat] --> Redis
    Redis --> Worker[Celery worker]
    Worker --> DB
    Worker --> Commerce
    Worker --> Gateway
```

Les boîtes externes représentent des dépendances de l'architecture cible. Leur intégration réelle n'est pas entièrement fournie dans l'environnement courant.

### Les quatre couches

1. **Présentation** : reçoit HTTP, valide la forme, obtient l'identité, traduit les erreurs. Exemple : `api/v1/campaign_proposals.py`.
2. **Application** : coordonne un cas d'usage, par exemple demander une approbation ou préparer une publication. Elle détermine quelles opérations appeler et dans quel ordre.
3. **Domaine** : représente les concepts et invariants : argent, éligibilité, état d'exécution, résultat ambigu, règles de stock et budget.
4. **Infrastructure** : implémente SQL, HTTP, Redis, le transport LLM et l'accès aux credentials.

Les interfaces permettent au métier de dépendre d'un contrat plutôt que d'un client fournisseur. Le point de composition construit les implémentations concrètes et les injecte.

Nuance honnête : certaines dépendances de route composent encore directement des objets d'infrastructure. Il s'agit d'une organisation inspirée des ports/adaptateurs et d'une architecture en couches, pas d'une séparation pure sans aucun couplage technique.

### Pourquoi pas des microservices ?

> Le périmètre et l'équipe ne justifient pas encore le coût de transactions distribuées, de déploiements multiples et de communication interservices supplémentaires. Les modules internes permettent déjà de séparer les responsabilités. Je distribuerais seulement un composant dont le besoin de charge, d'isolation ou d'équipe serait mesuré.

Les services commerciaux déjà existants restent externes. Plusieurs conteneurs API/worker ne transforment pas le backend en architecture microservices : ils exécutent les responsabilités du même système applicatif.

### Où lire la composition réelle ?

[main.py](../src/marketing_ai/main.py) crée l'application et gère son cycle de vie. [runtime/integrations.py](../src/marketing_ai/runtime/integrations.py) installe les adaptateurs selon la configuration complète disponible. Au shutdown, les connexions et ressources sont fermées.

## 8. Une requête du clic jusqu'à PostgreSQL

Réponse orale :

> Le composant React appelle un client API partagé. Ce client obtient le bearer auprès de l'identité de la plateforme. FastAPI vérifie le jeton, la permission et l'admission Redis. Le cas d'usage utilise l'identité vérifiée pour charger uniquement les ressources du vendeur. Le repository exécute la requête SQL. L'API renvoie une réponse typée ou une erreur canonique avec un identifiant de requête.

Points attendus lors d'une relance technique :

- Le vendeur provient du principal vérifié ; un champ du body ne permet pas de choisir un autre tenant.
- Un paramètre UUID identifie une ressource, il ne donne pas le droit d'y accéder.
- Le cache frontend dépend du vendeur, du principal, de l'époque d'identité et des filtres utiles.
- Une réponse tardive du vendeur A doit être annulée/ignorée après le passage au vendeur B.
- Le backend reste l'autorité, même si le bouton est caché dans l'interface.

## 9. LangGraph : comprendre précisément son usage

### LangGraph, LLM et LangChain : quelle différence ?

Le **LLM** génère une sortie à partir d'une entrée. **LangGraph** organise les étapes d'un traitement avec état. **LangChain** propose d'autres abstractions d'intégration ; son utilisation n'est pas un prérequis pour expliquer le graphe du dépôt. Un framework d'orchestration ne garantit pas la pertinence ou la sécurité des décisions générées.

La documentation officielle décrit un graphe par son état, ses nœuds et ses arêtes : [Graph API LangGraph](https://docs.langchain.com/oss/python/langgraph/graph-api).

### Quel graphe avons-nous vraiment ?

Source : [campaign_creation.py](../src/marketing_ai/ai/graphs/campaign_creation.py).

```mermaid
flowchart LR
    Start[START] --> Context[load_context]
    Context -->|Contexte autorisé et éligible| Strategy[strategy]
    Context -->|Erreur| Stop[END]
    Strategy -->|Réponse exploitable| Validate[validate]
    Strategy -->|Erreur fournisseur| Stop
    Validate -->|JSON invalide et reprises restantes| Strategy
    Validate -->|Proposition valide| Approval[approval]
    Validate -->|Erreur définitive| Stop
    Approval --> Stop
```

### Que contient l'état ?

`CampaignCreationState` est un `TypedDict` avec notamment : commande, contexte, sortie brute, réponse fournisseur, proposition validée, compteur de tentatives, erreur, motif de politique et indicateur d'approbation requise. `TypedDict` aide au typage ; Pydantic réalise la validation runtime des sorties structurées.

### Que fait chaque nœud ?

**load_context** : charge les ressources autorisées et contrôle l'éligibilité à partir du stock, de la marge et des faits de commandes disponibles. Il peut terminer le parcours avant tout coût de génération.

**strategy** : construit les contraintes et un contexte minimal, puis appelle l'interface LLM. Dans le code actuel, les éléments envoyés comprennent les références/contraintes de campagne et des informations produit/créatif limitées. Ne prétends pas que le modèle reçoit toutes les données de commandes : une partie sert aux validations déterministes en amont.

**validate** : parse la sortie avec un schéma Pydantic, contrôle sa correspondance avec les contraintes d'entrée et applique un filtrage déterministe du texte publicitaire. Un JSON valide n'est qu'une première condition.

**approval** : retourne `approval_required=True` puis le graphe se termine. Ce nœud ne signe aucune décision humaine, ne publie pas et ne suspend pas le graphe avec `interrupt()`.

### Pourquoi ce choix plutôt qu'une seule fonction ?

> Une fonction aurait été suffisante pour un prototype linéaire. Le graphe rend les branches d'erreur, les reprises structurées et les étapes testables plus explicites. Je garde cependant un workflow borné et prévisible plutôt qu'une autonomie ouverte.

### Comment éviter une boucle infinie ?

Le maximum d'étapes est injecté dans `recursion_limit`. Les nouvelles tentatives de sortie structurée sont bornées séparément. Dans la configuration MVP approuvée, il existe 12 étapes maximales et 2 reprises structurées, soit au plus 3 tentatives du modèle si les autres limites le permettent. Les étapes du graphe ne sont pas équivalentes au nombre d'appels LLM.

### La mémoire du graphe survit-elle à un redémarrage ?

> Le graphe actuel est compilé sans checkpointer natif. Les propositions, approbations et opérations sont persistées séparément dans PostgreSQL. Je distingue donc la persistance métier de la reprise d'un graphe au milieu de ses nœuds. Pour ajouter une reprise native, il faudrait intégrer un checkpointer et identifier ses threads, puis tester la compatibilité avec les effets externes.

La persistance native LangGraph repose sur un checkpointer : [documentation officielle](https://docs.langchain.com/oss/python/langgraph/persistence). Le `thread_id` d'un assistant métier ne crée pas automatiquement un checkpoint LangGraph.

### Et pour le diagnostic ?

Le graphe de diagnostic charge les métriques autorisées, produit une analyse structurée et valide son ancrage dans les éléments de preuve. Il conserve des métadonnées de modèle, tokens, coût et incertitude. La recommandation demeure consultative : elle n'exécute pas une hausse de budget ou un changement de statut.

## 10. MCP : définition, contrat réel et chemin d'intégration

### Réponse courte à retenir

> MCP est un protocole d'échange entre une application hôte et des serveurs fournissant des outils ou du contexte. LangGraph organise le workflow ; MCP standardise la frontière d'intégration. Dans mon dépôt, le domaine utilise surtout MetaAdsGateway. L'adaptateur actuel échange avec un pont HTTP à outils nommés ; sa conformité complète au MCP standard reste à démontrer.

### Architecture standard

MCP distingue un host, ses clients et des serveurs spécialisés. La spécification décrit des messages JSON-RPC et une négociation de capacités. Le protocole propose notamment des outils avec des schémas d'entrée. Références de la version documentaire étudiée : [architecture MCP 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/architecture), [outils MCP 2025-11-25](https://modelcontextprotocol.io/specification/2025-11-25/server/tools). Ces liens fixent une version d'étude, sans prétendre qu'elle est la plus récente.

Le mot « host » de MCP désigne l'application qui coordonne les clients MCP. `marocAffiliateHost` désigne ici le bridge frontend d'identité : ce sont deux concepts différents.

### Ce que le code fait réellement

Source : [mcp_client.py](../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py).

Le client envoie un POST vers `/tools/call` avec un objet `tool` et `arguments`. Les noms d'outils sont fixés par le code, par exemple `meta.ads.accounts.list` ou `meta.ads.campaigns.insights.get`. Une référence de credential est résolue côté serveur puis utilisée dans l'en-tête Authorization. Les réponses sont traduites vers les types de la passerelle métier.

Exemple pédagogique de corps correspondant à ce contrat, sans credential :

```json
{
  "tool": "meta.ads.campaigns.insights.get",
  "arguments": {
    "account_id": "act_demo",
    "campaign_id": "campaign_demo",
    "date_start": "2026-10-01",
    "date_end": "2026-10-02"
  }
}
```

Ces identifiants sont uniquement illustratifs. Aucune commande n'est exécutée par cet exemple.

### Pourquoi ne pas appeler cela un serveur MCP standard complet ?

Dans la spécification étudiée, `tools/call` est une méthode JSON-RPC avec un identifiant de requête et des paramètres nommés. Le dépôt utilise un corps HTTP spécifique et n'apporte pas ici la démonstration du cycle protocolaire complet. Le nom d'une classe ou d'une URL n'établit pas l'interopérabilité. Un serveur MCP arbitraire ne peut donc pas être configuré sans vérifier sa compatibilité.

### Comment terminer proprement l'intégration ?

Plan de conception à présenter, distinct du travail déjà livré :

1. Fixer le contrat visé : pont compatible avec le dépôt ou véritable client/serveur MCP selon une version choisie.
2. Si MCP standard est choisi, s'appuyer sur un SDK officiel compatible et vérifier les capacités, le transport et les schémas négociés.
3. Définir une petite surface d'outils, d'abord en lecture, avec validation serveur des entrées et sorties.
4. Relier chaque requête à une identité et à un compte publicitaire réellement autorisés. Une description d'outil ne remplace pas une autorisation.
5. Implémenter côté serveur les appels Meta, le traitement des quotas, les erreurs sûres et le cloisonnement des secrets.
6. Conserver les écritures derrière les cas d'usage d'approbation et d'exécution ; éviter de donner un outil de publication libre au modèle.
7. Tester le transport, les contrats, les comptes étrangers et les timeouts avec un environnement isolé avant d'utiliser un compte réel autorisé.

### Pourquoi conserver MetaAdsGateway ?

> Le domaine doit parler de compte, campagne, statut et résultat de publication. Il ne devrait pas connaître les noms d'outils MCP, le format HTTP ou les objets bruts de Meta. La passerelle absorbe ces détails et permet de remplacer l'adaptateur par une API directe ou un transport protocolaire sans réécrire les règles métier.

### Est-ce que le LLM appelle lui-même ces outils ?

Dans la génération actuelle, le modèle ne reçoit aucun outil exécutable de mutation. Le backend charge le contexte puis appelle le fournisseur de sortie structurée. Le registre en lecture seule indique une capacité autorisée ; ce n'est pas une preuve d'une boucle automatique de tool-calling. Ne dessine pas un lien direct « LLM → publication Meta ».

## 11. Toutes les connexions : qui parle à qui ?

| Liaison | Identification / autorité | Où sont les secrets ? |
|---|---|---|
| Navigateur → API | Bearer obtenu du host de plateforme | Jeton en mémoire selon le bridge ; jamais clé de signature dans React |
| API → PostgreSQL | URL/identité DB configurée | Configuration serveur protégée |
| API/worker → Redis | URL et credential locaux ou déployés | Configuration serveur protégée |
| API → services commerciaux | Identité de service et contexte vendeur autorisé | Serveur uniquement |
| Application → fournisseur LLM | Clé API serveur | Configuration serveur ; jamais dans le prompt |
| API/worker → pont Meta | Credential résolu à partir d'une référence protégée | Coffre/résolveur serveur, hors réponses frontend |
| Pont → Meta | Autorisation publicitaire du compte | Intégration externe protégée |
| Beat → worker | Message Celery via Redis | Broker configuré ; message ≠ autorisation métier |

### JWT, OAuth et clé API : les distinguer

- **JWT plateforme** : transporte des claims vérifiés sur l'utilisateur et son contexte vendeur.
- **OAuth Meta** : permet au vendeur de déléguer un accès Meta selon des scopes ; ce n'est pas la connexion de l'utilisateur à l'API métier.
- **Clé fournisseur LLM** : autorise le backend à utiliser un service facturé ; elle ne doit pas donner d'autorité sur les campagnes.

Le vérificateur plateforme courant attend HS256, issuer et audience configurés. Une identité RS256/JWKS demanderait une intégration correspondante ; modifier une URL ne change pas l'algorithme accepté.

### À quoi servent les factories ?

`META_TOKEN_VAULT_FACTORY` et `META_CREDENTIAL_RESOLVER_FACTORY` identifient du code Python installé, sous la forme `module:callable`. Le point de composition appelle ce code pour construire l'implémentation protégée. Ces paramètres ne sont pas des tokens ni des noms de serveurs.

## 12. OAuth Meta et protection des credentials

Parcours cible à expliquer : début de connexion authentifié → état lié au vendeur/session et limité dans le temps → autorisation Meta → callback de confiance → vérification de l'état → échange du code → stockage protégé du credential → lecture des comptes autorisés → liaison explicite au vendeur.

Dans le dépôt, le début de connexion et les services de cycle de vie existent, mais le callback public/code-exchange et la composition réelle restent à terminer. Une réponse de `/meta/connections/start` ne prouve pas un compte connecté.

`OAuthStateSigner` signe l'état avec HMAC et vérifie son expiration. Une signature protège l'intégrité ; elle ne chiffre pas le contenu. La liaison de session et la protection contre la réutilisation doivent être vérifiées dans le parcours complet, pas déduites de la signature seule.

`EnvelopeTokenVault` utilise des interfaces d'encryptor et de secret manager et retourne une référence opaque. Il ne constitue pas, seul, une implémentation KMS opérationnelle. Ne cite pas un algorithme de chiffrement ou un fournisseur de coffre qui n'est pas réellement configuré.

Réponse à « pourquoi pas le token Meta dans une colonne simple ? » :

> Je veux limiter la propagation du secret, faciliter sa révocation et séparer les données métier de la capacité d'utiliser un compte publicitaire. Le domaine manipule une référence, et seul l'adaptateur autorisé résout le credential au moment nécessaire.

## 13. Approvisionnement d'une proposition et approbation

### Les étapes exactes

1. Le vendeur choisit des références qui lui sont autorisées.
2. Le backend applique l'admission et les règles d'éligibilité.
3. Le graphe produit une proposition JSON et le serveur la valide.
4. La proposition est persistée avec ses références, sa version et les métadonnées IA.
5. Une demande d'approbation lie la décision à une version et un hash de payload, avec expiration.
6. Un utilisateur possédant la permission d'approbation accepte ou refuse explicitement.
7. Une publication distincte revalide et exécute sous contrôle serveur.

Le brouillon manuel et la génération IA sont deux parcours distincts. Le POST de génération crée un nouveau brouillon ; il ne modifie pas automatiquement un brouillon arbitraire.

### Pourquoi lier l'approbation au contenu exact ?

> Une autorisation « publier quelque chose » serait trop large. L'accord porte sur un compte, un budget, un créatif et un contenu déterminés. Le hash permet de détecter une divergence du matériel ; la version et l'expiration permettent de rejeter un accord devenu inapplicable.

Un hash n'est pas une signature de l'approbateur. L'identité et la permission de l'acteur, la décision stockée et les contraintes serveur lui donnent son sens.

### Limite actuelle importante

Le serveur persiste du matériel IA, mais le GET public de proposition ne retourne pas l'intégralité des éléments nécessaires à une revue indépendante et rechargeable. Le frontend ne doit pas reconstruire cette autorité à partir de son cache. La lecture canonique complète est un travail restant avant d'activer une vraie revue indépendante.

## 14. Publication et cohérence distribuée

### Pourquoi plusieurs commits ?

La publication prépare une exécution durable, la réclame, appelle le fournisseur puis persiste le résultat. Un appel réseau et un commit PostgreSQL ne forment pas une seule transaction atomique. Les frontières doivent rendre visible ce qui était préparé, envoyé et observé.

```mermaid
sequenceDiagram
    participant V as Gestionnaire autorisé
    participant A as API et cas d'usage
    participant D as PostgreSQL
    participant M as Passerelle Meta
    V->>A: Publier avec une clé stable
    A->>D: Préparer ou retrouver l'exécution
    A->>D: Réclamer l'exécution et committer
    A->>A: Revalider et vérifier la barrière d'écriture
    A->>M: Créer les objets en PAUSED
    alt Résultat complet connu
        M-->>A: Identifiants externes
        A->>D: Enregistrer PUBLISHED et consommation
    else Timeout ou résultat partiel
        A->>D: Enregistrer RECONCILIATION_REQUIRED
    end
    A-->>V: Reçu et statut métier
```

### Le scénario décisif : Meta crée, la réponse se perd

Réponse attendue :

> Je ne conclus ni réussite ni absence d'effet. Je conserve l'identité d'opération et le résultat inconnu, puis je recherche l'objet externe dans le compte autorisé. Une nouvelle création aveugle pourrait dupliquer les campagnes. Je réconcilie donc l'observation avant de décider si une reprise est sûre.

### Idempotence, concurrence et exactement une fois

Une clé stable identifie la même intention logique. Une réutilisation avec un payload différent doit provoquer un conflit. Les contraintes uniques et verrous SQL protègent la concurrence locale. Leur efficacité externe dépend aussi des garanties de la passerelle et de l'observation distante.

Ne promets pas une livraison réseau « exactement une fois ». La cible est un effet métier unique et observable malgré une livraison ou des requêtes répétées. Les tests montrent un cas de replay sans second appel de la passerelle, pas une garantie universelle de toute API distante.

### Pourquoi PAUSED ?

Une publication réussie indique que les objets prévus existent. Elle ne doit pas être assimilée à une activation qui dépense. Le passage à ACTIVE constitue une action financière distincte avec ses contrôles. Les garanties complètes de reprise pause/resume restent à terminer dans la version actuelle.

### Pourquoi pas un rollback SQL pour annuler Meta ?

Parce que PostgreSQL ne peut pas effacer l'effet déjà exécuté dans un autre système. Une compensation serait une nouvelle action externe à autoriser et tracer. La réconciliation cherche d'abord à connaître l'état réel.

## 15. Base de données et concurrence

### Les groupes de tables à connaître

| Groupe | Tables principales | Pourquoi les séparer ? |
|---|---|---|
| Connexion | meta_connections, meta_ad_account_links | Cycle de vie du credential et comptes autorisés |
| Proposition | campaign_drafts | Matériel et version de la proposition |
| Décision | approvals | Identité, hash, version et période d'autorité |
| Exécution | campaign_executions, idempotency_records | Tentative, replay et effet externe observable |
| Observations | campaign_performance_snapshots, campaign_commerce_snapshots | Provenance publicitaire et commerciale séparées |
| Conseil | campaign_recommendations | Diagnostic et éléments de preuve |
| Assistant | assistant_threads, assistant_operations, assistant_messages | Historique et reçu durable d'opération |
| Gouvernance | audit_events, write_controls, seller_notifications | Traçabilité, barrière et événements vendeur |

Les noms ci-dessus correspondent aux modèles actuels. Les produits et commandes détaillés restent la responsabilité des services commerciaux.

### Clés et indexes

Les UUID identifient les objets. Les recherches utilisent le vendeur et l'objet ; les contraintes composites préviennent certaines associations incohérentes entre tenants. Une contrainte unique sur vendeur/clé d'idempotence protège une intention répétée. Les indexes suivent les prédicats de recherche et les ordres de pagination.

Pour une requête lente : reproduire, observer le plan SQL, volume et sélectivité, puis mesurer l'effet d'un index. Ajouter des indexes partout augmente le coût des écritures et le stockage.

### Verrou pessimiste et version optimiste

Un verrou de ligne sérialise une section critique concurrente. Une version attendue refuse une modification fondée sur un état ancien. Les deux résolvent des problèmes complémentaires. Le niveau d'isolation de PostgreSQL ne remplace pas la définition de l'invariant métier.

### Pourquoi les montants sont des entiers ?

Les budgets et montants persistés utilisent des centimes MAD pour éviter les approximations binaires des float et rendre les bornes explicites. Certaines politiques utilisent Decimal pour les pourcentages ; les ratios de rentabilité peuvent être représentés exactement par Fraction puis sérialisés sous forme décimale documentée.

### Pourquoi le snapshot ?

Conserver date d'observation, origine et version de configuration permet d'interpréter le résultat historique. Changer un coût de livraison ne doit pas réécrire silencieusement la rentabilité passée. Un snapshot peut être incomplet ou provisoire : son existence ne le rend pas définitif.

## 16. Redis, Celery et tâches de fond

Réponse courte :

> PostgreSQL conserve l'état durable. Redis sert au broker et à la coordination éphémère. Celery exécute les tâches hors requête HTTP, et Beat déclenche les traitements planifiés. Je distingue le message, l'exécution et le résultat métier persisté.

Les messages contiennent des identifiants et des périodes utiles, sans token Meta ou contenu client inutile. Les workers rechargent et contrôlent les ressources persistées. Le broker n'est pas une source d'autorisation.

Le worker utilise des limites de temps et de concurrence, des serializers JSON et des reprises bornées. Le projet n'utilise pas de result backend Celery : les résultats métier se lisent dans PostgreSQL.

### Que se passe-t-il si une tâche arrive deux fois ?

Elle doit retrouver une observation ou opération déjà traitée et préserver les contraintes de déduplication. Une lease Redis peut limiter les exécutions simultanées mais n'est pas une preuve durable d'unicité. Une lease peut expirer et une redélivrance est possible.

### Que se passe-t-il si Redis est indisponible ?

Les opérations dépendantes de l'admission distribuée échouent de façon contrôlée. La liveness peut rester disponible. PostgreSQL conserve les décisions déjà committées. Après reprise, il faut vérifier la consommation et les invariants, pas uniquement le statut du conteneur.

### Attention aux métriques cumulées

Si Meta retourne le cumul journalier à plusieurs heures, additionner chaque observation multiplie artificiellement la dépense. Les observations et la date de reporting doivent donc être interprétées avec leur sémantique de source.

### Limite de planification actuelle

Beat enregistre la synchronisation de performance et la rétention de l'assistant. Les helpers de réconciliation existent mais leur présence ne signifie pas qu'une tâche périodique de récupération est câblée. Cette composition reste un blocage documenté.

## 17. Assistant et POST SSE

L'assistant expose quatre intentions : expliquer une campagne, inspecter les métriques, lire les recommandations et commencer une proposition. Les trois premières peuvent s'appuyer sur des cas d'usage existants ; toutes les réponses ne nécessitent pas un appel génératif au LLM.

### Pourquoi SSE ?

> Le besoin est de pousser au navigateur des événements de progression et un résultat. SSE convient à ce sens serveur vers navigateur. J'utilise fetch avec un POST authentifié, car la requête contient un body et un bearer ; ce n'est pas un EventSource natif.

Événements utiles : status, text, proposal_ready, recommendation_ready, error et done. Il s'agit d'événements métier et de résultats, pas nécessairement d'une diffusion token par token du modèle.

### Si le navigateur se déconnecte ?

Arrêter l'écoute ne prouve pas que le serveur a annulé le travail. L'opération durable possède un identifiant exposé et un endpoint de lecture. Le navigateur interroge ce reçu ou rejoue délibérément la même intention avec la même clé lorsque le contrat le permet. Il ne crée pas automatiquement une nouvelle génération.

### HTTP 200 peut-il contenir un échec ?

Oui : les en-têtes du flux peuvent déjà avoir été envoyés. Le résultat métier est indiqué dans error/done et dans le reçu durable. Le client doit traiter un flux coupé, incomplet ou malformé comme une issue inconnue tant qu'il n'a pas d'observation faisant autorité.

## 18. Sécurité : questions attendues

### Authentification ou autorisation ?

L'authentification établit l'identité. L'autorisation décide si cette identité peut lire ou agir sur cette ressource. Un JWT valide ne donne pas automatiquement accès à toutes les campagnes.

### RBAC ou ownership ?

Le RBAC accorde une capacité, par exemple ads.manage. L'ownership impose que le vendeur possède la ressource. Les deux contrôles sont nécessaires. Les conditions supplémentaires de compte actif, approbation, stock et budget sont des politiques contextuelles.

### Pourquoi l'admin vendeur ne suffit pas pour le contrôle global ?

Le contrôle global exige une autorité d'administration plateforme et la permission ads.admin. Le rôle publicitaire d'un vendeur ne doit pas lui donner le pouvoir de bloquer ou réactiver tous les autres vendeurs.

### Comment limiter l'injection dans les prompts ?

Le backend construit les contraintes autorisées et délimite le contexte non fiable. Le modèle n'a pas d'outil financier exécutable ; ses sorties sont validées. Cette défense réduit le risque mais ne prouve pas une immunité aux injections ni la conformité publicitaire de tous les textes générés.

### Hallucination et preuve

Le modèle reçoit des faits sélectionnés et doit fournir une structure contrôlée. Le diagnostic vérifie les références de preuve. Les valeurs financières et règles restent calculées par du code. La qualité linguistique et factuelle doit être évaluée sur des exemples français/arabe/darija autorisés ; un schéma JSON ne garantit pas cette qualité.

### CORS est-il un système de permissions ?

Non. CORS règle l'accès depuis un navigateur selon l'origine. Un client serveur peut émettre des requêtes autrement ; l'API doit toujours vérifier son bearer et ses droits. L'origine frontend locale doit être autorisée exactement.

### XSS et contenu IA

Le texte généré reste une donnée non fiable : éviter le rendu HTML arbitraire et les liens dangereux. React échappe le texte ordinaire mais un usage de HTML brut ou d'URL non contrôlée peut contourner cette protection. Les tests et la politique CSP contribuent à la défense.

### Une erreur doit-elle retourner la stack trace ?

Non. L'API renvoie un code stable, un message sûr et un request_id. Les observations serveur restent filtrées et corrélables. Les secrets, données personnelles et URLs contenant des credentials ne doivent pas apparaître dans les traces.

## 19. Coûts IA : réponse honnête à une question difficile

La configuration possède des limites de tokens, timeout, reprises, nombre quotidien de propositions et plafond de coût. Ces valeurs sont centralisées. Leur présence n'est pas une preuve que toutes les dépenses concurrentes sont correctement réservées.

Deux défauts importants restent identifiés : la génération peut admettre simultanément plusieurs appels sans réservation commune, et certaines tentatives échouées ne sont pas entièrement enregistrées dans le coût durable partagé.

Réponse à retenir :

> Le plafond est une exigence métier, et l'audit a montré que sa garantie concurrente doit être renforcée. La correction visée est un ledger PostgreSQL commun aux parcours proposition, diagnostic et assistant. Il doit réserver avant l'appel, enregistrer chaque tentative même invalide, solder une seule fois et conserver une réserve lorsque la facturation est incertaine. Je n'active pas la génération facturée en prétendant que le contrôle est déjà complet.

Ne propose pas un simple compteur Python ou un verrou de processus : plusieurs API et workers peuvent agir en parallèle. Un log de coût n'est pas un mécanisme d'admission transactionnelle.

## 20. System design : répondre au tableau

### « Comment concevriez-vous ce système ? »

1. Clarifier le nombre de vendeurs, les parcours, les contraintes financières, le délai attendu et la portée de l'autorisation.
2. Définir les invariants : isolation, aucun effet financier sans contrôle, conservation des décisions et traitement des résultats inconnus.
3. Identifier les sources de vérité : commerce, Meta et base locale pour leurs responsabilités respectives.
4. Dessiner API, application, DB, file de tâches et adaptateurs externes.
5. Détailler le parcours critique de publication avant d'ajouter du cache.
6. Choisir les modèles de données, clés d'idempotence, index et frontières transactionnelles.
7. Traiter timeouts, doublons, panne DB, saturation et révocation de credential.
8. Mesurer puis dimensionner ; présenter les compromis.

### « Et si on multiplie la charge par dix ? »

> Je commencerais par mesurer la part de temps SQL, fournisseur, génération et sérialisation. L'API peut être répliquée si les états durables et quotas sont partagés. Les workers se dimensionnent indépendamment, sous les quotas externes et la capacité DB. Je contrôlerais les connexions totales, la profondeur/ancienneté des files et l'équité entre vendeurs avant d'ajouter de nouvelles instances.

Le nombre de processus multiplie les pools de connexions. Ajouter des workers peut aggraver la saturation et les quotas. Une mise à l'échelle n'est pas automatiquement linéaire.

### « Qu'est-ce qui doit être fortement cohérent ? »

Décision, consommation d'approbation, unicité d'intention et état local des opérations exigent des contraintes transactionnelles appropriées. Les métriques synchronisées sont des observations retardées ; leur fraîcheur et leur caractère provisoire doivent être visibles. On ne peut pas imposer à Meta une transaction SQL commune.

### « Comment éviter qu'un gros vendeur monopolise le service ? »

Combiner admission par vendeur/principal, budgets IA, quotas fournisseur et dispatch borné. Une isolation plus forte des files ou une planification équitable peut être proposée après mesure ; ne prétends pas qu'un ordonnanceur équitable avancé existe déjà.

### « Où ajouter un outbox ? »

Si le produit exige qu'un commit métier entraîne de manière fiable la publication d'un message, un outbox transactionnel puis un dispatcher sont une option. Le consommateur reste idempotent. Ce pattern n'est pas démontré dans le schéma courant et ne rend pas l'appel fournisseur atomique.

### « Quel cache ajouter ? »

Des lectures non critiques peuvent être mises en cache avec une fraîcheur explicite. Pour une action financière, le stock ou l'approbation doivent être revalidés à la source prévue. Un cache ne doit pas devenir l'autorité sur le budget ou une décision humaine.

## 21. Déploiement, Docker et observabilité

### Démarrage local

```bash
cd /home/oussama/Documents/marketing_ai
./scripts/dev-up.sh
./scripts/dev-compose.sh --profile frontend up -d --build --wait frontend
```

Le lanceur prépare des secrets locaux, des fichiers privés et les services. Il ne crée pas les comptes Meta, services commerce, identité réelle ou clé IA. Le dernier journal utilisateur a révélé un problème de décodage de la liste Content Hub par le bootstrap ; il figure dans la checklist manuelle. Ne masque pas cet incident si la démonstration l'utilise.

### Liveness et readiness

La liveness indique que le processus répond. La readiness vérifie certaines dépendances ; son corps fournit aussi l'état de fond selon la composition. Aucune des deux ne signifie que tous les fournisseurs sont connectés ou qu'une campagne peut être publiée.

### Traces, logs et métriques

Le request_id sert au support/corrélation ; une trace relie les spans du parcours. Les métriques servent à mesurer des distributions et taux agrégés. Éviter de placer chaque seller_id ou campaign_id comme label de métrique : cela augmente la cardinalité et peut divulguer des informations.

### Release et rollback

La cible décidée est un Docker host avec environnements GitHub protégés : tester en staging, obtenir l'approbation humaine, promouvoir les mêmes digests frontend/backend. Le rollback doit respecter la compatibilité de schéma et les opérations externes déjà envoyées. Une restauration DB automatique peut perdre des décisions ou dupliquer un effet externe.

Le dépôt ne démontre pas encore une promotion complète prête : le vérificateur de release et plusieurs gates restent bloqués. La politique de release décrit une exigence, pas un déploiement réalisé.

## 22. Tests : comment défendre les preuves ?

Réponse courte :

> J'utilise plusieurs niveaux de validation : domaine pur pour les règles, contrats pour les adaptateurs, PostgreSQL et Redis jetables pour les garanties dépendantes de leur comportement, et navigateur pour l'interface construite. J'ajoute des vérifications HTTP réelles et des pannes contrôlées dans une pile isolée. Je distingue chaque fois la vraie infrastructure du fournisseur simulé.

Résultats enregistrés dans l'audit du 20 octobre 2026 : 1 045 tests Python par défaut, 121 tests PostgreSQL/restauration et 13 tests conteneurs. Le frontend possède une preuve antérieure de 189 tests unitaires et 43 contrôles Chrome sur le code produit inchangé. Le démarrage Docker, la consommation de tâche, les erreurs lors de pannes et la reprise ont été vérifiés dans un projet jetable.

Ces nombres ne représentent pas des utilisateurs ni une couverture de production. La couverture en pourcentage, le taux de succès métier et les gains commerciaux ne doivent pas être inventés.

### Pourquoi du vrai PostgreSQL ?

Pour tester verrous, contraintes, concurrence, migrations et commits de sessions séparées. Une base en mémoire ou un repository simulé ne reproduit pas nécessairement ces propriétés.

### Pourquoi simuler Meta ?

Pour provoquer de façon répétable timeout, réponse partielle et doublon sans dépenser ni modifier un compte réel. Cela prouve le comportement face au contrat simulé ; l'acceptation réelle du fournisseur reste distincte.

### Un bug concret à raconter

> Une approbation consommée était reconstruite avec dataclasses.replace, ce qui perdait des champs de décision déclarés init=False. Cela pouvait empêcher la persistance après un succès externe. La correction conserve explicitement l'acteur et la date. Le test de régression vérifie aussi la reconstruction après commit et le replay avec la même clé.

Autre exemple plus simple : la sonde worker était enregistrée sur une autre instance Celery créée par un import paresseux. Une tâche partagée a corrigé l'enregistrement ; un test avant/après et une vraie réception Redis l'ont confirmé.

### Le problème des pages identiques

La garde d'identité retournait le même état de session sur tous les chemins protégés lorsque le bridge plateforme était absent. Les composants étaient distincts. La correction rend le contexte de chaque route explicite et les tests vérifient contenu, appels API, reload et navigation. Cela ne remplace pas la vraie connexion plateforme.

## 23. Questions courtes du jury et réponses

### 1. Votre projet est-il un chatbot ?

L'assistant conversationnel est une interface parmi d'autres. Le cœur est un workflow publicitaire contrôlé avec données métier, validation, décisions et exécution traçable.

### 2. Quel est le rôle exact de l'IA ?

Proposer du contenu structuré et une analyse argumentée. Les calculs, permissions, limites, décisions et effets financiers restent contrôlés par le code et les humains autorisés.

### 3. Avez-vous entraîné un modèle ?

Non, le dépôt intègre un fournisseur via une abstraction. Le travail concerne surtout le contexte, le workflow, les validations et l'évaluation. Aucun fine-tuning ne doit être revendiqué.

### 4. Pourquoi pas du RAG ?

Les faits nécessaires proviennent principalement d'API et observations structurées. Une base vectorielle ne résout pas le contrôle de stock ou de permission. Un besoin documentaire mesuré pourrait justifier une recherche supplémentaire plus tard.

### 5. Plusieurs agents autonomes ?

Non. Les graphes représentent des étapes explicites et bornées. Plusieurs nœuds ne signifient pas plusieurs agents autonomes.

### 6. Peut-on remplacer le fournisseur LLM ?

L'interface facilite le remplacement du transport. Il faut néanmoins revalider formats, tokens, erreurs, refus, coûts et qualité sur le jeu d'évaluation.

### 7. Pourquoi du JSON ?

Pour transformer le résultat en objet vérifiable. Le parseur valide ensuite le schéma et les contraintes ; demander du JSON au modèle ne suffit pas.

### 8. Le modèle peut-il changer le budget ?

Le validateur courant exige que le budget retourné corresponde à la contrainte d'entrée autorisée. Une modification financière nécessite son propre parcours contrôlé.

### 9. Comment gérez-vous un JSON invalide ?

Reprise bornée seulement lorsque le workflow la prévoit, puis erreur explicite. Ne pas accepter silencieusement une sortie partielle pour faire réussir le parcours.

### 10. Comment valider les textes français/arabe/darija ?

Préparer des exemples autorisés et une grille : exactitude produit, respect des contraintes, langue, promesses interdites, ancrage dans les preuves. Les résultats doivent être mesurés ; aucun score non exécuté n'est avancé.

### 11. Pourquoi l'argent en centimes ?

Pour des comparaisons exactes et une persistance déterministe. Les conversions d'affichage restent explicites et les ratios conservent leur unité.

### 12. Que renvoyer quand aucune dépense n'existe ?

Un ratio indisponible avec une raison appropriée, pas une division par zéro ou un zéro qui ferait croire à une mesure valable.

### 13. Peut-on additionner les ROAS ?

Non. Pour un agrégat cohérent, il faut des numérateurs/dénominateurs compatibles et le bon périmètre. Le frontend ne fabrique pas de total vendeur à partir d'une page de résultats.

### 14. Pourquoi une fenêtre d'attribution ?

Les commandes livrées apparaissent après l'interaction publicitaire. Il faut documenter la période et les cohortes rapprochées ; juxtaposer deux dates ne prouve pas l'attribution.

### 15. Vos recommandations sont-elles exécutables ?

Non. Elles exposent preuves, confiance et limites. Aucune recommandation ne déclenche automatiquement une hausse de budget.

### 16. Un même utilisateur peut-il gérer et approuver ?

Les rôles ont des permissions explicites. Je ne revendique pas une règle universelle d'approbateur distinct si elle n'est pas imposée par le contrat produit actuel.

### 17. Pourquoi 404 pour une ressource étrangère ?

Pour ne pas dévoiler l'existence d'une ressource à un autre vendeur, tout en conservant les contrôles de permission de l'opération.

### 18. Pourquoi ne pas faire confiance au seller_id du formulaire ?

Il peut être modifié. Le contexte vendeur doit provenir de l'identité vérifiée côté serveur.

### 19. Une clé d'idempotence suffit-elle ?

Non. Il faut le binding du payload, des contraintes SQL, une gestion de la concurrence et les garanties/observations du système externe.

### 20. Que signifie HTTP 202 ?

Un traitement accepté ou un résultat encore en attente selon le contrat. Le statut métier du reçu précise l'état ; ce n'est pas une preuve de publication.

### 21. Qui décide du retry ?

Le code d'intégration selon la nature de l'opération et les preuves disponibles. Une lecture peut être répétable ; une écriture avec effet inconnu doit être réconciliée avant une éventuelle reprise.

### 22. Qu'est-ce qu'un kill switch ?

Une barrière contrôlée qui bloque de nouvelles écritures Meta. Elle ne signifie pas que les campagnes déjà actives chez Meta ont été arrêtées.

### 23. Déconnecter Meta arrête-t-il les dépenses ?

La révocation locale d'un credential ne démontre pas l'arrêt des campagnes externes. Il faut une procédure explicite et autorisée sur leur état réel.

### 24. Comment protéger les prompts ?

Versionner les instructions et schémas, minimiser les faits, séparer les données non fiables, retirer les secrets et tester les dérives. Une modification de prompt est une modification comportementale à évaluer.

### 25. Pourquoi le code ne journalise-t-il pas tout ?

Les journaux bruts peuvent contenir credentials et données personnelles. Je préfère des événements contrôlés, identifiants de corrélation et métriques finies.

### 26. async signifie-t-il plus rapide ?

Il aide à attendre des I/O sans monopoliser un thread par attente. Il ne réduit pas la latence du fournisseur et ne parallélise pas automatiquement un traitement CPU lourd.

### 27. Qu'est-ce qui se passe si la DB tombe ?

Les décisions financières ne doivent pas continuer avec une autorité de remplacement improvisée. Le système expose une erreur de dépendance ; les tests locaux vérifient liveness, readiness et reprise.

### 28. Pourquoi ne pas stocker les approbations dans Redis ?

Elles doivent survivre aux redémarrages et être liées transactionnellement aux opérations. Redis reste éphémère dans cette architecture.

### 29. Comment gérez-vous la configuration ?

Par Settings typé et règles centrales. Les secrets sont injectés côté serveur, les réglages activés incomplets doivent être rejetés. Les valeurs locales de démonstration ne constituent pas un dimensionnement de production.

### 30. Pourquoi les services commerciaux sont-ils en lecture seule ?

Ils possèdent leur propre autorité métier. L'assistant lit des faits autorisés ; il ne modifie pas le stock ou les commandes pour satisfaire une campagne.

### 31. Qu'est-ce qu'une architecture hexagonale vous apporte ici ?

Des contrats de domaine stables autour de SQL, LLM et Meta, afin de tester les règles et remplacer un adaptateur. Le dépôt applique ces principes avec certaines compositions techniques encore proches des routes.

### 32. Avez-vous besoin de Kubernetes ?

Pas pour justifier le MVP. Docker host et déploiement protégé répondent au périmètre choisi ; une autre plateforme doit être motivée par des besoins opérationnels mesurés.

### 33. Comment gérer les secrets sur une image Docker ?

Les injecter au runtime via les mécanismes protégés prévus ; ne pas les copier dans l'image, le frontend ou ses arguments publics de build. Le coffre Meta et sa gestion de clés sont des dépendances réelles à composer.

### 34. Quels tests sont les plus importants ?

Ceux des invariants financiers et d'isolation, les cas de concurrence/ambiguïté, et les tests des vraies dépendances transactionnelles. Le nombre total de tests ne suffit pas à prouver leur pertinence.

### 35. Quelle est votre difficulté technique principale ?

La frontière entre décision locale durable et effet externe incertain. Elle exige d'expliciter l'intention, l'approbation, le dispatch et l'observation plutôt que de simplement appeler une API.

### 36. Quel est votre principal compromis ?

Un workflow contrôlé limite l'autonomie de l'IA, mais rend les actions explicables, testables et gouvernables. C'est cohérent avec des budgets réels et des comptes multi-vendeurs.

### 37. Tout fonctionne-t-il en production ?

Non. L'audit distingue l'infrastructure locale et les parcours testés des intégrations manquantes et garanties financières restantes. Le verdict courant reste NO-GO production.

### 38. Que feriez-vous en priorité ensuite ?

Fermer le contrôle partagé des coûts, la revue canonique d'approbation et la récupération planifiée ; terminer les vraies intégrations ; traiter les gates de sécurité ; puis valider un couple d'images exact en staging.

### 39. Comment prouvez-vous votre contribution personnelle ?

Choisir deux ou trois cas précis, expliquer besoin, code, alternative, bug et preuve. Utiliser l'historique ou les changements réellement attribuables. Ne pas attribuer à son travail un module qu'on ne maîtrise pas ou une mesure jamais réalisée.

### 40. Qu'avez-vous appris ?

Adapter la réponse à ton expérience. Exemple : « J'ai appris qu'une intégration IA fiable dépend autant des frontières d'autorité, de la qualité des données et de la gestion des échecs que du prompt. » Ajouter un incident concret et son test, plutôt qu'une formule générale seule.

## 24. Cinq exercices de défense à pratiquer

### Exercice A — stock devenu insuffisant

Le produit était éligible au moment de la génération, puis son stock diminue. Expliquer pourquoi la proposition n'est pas une réservation de stock et pourquoi il faut revalider juste avant l'action. Citer la politique centrale et la limite actuelle du parcours resume.

### Exercice B — deux générations simultanées

Deux processus lisent le même budget restant et appellent le modèle. Montrer pourquoi le contrôle lecture-puis-écriture est insuffisant et dessiner une réservation SQL commune. Préciser que cette correction reste à terminer.

### Exercice C — crash après création Meta

La DB n'enregistre pas la réponse. Montrer l'identité durable avant dispatch, l'état ambigu, la recherche distante et l'absence de nouvelle création aveugle. Ne pas promettre un rollback distant.

### Exercice D — changement de vendeur dans le navigateur

Une réponse A arrive après l'ouverture de B. Montrer annulation, epoch et purge du cache ; rappeler que l'API applique en plus le vendeur vérifié. Un simple changement visuel de nom n'isole pas les données.

### Exercice E — IA persuasive mais erronée

Le texte propose un budget interdit ou cite une donnée absente. Montrer la validation des contraintes, l'ancrage du diagnostic et le résultat explicite d'échec/insuffisance, sans exécution financière.

## 25. Ce qu'il faut affirmer avec précision

| Formulation risquée | Formulation défendable |
|---|---|
| « J'ai un agent autonome qui gère les dépenses » | « J'ai des workflows IA bornés et des actions financières séparées » |
| « Mon MCP est entièrement standard » | « Mon adaptateur utilise un pont à outils ; la conformité complète reste à démontrer » |
| « LangGraph suspend et reprend l'approbation » | « Le graphe marque le besoin ; la décision est un état métier SQL distinct » |
| « Redis garantit une seule exécution » | « Les leases limitent la concurrence ; les garanties durables exigent SQL et idempotence » |
| « Le modèle ne peut pas halluciner » | « J'applique des validations et j'évalue la qualité ; le risque n'est pas nul » |
| « Les coûts sont parfaitement plafonnés » | « L'audit identifie encore un travail de réservation et de comptabilisation partagées » |
| « Le ROAS est mon bénéfice » | « Le ROAS rapporte un revenu à une dépense ; la contribution inclut d'autres coûts » |
| « Mes 1 045 tests prouvent la production » | « Ils prouvent leurs scénarios ; les intégrations et gates restantes sont explicites » |
| « Docker configure toutes les connexions métier » | « Docker prépare l'infrastructure ; les autorités et services externes restent à intégrer » |
| « Une signature OAuth chiffre l'état » | « Elle protège son intégrité ; le chiffrement est une propriété différente » |

## 26. Comment répondre à une question imprévue

Utiliser quatre phrases : le besoin, la décision, son mécanisme, puis sa limite ou sa preuve.

Exemple : « L'objectif est d'éviter une duplication de campagne. J'utilise une identité d'opération stable et une exécution persistée. SQL protège la concurrence locale et une lookup distante aide à lever l'ambiguïté. Je ne prétends pas que cela remplace toutes les garanties du fournisseur. »

Si tu ne connais pas une API exacte : annoncer le principe maîtrisé et expliquer comment tu vérifierais le détail. Une limite précise est plus crédible qu'un composant inventé.

## 27. Révision et démonstration

- Savoir faire les présentations 30 secondes et 2 minutes sans lire.
- Dessiner l'architecture et le graphe de génération sur une feuille.
- Expliquer les trois autorités : plateforme, commerce et Meta.
- Expliquer un timeout après effet externe, l'idempotence et la réconciliation.
- Calculer l'exemple de contribution et distinguer zéro/inconnu.
- Relire au moins un cas d'usage, son interface et son adaptateur pour les suivre dans le code.
- Choisir un bug dont tu sais raconter le test avant/après.
- Préparer la démo avec les étiquettes local réel, simulé et bloqué.
- Ne jamais afficher le `.env`, un bearer ou une clé pendant le partage d'écran.
- Préparer une réponse précise sur les travaux restants et ta contribution personnelle.

## 28. Fichiers à ouvrir pendant la préparation

| Sujet | Source |
|---|---|
| Contexte et périmètre | [PROJECT_CONTEXT.md](../PROJECT_CONTEXT.md) |
| Limites et formules | [BUSINESS_CONSTANTS.md](../BUSINESS_CONSTANTS.md) |
| Composition de l'application | [main.py](../src/marketing_ai/main.py) |
| Adaptateurs selon configuration | [integrations.py](../src/marketing_ai/runtime/integrations.py) |
| Graphe de génération | [campaign_creation.py](../src/marketing_ai/ai/graphs/campaign_creation.py) |
| Sortie IA et contraintes | [validate_proposal.py](../src/marketing_ai/ai/nodes/validate_proposal.py) |
| Graphe de diagnostic | [campaign_analysis.py](../src/marketing_ai/ai/graphs/campaign_analysis.py) |
| Frontière LLM | [provider.py](../src/marketing_ai/infrastructure/llm/provider.py) |
| Client pont Meta | [mcp_client.py](../src/marketing_ai/infrastructure/integrations/meta/mcp_client.py) |
| Écritures Meta | [mutations.py](../src/marketing_ai/infrastructure/integrations/meta/mutations.py) |
| Coffre et état OAuth | [token_vault.py](../src/marketing_ai/infrastructure/crypto/token_vault.py) |
| Publication | [publish.py](../src/marketing_ai/application/campaigns/publish.py) |
| Isolation et permissions | [dependencies.py](../src/marketing_ai/api/dependencies.py) |
| Calculs exacts | [analytics.py](../src/marketing_ai/domain/advertising/analytics.py) |
| Contrats frontend et API | [contract map](../frontend/docs/backend-contract-map.md) |
| Verdicts et preuves datées | [rapport de vérification](verification/PRODUCTION_READINESS_REPORT.md) |
| Travail restant | [registre des blocages](verification/PRODUCTION_GAPS.md) |
| Configuration réelle à obtenir | [checklist manuelle](MANUAL_SETUP_CHECKLIST.md) |

Les explications générales MCP/LangGraph ci-dessus s'appuient sur leurs documentations officielles liées dans les sections concernées. Les descriptions d'implémentation et les limites proviennent du code et des preuves locales de ce dépôt.
