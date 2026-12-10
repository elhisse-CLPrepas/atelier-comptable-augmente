from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import threading
import zipfile
from docx import Document
from openpyxl import load_workbook
import pytest
from sqlalchemy import select,func
from test_a2 import local,allocated,imported,new,send,read,migrate
from app import storage as db
import app.export_service as export_module

FILES={'00-cadrage/mission.md','01-sources/lot-source.json','01-sources/inventaire.json',
 '02-production/prompts.md','02-production/reponses-v1.md','02-production/extraction-v1.xlsx',
 '03-controles/registre.xlsx','03-controles/journal.json','04-livrables/suivi-final.xlsx',
 '04-livrables/synthese.docx','04-livrables/dossier.json','05-validation/fiche-validation.docx','manifest.json','README.md'}


def export(client,v,key='export-reference',**extra):
    return send(client,v,'/exports',dict(idempotency_key=key,**extra))


def archive(client,v,receipt):
    r=client.get(f"/api/v1/dossiers/{v['dossier']['id']}/exports/{receipt['export_id']}")
    assert r.status_code==200,r.text
    return r,zipfile.ZipFile(BytesIO(r.content))


def test_a4_reference_reopened_and_same_snapshot(local):
    client,_,_=local;v,_=allocated(client)
    receipt,body=export(client,v)
    response,z=archive(client,v,receipt)
    assert set(z.namelist())==FILES
    manifest=json.loads(z.read('manifest.json'))
    snap=json.loads(z.read('04-livrables/dossier.json'))
    assert manifest['totaux']==v['resultats']['totaux']
    assert manifest['dossier_revision']==v['dossier_revision']==receipt['dossier_revision']
    assert snap['export_id']==receipt['export_id']
    assert len(json.loads(z.read('01-sources/inventaire.json')))==9
    for path,info in manifest['fichiers'].items():assert hashlib.sha256(z.read(path)).hexdigest()==info['sha256']
    wb=load_workbook(BytesIO(z.read('04-livrables/suivi-final.xlsx')),data_only=False)
    assert set(wb.sheetnames)=={'Suivi','Totaux','Sources','Extractions','Paiements','Affectations','Contrôles'}
    totals={r[0]:r[1] for r in wb['Totaux'].iter_rows(min_row=7,min_col=2,max_col=3,values_only=True)}
    assert totals['TTC retenu']==6960 and totals['Règlements affectés']==3440 and totals['Reste à régler']==3520
    source=list(wb['Sources'].iter_rows(min_row=7,min_col=2,max_col=12,values_only=True))
    assert next(r for r in source if r[0]=='P04')[9]==970
    rows=list(wb['Contrôles'].iter_rows(min_row=7,min_col=2,max_col=11,values_only=True))
    assert next(r for r in rows if r[0]=='P04')[1:4]==(970,960,10)
    doc=Document(BytesIO(z.read('04-livrables/synthese.docx')))
    for filename in ['04-livrables/synthese.docx','05-validation/fiche-validation.docx']:
        with zipfile.ZipFile(BytesIO(z.read(filename))) as word:
            media=[word.read(p) for p in word.namelist() if p.startswith('word/media/')]
            for asset in ['logo-LN-IA.png','prof-el-hisse.png']:
                assert (Path(__file__).resolve().parents[1]/'frontend/public/identite'/asset).read_bytes() in media
    text=' '.join(p.text for p in doc.paragraphs)
    assert '6 960,00 MAD' in text and '3 520,00 MAD' in text and 'gabarit déterministe' in text
    assert 150<=manifest['mots_synthese']<=200
    assert 'à reprendre' in ' '.join(p.text for p in Document(BytesIO(z.read('05-validation/fiche-validation.docx'))).paragraphs)
    after=read(client,v['dossier']['id'])
    assert after['dossier_revision']==v['dossier_revision']
    assert after['exports'][0]['courant'] and response.headers['X-Export-Etat']=='courant'


def test_a4_replay_and_historical_export_after_mutation(local):
    client,_,_=local;v,_=allocated(client)
    receipt,body=export(client,v)
    first,z=archive(client,v,receipt)
    current=read(client,v['dossier']['id'])
    changed,_=send(client,current,'',dict(date_situation='2026-12-07'),method='patch')
    replay=client.post(f"/api/v1/dossiers/{v['dossier']['id']}/exports",json=body)
    assert replay.status_code==200 and replay.json()['replayed']
    later,_=archive(client,changed,receipt)
    assert later.content==first.content and later.headers['X-Export-Etat']=='historique'
    assert read(client,v['dossier']['id'])['exports'][0]['courant'] is False
    changed_body={**body,'motif':'Autre contenu'}
    assert client.post(f"/api/v1/dossiers/{v['dossier']['id']}/exports",json=changed_body).status_code==409
    next_receipt,_=export(client,changed,key='nouvel-export')
    assert next_receipt['manifest']['totaux']['reste_minor']==552000


def test_a4_equal_business_revision_two_exports_stay_current(local):
    client,_,_=local;v,_=allocated(client)
    one,_=export(client,v);two,_=export(client,v,key='seconde-cle')
    assert one['export_id']!=two['export_id']
    assert all(e['courant'] for e in read(client,v['dossier']['id'])['exports'])
    assert one['dossier_revision']==two['dossier_revision']==v['dossier_revision']


