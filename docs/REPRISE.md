# Reprise de l’atelier comptable LN-IA

## État courant

Session du 10 décembre 2026. **A1 à A5 réalisés**, identité LN-IA intégrée. Le palier A fonctionne localement sur données structurées, sans IA ni OCR. Schéma **0002**. Dépôt Git local initialisé sur `main` ; les manifestes historiques identifient les fichiers par SHA-256. Les guides et le prompt d’origine restent conservés.

## A5 livré

Le lanceur `lancer-atelier.cmd` appelle `scripts/demarrer-atelier.ps1` : diagnostic, serveur sur 127.0.0.1, navigateur après santé, journaux et arrêt de son propre arbre Python. Un port occupé est refusé sans arrêter son occupant. Le démarrage ne reconstruit rien et ne migre pas une base existante.

Les scripts `diagnostiquer.ps1`, `sauvegarder.ps1` et `restaurer.ps1` contrôlent les versions, empreintes et données. La sauvegarde utilise sqlite3.backup sous verrou d’écriture avec les fichiers associés. La restauration impose une destination neuve, vérifie intégrité SQLite, clés étrangères, schéma, empreintes et inventaire métier. La base d’origine reste intacte.

Les ZIP `supports/M1/M1-participant.zip` et `M1-formateur.zip` sont séparés : sources sans décisions, consignes P1–P5 intégrales du guide S, tableaux de travail, conduite de 180 minutes, grille sur 20 et corrigé réservé au formateur. Logo et portrait sont incorporés aux supports Word.

`livraison/manifest.json` fige les versions exactes. `livraison/atelier-ln-ia-a5-sources.zip` livre le code, le build et les supports au responsable de séance, sans environnement Python ni données de travail. La .venv doit être préparée à son emplacement définitif ; elle n’est pas portable. Voir [KIT-A5.md](KIT-A5.md).

Le lanceur CMD et la recette utilisent explicitement RemoteSigned pour leur seul processus PowerShell, sans configuration globale ni Bypass. Les politiques centrales restent prioritaires. Les scripts PS1 sont UTF-8 avec BOM pour Windows PowerShell 5.1.

## Vérifications

Commande : `$env:PYTHONIOENCODING='utf-8'; .venv\Scripts\python.exe scripts/recette_a5.py`.

**73 tests Python et 3 parcours Edge réussis**, types et build vérifiés. A5 contrôle le cycle de reprise, un export historique identique, les mutations après reprise et une nouvelle sauvegarde, le refus de corruption/version inconnue/écrasement, l’écriture concurrente bloquée pendant l’instantané, l’échec atomique et les sources/prompts du participant.

Les scripts PowerShell ont été réellement exécutés sur une copie isolée : diagnostic, sauvegarde, restauration, refus d’écrasement et port occupé. Le lanceur sert le build restauré, ses deux images, les données et l’archive historique. Arrêt temporisé et port libre vérifiés. La base d’origine de recette reste identique ; la base de travail n’a pas reçu le corrigé.

Preuves : `docs/preuves/a5/`, notamment `reprise-verifiee.json`, journaux PS et rapports Python/Edge. Les rendus M1 définitifs portent le préfixe `rendu-final-` ; les autres rendus sont des essais de pagination. L’inspection finale est consignée dans `inspection-supports.json`. Les preuves A1–A4 restent historiques. LibreOffice, Poppler et le runtime Documents servent à la recette visuelle ; ils ne sont pas nécessaires aux exports quotidiens.

## Démarrer et reprendre

Sur la copie actuelle, double-cliquer `lancer-atelier.cmd`. La base est déjà migrée : ne pas utiliser `-Initialiser`. Créer un dossier neuf puis charger NOVA-ATELIER. Sur une nouvelle copie préparée sans base uniquement, `-Initialiser` crée une base vide.

Restaurer dans un répertoire neuf puis lancer avec `-Reprise` et son chemin. Le répertoire porte `reprise.json`, témoin de la vérification initiale ; sa base peut ensuite évoluer. Le diagnostic vérifie les fichiers associés et recalcule l’état courant. Le serveur et les exports Word utilisent le build et les images restaurés.

Faire enregistrer les brouillons avant sauvegarde : les brouillons du navigateur ne sont pas dans SQLite. Le ZIP de remise pédagogique ne constitue pas une sauvegarde complète.

## Suite

Le prochain périmètre du prompt maître est **le palier B, lecture documentaire** : PDF texte, images/OCR, limites de ressources, provenance et relecture. Il n’est pas lancé dans A5. Les comptes et droits restent le palier D. P04, P05 et B03 restent les points ouverts attendus ; les responsables et échéances manquants ne sont pas inventés.
