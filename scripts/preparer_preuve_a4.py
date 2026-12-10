"""Scénario corrigé de recette, jamais injecté dans une copie participant ni dans data/."""
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'backend'),str(ROOT/'tests')]
from alembic.config import Config
from alembic import command
from fastapi.testclient import TestClient
from app.main import create_app
from test_a2 import allocated


def main():
    out=ROOT/'docs/preuves/a4';out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='lnia-a4-reference-') as tmp:
        url='sqlite:///'+(Path(tmp)/'reference.sqlite3').as_posix()
        cfg=Config(str(ROOT/'alembic.ini'));cfg.attributes['database_url']=url;command.upgrade(cfg,'head')
        app=create_app(url)
        with TestClient(app) as client:
            v,_=allocated(client)
            r=client.post(f"/api/v1/dossiers/{v['dossier']['id']}/exports",json=dict(expected_revision=v['dossier_revision'],acteur='relecteur-test',
                motif='Scénario corrigé de recette ; validation pédagogique humaine restant à faire',idempotency_key='preuve-A4'))
            r.raise_for_status();receipt=r.json()
            archive=client.get(receipt['url']);archive.raise_for_status()
            (out/'dossier-reference.zip').write_bytes(archive.content)
            (out/'export-observe.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
            (out/'openapi.json').write_text(json.dumps(client.get('/openapi.json').json(),ensure_ascii=False,indent=2),encoding='utf-8')
            with zipfile.ZipFile(BytesIO(archive.content)) as z:
                dest=(out/'dossier-reference').resolve()
                for name in z.namelist():
                    relative=PurePosixPath(name)
                    if relative.is_absolute() or '..' in relative.parts or '\\' in name:raise ValueError('Chemin ZIP invalide')
                    target=dest.joinpath(*relative.parts).resolve()
                    if not target.is_relative_to(dest):raise ValueError('Chemin hors dossier de preuve')
                    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(name))
        app.state.service.engine.dispose()
    print('Dossier de référence A4 produit :',out/'dossier-reference.zip')


if __name__=='__main__':main()
