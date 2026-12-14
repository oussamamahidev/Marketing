# Atlas Studio · démo locale et accès Meta en lecture seule

Les commandes se lancent depuis le dossier contenant `scripts/`. Si vous êtes dans
`frontend/`, tapez `cd ..`. Prérequis pour les deux piles locales, Docker avec Compose
2.30 ou plus récent, Bash et une connexion pour le premier téléchargement.

| Objectif | Commande | Ce qu’il faut fournir |
|---|---|---|
| Montrer le parcours vendeur sans dépenser | `./scripts/demo.sh` | Rien |
| Lancer l’application normale | `./scripts/dev-up.sh --frontend` | Identité de plateforme pour les vues privées |
| Lire un compte Meta en terminal | `./scripts/meta-read.sh --help` pour voir les options | Compte autorisé, version Graph et jeton Meta |
| Lire depuis l’API métier | Configuration de la section 3 | Identité, lien actif et résolveur de coffre |

## 1. Démonstration disponible immédiatement

```bash
./scripts/demo.sh
./scripts/demo.sh ps
curl -fsS http://127.0.0.1:5174/health/ready
```

Utilisez exactement **http://127.0.0.1:5174**. L’adresse avec `localhost` ne correspond
pas à l’origine autorisée. La bannière jaune indique que les services externes sont simulés.
Le vendeur de démonstration possède les rôles gestionnaire et approbateur. Il ne peut pas
modifier le contrôle global. Cette session locale ne démontre pas une séparation réelle
entre deux personnes. Rechargez la page pour renouveler une session expirée.