def test_a4_formula_injection_and_v1_preserved(local):
    client,_,_=local;v,_=imported(client)
    v,_=send(client,v,'/enregistrements/P01',dict(modifications={'fournisseur':'=1+1'}),method='patch')
    receipt,_=export(client,v)
    _,z=archive(client,v,receipt)
    wb=load_workbook(BytesIO(z.read('04-livrables/suivi-final.xlsx')))
    cell=next(c for row in wb['Extractions'] for c in row if c.value=='=1+1')
    assert cell.data_type=='s'
    for name in [p for p in z.namelist() if p.endswith('.xlsx')]:
        book=load_workbook(BytesIO(z.read(name)))
        assert not any(c.data_type=='f' for sheet in book for row in sheet for c in row)
    v1=load_workbook(BytesIO(z.read('02-production/extraction-v1.xlsx')))
    assert v1['Factures V1']['E7'].value=='ALPHA PAPETERIE'
    assert wb['Extractions']['E7'].value=='=1+1'


def test_a4_review_score_never_validates_a_draft(local):
    client,_,_=local;v,_=imported(client)
    full=dict(mission=2,sources=4,anomalies=4,affectations=4,synthese=3,tracabilite=3,
              fidelite=True,sans_double_compte=True,ecarts_conserves=True,paiements_justifies=True,concordance=True)
    r,_=export(client,v,relecture=full)
    assert r['manifest']['relecture']['score']==20 and r['manifest']['relecture']['decision']=='à reprendre'
    completed,_=allocated(client);r,_=export(client,completed,relecture=full)
    assert r['manifest']['relecture']['decision']=='validé'
    full['ecarts_conserves']=False
    r,_=export(client,completed,key='sans-controle',relecture=full)
    assert r['manifest']['relecture']['decision']=='à reprendre'


def test_a4_wrong_revision_fields_and_scope(local):
    client,_,_=local;v,_=allocated(client)
    r,_=export(client,v)
    other=new(client)
    assert client.get(f"/api/v1/dossiers/{other['dossier']['id']}/exports/{r['export_id']}").status_code==404
    path=f"/api/v1/dossiers/{v['dossier']['id']}/exports/{r['export_id']}"
    for filename in ['../data/atelier.sqlite3','/etc/passwd','inconnu']:
        assert client.get(path,params={'fichier':filename}).status_code==404
    individual=client.get(path,params={'fichier':'04-livrables/suivi-final.xlsx'})
    assert individual.status_code==200 and load_workbook(BytesIO(individual.content))
    send(client,v,'/exports',dict(idempotency_key='bad',relecture={'mission':True}),status=422)
    send(client,{**v,'dossier_revision':1},'/exports',dict(idempotency_key='stale'),status=409)


def test_a4_generation_failure_is_atomic(local,monkeypatch):
    client,app,_=local;v,_=allocated(client)
    def fail(snapshot):raise ValueError('Erreur de génération injectée')
    monkeypatch.setattr(export_module,'build',fail)
    send(client,v,'/exports',dict(idempotency_key='failure'),status=422)
    after=read(client,v['dossier']['id'])
    assert after['exports']==[] and after['audit']==v['audit'] and after['dossier_revision']==v['dossier_revision']
    with db.transaction(app.state.service.engine) as conn:
        assert conn.execute(select(db.commandes).where(db.commandes.c.cle=='failure')).first() is None


def test_a4_concurrent_export_and_change_coherent(local,monkeypatch):
    client,app,_=local;v,_=allocated(client)
    started=threading.Event();release=threading.Event();original=export_module.build
    def delayed(s):started.set();assert release.wait(10);return original(s)
    monkeypatch.setattr(export_module,'build',delayed)
    from app.schemas.exports import ExportCommand
    from app.schemas.commands import Mission
    exporter=export_module.ExportService(app.state.service.engine)
    with ThreadPoolExecutor(max_workers=2) as pool:
        future=pool.submit(exporter.create,v['dossier']['id'],ExportCommand(expected_revision=v['dossier_revision'],acteur='test',motif='Export concurrent',idempotency_key='concurrent'))
        assert started.wait(10)
        mutation=pool.submit(app.state.service.mutate,v['dossier']['id'],'mission',Mission(expected_revision=v['dossier_revision'],acteur='test',motif='Date concurrente',date_situation='2026-12-07'))
        release.set();r=future.result(timeout=15);mutation.result(timeout=15)
    response,z=archive(client,v,r)
    assert json.loads(z.read('manifest.json'))['totaux']['reste_minor']==352000
    assert response.headers['X-Export-Etat']=='historique'
    assert read(client,v['dossier']['id'])['resultats']['totaux']['reste_minor']==552000


def test_a4_upgrade_preserves_existing_dossier(local):
    client,app,url=local;v,_=allocated(client)
    from alembic import command
    from alembic.config import Config
    cfg=Config(str(Path(__file__).resolve().parents[1]/'alembic.ini'));cfg.attributes['database_url']=url
    command.downgrade(cfg,'0001');command.upgrade(cfg,'head')
    assert read(client,v['dossier']['id'])['resultats']==v['resultats']


def test_a4_empty_draft_and_excel_precision_limit(local):
    client,_,_=local
    empty=new(client);receipt,_=export(client,empty,relecture={'commentaire':''})
    assert receipt['manifest']['relecture']['decision']=='à reprendre'
    assert 150<=receipt['manifest']['mots_synthese']<=200
    v,_=imported(client)
    v,_=send(client,v,'/enregistrements/B01',dict(modifications={'montant_minor':10**15}),method='patch')
    send(client,v,'/exports',dict(idempotency_key='precision-excel'),status=422)
    assert read(client,v['dossier']['id'])['exports']==[]
