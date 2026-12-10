# Recette de l'atelier comptable LN-IA

## Recette courante A5 — 10 décembre 2026

Commande : `$env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python.exe scripts/recette_a5.py`.

**73 tests Python et 3 parcours Edge réussis**, types et build vérifiés. Les cinq tests A5 ajoutent le cycle complet de reprise et sa mutation ultérieure, la corruption et les versions refusées, la concurrence pendant l’instantané, l’échec atomique et la séparation des sources/prompts participant. Les contrôles A1–A4 restent inclus.

Les scripts PowerShell ont été exécutés avec RemoteSigned limité au processus, sur une base de recette distincte : diagnostic, sauvegarde et restauration réussis ; écrasement et port occupé refusés. Démarrage réel de la reprise, neuf éléments sources, révisions, décisions et totaux conservés, identité restaurée servie et ancien export téléchargé à l’identique. Arrêt de l’instance et port libéré ; source intacte. Voir [reprise-verifiee.json](preuves/a5/reprise-verifiee.json) et [le manifeste](preuves/a5/manifest.json).

Les rendus M1 définitifs portent le préfixe `rendu-final-` dans les preuves A5. Les répertoires `rendu-` sans ce préfixe sont des essais de pagination. Le résultat de l’inspection finale est consigné dans `inspection-supports.json`.

**10 pages inspectées** : participant 6, formateur 3, grille 1 (copie identique dans les deux lots). Tableaux, prompts complets, lisibilité, absence de débordement, identité et zone de signature vérifiés.

Limites : test automatique du lanceur avec `-SansNavigateur` et arrêt temporisé ; les parcours de navigation utilisent Edge réel en mode sans fenêtre. Le kit de sources exige une préparation de l’environnement à son emplacement définitif. Pas de service IA, OCR, comptes ou droits partagés au palier A.

Les sections suivantes conservent les recettes historiques.

## Complément identité avant A5

Recette A4 rejouée après intégration : **68 tests Python et 3 parcours Edge réussis**. Contrôles supplémentaires : chargement réel du logo et du portrait dans le navigateur, présence des deux PNG originaux dans chacun des deux DOCX, inspection des deux pages Word rendues et de l’interface. Preuves : [interface](preuves/a4/identite/interface.png), [fiche](preuves/a4/identite/validation-apercu.png), [synthèse](preuves/a4/rendu-synthese/page-1.png). Les XLSX conservent leur présentation précédente.

## Recette courante A4 — 10 décembre 2026

Commande : `.venv\Scripts\python.exe scripts/recette_a4.py`. **68 tests Python et 3 parcours Edge réussis**, incluant le téléchargement réel du ZIP depuis Dossier final. Les preuves A1–A3 ci-dessous restent historiques ; leur non-régression est incluse. Versions, fichiers et empreintes : [manifest.json](preuves/a4/manifest.json).

| Contrôle | Statut | Résultat observé |
|---|---|---|
| R01–R10 et parcours A3 | réussi | Non-régression, types et build réussis |
| Exports du même instantané | réussi | 14 éléments ZIP, mêmes identifiant, révision, date et totaux XLSX/DOCX/JSON/manifest |
| Fichiers rouverts | réussi | openpyxl, python-docx, parseur JSON et ZIP ; empreintes de chaque élément vérifiées |
| R11 injection de formule | réussi | Fournisseur « =1+1 » écrit comme cellule texte et rouvert ; V1 originale conservée |
| Courant et historique | réussi | Export sans changement de révision métier ; deux exports courants, puis ancien ZIP identique après modification de date |
| Rejeu d'export | réussi | Ancienne révision reconnue pour une commande déjà réussie ; contenu différent sous la même clé refusé |
| Concurrence | réussi | Export cohérent verrouillé, mutation de date ensuite ; archive ancienne à 352000, dossier courant à 552000 centimes de reste |
| Échec de génération | réussi | Aucun BLOB, reçu ni audit partiel ; révision métier inchangée |
| Validation | réussi | Brouillon refusé comme validé même avec 20/20 ; contrôle essentiel absent reste à reprendre ; cas complet avec confirmations peut être validé |
| Commentaire facultatif | réussi | Vide normalisé sans bloquer l'export ; scores/types invalides refusés |
| Précision Excel | réussi | Montant excessif refusé avant écriture, sans arrondi silencieux ni export partiel |
| Téléchargements | réussi | ZIP et XLSX individuels ; fichier arbitraire ou autre dossier refusé ; empreintes et état dans les en-têtes |
| Migration 0002 | réussi | Montée conservant les dossiers existants ; clés étrangères et tests de migration rejoués |
| Synthèse | réussi | 175 mots sur le cas de référence ; P03, P04 (+10,00), P05 et B03 explicités ; texte identique à l'écran et dans Word |
| Rendu Office | réussi | DOCX et trois classeurs convertis en PDF/PNG pour inspection de toutes les pages ; résultat d'inspection consigné séparément |
| Restauration complète et kit M1 | à concevoir | A5 |

