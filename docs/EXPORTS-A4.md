# Exporter le dossier comptable LN-IA

Abderrahman EL HISSE — LN-IA. Palier A4, instance locale individuelle, données fictives.

## Depuis Dossier final

Enregistrer ou effacer les brouillons des autres formulaires. Relire les chiffres, le périmètre et la synthèse de 150 à 200 mots affichée : le même texte sera repris dans Word.

Renseigner la grille sur 20 et les cinq confirmations essentielles. Le commentaire est facultatif ; le motif de l'export et le nom du relecteur sont requis. « Produire les exports » crée l'archive ; les liens ZIP, XLSX, DOCX, JSON et fiche de validation apparaissent dans « Exports conservés ».

La fiche propose « validé » si le score atteint 16/20, si tous les contrôles essentiels sont confirmés et si toutes les décisions sont renseignées. Sinon elle porte « à reprendre ». Le score et les confirmations proviennent du relecteur ; l'application ne les invente pas. P04 suspendue, P05 sans échéance et B03 à rapprocher peuvent rester ouverts si leur traitement est correctement expliqué.

## Contenu du ZIP

| Emplacement | Contenu |
|---|---|
| 00-cadrage | Mission et périmètre datés |
| 01-sources | Lot original structuré et inventaire des neuf éléments du cas |
| 02-production | Consignes, réponses initiales réellement fournies et extraction V1 conservée |
| 03-controles | Registre avec décisions, contrôles, preuves, historique et journal |
| 04-livrables | Suivi Excel, synthèse Word, dossier JSON complet |
| 05-validation | Grille sur 20, confirmations, auteur, commentaire et décision pédagogique |
| manifest.json | Révision, date, règles, schémas, versions, périmètre, chiffres, empreintes des sources et des fichiers |
| README.md | Ordre de lecture, état et points ouverts |

Le classeur final contient Suivi, Totaux, Sources, Extractions, Paiements, Affectations et Contrôles. Les montants sont numériques en MAD à deux décimales. Les calculs sont figés depuis le moteur serveur : ce classeur est un instantané, pas un modèle de recalcul après modification des cellules. Les textes commençant par « = » restent des textes. Les valeurs et décisions complètes, y compris les anciennes versions, restent accessibles dans le JSON.

## Révisions, erreurs et conservation

Exporter ne modifie pas la révision métier. Deux exports de la même révision restent courants. Une modification ultérieure du dossier les rend historiques ; leurs fichiers et empreintes ne changent pas. Un rejeu exact avec la même clé retourne le même export, même si sa révision est devenue ancienne. Pour récupérer un autre état, produire un nouvel export avec une nouvelle commande.

L'instantané, l'archive et le reçu sont conservés dans la table SQLite exports, en une transaction. Aucune source privée n'est publiée dans le montage statique. Les téléchargements passent par le dossier et l'identifiant de l'export. Le service local utilise l'acteur déclaré ; les comptes et droits de partage restent le palier D.

La génération est séquentielle et bloque brièvement les mutations pendant l'instantané et l'écriture. Si elle échoue, aucun export ni reçu partiel n'est validé. La saisie de relecture reste dans le navigateur pour correction ou reprise.

Pour préserver les centimes lors de l'ouverture dans Excel, un montant dépassant 999 999 999 999 999 centimes est refusé par la génération XLSX ; le domaine accepte une borne plus large pour son calcul entier. Aucun montant n'est silencieusement arrondi pour contourner cette limite.

Le ZIP pédagogique ne remplace pas la sauvegarde complète de restauration du logiciel. Les lanceurs, sauvegardes, restauration et supports M1 relèvent d'A5.

## Contrat API A4

POST `/api/v1/dossiers/{id}/exports` prend `expected_revision`, `acteur`, `motif`, `idempotency_key` et éventuellement `relecture` (six scores entiers, cinq confirmations booléennes, commentaire facultatif). Une grille omise reste à zéro et à reprendre. L'enregistrement ne change pas dossier_revision.

GET `/api/v1/dossiers/{id}/exports/{eid}` télécharge le ZIP ; le paramètre `fichier` sélectionne uniquement un chemin présent dans le manifeste. Les chemins arbitraires et les exports d'un autre dossier sont refusés. Les en-têtes X-Dossier-Revision et X-Export-Etat indiquent la version et le caractère courant/historique ; ETag identifie l'empreinte du téléchargement. Les réponses sont privées et non mises en cache.

Le schéma SQLite passe de 0001 à 0002 par Alembic, avec conservation des dossiers existants. Avant de lancer une copie A3 mise à jour : `.venv\Scripts\python.exe -m alembic upgrade head`.
