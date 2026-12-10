"""Recette A4 : backend, navigateur, archive rouvrable et rendu Office avec le runtime fourni."""
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import importlib.metadata

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/preuves/a4'
RUNTIME=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
RENDER=Path.home()/'.codex/plugins/cache/openai-primary-runtime/documents/26.1207.11428/skills/documents/render_docx.py'


def run(name,args,env):
    result=subprocess.run(args,cwd=ROOT,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
    text=result.stdout+result.stderr
    (OUT/(name+'.txt')).write_text(text,encoding='utf-8');print(text,flush=True)
    if result.returncode:raise SystemExit(result.returncode)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    env={**os.environ,'PYTHONIOENCODING':'utf-8'}
    # Rejoue également les contrôles A1–A3 ; leur manifeste est historique pour ce jalon.
    run('recette-complete',[sys.executable,'scripts/recette_a3.py'],env)
    for name in ['pytest.txt','pytest.xml','navigateur.txt','playwright.json','typecheck.txt','build.txt']:
        (OUT/name).write_bytes((ROOT/'docs/preuves/a3'/name).read_bytes())
    run('reference',[sys.executable,'scripts/preparer_preuve_a4.py'],env)
    python=RUNTIME/'python/python.exe'
    env['PATH']=os.pathsep.join([str(Path('C:/Program Files/LibreOffice/program')),
        str(RUNTIME/'native/poppler/Library/bin'),str(RUNTIME/'native/poppler/bin'),env['PATH']])
    targets=[('synthese','04-livrables/synthese.docx'),('validation','05-validation/fiche-validation.docx'),
        ('suivi','04-livrables/suivi-final.xlsx'),('registre','03-controles/registre.xlsx'),('v1','02-production/extraction-v1.xlsx')]
    def render(target):
        name,filename=target
        run('rendu-'+name,[str(python),str(RENDER),str(OUT/'dossier-reference'/filename),'--output_dir',str(OUT/('rendu-'+name)),'--emit_pdf','--dpi','120'],env)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for future in [pool.submit(render,target) for target in targets]:future.result()
    files=sorted([*ROOT.glob('backend/**/*.py'),*ROOT.glob('tests/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('migrations/**/*.py'),
        *ROOT.glob('frontend/src/*'),*ROOT.glob('frontend/e2e/*'),*ROOT.glob('frontend/scripts/*'),*ROOT.glob('frontend/dist/**/*'),
        *ROOT.glob('frontend/public/identite/*.png'),*ROOT.glob('fixtures/*.json'),*ROOT.glob('*.docx'),ROOT/'pyproject.toml',ROOT/'uv.lock',ROOT/'alembic.ini',
        ROOT/'frontend/package.json',ROOT/'frontend/package-lock.json',ROOT/'frontend/playwright.config.mjs',
        ROOT/'frontend/tsconfig.json',ROOT/'frontend/index.html',ROOT/'PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md'])
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()}
    result=dict(date=datetime.now(timezone.utc).isoformat(),date_session='2026-12-10',statut='réussi',
        commande=r'.venv\Scripts\python.exe scripts/recette_a4.py',python=sys.version,
        dependances={d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
        empreinte_travail=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest(),fichiers_sha256=hashes,
        preuves_sha256={p.relative_to(OUT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.rglob('*') if p.is_file() and p.name!='manifest.json'},
        inspection_visuelle='à consigner après inspection des pages rendues')
    (OUT/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Recette A4 réussie ; pages à inspecter :',OUT,flush=True)


if __name__=='__main__':main()
