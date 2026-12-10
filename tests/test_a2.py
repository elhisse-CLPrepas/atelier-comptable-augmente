from concurrent.futures import ThreadPoolExecutor
import copy
import json
from pathlib import Path
import threading
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import insert, inspect, text
from sqlalchemy.exc import IntegrityError
from app.main import create_app
from app import storage as db
import app.service as service_module

ROOT = Path(__file__).resolve().parents[1]
SOURCE = json.loads((ROOT / "fixtures/nova-atelier.json").read_text(encoding="utf-8"))
EXPECTED = json.loads((ROOT / "fixtures/resultats-attendus.json").read_text(encoding="utf-8"))


def migrate(url, target="head"):
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.attributes["database_url"] = url
    if target == "base": command.downgrade(cfg, target)
    else: command.upgrade(cfg, target)


@pytest.fixture
def local(tmp_path):
    url = "sqlite:///" + (tmp_path / "atelier.sqlite3").as_posix()
    migrate(url)
    app = create_app(url)
    with TestClient(app) as client:
        yield client, app, url
    app.state.service.engine.dispose()


def new(client):
    response = client.post("/api/v1/dossiers", json=dict(titre="Copie pédagogique NOVA", date_situation="2026-12-09", acteur="relecteur-test"))
    assert response.status_code == 201, response.text
    return response.json()


def send(client, view, suffix, extra, method="post", status=200):
    body = dict(expected_revision=view["dossier_revision"], acteur="relecteur-test", motif="Contrôle pédagogique documenté", **extra)
    response = getattr(client, method)("/api/v1/dossiers/" + view["dossier"]["id"] + suffix, json=body)
    assert response.status_code == status, response.text
    return response.json(), body


def imported(client):
    v = new(client)
    case = copy.deepcopy(SOURCE)
    case["dossier_id"] = v["dossier"]["id"]
    v, body = send(client, v, "/sources", dict(idempotency_key="import-NOVA", lot=case))
    return v, body


def reviewed(client):
    v, _ = imported(client)
    for f in SOURCE["factures"]:
        v, _ = send(client, v, "/enregistrements/" + f["piece_id"], dict(modifications={"lecture": "relue"}), method="patch")
    for original in EXPECTED["decisions"]:
        decision = {**original, "revision": 2}
        v, _ = send(client, v, "/decisions", dict(decision=decision))
    return v


def allocated(client):
    v = reviewed(client)
    bodies = []
    for index, original in enumerate(EXPECTED["affectations"]):
        allocation = {**original, "facture_revision": 2}
        v, body = send(client, v, "/affectations", dict(action="ajouter", affectation=allocation, idempotency_key=f"aff-{index}"))
        bodies.append(body)
    return v, bodies


def read(client, did):
    response = client.get("/api/v1/dossiers/" + did)
    assert response.status_code == 200, response.text
    return response.json()


def test_a2_migration_schema_constraints_and_roundtrip(local):
    client, app, url = local
    engine = app.state.service.engine
    assert set(db.metadata.tables) <= set(inspect(engine).get_table_names())
    with db.transaction(engine, write=True) as conn:
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
        with pytest.raises(IntegrityError):
            conn.execute(insert(db.enregistrements).values(dossier_id="autre", rid="P01", revision=1,
                         type="facture", source_id="absente", contenu={}))
    migrate(url, "base")
    assert "dossiers" not in inspect(engine).get_table_names()
    migrate(url)
    assert new(client)["dossier_revision"] == 1


def test_a2_reference_survives_reopen_and_audit(local):
    client, app, url = local
    v, _ = allocated(client)
    assert v["resultats"]["totaux"] == EXPECTED["totaux"]
    assert v["resultats"]["ventilation"] == EXPECTED["ventilation"]
    assert len(v["sources"]) == 1 and len(v["revisions"]) == 15
    assert len(v["audit"]) == v["dossier_revision"]
    assert [e["revision"] for e in v["audit"]] == list(range(1, v["dossier_revision"] + 1))
    assert all(e["acteur"] and e["date"] and e["motif"] for e in v["audit"])
    assert v["traces"][0]["contenu"]["outil"] == "import_structure"
    did = v["dossier"]["id"]
    app.state.service.engine.dispose()
    other = create_app(url)
    with TestClient(other) as reopened:
        restored = read(reopened, did)
        assert restored["resultats"] == v["resultats"]
        assert restored["decisions"] == v["decisions"]
        assert restored["affectations"] == v["affectations"]
        assert restored["sources"] == v["sources"]
    other.state.service.engine.dispose()


