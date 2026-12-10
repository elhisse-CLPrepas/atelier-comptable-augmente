"""Qualification Windows réelle du kit, sans toucher la base de travail."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request
from uuid import uuid4

from kit_atelier import ROOT, backup, restore, summary, code_hashes, sha, dump

OUT=ROOT/'docs/preuves/a5'
PS=Path(os.environ['SystemRoot'])/'System32/WindowsPowerShell/v1.0/powershell.exe'


def run(name,args,success=True):
    result=subprocess.run(args,cwd=ROOT,capture_output=True,encoding='utf-8',errors='replace',env={**os.environ,'PYTHONIOENCODING':'utf-8'})
    (OUT/(name+'.txt')).write_text(result.stdout+result.stderr,encoding='utf-8')
    print(name,':',result.returncode,flush=True)
    if (result.returncode==0)!=success:raise RuntimeError(f'Échec de {name}, voir le journal')


def powershell(script,*args):return [str(PS),'-NoProfile','-ExecutionPolicy','RemoteSigned','-File',str(ROOT/'scripts'/script),*map(str,args)]


def free_port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]


def get(url):
    with urllib.request.urlopen(url,timeout=3) as r:return r.read()


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    run('regression',[sys.executable,'scripts/recette_a3.py'])
    run('supports',[sys.executable,'scripts/preparer_supports_m1.py'])
    run('livraison',[sys.executable,'scripts/preparer_livraison_a5.py'])
    # Les preuves de reprise sont conservées pour inspection ; jamais servies comme interface.
    work=OUT/('execution-'+str(uuid4()));work.mkdir()
    sys.path.insert(0,str(ROOT/'tests'))
    from test_a2 import migrate,allocated,send
    from test_a4 import export,archive
    from app.main import create_app
    from fastapi.testclient import TestClient
    database=work/'original.sqlite3';url='sqlite:///'+database.as_posix();migrate(url)
    app=create_app(url)
    with TestClient(app) as client:
        v,_=allocated(client);receipt,_=export(client,v);download,_=archive(client,v,receipt)
        original_zip=download.content
        send(client,v,'',dict(titre='Copie A5 après export',date_situation='2026-12-09'),method='patch')
    app.state.service.engine.dispose()
    expected=summary(database)
    backup(database,work/'initiale',ROOT);restore(work/'initiale',work/'poste-formation')
    port=free_port()
    run('diagnostic',powershell('diagnostiquer.ps1','-Reprise',work/'poste-formation','-Port',port))
    run('sauvegarde',powershell('sauvegarder.ps1','-Reprise',work/'poste-formation','-Destination',work/'sauvegarde-seance'))
    run('restauration',powershell('restaurer.ps1','-Source',work/'sauvegarde-seance','-Destination',work/'reprise-seance'))
    run('refus-ecrasement',powershell('restaurer.ps1','-Source',work/'sauvegarde-seance','-Destination',work/'reprise-seance'),False)
    with socket.socket() as held:
        held.bind(('127.0.0.1',0));held.listen();busy=held.getsockname()[1]
        run('refus-port-occupe',powershell('demarrer-atelier.ps1','-Reprise',work/'reprise-seance','-Port',busy,'-SansNavigateur'),False)
        assert held.getsockname()[1]==busy
    assert summary(work/'reprise-seance/data/atelier.sqlite3')==expected
    port=free_port();base=f'http://127.0.0.1:{port}'
    with (OUT/'lanceur.txt').open('w',encoding='utf-8') as log:
        process=subprocess.Popen(powershell('demarrer-atelier.ps1','-Reprise',work/'reprise-seance','-Port',port,
            '-SansNavigateur','-ArretApresSecondes',10),cwd=ROOT,stdout=log,stderr=log)
        try:
            ready=False
            for _ in range(150):
                if process.poll() is not None:break
                try:
                    if json.loads(get(base+'/api/v1/sante'))['schema']=='0002':ready=True;break
                except OSError:time.sleep(.2)
            if not ready:raise RuntimeError('Lanceur non prêt ; voir lanceur.txt')
            assert b'LN-IA' in get(base+'/')
            for asset in ['logo-LN-IA.png','prof-el-hisse.png']:
                assert hashlib.sha256(get(base+'/identite/'+asset)).hexdigest()==sha(ROOT/'frontend/public/identite'/asset)
            view=json.loads(get(base+'/api/v1/dossiers/'+v['dossier']['id']))
            assert view['resultats']['totaux']==expected['dossiers'][0]['totaux']
            historical=get(base+f"/api/v1/dossiers/{v['dossier']['id']}/exports/{receipt['export_id']}")
            assert historical==original_zip
            (OUT/'export-historique-restaure.zip').write_bytes(historical)
            process.wait(timeout=30)
            if process.returncode:raise RuntimeError('Lanceur terminé avec erreur')
        finally:
            if process.poll() is None:
                # Arrêt borné à l’arbre de recette que nous avons créé.
                subprocess.run(['taskkill.exe','/PID',str(process.pid),'/T','/F'],capture_output=True)
                process.wait(timeout=10)
    with socket.socket() as probe:
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):probe.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        probe.bind(('127.0.0.1',port))
    assert summary(database)==expected
    record={'date':datetime.now(timezone.utc).isoformat(),'statut':'réussi','execution':work.relative_to(ROOT).as_posix(),
            'etat_avant_et_apres':expected,'source_intacte':True,'ancien_export_identique':True,
            'port_libere':True,'code_sha256':code_hashes(),'livraison_sha256':sha(ROOT/'livraison/manifest.json')}
    (OUT/'reprise-verifiee.json').write_text(dump(record),encoding='utf-8')
    for name in ['pytest.txt','pytest.xml','navigateur.txt','typecheck.txt','build.txt','playwright.json']:
        (OUT/name).write_bytes((ROOT/'docs/preuves/a3'/name).read_bytes())
    (OUT/'manifest.json').write_text(dump({'statut':'réussi','date':record['date'],'code_sha256':code_hashes(),
        'livraison_sha256':record['livraison_sha256'],'inspection_supports':'à consigner après rendu',
        'preuves_sha256':{p.relative_to(OUT).as_posix():sha(p) for p in OUT.glob('*') if p.is_file() and p.name!='manifest.json'}}),encoding='utf-8')
    print('Recette A5 réussie :',OUT,flush=True)


if __name__=='__main__':main()
