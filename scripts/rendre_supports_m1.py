"""Rendu de recette des trois supports Word distincts avec le runtime Documents du poste."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
RUNTIME=Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies'
RENDER=Path.home()/'.codex/plugins/cache/openai-primary-runtime/documents/26.1207.11428/skills/documents/render_docx.py'
OUT=ROOT/'docs/preuves/a5'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--prefixe',default='rendu')
    args=parser.parse_args()
    if not args.prefixe.replace('-','').isalnum():raise ValueError('Préfixe de rendu invalide')
    env={**os.environ,'PYTHONIOENCODING':'utf-8'}
    env['PATH']=os.pathsep.join(['C:/Program Files/LibreOffice/program',str(RUNTIME/'native/poppler/Library/bin'),
                                str(RUNTIME/'native/poppler/bin'),env['PATH']])
    targets=[('participant','participant/M1-participant.docx'),('formateur','formateur/M1-formateur.docx'),
             ('grille','participant/M1-grille-validation.docx')]
    def render(item):
        name,path=item
        result=subprocess.run([str(RUNTIME/'python/python.exe'),str(RENDER),str(ROOT/'supports/M1'/path),
            '--output_dir',str(OUT/(args.prefixe+'-'+name)),'--emit_pdf','--dpi','120'],env=env,capture_output=True,text=True,encoding='utf-8',errors='replace')
        (OUT/(args.prefixe+'-'+name+'.txt')).write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:raise RuntimeError('Rendu échoué : '+name)
        print('Rendu terminé :',name,flush=True)
    OUT.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(render,targets))


if __name__=='__main__':main()
