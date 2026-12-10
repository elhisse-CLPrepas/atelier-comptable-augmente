"""Fige les versions et prépare une archive de code ; l’environnement reste préparé par poste."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import zipfile
from kit_atelier import ROOT, code_hashes, dependencies, assets, dump, sha


def main():
    output=ROOT/'livraison';output.mkdir(exist_ok=True)
    runtime=[*assets(ROOT),*ROOT.glob('scripts/*.ps1'),*ROOT.glob('scripts/*.py'),ROOT/'lancer-atelier.cmd']
    manifest={'livraison':'A5 0.1','date':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
              'node':subprocess.check_output(['node','--version'],text=True).strip(),
              'npm':subprocess.check_output([shutil.which('npm.cmd') or 'npm','--version'],text=True).strip(),
              'dependances':dependencies(),'dependances_python_installees':{},'schema':'0002',
              'regles':'1.0','prompts':'P maître 1.0 ; S P1-P5 repris intégralement','cas':'NOVA-ATELIER 1.0',
              'mode':'donnees_structurees','ocr':'non installé, hors palier A','assistance_ia':'aucun appel',
              'code_sha256':code_hashes(),
              'frontend':json.loads((ROOT/'frontend/dist/build-info.json').read_text(encoding='utf-8')),
              'fichiers_exploitation':{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(runtime)},
              'supports_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in sorted((ROOT/'supports/M1').rglob('*')) if p.is_file()}}
    import importlib.metadata
    manifest['dependances_python_installees']={d.metadata['Name']:d.version for d in importlib.metadata.distributions()}
    (output/'manifest.json').write_text(dump(manifest),encoding='utf-8')
    paths=[*ROOT.glob('backend/**/*.py'),*ROOT.glob('migrations/**/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('scripts/*.ps1'),
           *ROOT.glob('frontend/src/*'),*ROOT.glob('frontend/scripts/*'),*assets(ROOT),*ROOT.glob('supports/M1/**/*'),
           ROOT/'pyproject.toml',ROOT/'uv.lock',ROOT/'.python-version',ROOT/'alembic.ini',ROOT/'lancer-atelier.cmd',
           *ROOT.glob('fixtures/*.json'),*ROOT.glob('tests/*.py'),*ROOT.glob('frontend/e2e/*'),ROOT/'frontend/playwright.config.mjs',ROOT/'frontend/package.json',ROOT/'frontend/package-lock.json',
           ROOT/'frontend/index.html',ROOT/'frontend/tsconfig.json',ROOT/'README.md',*ROOT.glob('docs/*.md'),
           ROOT/'docs/IDENTITE-LN-IA.md',ROOT/'PROMPT-MAITRE-SUIVI-ATELIER-COMPTABLE-LN-IA.md',output/'manifest.json',
           *ROOT.glob('docs/sources/*'),*ROOT.glob('*.docx')]
    with zipfile.ZipFile(output/'atelier-ln-ia-a5-sources.zip','w',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(paths)):
            if path.is_file() and '__pycache__' not in path.parts:archive.write(path,path.relative_to(ROOT).as_posix())
    (output/'empreinte-archive.json').write_text(dump({'atelier-ln-ia-a5-sources.zip':sha(output/'atelier-ln-ia-a5-sources.zip')}),encoding='utf-8')
    print('Livraison A5 figée :',output)


if __name__=='__main__':main()
