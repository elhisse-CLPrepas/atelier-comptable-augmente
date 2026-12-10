# API locale A2

Évolution A4 : les routes POST/GET exports sont désormais implémentées et le schéma SQLite courant est 0002. Voir [EXPORTS-A4.md](EXPORTS-A4.md) et [OpenAPI courant](preuves/a4/openapi.json) pour la grille de relecture, les reçus et les téléchargements. Les mentions de routes réservées ci-dessous décrivent l'état initial A2.

Ajouts compatibles du jalon A3 : GET `/api/v1/dossiers` liste les missions ; chaque lecture de dossier fournit `disponibilites.paiements` et `disponibilites.factures`, calculées côté serveur toutes dates confondues. L'interface compilée est servie sur `/` depuis frontend/dist. Les fichiers privés ne sont pas montés. Le [schéma courant](preuves/a3/openapi.json) remplace l'instantané A2 ci-dessous pour ces ajouts.

Abderrahman EL HISSE — LN-IA. Version 0.1.0a2, mode `donnees_structurees`, devise MAD. Schéma réel : [OpenAPI de recette](preuves/a2/openapi.json), également servi par `/openapi.json` et `/docs` sur l'instance démarrée.

## Commandes disponibles

Préfixe `/api/v1`. Les identifiants logiques de pièce ou mouvement sont propres au dossier ; l'identifiant du dossier est généré à la création.

| Méthode et route | Corps / effet |
|---|---|
| GET `/sante` | Contrôle la disponibilité de la base et sa migration `0001` |
| POST `/dossiers` | `titre`, `date_situation`, `acteur` ; devise MAD et mode structuré ; révision initiale 1 |
| GET `/dossiers/{id}` | Mission, données courantes, calculs, sources, révisions, décisions, affectations, traces et journal |
| PATCH `/dossiers/{id}` | Commande avec `titre` et/ou `date_situation` ; ne change pas les versions des pièces |
| POST `/dossiers/{id}/sources` | Commande avec `idempotency_key` et `lot` conforme à Case ; ajoute les sources et leurs premières propositions |
| POST `/dossiers/{id}/extractions` | Commande avec `trace` : conserve consigne, contexte, outil et réponse manuelle/importée fournis ; aucune reconnaissance documentaire |
| PATCH `/dossiers/{id}/enregistrements/{rid}` | Commande avec `modifications` ; crée une nouvelle version et conserve la précédente |
| POST `/dossiers/{id}/controles` | Commande avec révision attendue ; relit les contrôles sans mutation ni incrément |
| POST `/dossiers/{id}/decisions` | Commande avec `decision` visant une révision courante ; relecture obligatoire pour inclure |
| POST `/dossiers/{id}/affectations` | Commande avec `idempotency_key`, `action` et soit `affectation`, soit `affectation_id` |

Les routes d'exports de P §9 sont réservées à A4 et ne figurent pas comme fonctions disponibles dans OpenAPI. Les six écrans relèvent d'A3.

## Révisions et erreurs

Toutes les commandes sur un dossier existant comprennent :

```json
{"expected_revision": 2, "acteur": "relecteur", "motif": "Contrôle documenté"}
```

Ajouter les champs spécifiques de la route. Les champs inconnus sont refusés. Centimes, révisions et décisions utilisent des types stricts ; les dates sont ISO ou null selon le champ. Aucun texte requis ne peut être uniquement composé d'espaces.

Une correction porte sur les références, fournisseur/bénéficiaire, dates, montants transcrits ou état de lecture autorisés. L'identifiant, la version et les champs sources sont immuables. La version augmente côté serveur. Une correction de facture remet sa lecture à `proposee`, sauf relecture explicitement transmise. Une correction de date déclenche également la révision et l'invalidation.

Les décisions et affectations dépendantes deviennent `a_revoir`. Une exclusion de copie dépend aussi de l'original : si celui-ci change, l'exclusion est à confirmer à nouveau. Les agrégats utilisent seulement les décisions et affectations actives sur les révisions courantes. Une nouvelle décision peut être soumise après relecture. Une affectation à revoir se confirme avec `action: "confirmer"` et son identifiant : une nouvelle ligne vise les révisions courantes, l'ancienne demeure révoquée. La confirmation respecte les décisions et plafonds actuels.