Rapports : [pytest.txt](preuves/a4/pytest.txt), [JUnit](preuves/a4/pytest.xml), [navigateur.txt](preuves/a4/navigateur.txt), [Playwright](preuves/a4/playwright.json). Exemple : [dossier-reference.zip](preuves/a4/dossier-reference.zip). Le téléchargement de l'essai Edge est conservé séparément dans telechargement-navigateur.zip ; les données viennent d'une base temporaire, jamais du dossier de travail.

Inspection finale : [inspection-visuelle.json](preuves/a4/inspection-visuelle.json), 13 pages correspondant à l'instantané courant (1 synthèse, 1 validation, 7 suivi, 2 registre, 2 V1). Espacement des colonnes et libellés métier corrigés puis revérifiés ; aucune coupure de texte observée. Les empreintes du code, de l'archive et de chacun des éléments du manifeste ont été contrôlées après cette inspection.

Corrections observées pendant la recette : commentaire facultatif vide initialement rejeté par le contrat général, normalisé en null ; test clavier synchronisé sur la fin du chargement pour éviter la perte de focus pendant le rendu initial. Les 68 tests et les 3 parcours cités correspondent à l'exécution corrigée. Avertissement Starlette/httpx déjà connu, non bloquant.

## Recette courante A1 + A2 + A3 — 10 décembre 2026

Commande : `.venv\Scripts\python.exe scripts/recette_a3.py`. Préparation reproductible exécutée : `npm.cmd --prefix frontend ci` (18 paquets, 0 vulnérabilité signalée à cet instant). Les sections A1/A2 suivantes restent historiques ; leurs contrôles sont rejoués dans la recette courante.

| Vérification | Statut | Résultat / preuve |
|---|---|---|
| Types TypeScript | réussi | tsc --noEmit ; [typecheck.txt](preuves/a3/typecheck.txt) |
| Interface compilée | réussi | Vite 7.3.8 ; [build.txt](preuves/a3/build.txt) |
| Backend et non-régression | réussi | 58 tests ; [pytest.txt](preuves/a3/pytest.txt), [JUnit](preuves/a3/pytest.xml) |
| Parcours métier réel | réussi | Edge : chargement sans décisions, six lectures, six décisions, deux affectations, totaux 696000 / 344000 / 352000 centimes |
| Fermeture complète du navigateur | réussi | Profil persistant fermé et rouvert ; mêmes décisions, révision et totaux ; [observation](preuves/a3/parcours-observe.json) |
| Brouillon après fermeture | réussi | Titre et motif non enregistrés retrouvés dans le profil du navigateur |
| Conflit 409 | réussi | Modification par une autre session ; champs conservés après échec et actualisation ; rattachement explicite puis enregistrement |
| Réseau indisponible | réussi | Champs de lecture et commande conservés ; reprise après rétablissement |
| Réponse import perdue | réussi | Import réellement exécuté avant perte de réponse ; rechargement puis rejeu exact ; une source, neuf enregistrements, révision 2 |
| Clavier et écran étroit | réussi | Lien d'évitement et focus clavier ; largeur 390 px sans débordement global |
| Sources privées et corrigé | réussi | Routes privées inaccessibles depuis le montage statique ; corrigé absent du bundle participant |
| Inspection visuelle | réussi | Lecture P04, contrôles, suivi final et écran mobile inspectés ; montants, contrastes et tableaux lisibles |
| R11 fichiers exportés | à concevoir | A4 |
| Validation pédagogique et restauration | à concevoir | A4/A5 |

