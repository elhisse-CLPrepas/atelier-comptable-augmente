"""Reproduit les fixtures depuis les tableaux S ; conserve les originaux et leur ordre."""
import hashlib
import json
from pathlib import Path
import shutil
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main():
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    manifest = []
    tables = []
    for name in ["guide-comptable-ln-in.docx", "guide-technique-comptable-ln-ia.docx"]:
        original = ROOT / name
        dest = ROOT / "docs/sources" / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, dest)
        body = ET.fromstring(zipfile.ZipFile(original).read("word/document.xml")).find("w:body", ns)
        lines = []
        for element in body:
            if element.tag.endswith("tbl"):
                rows = [["".join(t.text or "" for t in cell.findall(".//w:t", ns))
                         for cell in row.findall("w:tc", ns)] for row in element.findall("w:tr", ns)]
                lines.extend(" | ".join(row) for row in rows)
                if name == "guide-comptable-ln-in.docx":
                    tables.append(rows)
            else:
                lines.append("".join(t.text or "" for t in element.findall(".//w:t", ns)))
        dest.with_suffix(".txt").write_text("\n".join(lines), encoding="utf-8")
        manifest.append(dict(fichier=name, sha256=hashlib.sha256(original.read_bytes()).hexdigest(), version="1.0"))
    a = next(t for t in tables if t[0][:2] == ["Pièce", "Facture"])
    b = next(t for t in tables if t[0][0] == "Pièce" and "HT lu" in t[0][1])
    c = next(t for t in tables if t[0][0] == "Mvt")
    import sys
    sys.path.insert(0, str(ROOT / "backend"))
    from app.domain.money import parse_money
    from datetime import datetime
    def iso(s):
        return None if s == "Non fournie" else datetime.strptime(s, "%d/%m/%Y").date().isoformat()
    amounts = {row[0]: row[1:] for row in b[1:]}
    invoices = []
    for pid, ref, supplier, issued, due in a[1:]:
        ht, tax, ttc = amounts[pid]
        invoices.append(dict(piece_id=pid, revision=1, facture_ref=ref, fournisseur=supplier,
                             date_facture=iso(issued), echeance=iso(due), ht_minor=parse_money(ht),
                             tax_minor=parse_money(tax), ttc_source_minor=parse_money(ttc),
                             source_repere=f"S, section 03, tableaux A et B, pièce {pid}",
                             valeurs_sources=dict(ht_lu=ht, tva_lue=tax, ttc_lu=ttc, date_facture=issued, echeance=due),
                             lecture="proposee"))
    payments = [dict(mouvement_id=pid, revision=1, date=iso(day), montant_minor=parse_money(amount),
                     reference=ref, beneficiaire=recipient, montant_source=amount,
                     source_repere=f"S, section 04, tableau C, mouvement {pid}")
                for pid, day, amount, ref, recipient in c[1:]]
    write(ROOT / "fixtures/nova-atelier.json", dict(schema_version="1.0", dossier_id="NOVA-ATELIER",
          devise="MAD", date_situation="2026-12-09", processing_mode="donnees_structurees",
          factures=invoices, paiements=payments))
    write(ROOT / "docs/sources/empreintes.json", manifest)


if __name__ == "__main__":
    main()
