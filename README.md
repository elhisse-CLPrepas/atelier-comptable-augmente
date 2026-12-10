# Atelier comptable LN-IA

Abderrahman EL HISSE — LN-IA. Cas fictif NOVA-ATELIER, situation au **9 décembre 2026**, en MAD.

Les jalons **A1 à A5** couvrent les règles, l’API, SQLite, les six écrans, les exports XLSX/DOCX/JSON/ZIP, le lanceur Windows, la sauvegarde/restauration et les supports M1. Voir le [mode d’emploi du kit A5](docs/KIT-A5.md).

Après préparation, démarrer avec `lancer-atelier.cmd`. Le lanceur utilise RemoteSigned uniquement pour son processus PowerShell, sans modifier la politique globale du poste. Pour la première base vide, ajouter `-Initialiser` ; sur la copie existante, conserver la base présente. Répartir les [supports participant](supports/M1/M1-participant.zip) et garder le [support formateur](supports/M1/M1-formateur.zip) séparé.

## Vérifier le parcours et les exports A4

Environnement qualifié : Python 3.14.3, openpyxl 3.1.5, python-docx 1.2.0 et les dépendances verrouillées dans uv.lock ; Node 24.12.0, npm 11.6.2, Vite 7.3.8, TypeScript 5.9.3, Playwright 1.65.2 et Edge 158.0.4370.61. Versions et empreintes : `docs/preuves/a4/manifest.json`.

```powershell
uv sync --locked
npm.cmd --prefix frontend ci
.venv\Scripts\python.exe scripts/recette_a4.py
```

La recette vérifie les types et le build, exécute **68 tests Python** et **3 scénarios Edge**, télécharge le ZIP depuis l'écran, rouvre les livrables et produit leurs rendus via LibreOffice/Poppler avec le Python du runtime fourni. Elle emploie des bases temporaires distinctes. Les chemins du moteur de rendu sont ceux du poste qualifié ; la génération quotidienne des exports utilise seulement les dépendances .venv. Preuves : `docs/preuves/a4/`. Aucun service IA requis.

Un [dossier de référence ZIP](docs/preuves/a4/dossier-reference.zip) est disponible. Le cas corrigé de recette y retrouve 6 960,00 / 3 440,00 / 3 520,00 MAD ; la fiche humaine est volontairement « à reprendre » avec un score non renseigné, et ne prétend pas valider la production d'un participant.

Sous PowerShell, utiliser `npm.cmd` respecte la politique d'exécution du poste, sans désactiver cette politique. L'installation reproductible par `npm.cmd --prefix frontend ci` a été vérifiée.

`fixtures/nova-atelier.json` est le lot participant sans décisions ni affectations. `fixtures/resultats-attendus.json` contient le scénario corrigé pour les tests et le formateur. Le script de recette marque explicitement les lectures comme relues par le scénario de test ; il ne modifie pas la fixture participant.

Les originaux Word restent à la racine. Des copies identiques et leur extraction textuelle, paragraphes et tableaux dans leur ordre, sont conservées dans `docs/sources/`. `scripts/preparer_sources.py` reproduit le lot à partir des tableaux Word avec le parseur monétaire du projet.

## Préparer et démarrer l'API locale

Depuis la racine du projet, après préparation de .venv :

```powershell
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
```

La migration crée ou met à niveau `data/atelier.sqlite3`. L'interface compilée est servie à **http://127.0.0.1:8000/** par le même serveur que l'API. Documentation technique : `/docs` ; santé : `/api/v1/sante`. Arrêt : Ctrl+C. Le démarrage et le parcours ont été vérifiés sur un port libre ; le port 8000 doit être disponible. Aucun serveur n'est maintenu en arrière-plan par la recette. Le démarrage ne reconstruit pas l'interface et ne met pas à jour les dépendances.

La création d'un dossier ne charge pas le corrigé. Pour l'import, adapter `lot.dossier_id` à l'identifiant créé et conserver la date de situation du dossier. Le [contrat API](docs/API-A2.md) décrit les commandes et le rejeu.

Le [mode d'emploi](docs/UTILISER-A3.md) décrit les six écrans ; le [mode d'emploi des exports](docs/EXPORTS-A4.md) explique la relecture et les téléchargements. Pour préparer le kit A5 : **« Continuer l'atelier »**, voir [le point de reprise](docs/REPRISE.md).

## Site de ressources GitHub Pages

Le site public est disponible sur https://elhisse-clprepas.github.io/atelier-comptable-augmente/ . Il présente le parcours et les supports à télécharger. L’application Python/SQLite s’exécute en local ; GitHub Pages héberge uniquement les ressources statiques.

Le workflow .github/workflows/pages.yml publie le dossier site et les archives pédagogiques lors des changements concernés sur main. Les supports formateur et le kit complet contiennent le corrigé et sont accessibles publiquement, comme dans ce dépôt.
