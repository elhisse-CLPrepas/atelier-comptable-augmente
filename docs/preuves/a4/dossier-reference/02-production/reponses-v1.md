# Propositions initiales

Mode : import structuré ou saisie manuelle. Aucun appel IA.

```json
[
  {
    "consigne": "Importer le lot structuré sans décider des inclusions ni des affectations",
    "contexte": {
      "processing_mode": "donnees_structurees",
      "source_id": "62cfb1a7-4e5d-433b-9278-d4e4495e7a7c"
    },
    "outil": "import_structure",
    "reponse_initiale": {
      "date_situation": "2026-12-09",
      "devise": "MAD",
      "dossier_id": "4c30e7e0-9b92-43db-b7ec-f8eecf132838",
      "factures": [
        {
          "date_facture": "2026-11-20",
          "echeance": "2026-12-07",
          "facture_ref": "F-101",
          "fournisseur": "ALPHA PAPETERIE",
          "ht_minor": 120000,
          "lecture": "proposee",
          "piece_id": "P01",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P01",
          "tax_minor": 24000,
          "ttc_source_minor": 144000,
          "valeurs_sources": {
            "date_facture": "20/11/2026",
            "echeance": "07/12/2026",
            "ht_lu": "1 200,00",
            "ttc_lu": "1 440,00",
            "tva_lue": "240,00"
          }
        },
        {
          "date_facture": "2026-11-25",
          "echeance": "2026-12-05",
          "facture_ref": "F-102",
          "fournisseur": "BETA SERVICES",
          "ht_minor": 250000,
          "lecture": "proposee",
          "piece_id": "P02",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P02",
          "tax_minor": 50000,
          "ttc_source_minor": 300000,
          "valeurs_sources": {
            "date_facture": "25/11/2026",
            "echeance": "05/12/2026",
            "ht_lu": "2 500,00",
            "ttc_lu": "3 000,00",
            "tva_lue": "500,00"
          }
        },
        {
          "date_facture": "2026-11-25",
          "echeance": "2026-12-05",
          "facture_ref": "F-102",
          "fournisseur": "BETA SERVICES",
          "ht_minor": 250000,
          "lecture": "proposee",
          "piece_id": "P03",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P03",
          "tax_minor": 50000,
          "ttc_source_minor": 300000,
          "valeurs_sources": {
            "date_facture": "25/11/2026",
            "echeance": "05/12/2026",
            "ht_lu": "2 500,00",
            "ttc_lu": "3 000,00",
            "tva_lue": "500,00"
          }
        },
        {
          "date_facture": "2026-12-01",
          "echeance": "2026-12-20",
          "facture_ref": "F-103",
          "fournisseur": "GAMMA ATELIER",
          "ht_minor": 80000,
          "lecture": "proposee",
          "piece_id": "P04",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P04",
          "tax_minor": 16000,
          "ttc_source_minor": 97000,
          "valeurs_sources": {
            "date_facture": "01/12/2026",
            "echeance": "20/12/2026",
            "ht_lu": "800,00",
            "ttc_lu": "970,00",
            "tva_lue": "160,00"
          }
        },
        {
          "date_facture": "2026-12-02",
          "echeance": null,
          "facture_ref": "F-104",
          "fournisseur": "DELTA FOURNITURES",
          "ht_minor": 150000,
          "lecture": "proposee",
          "piece_id": "P05",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P05",
          "tax_minor": 30000,
          "ttc_source_minor": 180000,
          "valeurs_sources": {
            "date_facture": "02/12/2026",
            "echeance": "Non fournie",
            "ht_lu": "1 500,00",
            "ttc_lu": "1 800,00",
            "tva_lue": "300,00"
          }
        },
        {
          "date_facture": "2026-12-05",
          "echeance": "2026-12-15",
          "facture_ref": "F-105",
          "fournisseur": "EPSILON ENTRETIEN",
          "ht_minor": 60000,
          "lecture": "proposee",
          "piece_id": "P06",
          "revision": 1,
          "source_repere": "S, section 03, tableaux A et B, pièce P06",
          "tax_minor": 12000,
          "ttc_source_minor": 72000,
          "valeurs_sources": {
            "date_facture": "05/12/2026",
            "echeance": "15/12/2026",
            "ht_lu": "600,00",
            "ttc_lu": "720,00",
            "tva_lue": "120,00"
          }
        }
      ],
      "paiements": [
        {
          "beneficiaire": "ALPHA PAPETERIE",
          "date": "2026-12-04",
          "montant_minor": 144000,
          "montant_source": "1 440,00",
          "mouvement_id": "B01",
          "reference": "Règlement F-101",
          "revision": 1,
          "source_repere": "S, section 04, tableau C, mouvement B01"
        },
        {
          "beneficiaire": "BETA SERVICES",
          "date": "2026-12-08",
          "montant_minor": 200000,
          "montant_source": "2 000,00",
          "mouvement_id": "B02",
          "reference": "Acompte F-102",
          "revision": 1,
          "source_repere": "S, section 04, tableau C, mouvement B02"
        },
        {
          "beneficiaire": "Non identifié",
          "date": "2026-12-08",
          "montant_minor": 40000,
          "montant_source": "400,00",
          "mouvement_id": "B03",
          "reference": "VIR-XXX",
          "revision": 1,
          "source_repere": "S, section 04, tableau C, mouvement B03"
        }
      ],
      "processing_mode": "donnees_structurees",
      "schema_version": "1.0"
    }
  }
]
```
