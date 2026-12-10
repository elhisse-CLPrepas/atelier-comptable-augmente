from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import socket
import sqlite3
import sys
import threading
import zipfile
from docx import Document
import pytest
from fastapi.testclient import TestClient
from test_a2 import local, allocated, read, send
from test_a4 import export, archive

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import kit_atelier as kit
from app.main import create_app


def test_a5_roundtrip_all_state_and_historical_export(local,tmp_path,monkeypatch):
    client,_,url=local
    v,_=allocated(client);receipt,_=export(client,v);response,_=archive(client,v,receipt)
    # La révision d’export devient historique avant sauvegarde.
    v,_=send(client,v,'',dict(titre='Copie modifiée après export',date_situation='2026-12-09'),method='patch')
    database=Path(url.removeprefix('sqlite:///'))
    before=kit.summary(database)
    backup=tmp_path/'sauvegarde';restored=tmp_path/'reprise'
    kit.backup(database,backup,kit.ROOT)
    kit.restore(backup,restored)
    assert kit.summary(restored/'data/atelier.sqlite3')==before
    assert before['dossiers'][0]['elements_sources']==9
    assert before['tables']['decisions']['nombre']==6
    assert before['dossiers'][0]['totaux']['ttc_minor']==696000
    monkeypatch.setenv('ATELIER_STATIC_DIR',str(restored/'frontend/dist'))
    monkeypatch.setenv('ATELIER_IDENTITY_DIR',str(restored/'frontend/public/identite'))
    app=create_app('sqlite:///'+(restored/'data/atelier.sqlite3').as_posix())
    with TestClient(app) as restored_client:
        r=restored_client.get(f"/api/v1/dossiers/{v['dossier']['id']}/exports/{receipt['export_id']}")
        assert r.content==response.content and r.headers['X-Export-Etat']=='historique'
        for path in ['/','/identite/logo-LN-IA.png','/identite/prof-el-hisse.png']:
            assert restored_client.get(path).status_code==200
        current=read(restored_client,v['dossier']['id'])
        send(restored_client,current,'',dict(titre='Reprise utilisable',date_situation='2026-12-09'),method='patch')
        assert kit.summary(restored/'data/atelier.sqlite3')!=before
        # Sauvegarder également une reprise après de nouvelles mutations.
        kit.backup(restored/'data/atelier.sqlite3',tmp_path/'sauvegarde-suivante',restored)
    app.state.service.engine.dispose()


def test_a5_refuses_corruption_existing_destination_and_wrong_version(local,tmp_path):
    _,_,url=local;db=Path(url.removeprefix('sqlite:///'))
    source=tmp_path/'sauvegarde';kit.backup(db,source,kit.ROOT)
    destination=tmp_path/'ne-pas-ecraser';destination.mkdir();(destination/'preuve.txt').write_text('conserver')
    with pytest.raises(ValueError,match='existante'):kit.restore(source,destination)
    assert (destination/'preuve.txt').read_text()=='conserver'
    manifest=source/'sauvegarde.json';original=manifest.read_bytes()
    data=json.loads(original);data['code_sha256']={};manifest.write_text(json.dumps(data),encoding='utf-8')
    with pytest.raises(ValueError,match='incompatible'):kit.restore(source,tmp_path/'autre')
    manifest.write_bytes(original)
    (source/'frontend/dist/index.html').write_text('corrompu')
    with pytest.raises(ValueError,match='Empreinte'):kit.restore(source,tmp_path/'autre')
    assert not (tmp_path/'autre').exists()


def test_a5_mutation_waits_for_snapshot_and_assets_failure_atomic(local,tmp_path,monkeypatch):
    client,_,url=local;allocated(client);database=Path(url.removeprefix('sqlite:///'))
    entered=threading.Event();attempted=threading.Event();done=threading.Event()
    original_assets=kit.assets
    def writer():
        entered.wait(5)
        with sqlite3.connect(database,timeout=10) as conn:
            attempted.set();conn.execute("UPDATE dossiers SET titre='Après instantané'")
        done.set()
    def delayed_assets(base):
        if base==kit.ROOT:
            entered.set();assert attempted.wait(5);assert not done.wait(.1)
        return original_assets(base)
    before=kit.summary(database)
    monkeypatch.setattr(kit,'assets',delayed_assets)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future=pool.submit(writer)
        kit.backup(database,tmp_path/'instantane',kit.ROOT)
        future.result(timeout=10)
    assert done.is_set()
    assert kit.summary(tmp_path/'instantane/data/atelier.sqlite3')==before
    assert kit.summary(database)!=before
    def failed_assets(_):raise ValueError('Copie de fichier interrompue')
    monkeypatch.setattr(kit,'assets',failed_assets)
    with pytest.raises(ValueError,match='interrompue'):kit.backup(database,tmp_path/'echec',kit.ROOT)
    assert not (tmp_path/'echec').exists() and not list(tmp_path.glob('echec.preparation-*'))


def test_a5_busy_port_and_unknown_schema_are_refused(local,tmp_path):
    _,_,url=local;database=Path(url.removeprefix('sqlite:///'))
    with socket.socket() as held:
        held.bind(('127.0.0.1',0));held.listen()
        with pytest.raises(ValueError,match='occupé'):kit.diagnostic(database,kit.ROOT,held.getsockname()[1])
    with sqlite3.connect(database) as conn:conn.execute("UPDATE alembic_version SET version_num='9999'")
    with pytest.raises(ValueError,match='Schéma'):kit.backup(database,tmp_path/'incompatible',kit.ROOT)
    assert not (tmp_path/'incompatible').exists()


def test_a5_participant_sources_and_prompts_without_validated_correction():
    from preparer_supports_m1 import prompts,STEPS
    assert [int(row[1]) for row in STEPS]==[15,20,30,10,35,25,25,20]
    with zipfile.ZipFile(kit.ROOT/'supports/M1/M1-participant.zip') as archive:
        assert not any('formateur' in name or 'attendus' in name for name in archive.namelist())
        case=json.loads(archive.read('sources-nova-atelier.json'))
        assert case==json.loads((kit.ROOT/'fixtures/nova-atelier.json').read_text(encoding='utf-8'))
        assert 'decisions' not in case and 'affectations' not in case
        prompt_text=archive.read('prompts-P1-P5.md').decode('utf-8').replace('\r\n','\n')
        for _,_,text in prompts():assert text in prompt_text
        from io import BytesIO
        doc=Document(BytesIO(archive.read('M1-participant.docx')))
        text=' '.join(p.text for p in doc.paragraphs)
        for table in doc.tables:
            text+=' '.join(c.text for r in table.rows for c in r.cells)
        assert '6 960,00' not in text and '3 520,00' not in text