Rapport des **3 scénarios Edge réussis** : [navigateur.txt](preuves/a3/navigateur.txt), [Playwright JSON](preuves/a3/playwright.json). Captures : [lecture](preuves/a3/lecture-p04.png), [contrôles](preuves/a3/controles.png), [dossier final](preuves/a3/dossier-final.png), [mobile](preuves/a3/mobile.png). Version du code et SHA-256 : [manifest.json](preuves/a3/manifest.json). Schéma API courant : [openapi.json](preuves/a3/openapi.json).

Écarts corrigés pendant cette recette : sélecteur de test trop strict sur un champ Décision, noms accessibles des sélecteurs, format régional de milliers avec points remplacé par espaces, et libération tardive du fichier SQLite temporaire sous Windows (nettoyage réessayé après arrêt du serveur). L'avertissement Starlette/httpx déjà identifié en A2 demeure non bloquant. Les preuves de succès correspondent à la dernière exécution après correction.

## Recette courante A1 + A2 — 10 décembre 2026

**56 tests réussis** : 36 A1 et 20 cas A2. Commande exécutée :

```powershell
.venv\Scripts\python.exe scripts/recette_a2.py
```

État exact du code, fichiers, versions et horodatage : [manifest.json](preuves/a2/manifest.json). Rapports : [pytest.txt](preuves/a2/pytest.txt), [JUnit](preuves/a2/pytest.xml). [Scénario persistant](preuves/a2/scenario-persistant.json), [lot en brouillon](preuves/a2/brouillon.json), [OpenAPI](preuves/a2/openapi.json) et [preuve HTTP réelle](preuves/a2/demarrage-http.txt).

| Contrôle A2 | Statut | Résultat observé |
|---|---|---|
| R01–R06 et variante A1 | réussi | Non-régression ; scénario persistant 696000 / 344000 / 352000 centimes |
| Migration SQLite | réussi | Montée, descente puis remontée sur une base séparée ; clés étrangères actives ; source d'un autre dossier refusée |
| Réouverture | réussi | Nouveau moteur/client, mêmes données, décisions, affectations et journal |
| R07 idempotence | réussi | Imports et affectations rejoués avec ancienne révision sans double effet ; clé différente en contenu refusée 409 ; échec ne consommant pas la clé |
| R07 plafonds | réussi | Pièces exclues/suspendues refusées ; plafonds sur toutes les affectations, même futures ; écritures simultanées sans double affectation |
| R08 corrections | réussi | Date de facture, montant ou date de paiement : nouvelle version, source et ancienne version conservées, dépendances à revoir, aucune affectation active sur une ancienne version |
| R08 reconfirmation et révocation | réussi | Lecture et décision nécessaires ; nouvelle affectation liée aux versions courantes, ancienne ligne conservée ; révocation historisée |
| R09 conflit | réussi | Deux moteurs/clients concurrents sur le même fichier SQLite : un succès, un 409 ; une seule révision supplémentaire |
| R09 atomicité | réussi | Erreur d'audit injectée après écriture : rollback des versions, invalidations, révision et journal |
| R10 import API | réussi | Flux de plus de 1 Mio, JSON invalide, identifiant hors dossier et types invalides refusés ; ajout invalide sans source partielle |
| Inventaire et date | réussi | Agrégats recalculés sans modifier les versions ni affectations valides ; débordement futur refusé |
| Traces et commandes | réussi | Consigne, contexte, outil et réponse initiale conservés ; contrôle en lecture seule sans incrément |
| Origine et erreurs | réussi | Origine externe, Host externe et requête non JSON refusés ; erreurs structurées avec request_id |
| Santé | réussi | Base migrée disponible ; base non migrée 503 |
| Démarrage HTTP réel | réussi | Uvicorn sur port libre, création et import des neuf éléments, arrêt du processus puis redémarrage et données identiques |
| Base locale de travail | réussi | `python -m alembic upgrade head`, puis `current` : 0001 (head), sans chargement du corrigé |
| R11 exports | à concevoir | A4 |
| R12 calculs/API sans IA | réussi | Aucun fournisseur ni secret requis |
| R12 parcours et exports sans IA | à concevoir | A3/A4 |
| Navigateur, fermeture, saisie conservée | à concevoir | A3 ; essai HTTP seul ne démontre pas une interface |
| Sauvegarde/restauration | à concevoir | A5 ; redémarrage sur la même base ne démontre pas une restauration |
| PostgreSQL, comptes et droits | non applicable au palier | Palier D |

