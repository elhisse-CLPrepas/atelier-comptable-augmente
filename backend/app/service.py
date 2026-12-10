"""Service transactionnel individuel A2. Les documents sources ne sont jamais réécrits."""
from datetime import datetime, timezone
import hashlib
import json
from uuid import uuid4
from sqlalchemy import select, insert, update
from app import storage as db
from app.domain.money import total
from app.domain.rules import compute, controls, RULES_VERSION
from app.schemas.case import Case, Invoice, Payment, Decision, Allocation


class Problem(Exception):
    def __init__(self, status, message, revision=None):
        self.status, self.message, self.revision = status, message, revision


def uid():
    return str(uuid4())


def now():
    return datetime.now(timezone.utc).isoformat()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def rows(conn, table, did):
    return [dict(r) for r in conn.execute(select(table).where(table.c.dossier_id == did)).mappings()]


def dossier(conn, did):
    row = conn.execute(select(db.dossiers).where(db.dossiers.c.id == did)).mappings().first()
    if row is None:
        raise Problem(404, "Dossier introuvable")
    return dict(row)


def current(conn, did):
    latest = {}
    for row in rows(conn, db.enregistrements, did):
        if row["rid"] not in latest or row["revision"] > latest[row["rid"]]["revision"]:
            latest[row["rid"]] = row
    return latest


def state(conn, did):
    mission = dossier(conn, did)
    records = current(conn, did)
    case = Case(schema_version="1.0", dossier_id=did, devise=mission["devise"],
                date_situation=mission["date_situation"], processing_mode=mission["processing_mode"],
                factures=[r["contenu"] for r in records.values() if r["type"] == "facture"],
                paiements=[r["contenu"] for r in records.values() if r["type"] == "paiement"])
    decisions = [Decision(**r["contenu"]) for r in rows(conn, db.decisions, did) if r["etat"] == "active"]
    allocations = [Allocation(**r["contenu"]) for r in rows(conn, db.affectations, did) if r["etat"] == "active"]
    # Borne aussi les inventaires, même si une date les exclut du calcul courant.
    total(p.montant_minor for p in case.paiements)
    for field in ["ht_minor", "tax_minor", "ttc_source_minor"]:
        total(getattr(f, field) for f in case.factures if getattr(f, field) is not None)
    result = compute(case, decisions, allocations)
    if not case.factures:
        result["etat"] = "brouillon"
    return mission, case, result


def view(conn, did):
    mission, case, aggregates = state(conn, did)
    active = [r["contenu"] for r in rows(conn, db.affectations, did) if r["etat"] == "active"]
    available = dict(paiements={p.mouvement_id:p.montant_minor-total(a["montant_minor"] for a in active if a["mouvement_id"] == p.mouvement_id) for p in case.paiements},
                     factures={f.piece_id:None if f.ttc_source_minor is None else f.ttc_source_minor-total(a["montant_minor"] for a in active if a["piece_id"] == f.piece_id) for f in case.factures})
    result = dict(dossier=mission, dossier_revision=mission["revision"], processing_mode=mission["processing_mode"],
                disponibilites=available,
                exports=[dict(id=r.id,revision=r.revision,date=r.date,sha256=r.sha256,
                              courant=r.revision==mission['revision']) for r in conn.execute(select(db.exports.c.id,db.exports.c.revision,db.exports.c.date,db.exports.c.sha256).where(db.exports.c.dossier_id==did).order_by(db.exports.c.date))],
                donnees=case.model_dump(), resultats=aggregates,
                sources=rows(conn, db.sources, did), revisions=rows(conn, db.enregistrements, did),
                decisions=rows(conn, db.decisions, did), affectations=rows(conn, db.affectations, did),
                traces=rows(conn, db.traces, did), audit=sorted(rows(conn, db.audit, did), key=lambda e: e["revision"]))
    from app.export_files import synthesis
    result['synthese'] = synthesis(result)
    return result


def event(conn, did, revision, action, actor, reason, before, after):
    conn.execute(insert(db.audit).values(id=uid(), dossier_id=did, revision=revision, action=action,
                 acteur=actor, motif=reason, date=now(), avant=before, apres=after))


def journal_state(conn, did):
    return dict(mission=dossier(conn, did),
                references={rid: r["revision"] for rid, r in current(conn, did).items()},
                decisions=[dict(id=r["id"], etat=r["etat"]) for r in rows(conn, db.decisions, did)],
                affectations=[dict(id=r["id"], etat=r["etat"]) for r in rows(conn, db.affectations, did)])