Les réponses portent `request_id`, `dossier_revision` et `processing_mode`. Les erreurs portent aussi `erreur` et `champs`. Un conflit retourne 409 et la révision courante ; les entrées invalides 422, une taille excessive 413, un contenu non JSON 415, un objet absent du dossier 404, une base indisponible ou non migrée 503. Un échec ne valide aucun effet métier partiel.

## Imports et idempotence

Le corps est limité à **1 Mio**, par lecture bornée du flux, sans se fier à Content-Length. Chaque collection est limitée à 1 000 lignes, y compris après ajout au dossier. L'inventaire entier reste borné en centimes, même pour des mouvements futurs.

Le lot porte l'identifiant et la date courante du dossier. Il ne contient ni décisions ni affectations. Les premières révisions valent 1 ; les factures arrivent comme propositions à relire. Un identifiant déjà importé est refusé sous une nouvelle clé : utiliser une correction. Deux pièces distinctes représentant une copie restent dans l'inventaire.

Pour imports et affectations, la clé est unique par dossier, avec empreinte de l'action et du corps complet, y compris expected_revision. Un rejeu exact déjà réussi est reconnu **avant** le rejet d'une ancienne révision et renvoie la réponse initiale avec `replayed: true`. Cette réponse peut représenter un ancien état : utiliser GET pour afficher l'état courant. Une même clé avec un autre contenu retourne 409. Un échec ne réserve pas la clé. L'idempotence des exports relève d'A4.

## Transactions et stockage

SQLAlchemy Core gère huit tables : dossiers, sources, enregistrements versionnés, décisions, affectations, événements d'audit, reçus d'idempotence et traces pédagogiques. Factures et paiements partagent une table de révisions avec un type explicite et des contrats Pydantic distincts. Les clés étrangères composées empêchent les références entre dossiers, y compris vers une source.

Les contenus sources et chaque transcription sont conservés en JSON typé contenant des centimes entiers. Les originaux structurés ont une empreinte SHA-256. Les corrections ne réécrivent pas les sources. Les décisions conservent leurs contrôles, la version des règles et les références courantes.

Chaque mutation utilise `BEGIN IMMEDIATE` sur SQLite, reconnaît le rejeu, vérifie la révision, contrôle les plafonds, écrit les effets, incrémente conditionnellement la révision, enregistre l'audit et le reçu dans la même transaction. Les lectures assemblent un instantané en transaction. Une erreur, y compris de journal, annule la transaction. L'audit conserve auteur, motif, date et références avant/après ; il n'est pas présenté comme infalsifiable.

La migration Alembic est figée dans `migrations/versions/0001_initial.py`. Le serveur ne crée pas silencieusement le schéma. Les tests ont appliqué la montée, la descente puis la remontée sur une base temporaire et testé les clés étrangères. Ces essais qualifient SQLite seulement.

## Instance locale et traces

Le service écoute sur 127.0.0.1. Les commandes attendent du JSON et refusent une origine externe ; le Host est contrôlé. Le nom d'acteur est une trace déclarative dans l'instance individuelle. Comptes et droits relèvent du palier D ; les contrôles de référence par dossier d'A2 ne sont pas une authentification.

L'import enregistre la consigne déterministe utilisée, le contexte, l'outil `import_structure` et le lot initial. `/extractions` conserve une saisie manuelle ou un import fourni ; cette route ne lance ni OCR ni IA et ne modifie pas les transcriptions. Celles-ci passent par les routes d'import et de correction. Aucune réponse IA n'est inventée.

Références : [transactions SQLite avec SQLAlchemy](https://docs.sqlalchemy.org/en/21/dialects/sqlite.html), [tests FastAPI](https://fastapi.tiangolo.com/tutorial/testing/), [migrations Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html). Les preuves locales qualifient les versions installées.