L'environnement a été préparé par `uv lock` et `uv sync --locked`, avec autorisation d'accès au cache et réseau. Un avertissement de dépréciation Starlette/httpx apparaît, sans échec des requêtes ; dépendances verrouillées. Les preuves A1 ci-dessous sont historiques car manifestes, schémas et scripts ont évolué ; la preuve A2 les remplace pour la non-régression courante.

## Historique de la première recette A1

Session : 10 décembre 2026. Jalon A1. Empreinte de travail, horodatage réel, Python et dépendances : [manifest.json](preuves/a1/manifest.json). Les preuves s'appliquent aux fichiers dont les empreintes figurent dans ce manifeste ; toute modification concernée demande un nouveau contrôle.

## Commandes exécutées

```powershell
uv lock
uv sync --locked
.venv\Scripts\python.exe scripts/preparer_sources.py
.venv\Scripts\python.exe scripts/recette_a1.py
```

Le premier accès au cache uv a été refusé par le bac à sable. L'accès autorisé a permis le verrouillage et l'installation locale. L'avertissement de copie au lieu de liens physiques n'a pas empêché l'installation. Aucun paquet global installé.

## Résultats

| Contrôle | Statut | Résultat observé / preuve |
|---|---|---|
| R01 : lot, brouillon et scénario relu | réussi | 6 factures, 3 mouvements ; brouillon sans décisions ; scénario 696000 / 344000 / 352000 centimes |
| R02 : doublon conservé | réussi | P03 reliée à P02, 300000 source conservés, hors total |
| R03 : incohérence conservée | réussi | P04 : 97000 lus, 96000 calculés, +1000 ; suspension |
| R04 : échéance inconnue | réussi | P05 null ; reste 180000 dans échéance inconnue |
| R05 : changement de situation | réussi | 07/12 : banque et affectations 144000, reste 552000 ; B02/B03 conservés. Échéance du jour également testée |
| R06 : précision et contrats | réussi | 10+20=30 centimes ; booléens, flottants, mauvaise précision, date invalide, champs inconnus, devise et débordements refusés |
| R07 : plafonds et pièces non incluses, calcul pur | réussi | Plafonds paiement/facture, références et décisions contrôlés même avant la date d'un paiement |
| R07 : rejeu idempotent des commandes | à concevoir | A2 : absence de commandes persistantes dans A1 |
| R08 : invalidation et historique des corrections | à concevoir | A2 ; A1 refuse seulement les références anciennes |
| R09 : conflit 409, concurrence et atomicité | à concevoir | A2 : API/base absentes |
| R10 : import structuré local | réussi | Plus de 1 Mio, JSON malformé, doublons d'identifiants et devise invalide refusés |
| R10 : import par API | à concevoir | A2 |
| R11 : export XLSX et réouverture | à concevoir | A4 |
| R12 : calculs sans IA | réussi | Tests locaux sans configuration ni adaptateur IA |
| R12 : saisie via écran et exports sans IA | à concevoir | A3/A4 |
| Coupure d'un fournisseur réel | non applicable au palier | Aucun fournisseur intégré |
| Variante des valeurs et identifiants | réussi | TTC 706000, reste 362000 ; mêmes règles après renommage des pièces |
| Navigateur, fermeture et reprise | à concevoir | A3 |
| Sauvegarde restaurée dans un autre emplacement | à concevoir | A5 |

Rapport détaillé et nombre de tests : [pytest.txt](preuves/a1/pytest.txt), [pytest.xml](preuves/a1/pytest.xml). Résultats calculés : [scénario corrigé](preuves/a1/scenario-corrige.json) et [brouillon participant](preuves/a1/brouillon.json). Contrat de données généré : [schema-cas.json](preuves/a1/schema-cas.json).

Les totaux du scénario sont calculés depuis les sources et comparés au corrigé distinct. Aucune interface, base, transaction, sauvegarde ou export pédagogique n'est présenté comme vérifié par cette recette A1.