1. Dans [Connections](http://127.0.0.1:5174/connections), cherchez **Atlas Studio · Demo MAD**.
   Si vous avez déconnecté ce compte, relancez la connexion simulée depuis cet écran.
2. Dans [New campaign](http://127.0.0.1:5174/campaigns/new), sélectionnez ce compte,
   puis **Atlas travel bag** et sa création. Gardez l’objectif de vente et le Maroc.
   Saisissez par exemple **75.00** dans le champ en MAD. Les créations sont des
   métadonnées de démonstration sans fichier média réel.
3. Cliquez sur **Generate proposal**. Relisez le contenu puis cliquez sur **Request approval**
   et confirmez. Cliquez sur **Approve this proposal**, puis **Confirm decision**.
4. Ouvrez **Review publication**, confirmez puis cliquez sur **Publish paused campaign**.
   Retournez dans [Campaigns](http://127.0.0.1:5174/campaigns) et ouvrez la nouvelle
   campagne pour vérifier son état en pause. Les confirmations ne dépensent rien.
5. Pour les statistiques, ouvrez [la campagne historique](http://127.0.0.1:5174/campaigns/11111111-0000-4000-8000-000000000004).
   Dans [Analytics](http://127.0.0.1:5174/analytics), choisissez hier en UTC, avec
   aujourd’hui comme fin exclusive. Les données du jour en cours peuvent rester provisoires.
   Les nouvelles campagnes en pause ne possèdent pas cet historique.
6. Dans [Assistant](http://127.0.0.1:5174/assistant), utilisez cette même campagne pour
   l’explication. Si un identifiant est demandé, utilisez
   `11111111-0000-4000-8000-000000000004`. Un identifiant de conversation ne convient pas.

Le navigateur et FastAPI utilisent le vrai parcours applicatif. PostgreSQL conserve
les enregistrements dans un volume dédié et Redis assure la coordination. Le fournisseur
de modèle renvoie des réponses déterministes au graphe. Le catalogue, les commandes,
le stock, les créations, la connexion et les opérations Meta sont simulés.
Le démarrage de l’API appelle la routine de synchronisation sur la campagne historique.
La démo ne lance pas de worker périodique. Pour rafraîchir l’historique après un changement
de jour, arrêtez et relancez la démo.

```bash
./scripts/demo.sh logs
./scripts/demo.sh stop
./scripts/demo.sh
```

Le lanceur crée `.env.demo` privé et ignoré par Git. Conservez-le avec le volume local.
N’ajoutez jamais vos secrets à ce fichier. La pile utilise son propre réseau Docker
et sa propre base. N’exposez pas le port de démonstration sur Internet. L’accès local
est volontairement simplifié et toutes les sessions partagent le même vendeur.

### Vérification facultative

Ces deux commandes créent des données durables dans la démo. La première utilise
l’environnement Python du projet et vérifie aussi le diagnostic et le flux SSE.
La seconde utilise Chrome, Node et Playwright installé dans `frontend/node_modules`.
Les limites de fréquence et de génération restent actives.

```bash
.venv/bin/python -B demo/check.py
node demo/verify.cjs
```

## 2. Lire son compte réel une fois au terminal

Cette commande fonctionne sans enregistrer le jeton dans un fichier et sans lien
de compte dans la base. Elle affiche les données autorisées au terminal. Elle
n’importe aucune campagne et ne modifie ni la démo ni les annonces.

1. Utilisez une application Meta et un compte publicitaire auxquels vous êtes autorisé
   à accéder. Obtenez auprès de l’administrateur un jeton avec la permission `ads_read`
   pour cette ressource. Vérifiez la version Graph prise en charge par votre application.
   Consultez les références Meta sur [le compte publicitaire](https://developers.facebook.com/docs/marketing-api/reference/ad-account/)
   et [les statistiques](https://developers.facebook.com/docs/marketing-api/insights/).
2. Lancez la pile normale. Laissez les quatre paramètres Graph vides pour ce contrôle.
   Saisissez uniquement la version et l’identifiant du compte dans les deux premières invites.
3. Collez le jeton uniquement à l’invite masquée **Meta ads_read access token (hidden)**.
   N’utilisez ni votre App Secret ni le JWT Maroc Affiliate. Ne placez jamais le jeton
   dans une URL, une commande, le chat, une variable `VITE_*` ou le fichier `.env`.

```bash
./scripts/dev-up.sh --frontend
./scripts/meta-read.sh --help
read -r -p 'Version Graph de votre app (vNN.0) > ' VERSION
read -r -p 'Compte publicitaire (act_ suivi des chiffres) > ' ACCOUNT
./scripts/meta-read.sh --version "$VERSION" --account "$ACCOUNT"
```

Vérifiez le nom, la devise et le statut retournés. Pour un compte MAD, ajoutez
un identifiant numérique de campagne **Meta** et deux dates inclusives au format ISO.
Chaque commande demande à nouveau le jeton.

```bash
read -r -p 'ID numérique de campagne Meta > ' CAMPAIGN
read -r -p 'Premier jour YYYY-MM-DD > ' START
read -r -p 'Dernier jour YYYY-MM-DD > ' END
./scripts/meta-read.sh --version "$VERSION" --account "$ACCOUNT" \
  --campaign "$CAMPAIGN" --since "$START" --until "$END"
```

Le lecteur envoie uniquement des GET HTTPS vers `graph.facebook.com` avec une
authentification Bearer. Il vérifie la portée du résultat et convertit la dépense
MAD en centimes. Les achats et le fuseau horaire non collectés restent nuls.
Les dates de ce rapport Meta sont inclusives, contrairement à la fenêtre interne
des statistiques commerciales. Ne publiez pas les résultats privés du terminal.

| Résultat | Point à vérifier |
|---|---|
| FORBIDDEN | Validité du jeton, droits et compte autorisé |
| RESOURCE_NOT_FOUND | Identifiants et présence de données pour ces dates |
| RATE_LIMITED | Attendre avant une nouvelle tentative manuelle |
| UPSTREAM_INVALID_RESPONSE | Version, champs, devise, dates et portée du rapport. Les résultats partiels sont refusés |
| DEPENDENCY_UNAVAILABLE ou UPSTREAM_TIMEOUT | Accès HTTPS sortant ou disponibilité du fournisseur |

## 3. Brancher les deux routes HTTP sur Graph

Cette option est désactivée par défaut. Elle vise un vendeur, un utilisateur et un compte.
L’équipe plateforme doit d’abord fournir les éléments suivants.

- Une identité JWT de confiance et le droit `ads.read`. Les identités Docker et démo
  par défaut sont refusées. Un changement de nom de l’émetteur ne fournit pas un vrai login.
- Un parcours de connexion autorisé qui crée le lien vendeur-compte actif et une
  connexion `CONNECTED` non expirée avec `ads_read` et une référence opaque. La finalisation
  OAuth réelle nécessite encore l’intégration de l’hôte. Ne créez pas de fausses lignes SQL.
- Un module serveur installé dont la factory reçoit `Settings` et retourne un objet
  avec `resolve(reference: str) -> str`. Cet objet doit récupérer le jeton associé
  à la référence depuis le coffre protégé. Le projet ne fournit aucun coffre de production.
  Le parcours de connexion et de révocation utilise également `META_TOKEN_VAULT_FACTORY`.

Une fois ces dépendances disponibles, modifiez les lignes existantes dans le fichier
`.env` à la racine. Remplacez les descriptions entre chevrons par vos valeurs réelles.
Le lanceur normal prépare les lignes vides automatiquement. Laissez les quatre valeurs
Graph vides tant que les prérequis manquent.

```dotenv
META_GRAPH_VERSION=<version de votre application, au format vNN.0>
META_GRAPH_ACCOUNT_ID=<act_ suivi des chiffres>
META_GRAPH_SELLER_ID=<UUID vendeur Maroc Affiliate>
META_GRAPH_USER_ID=<UUID utilisateur Maroc Affiliate>
META_CREDENTIAL_RESOLVER_FACTORY=<module installé:factory>
META_MCP_BASE_URL=
META_LIVE_WRITES_ENABLED=false
```

```bash
./scripts/dev-up.sh --frontend
./scripts/dev-compose.sh exec -T app python -m marketing_ai.operations.integration_status
```

Le champ `meta_http_transport` doit indiquer `graph_read_only`. Il confirme uniquement
le choix du transport. Vérifiez ensuite avec l’identité autorisée les routes existantes
dans [Swagger local](http://127.0.0.1:8000/docs).

- `GET /meta/connections/ad-accounts`
- `GET /meta/connections/ad-accounts/{external_account_id}/campaigns/{external_campaign_id}/insights?date_start=YYYY-MM-DD&date_end=YYYY-MM-DD`

Le serveur vérifie le vendeur, l’utilisateur et le lien avant de résoudre la référence.
Après révocation du lien, une nouvelle requête doit être refusée. Vérifiez aussi qu’une
autre identité est rejetée. Le lecteur ne publie rien, ne remplit pas l’historique
des campagnes locales et ne fournit pas la synchronisation Celery. Le pont MCP reste
nécessaire pour celle-ci. Pour revenir au fonctionnement initial, videz les quatre
variables Graph, restaurez le résolveur et les réglages MCP précédents et relancez la pile.
Gardez les écritures réelles désactivées.

Pour le reste de l’intégration réelle, voir la [checklist manuelle](MANUAL_SETUP_CHECKLIST.md).
