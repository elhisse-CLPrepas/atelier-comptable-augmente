# Utiliser l'atelier comptable LN-IA

Abderrahman EL HISSE — LN-IA. Parcours A3/A4, cas fictif NOVA-ATELIER. Les exports et la fiche de validation sont désormais disponibles : voir [EXPORTS-A4.md](EXPORTS-A4.md).

## Ouvrir la séance

Après préparation du projet selon le README, démarrer le serveur et ouvrir http://127.0.0.1:8000/. Renseigner le nom du relecteur en haut de la page. Ce nom trace le travail individuel ; il ne constitue pas un compte d'utilisateur.

| Écran | Travail à faire |
|---|---|
| Mission | Choisir un dossier existant ou créer une copie indépendante. La date du cas est le 9 décembre 2026, même si la date du jour est différente. |
| Sources | Charger le cas dans la copie vide. Examiner les six pièces et trois mouvements, puis leurs repères. Le corrigé n'est pas appliqué. |
| Lecture | Choisir chaque facture ou mouvement ; comparer la source conservée et la transcription. Saisir un motif et enregistrer la lecture. Les dates absentes restent vides. |
| Contrôles | Examiner TTC lu, HT + TVA, écart, doublon possible et échéance. Confirmer une décision motivée pour chaque facture. Une exclusion de copie précise l'original. |
| Règlements | Choisir un mouvement et une facture incluse, saisir le montant en MAD et justifier le lien. Les disponibles tiennent compte de toutes les affectations actives. Examiner une affectation pour la révoquer ou la confirmer après correction. |
| Dossier final | Relire chiffres, périmètre, synthèse et points ouverts. Renseigner la grille et produire les exports. Les liens donnent le ZIP et les fichiers individuels ; le journal et l'état courant/historique gardent leur traçabilité. |

La saisie monétaire accepte par exemple `1 440,00` ou `1440.00`. Les montants restent transmis en centimes entiers ; les erreurs de groupement ou les décimales excessives sont refusées. Une valeur absente ne devient pas zéro.

## Enregistrement et reprise

« Enregistré » indique que la commande a été conservée dans la base locale. Les sources, versions, décisions, affectations et le journal restent dans SQLite après fermeture du navigateur ou redémarrage du serveur.

« Brouillon local conservé » signale une saisie de formulaire encore présente dans ce navigateur. Le brouillon est propre au dossier, à l'écran et à la pièce. On peut changer d'écran puis revenir, ou fermer le navigateur et retrouver les champs dans le même profil. Effacer les données du navigateur supprime ces brouillons, mais pas les données enregistrées dans SQLite. Le bouton « Effacer le brouillon » vise uniquement le formulaire concerné ; il ne remet pas à zéro le dossier.

Une correction crée une nouvelle version. Les décisions et affectations dépendantes deviennent à revoir. L'écran Lecture donne accès aux versions précédentes ; les anciennes sources ne sont pas réécrites.

## Reprendre après une erreur

Une entrée refusée conserve les champs. Corriger la donnée indiquée et soumettre de nouveau.

En cas de conflit, « Relire le dossier courant » recharge les données enregistrées et préserve le brouillon. Comparer les valeurs ; « Reprendre avec la révision courante » rattache explicitement le brouillon à cette révision. Vérifier encore les champs puis confirmer : aucune correction n'est fusionnée automatiquement.

Si une réponse réseau est perdue, « Réessayer la commande conservée » reprend le corps exact de la commande. Les imports et affectations utilisent une clé idempotente pour éviter le double effet. Une correction ou modification de mission déjà exécutée peut répondre 409 au rejeu : relire alors le dossier avant toute nouvelle saisie. Le dernier dossier et le dernier écran sont retrouvés à l'ouverture.

Le lien « Aller au contenu » est le premier élément accessible avec Tab. Les étapes, formulaires et tableaux restent utilisables au clavier. Sur un petit écran, les tableaux peuvent défiler dans leur propre zone.