def test_a2_import_draft_and_replay_stale(local):
    client, _, _ = local
    v, body = imported(client)
    did = v["dossier"]["id"]
    assert v["resultats"]["etat"] == "brouillon"
    assert not v["decisions"] and not v["affectations"]
    assert v["resultats"]["inventaire"] == {"factures": 6, "paiements": 3}
    v, _ = send(client, v, "", dict(date_situation="2026-12-07"), method="patch")
    replay = client.post(f"/api/v1/dossiers/{did}/sources", json=body)
    assert replay.status_code == 200 and replay.json()["replayed"]
    assert replay.json()["dossier_revision"] == 2
    unchanged = read(client, did)
    assert unchanged["dossier_revision"] == v["dossier_revision"]
    assert len(unchanged["sources"]) == 1
    body["motif"] = "Autre contenu"
    assert client.post(f"/api/v1/dossiers/{did}/sources", json=body).status_code == 409


def test_a2_allocation_replay_conflict_and_revoke(local):
    client, _, _ = local
    v, bodies = allocated(client)
    did = v["dossier"]["id"]
    replay = client.post(f"/api/v1/dossiers/{did}/affectations", json=bodies[0])
    assert replay.status_code == 200 and replay.json()["replayed"]
    assert len(read(client, did)["affectations"]) == 2
    changed = {**bodies[0], "motif": "Contenu modifié"}
    assert client.post(f"/api/v1/dossiers/{did}/affectations", json=changed).status_code == 409
    v, _ = send(client, v, "/affectations", dict(action="revoquer", affectation_id=v["affectations"][0]["id"], idempotency_key="revocation"))
    assert v["affectations"][0]["etat"] == "revoquee"
    assert len(v["affectations"]) == 2
    assert v["resultats"]["totaux"]["reste_minor"] == 496000


def test_a2_mission_date_keeps_valid_assignments(local):
    client, _, _ = local
    v, _ = allocated(client)
    old = copy.deepcopy(v)
    v, _ = send(client, v, "", dict(date_situation="2026-12-07"), method="patch")
    assert v["dossier_revision"] == old["dossier_revision"] + 1
    assert v["decisions"] == old["decisions"] and v["affectations"] == old["affectations"]
    assert v["revisions"] == old["revisions"]
    assert v["resultats"]["totaux"]["reste_minor"] == 552000
    extra = {**EXPECTED["affectations"][1], "facture_revision": 2, "montant_minor": 1}
    send(client, v, "/affectations", dict(action="ajouter", affectation=extra, idempotency_key="depassement-futur"), status=422)
    assert read(client, v["dossier"]["id"])["dossier_revision"] == v["dossier_revision"]


@pytest.mark.parametrize("rid,changes,expected_ttc,expected_paid", [
    ("P02", {"echeance":"2026-12-06"}, 396000, 144000),
    ("B02", {"date":"2026-12-07"}, 696000, 144000),
    ("P01", {"ht_minor":120001}, 552000, 200000)])
def test_a2_correction_invalidates_and_preserves_old(local, rid, changes, expected_ttc, expected_paid):
    client, _, _ = local
    v, _ = allocated(client)
    old_source = copy.deepcopy(v["sources"])
    old_records = copy.deepcopy(v["revisions"])
    v, _ = send(client, v, "/enregistrements/" + rid, dict(modifications=changes), method="patch")
    assert v["sources"] == old_source
    assert all(row in v["revisions"] for row in old_records)
    assert v["resultats"]["totaux"]["ttc_minor"] == expected_ttc
    assert v["resultats"]["totaux"]["paiement_minor"] == expected_paid
    assert any(a["etat"] == "a_revoir" for a in v["affectations"])
    if rid == "P02":
        assert all(d["etat"] == "a_revoir" for d in v["decisions"] if d["rid"] in {"P02", "P03"})
    current = {r["rid"]: r["revision"] for r in sorted(v["revisions"], key=lambda r:r["revision"])}
    for a in v["affectations"]:
        if a["etat"] == "active":
            assert a["facture_revision"] == current[a["piece_id"]]
            assert a["paiement_revision"] == current[a["mouvement_id"]]


def test_a2_reconfirm_payment_new_revision(local):
    client, _, _ = local
    v, _ = allocated(client)
    v, _ = send(client, v, "/enregistrements/B02", dict(modifications={"date":"2026-12-07"}), method="patch")
    old = next(a for a in v["affectations"] if a["mouvement_id"] == "B02")
    v, _ = send(client, v, "/affectations", dict(action="confirmer", affectation_id=old["id"], idempotency_key="confirmer-B02"))
    assert v["resultats"]["totaux"] == EXPECTED["totaux"]
    assert next(a for a in v["affectations"] if a["id"] == old["id"])["etat"] == "revoquee"
    active = next(a for a in v["affectations"] if a["mouvement_id"] == "B02" and a["etat"] == "active")
    assert active["paiement_revision"] == 2 and old["paiement_revision"] == 1


