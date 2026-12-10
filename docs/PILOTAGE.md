# Pilotage de l'atelier comptable LN-IA

## État courant après A5 — 10 décembre 2026

A5 confié explicitement et réalisé : diagnostic, lanceur Windows, sauvegarde SQLite coordonnée et restauration dans un nouvel emplacement ; mode d’emploi et manifeste de livraison ; supports M1 participant/formateur séparés, conduite de 180 minutes, prompts P1–P5 intégraux et grille sur 20. Voir [KIT-A5.md](KIT-A5.md) et [REPRISE.md](REPRISE.md).

Qualification : 73 tests Python et 3 parcours Edge ; exécution des scripts PS sur copie isolée, conservation des neuf éléments sources, versions, décisions et totaux, téléchargement identique d’un export historique ; refus d’écrasement et de port occupé, port libéré à l’arrêt. Les supports Word font l’objet d’un rendu et d’une inspection consignés dans les preuves A5.

Choix d’exploitation : build et environnement préparés, aucune reconstruction au démarrage ; RemoteSigned limité au processus PowerShell, sans changement global ; archive de sources distincte de l’environnement installé ; fichiers restaurés servis via configuration du lanceur. Sauvegarde complète distincte du ZIP pédagogique et brouillons navigateur hors SQLite explicitement signalés.

Le palier A est terminé ; le palier B constitue la suite possible et n’est pas lancé. Les sections suivantes retracent les jalons antérieurs.

## Identité intégrée avant A5 — 10 décembre 2026

À la demande de l’auteur, logo LN-IA et portrait intégrés à l’interface et aux deux exports Word. Originaux préservés, copies statiques locales et empreintes dans le manifeste. Voir [les emplacements et contraintes du kit](IDENTITE-LN-IA.md). Recette rejouée : 68 tests Python et 3 parcours Edge réussis ; deux pages Word inspectées, sans débordement. A5 demeure le prochain jalon.

## État courant après A4 — 10 décembre 2026

La demande explicite d'A4 a confié XLSX, DOCX, JSON et ZIP. **A1 à A4 sont vérifiés** ; A5 reste à réaliser. Les états A1/A2/A3 ci-dessous sont historiques. État courant : [manifeste A4](preuves/a4/manifest.json).

P §§9,11,12 : migration 0002 et table exports, transaction SQLite conservant instantané, archive et reçu, sans incrément métier ; routes de production/téléchargement ; historique après mutation ; idempotence reconnue avant conflit de révision. La génération séquentielle garde un verrou d'écriture jusqu'à l'enregistrement, de sorte qu'une mutation concurrente passe ensuite et rend l'export historique. Les fichiers sont des BLOB privés dans SQLite, évitant un état partiel entre fichiers et base.

Sources, V1, registre, suivi, synthèse de 175 mots dans le cas de référence, JSON, fiche sur 20, manifeste et ZIP produits. La synthèse est calculée côté serveur et affichée avant export. La validation déclarée appartient à l'instantané exporté ; elle ne confirme pas automatiquement les décisions encore manquantes. La copie de recette garde une validation humaine à reprendre ; les confirmations complètes du scénario navigateur sont explicitement des tests.

Bibliothèques prévues par le prompt conservées : openpyxl 3.1.5 et python-docx 1.2.0, lxml 6.2.1 et et-xmlfile 2.0.0 verrouillés. Le rendu utilise le Python fourni et le renderer Documents, lequel utilise LibreOffice natif sous Windows, puis Poppler. Les valeurs Excel sont des instantanés numériques calculés côté serveur, avec champs sources écrits comme textes ; pas de formule source exécutée ni de recalcul implicite du classeur après modification.

Preuves : 68 tests Python, 3 parcours Edge avec export et téléchargement, réouverture XLSX/DOCX/JSON/ZIP, contrôle des empreintes, ancien export conservé, test de concurrence et montée de migration conservant les données. Voir [RECETTE.md](RECETTE.md). Limite explicite : export refusé au-delà de 15 chiffres significatifs en centimes pour préserver Excel, sans changer la borne du domaine. Les ZIP ne remplacent pas la restauration complète d'A5.

## État courant après A3 — 10 décembre 2026

La demande « Continuer l'atelier » a confié A3. **A1, A2 et A3 sont vérifiés** ; A4 et A5 restent à réaliser. Les mentions A2 ci-dessous constituent désormais l'historique. Empreinte actuelle et versions : [manifeste A3](preuves/a3/manifest.json).

Six écrans TypeScript/Vite vanilla : Mission, Sources, Lecture, Contrôles, Règlements et Dossier final. Le même serveur sert frontend/dist et l'API. Liste des dossiers ajoutée ; disponibles calculés côté serveur. Le chargement du cas utilise uniquement la fixture participant dans une copie vide et ne prend aucune décision. Aucune fonction de remise à zéro destructive n'est introduite.