class Service:
    def __init__(self, engine):
        self.engine = engine

    def create(self, body):
        did = uid()
        with db.transaction(self.engine, write=True) as conn:
            conn.execute(insert(db.dossiers).values(id=did, titre=body.titre, date_situation=body.date_situation,
                         devise=body.devise, processing_mode=body.processing_mode, revision=1))
            event(conn, did, 1, "creer_dossier", body.acteur, "Création de la mission", None, body.model_dump())
            return view(conn, did)

    def read(self, did):
        with db.transaction(self.engine) as conn:
            return view(conn, did)

    def mutate(self, did, action, body, rid=None):
        payload = body.model_dump()
        key = payload.get("idempotency_key")
        digest = fingerprint(dict(action=action, rid=rid, contenu=payload))
        with db.transaction(self.engine, write=True) as conn:
            before = dossier(conn, did)
            if key:
                receipt = conn.execute(select(db.commandes).where(db.commandes.c.dossier_id == did,
                                          db.commandes.c.cle == key)).mappings().first()
                if receipt:
                    if receipt["empreinte"] != digest:
                        raise Problem(409, "Clé d'idempotence déjà utilisée avec un autre contenu", before["revision"])
                    return {**receipt["reponse"], "replayed": True}
            if body.expected_revision != before["revision"]:
                raise Problem(409, "Révision dépassée : relire le dossier avant de reprendre la saisie", before["revision"])
            before_journal = journal_state(conn, did)
            if action == "mission":
                changes = {k: v for k, v in payload.items() if k in {"titre", "date_situation"} and v is not None}
                conn.execute(update(db.dossiers).where(db.dossiers.c.id == did).values(**changes))
            elif action == "importer":
                self._import(conn, did, body)
            elif action == "corriger":
                self._correct(conn, did, rid, body)
            elif action == "decider":
                self._decide(conn, did, body)
            elif action == "affecter":
                self._affect(conn, did, body)
            elif action == "extraction":
                conn.execute(insert(db.traces).values(id=uid(), dossier_id=did, date=now(), contenu=body.trace.model_dump()))
            else:
                raise ValueError("Action inconnue")
            # Vérifie toutes les conséquences avant validation de la transaction.
            state(conn, did)
            new_revision = before["revision"] + 1
            changed = conn.execute(update(db.dossiers).where(db.dossiers.c.id == did,
                                   db.dossiers.c.revision == before["revision"]).values(revision=new_revision))
            if changed.rowcount != 1:
                raise Problem(409, "Conflit de révision")
            event(conn, did, new_revision, action, body.acteur, body.motif, before_journal,
                  dict(etat=journal_state(conn, did), commande=payload, enregistrement_id=rid))
            response = view(conn, did)
            if key:
                conn.execute(insert(db.commandes).values(dossier_id=did, cle=key, empreinte=digest, reponse=response))
            return response

    def _import(self, conn, did, body):
        mission = dossier(conn, did)
        c = body.lot
        if c.dossier_id != did or c.date_situation != mission["date_situation"]:
            raise ValueError("Le lot doit viser le dossier et sa date de situation courante")
        existing = current(conn, did)
        ids = [f.piece_id for f in c.factures] + [p.mouvement_id for p in c.paiements]
        if any(rid in existing for rid in ids):
            raise ValueError("Identifiant déjà importé ; utiliser une correction")
        if not ids:
            raise ValueError("Lot vide")
        source_id = uid()
        raw = c.model_dump()
        conn.execute(insert(db.sources).values(id=source_id, dossier_id=did, sha256=fingerprint(raw), contenu=raw))
        for kind, records in [("facture", c.factures), ("paiement", c.paiements)]:
            for record in records:
                if record.revision != 1:
                    raise ValueError("Un import crée uniquement une première révision")
                content = record.model_dump()
                if kind == "facture":
                    content["lecture"] = "proposee"
                conn.execute(insert(db.enregistrements).values(dossier_id=did,
                    rid=content.get("piece_id", content.get("mouvement_id")), revision=1,
                    type=kind, source_id=source_id, contenu=content))
        trace = dict(consigne="Importer le lot structuré sans décider des inclusions ni des affectations",
                     contexte=dict(source_id=source_id, processing_mode="donnees_structurees"),
                     outil="import_structure", reponse_initiale=raw)
        conn.execute(insert(db.traces).values(id=uid(), dossier_id=did, date=now(), contenu=trace))

    def _invalidate(self, conn, did, piece_ids, payment_id=None):
        for d in rows(conn, db.decisions, did):
            if d["etat"] == "active" and (d["rid"] in piece_ids or d["contenu"].get("doublon_de") in piece_ids):
                conn.execute(update(db.decisions).where(db.decisions.c.id == d["id"]).values(etat="a_revoir"))
                piece_ids.add(d["rid"])
        for a in rows(conn, db.affectations, did):
            if a["etat"] == "active" and (a["piece_id"] in piece_ids or a["mouvement_id"] == payment_id):
                conn.execute(update(db.affectations).where(db.affectations.c.id == a["id"]).values(etat="a_revoir"))

    def _correct(self, conn, did, rid, body):
        old = current(conn, did).get(rid)
        if old is None:
            raise Problem(404, "Enregistrement introuvable dans ce dossier")
        allowed = ({"facture_ref", "fournisseur", "date_facture", "echeance", "ht_minor", "tax_minor", "ttc_source_minor", "lecture"}
                   if old["type"] == "facture" else {"date", "montant_minor", "reference", "beneficiaire"})
        if set(body.modifications) - allowed:
            raise ValueError("Champ immuable ou inconnu dans la correction")
        new = {**old["contenu"], **body.modifications, "revision": old["revision"] + 1}
        if old["type"] == "facture":
            new["lecture"] = body.modifications.get("lecture", "proposee")
            new = Invoice(**new).model_dump()
            self._invalidate(conn, did, {rid})
        else:
            new = Payment(**new).model_dump()
            self._invalidate(conn, did, set(), payment_id=rid)
        conn.execute(insert(db.enregistrements).values(dossier_id=did, rid=rid, revision=new["revision"],
                     type=old["type"], source_id=old["source_id"], contenu=new))

    def _decide(self, conn, did, body):
        decision = body.decision
        if decision.acteur != body.acteur:
            raise ValueError("Auteur de décision incohérent")
        records = current(conn, did)
        f = records.get(decision.piece_id)
        if f is None or f["type"] != "facture" or f["revision"] != decision.revision:
            raise ValueError("Facture ou révision non courante")
        # Toute nouvelle décision demande de reconfirmer les affectations dépendantes.
        self._invalidate(conn, did, {decision.piece_id})
        conn.execute(insert(db.decisions).values(id=uid(), dossier_id=did, rid=decision.piece_id,
                     record_revision=decision.revision, etat="active", contenu=decision.model_dump(),
                     controles=dict(rules_version=RULES_VERSION, resultat=controls(state(conn, did)[1]),
                                    references_courantes={rid: r["revision"] for rid, r in records.items()}), date=now()))

    def _affect(self, conn, did, body):
        if body.action == "ajouter":
            content = body.affectation.model_dump()
            if content["acteur"] != body.acteur:
                raise ValueError("Auteur d'affectation incohérent")
            # Le moteur vérifie les références avant l'écriture et les contraintes SQL.
            _, c, _ = state(conn, did)
            d = [Decision(**r["contenu"]) for r in rows(conn, db.decisions, did) if r["etat"] == "active"]
            a = [Allocation(**r["contenu"]) for r in rows(conn, db.affectations, did) if r["etat"] == "active"]
            compute(c, d, a + [body.affectation])
            conn.execute(insert(db.affectations).values(id=uid(), dossier_id=did, etat="active", contenu=content,
                         piece_id=content["piece_id"], facture_revision=content["facture_revision"],
                         mouvement_id=content["mouvement_id"], paiement_revision=content["paiement_revision"], date=now()))
        else:
            old = next((a for a in rows(conn, db.affectations, did) if a["id"] == body.affectation_id), None)
            if old is None:
                raise Problem(404, "Affectation introuvable dans ce dossier")
            if body.action == "revoquer":
                if old["etat"] == "revoquee":
                    raise ValueError("Affectation déjà révoquée")
                conn.execute(update(db.affectations).where(db.affectations.c.id == old["id"]).values(etat="revoquee"))
            else:
                if old["etat"] != "a_revoir":
                    raise ValueError("Seule une affectation à revoir peut être confirmée")
                records = current(conn, did)
                new = {**old["contenu"], "facture_revision": records[old["piece_id"]]["revision"],
                       "paiement_revision": records[old["mouvement_id"]]["revision"],
                       "acteur": body.acteur, "justification": body.motif}
                # Une nouvelle ligne conserve intégralement les anciennes références.
                conn.execute(update(db.affectations).where(db.affectations.c.id == old["id"]).values(etat="revoquee"))
                allocation = Allocation(**new)
                from app.schemas.commands import Affect
                new_body = Affect(expected_revision=body.expected_revision, acteur=body.acteur, motif=body.motif,
                                  idempotency_key=body.idempotency_key, action="ajouter", affectation=allocation)
                self._affect(conn, did, new_body)