def test_a2_invalid_inputs_rollback_and_same_key_retry(local):
    client, _, _ = local
    v, _ = allocated(client)
    did = v["dossier"]["id"]
    snapshot = copy.deepcopy(v)
    for modifications in [{"ttc_source_minor":True}, {"echeance":"2026-02-30"}, {"piece_id":"P99"}, {"ttc_source_minor":0}]:
        send(client, v, "/enregistrements/P01", dict(modifications=modifications), method="patch", status=422)
    for pid in ["P03", "P04", "HORS-DOSSIER"]:
        allocation = {**EXPECTED["affectations"][0], "piece_id":pid, "facture_revision":2, "montant_minor":1}
        send(client, v, "/affectations", dict(action="ajouter", affectation=allocation, idempotency_key="echec-meme-cle"), status=422)
    for k in ["dossier_revision", "revisions", "decisions", "affectations", "audit", "sources"]:
        assert read(client, did)[k] == snapshot[k]
    # Un échec n'a pas consommé la clé d'idempotence.
    v, _ = send(client, v, "/affectations", dict(action="revoquer", affectation_id=v["affectations"][0]["id"], idempotency_key="echec-meme-cle"))
    assert v["dossier_revision"] == snapshot["dossier_revision"] + 1


def test_a2_rollback_when_audit_fails(local, monkeypatch):
    client, _, _ = local
    v, _ = allocated(client)
    did = v["dossier"]["id"]
    def fail(*args):
        raise RuntimeError("Erreur d'audit injectée")
    monkeypatch.setattr(service_module, "event", fail)
    with pytest.raises(RuntimeError):
        send(client, v, "/enregistrements/P02", dict(modifications={"echeance":"2026-12-06"}), method="patch")
    actual = read(client, did)
    for k in ["dossier_revision", "revisions", "decisions", "affectations", "audit"]:
        assert actual[k] == v[k]


def test_a2_two_writers_one_revision(local):
    client, app, url = local
    v = new(client)
    barrier = threading.Barrier(2)
    def writer(title):
        separate = create_app(url)
        try:
            with TestClient(separate) as c:
                barrier.wait(timeout=10)
                return c.patch("/api/v1/dossiers/" + v["dossier"]["id"], json=dict(expected_revision=1,
                       acteur="relecteur-test", motif="Essai concurrent", titre=title)).status_code
        finally:
            separate.state.service.engine.dispose()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(writer, title) for title in ["Premier", "Second"]]
        assert sorted(f.result(timeout=20) for f in futures) == [200, 409]
    actual = read(client, v["dossier"]["id"])
    assert actual["dossier_revision"] == 2 and len(actual["audit"]) == 2


def test_a2_two_writers_cannot_overallocate(local):
    client, _, url = local
    v = reviewed(client)
    barrier = threading.Barrier(2)
    def writer(index):
        separate = create_app(url)
        try:
            with TestClient(separate) as c:
                barrier.wait(timeout=10)
                return c.post("/api/v1/dossiers/" + v["dossier"]["id"] + "/affectations", json=dict(
                    expected_revision=v["dossier_revision"], acteur="relecteur-test", motif="Contrôle concurrent",
                    action="ajouter", idempotency_key=f"concurrent-{index}",
                    affectation={**EXPECTED["affectations"][0], "facture_revision":2})).status_code
        finally:
            separate.state.service.engine.dispose()
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(writer, i) for i in range(2)]
        assert sorted(f.result(timeout=20) for f in futures) == [200, 409]
    actual = read(client, v["dossier"]["id"])
    assert len(actual["affectations"]) == 1
    assert actual["resultats"]["totaux"]["paiement_minor"] == 144000


def test_a2_import_limits_and_cross_dossier(local):
    client, _, _ = local
    v = new(client)
    did = v["dossier"]["id"]
    path = f"/api/v1/dossiers/{did}/sources"
    assert client.post(path, content=b"x" * 1_048_577, headers={"Content-Type":"application/json"}).status_code == 413
    assert client.post(path, content=b"{bad", headers={"Content-Type":"application/json"}).status_code == 422
    assert client.post(path, json=dict(expected_revision=True, acteur="test", motif="test", lot=SOURCE, idempotency_key="bad")).status_code == 422
    send(client, v, "/sources", dict(idempotency_key="foreign", lot=SOURCE), status=422)
    assert read(client, did)["dossier_revision"] == 1
    v2, _ = allocated(client)
    send(client, v, "/affectations", dict(action="revoquer", affectation_id=v2["affectations"][0]["id"], idempotency_key="foreign-aff"), status=404)
    send(client, v, "/enregistrements/P01", dict(modifications={"lecture":"relue"}), method="patch", status=404)