Brouillons par dossier/formulaire/pièce, reprise du dernier écran, conservation après erreur et rattachement explicite à la nouvelle révision après conflit. La commande sans réponse est conservée avec son corps exact pour le rejeu. Les montants sont affichés à partir des centimes entiers avec BigInt, sans conversion flottante de référence. Sources textuelles et TTC incohérents restent visibles. Aucun logo séparé fourni : identité LN-IA typographique sobre.

Sources : P §§6,8,9,10,12 ; T §§03,05,07. Fichiers : frontend/src/, backend/app/main.py et service.py. Preuves : 58 tests Python, 3 parcours Edge, compilation TypeScript/Vite et captures inspectées. Voir [RECETTE.md](RECETTE.md) et [UTILISER-A3.md](UTILISER-A3.md). Les essais de navigateur emploient une base temporaire, sans toucher aux dossiers de travail.

Node 24.12.0 et npm 11.6.2 désormais qualifiés ; Vite 7.3.8, TypeScript 5.9.3, Playwright 1.65.2 et Edge 158.0.4370.61. package-lock.json créé ; npm ci exécuté. La politique PowerShell reste inchangée : npm.cmd permet d'exécuter npm. Références : [Vite](https://vite.dev/guide/) et [Playwright Edge](https://playwright.dev/docs/browsers).

Le gabarit à l'écran sert à relire le dossier ; le texte final de 150–200 mots, les fichiers exportés et la fiche de validation restent à produire au jalon A4. Pas de service IA, pas de comptes de partage qualifiés. Prochaine action : A4, instantanés et exports cohérents.

## État courant après A2 — 10 décembre 2026

La demande « Continuer l'atelier » a confié le jalon A2 selon P §§5 et 17. **A1 et A2 sont vérifiés** ; A3, A4 et A5 restent à réaliser. Aucun écart aux données du cas. Les fichiers initiaux sont conservés. Aucun dépôt Git disponible : la version du travail est identifiée par [le manifeste A2](preuves/a2/manifest.json).

| Exigence actuelle | Source | Réalisation / preuve |
|---|---|---|
| Persistance et migrations | T §§06,15,16 ; P §§9,13 | storage.py, migrations/0001 ; montée/descente/remontée et réouverture SQLite réussies |
| Révisions, décisions et affectations | T §§07,08 ; P §§8,9 | service.py ; R07/R08 réussis, sources et anciennes versions conservées |
| Atomicité, conflits et idempotence | P §9 | transaction BEGIN IMMEDIATE, révision conditionnelle et audit ; R07/R09 et injection d'erreur réussis |
| Import et contrats API | T §§08,12,14 ; P §§9,12 | schemas/commands.py, main.py ; R10 et contrôle du dossier réussis |
| Traces pédagogiques et journal | S §10 ; P §9 | consigne, contexte, outil, réponse initiale et références avant/après conservés |
| Démarrage de l'API locale | P §§6,13 | HTTP Uvicorn réel, chargement puis redémarrage et lecture réussis ; base locale migrée 0001 |

**56 tests réussis**, dont 36 A1. Résultats et limites : [RECETTE.md](RECETTE.md). Contrats disponibles : [API-A2.md](API-A2.md). Prochain jalon : A3, parcours utilisateur.

Décisions A2 : SQLAlchemy Core avec table commune de révisions pour factures et paiements, contrats distincts, clés étrangères composées par dossier ; sources et transcriptions JSON typées en centimes. Huit tables au schéma 0001 ; table d'exports réservée à A4. Migration figée indépendante des modèles, exécutée explicitement, jamais create_all au démarrage.

Les sources restent immuables ; toute correction crée une version. Les exclusions liées à l'original corrigé repassent aussi à revoir. Une confirmation d'affectation crée une nouvelle ligne sur les références courantes et conserve l'ancienne révoquée. Une nouvelle décision demande de reconfirmer les affectations dépendantes. Les reçus idempotents sont reconnus avant conflit de révision ; ils rendent la réponse initiale, puis le client doit relire le dossier courant. Les contrôles seuls sont une lecture et n'incrémentent pas la révision.

Versions réellement testées : Python 3.14.3, FastAPI 0.166.0, SQLAlchemy 2.1.10, Alembic 1.20.1, Uvicorn 0.56.0, Pydantic 2.14.4, pytest 9.2.0, httpx 0.29.0 et Starlette 1.10.0. uv.lock verrouille les dépendances. L'avertissement de dépréciation httpx dans Starlette est non bloquant et conservé dans la preuve. L'acteur déclaré sert à tracer le travail individuel ; l'authentification reste D. Aucun service IA intégré, aucune interface ni export pédagogique encore livré.

## Historique du cadrage et de A1

Les mentions « à réaliser » ci-dessous décrivent l'état du premier lancement ; l'état A2 ci-dessus les actualise. Les preuves A1 restent historiques, et la recette A2 démontre la non-régression sur le code courant.

Session du 10 décembre 2026. Responsable : Abderrahman EL HISSE — LN-IA.

Objectif : suivi documentaire des factures fournisseurs et règlements. Cible : palier A, version 0.1 ; périmètre de cette première intervention : A1 jusqu'à sa preuve, conformément à P §§3, 5 et 20.

