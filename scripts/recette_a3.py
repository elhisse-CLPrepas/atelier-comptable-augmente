"""Compile, teste le backend et le parcours Edge réel sur une base temporaire distincte."""
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/preuves/a3'


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def run(name,args,cwd=ROOT,env=None):
    process=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    output=process.stdout+process.stderr
    (OUT/(name+'.txt')).write_text(output,encoding='utf-8')
    print(output,flush=True)
    if process.returncode:
        save(OUT/'statut.json',dict(date=datetime.now(timezone.utc).isoformat(),statut='échoué',etape=name,code_retour=process.returncode))
        raise SystemExit(process.returncode)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    npm=shutil.which('npm.cmd') if os.name=='nt' else shutil.which('npm')
    env={**os.environ,'PYTHONIOENCODING':'utf-8','NO_COLOR':'1'}
    run('typecheck',[npm,'run','typecheck'],ROOT/'frontend',env)
    run('build',[npm,'run','build'],ROOT/'frontend',env)
    run('pytest',[sys.executable,'-m','pytest','-q','--junitxml='+str(OUT/'pytest.xml')],env=env)
    temporary_directory=tempfile.TemporaryDirectory(prefix='lnia-a3-')
    with temporary_directory as temporary:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        url=f'http://127.0.0.1:{port}'
        env.update(ATELIER_DATABASE_URL='sqlite:///'+(Path(temporary)/'recette.sqlite3').as_posix(),ATELIER_TEST_PORT=str(port),ATELIER_TEST_URL=url)
        with (OUT/'serveur.txt').open('w',encoding='utf-8') as serverlog:
            server=subprocess.Popen([sys.executable,'scripts/serveur_recette_a3.py'],cwd=ROOT,env=env,stdout=serverlog,stderr=serverlog,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            try:
                ready=False
                for _ in range(100):
                    if server.poll() is not None:break
                    try:
                        with urllib.request.urlopen(url+'/api/v1/sante',timeout=1) as r:
                            if json.load(r)['schema']=='0002':ready=True;break
                    except OSError:pass
                    time.sleep(.1)
                if not ready:raise RuntimeError('Serveur de recette non prêt ; voir serveur.txt')
                run('navigateur',[npm,'run','test:e2e'],ROOT/'frontend',env)
                with urllib.request.urlopen(url+'/openapi.json') as response:save(OUT/'openapi.json',json.load(response))
            finally:
                server.terminate();server.wait(timeout=10)
                # Sous Windows, un handle/antivirus peut libérer SQLite un peu après l'arrêt.
                for attempt in range(20):
                    try:
                        temporary_directory.cleanup()
                        break
                    except PermissionError:
                        if attempt==19:raise
                        time.sleep(.2)
    files=sorted([*ROOT.glob('backend/**/*.py'),*ROOT.glob('tests/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('migrations/**/*.py'),
        *ROOT.glob('fixtures/*.json'),*ROOT.glob('*.docx'),*ROOT.glob('frontend/src/*'),*ROOT.glob('frontend/e2e/*'),
        *ROOT.glob('frontend/dist/**/*'),ROOT/'frontend/package.json',ROOT/'frontend/package-lock.json',ROOT/'frontend/index.html',
        ROOT/'frontend/tsconfig.json',ROOT/'frontend/playwright.config.mjs',ROOT/'pyproject.toml',ROOT/'uv.lock',ROOT/'alembic.ini',ROOT/'.python-version',
        ROOT/'PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md'])
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    save(OUT/'manifest.json',dict(date=datetime.now(timezone.utc).isoformat(),date_session='2026-12-10',statut='réussi',
        commande=r'.venv\Scripts\python.exe scripts/recette_a3.py',python=sys.version,
        node=subprocess.check_output(['node','--version'],text=True).strip(),npm=subprocess.check_output([npm,'--version'],text=True).strip(),
        dependances_python={d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
        empreinte_travail=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),fichiers_sha256=hashes))
    save(OUT/'statut.json',dict(date=datetime.now(timezone.utc).isoformat(),statut='réussi'))
    print('Recette A3 réussie :',OUT)


if __name__=='__main__':main()