def test_a2_local_origin_and_error_contract(local):
    client, _, _ = local
    data = dict(titre="Test", date_situation="2026-12-09", acteur="test")
    assert client.post("/api/v1/dossiers", json=data, headers={"Origin":"https://externe.example"}).status_code == 403
    assert client.post("/api/v1/dossiers", json=data, headers={"Host":"externe.example"}).status_code == 400
    assert client.post("/api/v1/dossiers", content="x").status_code == 415
    invalid = client.post("/api/v1/dossiers", json={**data, "inconnu":True})
    assert invalid.status_code == 422
    assert invalid.json()["request_id"] and invalid.json()["champs"][0]["champ"][-1] == "inconnu"
    assert invalid.headers["X-Request-ID"] == invalid.json()["request_id"]
    assert client.get("/api/v1/dossiers/inconnu").status_code == 404


def test_a2_trace_and_readonly_controls(local):
    client, _, _ = local
    v, _ = imported(client)
    trace = dict(consigne="Transcrire les tableaux A B C", contexte={"source":"S sections 03 et 04"},
                 outil="saisie_manuelle", reponse_initiale={"observation":"Échéance absente"})
    v, _ = send(client, v, "/extractions", dict(trace=trace))
    assert v["traces"][-1]["contenu"] == trace
    checked, _ = send(client, v, "/controles", {})
    assert checked["dossier_revision"] == v["dossier_revision"]
    assert checked["resultats"]["controles"][3]["ecart_minor"] == 1000
    schema = client.get("/openapi.json").json()
    assert "/api/v1/dossiers/{did}/affectations" in schema["paths"]
    assert any("/exports" in p for p in schema["paths"])


def test_a2_source_fk_rejects_other_dossier(local):
    client, app, _ = local
    first, _ = imported(client)
    second = new(client)
    with pytest.raises(IntegrityError):
        with db.transaction(app.state.service.engine, write=True) as conn:
            conn.execute(insert(db.enregistrements).values(dossier_id=second["dossier"]["id"], rid="P01",
                         revision=1, type="facture", source_id=first["sources"][0]["id"], contenu=SOURCE["factures"][0]))


def test_a2_reconfirm_invoice_and_failed_confirmation_rollback(local):
    client, _, _ = local
    v, _ = allocated(client)
    v, _ = send(client, v, "/enregistrements/P01", dict(modifications={"echeance":"2026-12-06"}), method="patch")
    old = next(a for a in v["affectations"] if a["piece_id"] == "P01")
    # Confirmation refusée tant que la nouvelle lecture et la décision ne sont pas relues.
    send(client, v, "/affectations", dict(action="confirmer", affectation_id=old["id"], idempotency_key="reuse-P01"), status=422)
    actual = read(client, v["dossier"]["id"])
    assert actual["affectations"] == v["affectations"]
    assert actual["dossier_revision"] == v["dossier_revision"]
    v, _ = send(client, v, "/enregistrements/P01", dict(modifications={"lecture":"relue"}), method="patch")
    decision = {**EXPECTED["decisions"][0], "revision":4}
    v, _ = send(client, v, "/decisions", dict(decision=decision))
    v, _ = send(client, v, "/affectations", dict(action="confirmer", affectation_id=old["id"], idempotency_key="reuse-P01"))
    assert v["resultats"]["totaux"] == EXPECTED["totaux"]
    assert next(a for a in v["affectations"] if a["piece_id"] == "P01" and a["etat"] == "active")["facture_revision"] == 4


def test_a2_future_inventory_overflow_and_second_import_rollback(local):
    client, _, _ = local
    v, body = imported(client)
    second = copy.deepcopy(SOURCE)
    second["dossier_id"] = v["dossier"]["id"]
    send(client, v, "/sources", dict(idempotency_key="distinct-key", lot=second), status=422)
    # Les montants futurs sont aussi bornés : impossible de cacher un débordement par la date.
    second["factures"] = []
    second["paiements"] = [{**SOURCE["paiements"][0], "mouvement_id":"B99", "date":"2027-01-01", "montant_minor":2**53-1}]
    send(client, v, "/sources", dict(idempotency_key="overflow", lot=second), status=422)
    actual = read(client, v["dossier"]["id"])
    assert len(actual["sources"]) == 1 and len(actual["revisions"]) == 9
    assert actual["dossier_revision"] == v["dossier_revision"]


def test_a2_health_requires_migration(local, tmp_path):
    client, _, _ = local
    assert client.get("/api/v1/sante").json()["schema"] == "0002"
    app = create_app("sqlite:///" + (tmp_path / "not-migrated.sqlite3").as_posix())
    with TestClient(app) as empty:
        result = empty.get("/api/v1/sante")
        assert result.status_code == 503 and result.json()["request_id"]
    app.state.service.engine.dispose()
