# Kit de séance A5

Le kit démarre l’application locale préparée et permet une reprise complète de SQLite dans un nouvel emplacement. Les supports M1 durent 180 minutes. Le palier A fonctionne sans IA, OCR ni accès réseau pendant la séance.

## Préparer le poste avant la séance

Copie qualifiée sur Windows, Python 3.14.3 et Node 24.12.0. `uv.lock` et `frontend/package-lock.json` fixent les dépendances exactes. Préparer l’environnement **à son emplacement définitif** ; la `.venv` ne constitue pas une installation portable. L’archive `livraison/atelier-ln-ia-a5-sources.zip` contient les sources, le build et les supports, sans environnement Python ni données de travail. Elle est destinée au responsable de séance ; elle comprend le corrigé formateur.

Dans PowerShell, depuis la racine de la copie :

```powershell
.\scripts\preparer-kit.ps1
```

Cette préparation peut télécharger les dépendances verrouillées. Sur le poste qualifié, PowerShell bloque par défaut les scripts. Le lanceur CMD et la recette emploient explicitement **RemoteSigned pour leur seul processus**, sans modifier CurrentUser ni LocalMachine. Pour lancer un script depuis un terminal bloqué, utiliser par exemple `powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\preparer-kit.ps1`. Les politiques centrales MachinePolicy et UserPolicy restent prioritaires : si elles bloquent l’exécution, appliquer la procédure autorisée par le responsable du poste. Aucun mode Bypass ni changement global n’est utilisé. L’utilisation de `npm.cmd` évite de passer par `npm.ps1`.

Sur une copie sans base uniquement :

```powershell
.\scripts\demarrer-atelier.ps1 -Initialiser
```

La migration crée une base **vide**, sans corrigé préchargé. Sur une copie existante, ne pas utiliser `-Initialiser`. Si son schéma diffère de 0002, arrêter et préparer sa migration hors séance après sauvegarde ; le lanceur ne migre pas une base existante.

## Démarrer et arrêter

```powershell
.\scripts\diagnostiquer.ps1
.\scripts\demarrer-atelier.ps1
# Autre port si nécessaire :
.\scripts\demarrer-atelier.ps1 -Port 8010
```

Le double-clic sur `lancer-atelier.cmd` appelle le même lanceur. Il utilise la `.venv` et le build présents, vérifie leurs empreintes et ouvre le navigateur après le contrôle de santé. Aucun téléchargement, reconstruction ou mise à jour au lancement. `-SansNavigateur` affiche l’URL sans ouvrir de fenêtre ; `-ArretApresSecondes 10` sert au diagnostic de démarrage et arrête sa propre instance après dix secondes.

Le serveur écoute seulement `127.0.0.1`. Garder la fenêtre PowerShell ouverte. Arrêter avec **Ctrl+C** : seul l’arbre Python créé par ce lanceur est arrêté, y compris le redirecteur venv Windows. Les journaux sont dans `data/journaux/`, identifiés par lancement. Si le port est occupé, le lanceur refuse de démarrer et indique comment choisir un autre port ; il n’arrête pas le processus occupant le port.

## Sauvegarder le travail

Faire enregistrer les brouillons dans l’interface. Les brouillons conservés seulement dans le navigateur ne sont pas dans la base. Pour une copie sans mutations métier, la base peut être sauvegardée pendant que le serveur reste ouvert ; l’opération bloque brièvement les écritures et produit un instantané cohérent. Éviter toute reconstruction ou modification du code pendant la sauvegarde.

```powershell
.\scripts\sauvegarder.ps1 -Destination '.\sauvegardes\seance-01'
```

La destination doit être neuve. Le répertoire contient `data/atelier.sqlite3`, le build servi, les images de l’identité et `sauvegarde.json` : empreintes, versions, schéma, inventaire des tables, révisions, décisions, affectations, totaux et exports. Les sources structurées et les ZIP historiques sont des données SQLite. La copie emploie `sqlite3.backup` sous un verrou d’écriture, puis vérifie les fichiers et l’état métier. Aucun fichier partiel n’est publié comme sauvegarde terminée.

Conserver **tout le répertoire**, ainsi que la copie du code qualifiée et son manifeste de livraison. Le manifeste vérifie l’intégrité, il n’est pas une signature d’authenticité. Les fichiers de sauvegarde restent privés et ne sont pas servis par l’application.

## Restaurer sans écraser

```powershell
.\scripts\restaurer.ps1 -Source '.\sauvegardes\seance-01' -Destination '.\reprises\seance-01'
.\scripts\diagnostiquer.ps1 -Reprise '.\reprises\seance-01' -Port 8010
.\scripts\demarrer-atelier.ps1 -Reprise '.\reprises\seance-01' -Port 8010
```

La destination ne doit pas exister. La base d’origine reste intacte. Avant publication : empreintes, intégrité SQLite, clés étrangères, schéma 0002, archives BLOB et inventaire métier sont contrôlés. Un code ou un environnement différent est refusé : utiliser la copie qualifiée ayant produit la sauvegarde. Le résultat porte `reprise.json`, témoin de la vérification initiale ; sa base peut ensuite évoluer normalement. Le diagnostic de reprise vérifie les fichiers associés et recalcule l’état courant sans comparer les nouvelles données à leur état initial.

Le lanceur sert le build restauré et utilise les images restaurées dans les nouveaux DOCX. Les versions, décisions et totaux doivent être identiques au manifeste initial juste après restauration. Télécharger un export historique permet de confirmer la conservation exacte de ses octets. Ne jamais lancer deux serveurs sur la même base.

Une nouvelle sauvegarde du travail repris utilise :

```powershell
.\scripts\sauvegarder.ps1 -Reprise '.\reprises\seance-01' -Destination '.\sauvegardes\seance-01-suite'
```

## Conduire M1

Distribuer **uniquement** `supports/M1/M1-participant.zip`. Il contient le support participant, les neuf éléments sources, les prompts P1–P5 et une grille vierge. Les sources sont sans décisions confirmées. Conserver `M1-formateur.zip` pour l’animateur : fiche de conduite, corrigé et erreurs attendues. Ces deux ensembles sont séparés physiquement ; le palier A ne gère pas des comptes ou des droits de partage.

Créer un dossier neuf par binôme, charger NOVA-ATELIER et suivre les six écrans. Le support prévoit une continuité manuelle sur papier si l’application est indisponible. Remettre le ZIP produit depuis Dossier final ; ce ZIP pédagogique ne remplace pas la sauvegarde complète ci-dessus.

## Vérifier le kit

```powershell
$env:PYTHONIOENCODING='utf-8'
.venv\Scripts\python.exe scripts/recette_a5.py
```

La recette utilise une base et des destinations distinctes, jamais la base de travail. Elle rejoue les contrôles Python et Edge, appelle réellement les scripts PowerShell, vérifie le refus d’un port occupé, démarre la reprise et compare ses données et son ancien export. Les versions et journaux de preuve se trouvent dans `docs/preuves/a5/`.

Après modification des supports, le poste de recette doté de LibreOffice et Poppler peut exécuter `.venv\Scripts\python.exe scripts/rendre_supports_m1.py --prefixe rendu-final`. Inspecter chaque page rendue avant de diffuser les DOCX et les ZIP M1. Cette conversion est une opération de préparation, jamais une dépendance du lanceur.
