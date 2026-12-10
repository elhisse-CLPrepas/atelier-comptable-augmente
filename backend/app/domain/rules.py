"""Moteur pur A1. La persistance et les commandes transactionnelles relèvent de A2."""
import json
from pathlib import Path
from app.domain.money import total
from app.schemas.case import Case, Decision, Allocation

RULES_VERSION = "1.0"
MAX_IMPORT_BYTES = 1_048_576


def load_case(path: str | Path) -> Case:
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_IMPORT_BYTES + 1)
    if len(raw) > MAX_IMPORT_BYTES:
        raise ValueError("Import structuré limité à 1 Mio")
    return Case.model_validate_json(raw)


def signature(invoice):
    return (invoice.fournisseur.casefold().strip(), invoice.facture_ref.casefold().strip(),
            invoice.date_facture, invoice.ht_minor, invoice.tax_minor, invoice.ttc_source_minor)


def controls(case: Case) -> list[dict]:
    seen = {}
    rows = []
    for f in case.factures:
        calculated = None if f.ht_minor is None or f.tax_minor is None else total([f.ht_minor, f.tax_minor])
        delta = None if calculated is None or f.ttc_source_minor is None else f.ttc_source_minor - calculated
        key = signature(f)
        duplicate = seen.get(key) if all(v is not None for v in key) else None
        seen.setdefault(key, f.piece_id)
        anomalies = []
        if calculated is None or f.ttc_source_minor is None:
            anomalies.append("montant_absent")
        if delta not in (None, 0):
            anomalies.append("ecart_ttc")
        if duplicate:
            anomalies.append("doublon_possible")
        if f.echeance is None:
            anomalies.append("echeance_non_fournie")
        rows.append(dict(piece_id=f.piece_id, ttc_calcule_minor=calculated, ecart_minor=delta,
                         doublon_possible_de=duplicate, anomalies=anomalies))
    return rows


def compute(case: Case, decisions: list[Decision], allocations: list[Allocation]) -> dict:
    invoices = {f.piece_id: f for f in case.factures}
    payments = {p.mouvement_id: p for p in case.paiements}
    chosen = {}
    for d in decisions:
        f = invoices.get(d.piece_id)
        if f is None or d.revision != f.revision or d.piece_id in chosen:
            raise ValueError("Décision inconnue, répétée ou révision ancienne")
        if d.inclusion == "exclue":
            original = invoices.get(d.doublon_de)
            if original is None or original.piece_id == f.piece_id or signature(original) != signature(f):
                raise ValueError("Copie non justifiée")
        if d.inclusion == "incluse" and (f.lecture != "relue" or None in (f.ht_minor, f.tax_minor, f.ttc_source_minor)):
            raise ValueError("Facture incluse à relire ou montant absent")
        chosen[d.piece_id] = d
    for d in decisions:
        if d.inclusion == "exclue" and (d.doublon_de not in chosen or chosen[d.doublon_de].inclusion != "incluse"):
            raise ValueError("Original du doublon non inclus")
    paid_all = dict.fromkeys(invoices, 0)
    used_all = dict.fromkeys(payments, 0)
    paid_dated = dict.fromkeys(invoices, 0)
    for a in allocations:
        f, p = invoices.get(a.piece_id), payments.get(a.mouvement_id)
        if f is None or p is None or a.facture_revision != f.revision or a.paiement_revision != p.revision:
            raise ValueError("Affectation inconnue ou révision ancienne")
        if f.piece_id not in chosen or chosen[f.piece_id].inclusion != "incluse":
            raise ValueError("Affectation à une pièce non incluse")
        paid_all[f.piece_id] = total([paid_all[f.piece_id], a.montant_minor])
        used_all[p.mouvement_id] = total([used_all[p.mouvement_id], a.montant_minor])
        if paid_all[f.piece_id] > f.ttc_source_minor or used_all[p.mouvement_id] > p.montant_minor:
            raise ValueError("Plafond de facture ou mouvement dépassé")
        if p.date is not None and p.date <= case.date_situation:
            paid_dated[f.piece_id] = total([paid_dated[f.piece_id], a.montant_minor])
    rows = []
    buckets = dict(en_retard=0, echeance_du_jour=0, a_echoir=0, echeance_inconnue=0)
    for f in case.factures:
        if f.piece_id not in chosen or chosen[f.piece_id].inclusion != "incluse":
            continue
        rest = f.ttc_source_minor - paid_dated[f.piece_id]
        status = ("reglee" if rest == 0 else "echeance_inconnue" if f.echeance is None else
                  "en_retard" if f.echeance < case.date_situation else
                  "echeance_du_jour" if f.echeance == case.date_situation else "a_echoir")
        if rest:
            buckets[status] = total([buckets[status], rest])
        from datetime import date
        days = (date.fromisoformat(case.date_situation) - date.fromisoformat(f.echeance)).days if status == "en_retard" else 0
        rows.append(dict(piece_id=f.piece_id, ht_minor=f.ht_minor, tax_minor=f.tax_minor,
                         ttc_minor=f.ttc_source_minor, paiement_minor=paid_dated[f.piece_id],
                         reste_minor=rest, situation=status, jours_retard=days))
    ttc = total(r["ttc_minor"] for r in rows)
    paid = total(r["paiement_minor"] for r in rows)
    bank = total(p.montant_minor for p in case.paiements if p.date is not None and p.date <= case.date_situation)
    return dict(rules_version=RULES_VERSION, date_situation=case.date_situation,
                etat="brouillon" if len(chosen) < len(invoices) else "decisions_renseignees_non_valide",
                controles=controls(case), suivi=rows, ventilation=buckets,
                totaux=dict(ht_minor=total(r["ht_minor"] for r in rows), tax_minor=total(r["tax_minor"] for r in rows),
                            ttc_minor=ttc, paiement_minor=paid, reste_minor=ttc-paid,
                            banque_minor=bank, non_affecte_minor=bank-paid),
                inventaire=dict(factures=len(invoices), paiements=len(payments)))
