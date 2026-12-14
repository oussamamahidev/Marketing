# Rapport complet dans Overleaf — mode d’emploi

Le rapport est rédigé en anglais. Cette notice est en français. Le manuscrit actuel compile en **60 pages A4**, avec quatre chapitres principaux, une introduction/conclusion, une bibliographie et trois annexes. Les huit schémas sont encore représentés par des cadres explicitement provisoires : leurs sources complètes sont fournies.

## Option 1 — Copier-coller un seul fichier

1. Ouvrir [OVERLEAF_ALL_IN_ONE.tex](OVERLEAF_ALL_IN_ONE.tex) sur votre ordinateur.
2. Tout sélectionner et copier : **l’intégralité du fichier**, du premier commentaire à `\end{document}`.
3. Dans Overleaf, créer un projet vierge. Ouvrir son `main.tex`, supprimer son contenu initial et coller le fichier complet.
4. Dans les paramètres du projet, choisir `main.tex` comme **Main document** et **pdfLaTeX** comme compilateur.
5. Cliquer sur **Recompile**. Relancer si les références ou la table des matières nécessitent une passe supplémentaire.

Ce fichier intègre le style, les champs de couverture, tous les chapitres, les annexes, les six extraits de code et la bibliographie formatée. Il n’a pas besoin des autres fichiers `.tex`, des extraits `.txt` ni d’un `.bib` séparé pour compiler. Les images des schémas restent des exports à ajouter selon la procédure ci-dessous.

Pour modifier les références de cette version, rechercher `\begin{thebibliography}`. Pour la maintenance académique avec BibTeX, utiliser plutôt le projet modulaire de l’option 2.

## Option 2 — Importer tout le projet modulaire

1. Télécharger [Maroc_Affiliate_Internship_Report_LaTeX.zip](Maroc_Affiliate_Internship_Report_LaTeX.zip).
2. Dans Overleaf : **New Project → Upload Project**, puis choisir ce ZIP.
3. Sélectionner le fichier `main.tex` situé à la racine, choisir **pdfLaTeX**, puis recompiler.
4. Modifier `metadata.tex` pour les informations personnelles, les fichiers de `chapters/` pour le texte et `references.bib` pour les références.

Le ZIP conserve les dossiers et leurs dépendances. **Le petit `internship-report/main.tex` seul ne contient pas le rapport : il assemble d’autres fichiers avec `\input`.** Utiliser soit le ZIP complet, soit `OVERLEAF_ALL_IN_ONE.tex`.

Ces manipulations sont décrites dans la documentation officielle : [importer un ZIP](https://www.overleaf.com/learn/how-to/Uploading_a_project), [choisir le document principal](https://docs.overleaf.com/getting-started/recompiling-your-project/the-main-document).

## Informations à compléter

Dans `metadata.tex` du ZIP, ou dans la section **EDIT YOUR PERSONAL INFORMATION HERE** du fichier unique :

| Commande | Information à ajouter |
|---|---|
| `\UniversityName` | Université / école |
| `\DepartmentName` | Département / filière |
| `\HostCompany` | Nom officiel de l’entreprise d’accueil |
| `\StudentName` | Nom complet |
| `\AcademicSupervisor` | Encadrant académique |
| `\IndustrialSupervisor` | Encadrant en entreprise |
| `\AcademicYear` | Année universitaire |
| `\InternshipDates` | Dates exactes du stage |

Exemple : `\newcommand{\StudentName}{Votre nom complet}`. Conserver les accolades et les antislashs. En texte LaTeX, échapper les caractères spéciaux si nécessaire : `\&`, `\%`, `\_`.

Compléter aussi les remerciements et le profil factuel de l’entreprise. Relire les contributions personnelles et les résultats avec vos preuves réelles ; ces informations ne sont pas inventées dans le rapport.

## Tous les schémas à intégrer

Le document [ALL_ARCHITECTURE_DIAGRAMS.md](ALL_ARCHITECTURE_DIAGRAMS.md) contient les huit codes Eraser complets, ce qu’ils montrent, ce qu’il faut expliquer au jury, leurs limites, leurs emplacements et les noms exacts des exports.

| Schéma | Fichier à déposer dans Overleaf |
|---|---|
| Architecture globale du système | `figures/architecture/system_architecture.pdf` ou `.png` |
| Architecture interne du backend | `figures/architecture/backend_architecture.pdf` ou `.png` |
| Workflow de création d’une proposition avec LangGraph | `figures/architecture/proposal_workflow.pdf` ou `.png` |
| Séquence d’approbation, publication et réconciliation | `figures/architecture/publication_sequence.pdf` ou `.png` |
| Modèle de données et relations SQL | `figures/architecture/database_erd.pdf` ou `.png` |
| Architecture de déploiement Docker local | `figures/architecture/deployment_architecture.pdf` ou `.png` |
| Acteurs, permissions et fonctionnalités | `figures/architecture/actor_capabilities.pdf` ou `.png` |
| Assistant, POST SSE et récupération durable | `figures/architecture/assistant_sequence.pdf` ou `.png` |

Procédure : ouvrir le document des schémas, sélectionner le type indiqué dans Eraser, coller le code, vérifier le rendu, exporter PDF/PNG, créer les dossiers `figures` puis `architecture` dans Overleaf et y déposer les fichiers. Recompiler ensuite. Les légendes, numéros et références existent déjà dans le LaTeX.

Le rapport recherche d’abord le PDF, puis le PNG. Si les deux existent avec le même nom, le PDF est utilisé. Le code Eraser n’est pas du LaTeX : le coller dans Eraser, puis importer son image exportée. [Formats et options d’export Eraser](https://docs.eraser.io/export).

## Vérification finale

- [ ] Le PDF complet s’ouvre, les quatre chapitres et les trois annexes sont présents.
- [ ] La couverture et les remerciements ne contiennent plus de champs personnels provisoires.
- [ ] Les huit schémas ont été rendus, relus et importés ; rechercher `Eraser figure export pending` dans le PDF doit donner zéro résultat.
- [ ] La table des matières, les références et les renvois aux figures ne contiennent pas `??`.
- [ ] Les tableaux et figures restent lisibles à l’impression.
- [ ] Les limites techniques et l’état des intégrations correspondent à ce que vous pouvez démontrer.
- [ ] Les exigences de votre établissement (logos autorisés, ordre des pages, résumé français, déclaration personnelle, pagination) sont appliquées si elles diffèrent du modèle fourni.
- [ ] Le PDF final et les sources éditables sont sauvegardés.

## Ce qui a été vérifié ici

Le projet modulaire a été compilé avec Tectonic 0.17.0, et son ZIP a également été extrait puis recompilé indépendamment. Le fichier unique est vérifié par compilation dans un répertoire temporaire sans les fichiers source annexes. Les exports Eraser ne sont pas disponibles : ils constituent l’étape manuelle restante pour les illustrations.

Une compilation locale réussie n’est pas une exécution de votre compte Overleaf ; l’étape d’import/recompilation se fait dans votre compte. La pagination peut varier selon le compilateur et après ajout des images ou des informations personnelles.