## Diagnostic initial

Trois fichiers préexistants : prompt maître et deux guides Word. Aucun README, manifeste, code, test, point de reprise ni dépôt Git. Aucun AGENTS.md trouvé dans le dossier et ses ancêtres. Les trois originaux ont été conservés. Les fonctions décrites par les guides étaient toutes à réaliser.

Versions relevées : Python système 3.14.5 ; Python sélectionné par uv et réellement testé 3.14.3 ; Node 24.12.0 ; npm 11.6.2 ; uv 0.11.19 ; Git 2.52.0.windows.1. `.python-version` fixe désormais le Python testé. Node et npm ont seulement été recensés, sans qualification d'une interface.

## Sources lues et conservées

- S : guide comptable LN-IA, version 1.0 du 9 décembre 2026, `docs/sources/guide-comptable-ln-in.docx`.
- T : guide technique comptable LN-IA, version 1.0, décembre 2026, `docs/sources/guide-technique-comptable-ln-ia.docx`.
- P : prompt maître version 1.0, à la racine.

Les tableaux ont été extraits dans l'ordre du document. Empreintes des originaux : [empreintes.json](sources/empreintes.json). Aucun écart de données identifié entre S, T et P. Le mode manuel/IA pédagogique de S n'est pas une intégration distante du produit : le palier A reste déterministe conformément à T et P.

## Exigences, fichiers et preuves

| Fonction | Source | Fichiers | État / preuve |
|---|---|---|---|
| Cas participant et corrigé séparés | S §§03,04,09 ; T §09 ; P §7 | fixtures/*.json, scripts/preparer_sources.py | vérifiée, A1 / R01–R04 |
| Parseur, limites, null, types et devise | T §08 ; P §8 | backend/app/domain/money.py, schemas/case.py | vérifiée, A1 / R06 |
| Écarts, doublons proposés, échéances et totaux datés | S §§06,07 ; P §§7,8 | backend/app/domain/rules.py | vérifiée, A1 / R01–R05 et variante |
| Plafonds et références courantes en calcul pur | T §§07,08 ; P §8 | domain/rules.py | vérifiée dans A1 ; transaction et rejeu à réaliser A2 |
| Import structuré borné, schéma strict | T §§08,14 ; P §§9,12 | schemas/case.py, domain/rules.py | vérifiée en fichier local ; route à réaliser A2 |
| Persistance, API, révisions, décisions et audit | P §§8,9 | à créer | à réaliser, A2 |
| Six écrans | P §10 | à créer | à réaliser, A3 |
| Exports cohérents et relecture | P §11 | à créer | à réaliser, A4 |
| Kit, restauration et supports M1 | P §§13,14 | à créer | à réaliser, A5 |

Les commandes et preuves sont consignées dans [RECETTE.md](RECETTE.md). A1 est vérifié ; le palier A n'est pas livré.

## Décisions d'implémentation

1. Montants en centimes entiers, borne 2^53−1 sur chaque valeur et somme positive. La grammaire monétaire accepte un séparateur décimal virgule ou point, au plus deux décimales, et des milliers par espaces uniformes. Elle refuse les notations ambiguës.
2. Les valeurs absentes restent null. Une facture avec montant absent ne peut pas entrer dans le total. Les sources textuelles d'origine sont conservées séparément des centimes.
3. Les contrôles signalent des doublons ; seules les décisions explicites excluent les copies. Les règles ne dépendent pas des identifiants Pxx. Les affectations sont contrôlées sur toutes les dates avant de calculer les agrégats datés.
4. A1 contient des fonctions pures et des contrats. A2 implémentera le stockage SQLAlchemy/Alembic, les transactions et l'invalidation conservant l'historique. Rejeter une ancienne révision en A1 ne démontre pas cette invalidation.
5. Aucune dépendance de l'interface, de l'API ou des exports installée avant son jalon. Pydantic et pytest sont déclarés et verrouillés dans uv.lock. Aucun changement global de Python et aucun appel IA.
6. Convention A2 retenue de P §9 : révision initiale 1 ; expected_revision pour les mutations ; conflit 409 ; transaction regroupant contrôle, écriture, révision et audit ; idempotence par clé et empreinte, reconnue avant rejet d'une ancienne révision ; export sans incrément de révision métier.
7. Limite locale de l'import A1 : 1 Mio et 1 000 lignes maximum par collection. Il s'agit d'un seuil de conception testé, distinct des limites documentaires du palier B.

Références techniques consultées pour préparer l'environnement : [Pydantic officiel](https://pydantic.dev/articles/pydantic-v2-14-release) et [verrouillage uv](https://docs.astral.sh/uv/concepts/projects/sync/). La qualification effective repose sur les tests et versions du manifeste local.

## Points ouverts du cas

P04 : clarification du TTC 970,00, calcul 960,00, écart +10,00 MAD ; P05 : échéance à obtenir ; B03 : 400,00 MAD à rapprocher. Responsable : à désigner ; échéance : à fixer. Ces points ne sont pas des anomalies du logiciel.
