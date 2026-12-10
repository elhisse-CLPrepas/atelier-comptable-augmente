# Identité de l’atelier

Intégration du 10 décembre 2026, avant A5, à partir des deux PNG fournis dans la racine du projet.

- Interface : logo en tête de navigation ; portrait et mention « Auteur de l’atelier — Abderrahman EL HISSE » dans le bloc de signature, visibles aussi sur mobile.
- Synthèse et fiche de validation DOCX : logo en en-tête ; portrait et crédit auteur en pied de page. Les images sont incorporées aux fichiers, sans connexion externe.
- XLSX : identification LN-IA existante conservée, tableaux et montants inchangés.
- JSON et ZIP : empreintes des deux images dans `manifest.json`, rubrique `identite_sha256`. Les DOCX du ZIP incorporent les images.

Les originaux sont conservés sans retouche. Leurs copies de diffusion se trouvent dans `frontend/public/identite/` ; Vite les embarque dans `frontend/dist/identite/`. Le backend lit ces copies lors de la génération Word. Le kit A5 devra inclure le répertoire source et le build.

Les exports déjà enregistrés restent inchangés. Générer un nouvel export pour bénéficier de la présentation actualisée.

Vérification : recette A4, contrôle des images incorporées aux deux DOCX, chargement des images dans Edge et inspection des rendus.
