# Checklist manuelle — démarrage et intégrations

Pour essayer le parcours complet avec des données simulées, lancer `./scripts/demo.sh`
puis ouvrir [la démo locale](http://127.0.0.1:5174/connections). Aucun jeton réel à fournir.
Le [guide de démonstration et de lecture Meta](DEMO_AND_META_READS.md) explique aussi
comment vérifier son propre compte en lecture seule.

## 1. Préparer le démarrage local

- [ ] Ouvrir un terminal à la racine du projet, dans le dossier qui contient `scripts/` et `docker-compose.local.yml`. Depuis `frontend/`, faire `cd ..`.
- [ ] Vérifier que Docker fonctionne avec `docker info` et que `docker compose version` indique au moins 2.30.
- [ ] Laisser le lanceur préparer le fichier privé `.env`. Si le fichier existe déjà, conserver les secrets et remplacer les valeurs sur les lignes existantes sans dupliquer les clés.
- [ ] Sans Content Hub, conserver `CONTENT_HUB_APPROVED_STORAGE_HOSTS=[]`. Le lanceur décode ce tableau JSON avant validation. Avec Content Hub, fournir uniquement les noms DNS autorisés par le propriétaire du service.
- [ ] Si vous avez copié le modèle à la main, vérifier les origines CORS de l’étape 4. Une liste explicite vide bloque le navigateur.

## 2. Démarrer les services locaux

- [ ] Exécuter depuis la racine du dépôt :

  ```bash
  ./scripts/dev-up.sh --frontend
  ./scripts/dev-compose.sh --profile frontend ps --all
  ```

- [ ] Vérifier PostgreSQL, Redis, API, worker, Beat et frontend. Le service de migration doit terminer avec le code 0.
- [ ] Ouvrir le frontend : http://127.0.0.1:5173
- [ ] Ouvrir Swagger : http://127.0.0.1:8000/docs
- [ ] Vérifier les endpoints :

  ```bash
  curl -i http://127.0.0.1:8000/health/live
  curl -i http://127.0.0.1:8000/health/ready
  ./scripts/dev-compose.sh exec -T app alembic current
  ./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.integration_status
  ```

L'inventaire indique les paramètres manquants ; il ne teste pas la connexion réelle aux fournisseurs. Les ports ci-dessus correspondent aux valeurs locales par défaut ; adapter si le port API a été volontairement changé.

- [ ] Pour les journaux, utiliser `./scripts/dev-compose.sh --profile frontend logs --tail=60 app worker beat frontend`.
- [ ] Pour arrêter les services en conservant les données, utiliser `./scripts/dev-compose.sh --profile frontend stop`. Reprendre avec `./scripts/dev-up.sh --frontend`.
- [ ] Pour démarrer le backend seul, utiliser `./scripts/dev-up.sh`.

## 3. Ce que Docker prépare déjà

- [ ] Laisser le lanceur gérer PostgreSQL et Redis, leurs secrets locaux, leurs URL réseau internes, les migrations et les réglages locaux de processus.
- [ ] Conserver les limites métier approuvées de `BUSINESS_CONSTANTS.md`.
- [ ] Modifier les paramètres persistants dans `.env`, jamais dans `.docker-local/runtime.env`.
- [ ] Garder `.env` privé et exclu de Git. Ne pas envoyer son contenu dans le chat.

Pour ce démarrage local, aucun PostgreSQL ou Redis à installer sur l'hôte et aucun abonnement LLM ne sont nécessaires. Les services externes restent à obtenir pour les parcours métier.

## 4. Autoriser le navigateur

- [ ] Dans `.env`, utiliser les origines exactes des navigateurs locaux :

  ```dotenv
  CORS_ALLOW_ORIGINS=["http://127.0.0.1:5173","http://localhost:5173"]
  ```

- [ ] Relancer avec `./scripts/dev-up.sh --frontend`.
- [ ] Pour une autre adresse frontend, faire autoriser son origine exacte. Une origine contient protocole, nom d'hôte et port ; elle ne contient pas `/dashboard` ou un autre chemin.

Compose fournit au frontend `VITE_API_BASE_URL` avec l'adresse publique locale de l'API. Aucune clé JWT, Meta ou OpenAI ne doit être placée dans une variable `VITE_*`.

## 5. Obtenir la vraie connexion Maroc Affiliate

**Responsable : équipe plateforme / identité.**

- [ ] Obtenir les valeurs exactes pour les clés existantes :

  | Paramètre | Valeur à obtenir |
  |---|---|
  | `IDENTITY_JWT_ISSUER` | Émetteur exact des jetons plateforme |
  | `IDENTITY_JWT_AUDIENCE` | Audience attendue pour cette API |
  | `IDENTITY_JWT_HS256_SECRET` | Secret serveur partagé selon le contrat d'identité actuel |

- [ ] Confirmer que l'identité réelle utilise HS256. Pour RS256/JWKS, une adaptation du vérificateur est nécessaire ; ajouter une URL ne suffit pas.
- [ ] Faire fournir `window.marocAffiliateHost` avant le lancement du frontend avec `getSession`, `getAccessToken` et `subscribe`.
- [ ] Faire fournir les vrais seller/principal UUID, rôles et permissions. Le navigateur ne reçoit jamais la clé de signature serveur.
- [ ] Vérifier connexion, expiration, déconnexion et changement de vendeur.

Contrat existant : [host-integration.md](../frontend/docs/host-integration.md). Sans ce travail, les pages protégées affichent leur état de configuration même si Docker fonctionne.

## 6. Obtenir les services produits, stock, commandes et médias

**Responsables : équipes Maroc Affiliate de chaque service.**

- [ ] Obtenir et renseigner les quatre origines réelles dans `.env` :

  | Paramètre | Service |
  |---|---|
  | `CATALOG_SERVICE_BASE_URL` | Produits et informations commerciales |
  | `INVENTORY_SERVICE_BASE_URL` | Stock disponible |
  | `ORDERS_SERVICE_BASE_URL` | Commandes et résultats livraison/retour |
  | `CONTENT_HUB_SERVICE_BASE_URL` | Créatifs et métadonnées médias |

- [ ] Obtenir `INTERNAL_SERVICE_IDENTITY`, le secret d'accès serveur à ces services.
- [ ] Définir avec leurs propriétaires `INTERNAL_READ_TIMEOUT_SECONDS` : entier positif, et `INTERNAL_READ_MAX_RETRIES` : entier supérieur ou égal à zéro.
- [ ] Obtenir `CONTENT_HUB_APPROVED_STORAGE_HOSTS` : tableau JSON des noms d'hôte médias approuvés, sans protocole ni chemin.
- [ ] Vérifier les contrats de réponse des adaptateurs déjà présents ; une URL arbitraire n'est pas suffisante.
- [ ] Faire implémenter le sélecteur frontend `marocAffiliateHost.catalog` : liste des produits autorisés, créatifs d'un produit et origines médias autorisées.
- [ ] Disposer d'au moins un produit réel et d'un créatif approuvé appartenant au vendeur connecté.

Les quatre services sont nécessaires au contexte de proposition complet. Si les services n'existent pas encore, leur développement/provisionnement est un travail préalable ; aucun mot de passe ne peut les remplacer.

## 7. Préparer Meta

Pour une lecture ponctuelle, utiliser `./scripts/meta-read.sh` depuis la pile normale.
Le [guide de lecture directe](DEMO_AND_META_READS.md) détaille aussi l’option Graph pour les
deux routes HTTP. Les étapes suivantes concernent le parcours complet avec le pont MCP.

**Responsables : propriétaire Meta et équipe intégration backend.**

- [ ] Disposer d'une application Meta et d'un compte publicitaire autorisé pour le vendeur, compatible avec la devise MAD.
- [ ] Faire confirmer les autorisations `ads_read` et `ads_management` selon l'accès nécessaire.
- [ ] Faire implémenter/provisionner le pont compatible avec le contrat `/tools/call` de ce dépôt.
- [ ] Obtenir `META_MCP_BASE_URL`, l'origine de ce pont. L'adresse de Meta Graph ne remplace pas ce pont.
- [ ] Faire implémenter le stockage chiffré et son intégration de gestion de clés.
- [ ] Obtenir les chemins Python réels installés dans l'image pour `META_TOKEN_VAULT_FACTORY` et `META_CREDENTIAL_RESOLVER_FACTORY`.
- [ ] Faire terminer la prise en charge OAuth : session liée à l'état, échange du code, stockage du jeton et liaison des comptes autorisés.
- [ ] Faire intégrer le lancement OAuth dans le host frontend lorsque cette chaîne est prête.
- [ ] Faire valider `META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE` avec le fournisseur du pont ; la valeur de démonstration locale ne garantit pas un quota réel.
- [ ] Conserver `META_LIVE_WRITES_ENABLED=false` pendant la préparation.

Les factories sont des chemins `module:callable` vers du code existant, pas des identifiants Meta. App ID, App Secret et redirect URI appartiennent à l'implémentation OAuth protégée ; ce backend n'offre pas actuellement de paramètres Settings pour ces identifiants. Les jetons d'accès Meta vont dans le coffre chiffré.

## 8. Préparer le fournisseur IA

**Responsables : propriétaire du compte IA et développeur backend.**

- [ ] Obtenir une clé API privée et un modèle accessible au compte.
- [ ] Compléter les clés existantes sans les activer immédiatement :

  | Paramètre | Format attendu |
  |---|---|
  | `OPENAI_ENABLED` | Conserver `false` tant que les prérequis ne sont pas validés |
  | `OPENAI_API_KEY` | Clé privée, uniquement côté serveur |
  | `OPENAI_MODEL` | Identifiant exact du modèle choisi et accessible |
  | `OPENAI_REASONING_EFFORT` | Optionnel ; valeur prise en charge par le modèle et la configuration |
  | `LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS` | Entier positif approuvé, en centimes MAD par million de tokens d'entrée |
  | `LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS` | Entier positif approuvé, en centimes MAD par million de tokens de sortie |
  | `LLM_COST_TARIFF_VERSION` | Identifiant non vide de la version du tarif |

- [ ] Faire approuver le calcul du tarif MAD. Ne pas copier un tarif en dollars directement dans ces champs ni inventer un taux de change.
- [ ] Faire corriger et accepter la réservation concurrente de coût et l'enregistrement des tentatives échouées avant toute activation facturée.

Une clé IA seule ne fournit ni produits, ni médias, ni compte publicitaire. Les tarifs/modeles précis doivent être vérifiés au moment du choix ; cette checklist n'en sélectionne aucun.

## 9. Faire terminer les éléments qui demandent du code

Ces cases ne se résolvent pas avec des variables supplémentaires.

- [ ] Terminer le host d'identité et les sélecteurs produits/créatifs.
- [ ] Terminer Meta OAuth, le pont, le coffre et le résolveur.
- [ ] Corriger le contrôle partagé des coûts IA, notamment concurrence et échecs facturés.
- [ ] Fournir la lecture complète et immuable de la proposition à approuver indépendamment.
- [ ] Terminer les contrôles d'approbation/éligibilité/reprise des actions pause/resume.
- [ ] Câbler et vérifier la réconciliation périodique des mutations incertaines.
- [ ] Faire traiter les résultats de sécurité avant une mise en production.

Voir les [blocages et propositions de contrats](verification/PRODUCTION_GAPS.md). Les tests locaux réussis ne suppriment pas ces prérequis.

## 10. Vérifier après chaque groupe configuré

- [ ] Relancer `./scripts/dev-up.sh --frontend` et vérifier les services.
- [ ] Relire l'inventaire d'intégration de l'étape 2. Un groupe sans paramètre manquant doit encore être testé avec le service réel.
- [ ] Tester la connexion plateforme et un accès vendeur réel en lecture.
- [ ] Vérifier les comptes Meta autorisés et leur devise avant tout parcours d'annonce.
- [ ] Vérifier les vrais produits et créatifs dans le frontend.
- [ ] Pour l'assistant, utiliser un vrai campaign ID autorisé et vérifier le statut final de l'opération. Un thread ID n'est pas un campaign ID.
- [ ] Faire accepter les parcours payants et les écritures publicitaires avant toute activation. La présente checklist n'autorise ni facturation ni publication réelle.

## 11. Avant la production uniquement

- [ ] Identité et secrets de production, rotation et accès restreints.
- [ ] Origines HTTPS frontend/API, TLS, proxy et SSE validés.
- [ ] Capacités PostgreSQL/Redis/worker approuvées, sauvegardes/PITR et restauration mesurée.
- [ ] Métriques, traces et alertes avec seuils/destinations approuvés.
- [ ] Contrôles de sécurité acceptés et images immuables identifiées.
- [ ] Validation staging du couple exact frontend/backend et procédure de retour arrière.
- [ ] Approbation humaine avant promotion du même couple d'images en production.

L'état actuel reste **NO-GO production**. Après le démarrage local, commencer par l'identité, puis les quatre services métier. Terminer ensuite Meta et préparer l'IA avant de valider les parcours financiers et la livraison.
