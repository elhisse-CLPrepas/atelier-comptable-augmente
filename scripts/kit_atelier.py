"""Kit Windows A5 : diagnostic et instantanés SQLite vérifiables, sans dépendance réseau."""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import sqlite3
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'backend'))
SCHEMA = '0002'
DEPS = ['fastapi','uvicorn','sqlalchemy','alembic','pydantic','openpyxl','python-docx']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)


def code_hashes():
    paths=[*ROOT.glob('backend/**/*.py'), *ROOT.glob('migrations/**/*.py'),
           ROOT/'pyproject.toml', ROOT/'uv.lock', ROOT/'alembic.ini']
    return {p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths) if '__pycache__' not in p.parts}


def dependencies():
    return {name:importlib.metadata.version(name) for name in DEPS}


def connect(path):
    if not path.is_file():raise ValueError(f'Base absente : {path}. Préparer la copie avec -Initialiser.')
    return sqlite3.connect(path.as_uri()+'?mode=ro', uri=True, timeout=15)


def summary(path):
    from app.storage import make_engine, transaction, dossiers
    from app.service import view
    from sqlalchemy import select
    with closing(connect(path)) as conn:
        if conn.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]:raise ValueError('Intégrité SQLite incorrecte')
        if conn.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('Liens SQLite incorrects')
        if conn.execute('SELECT version_num FROM alembic_version').fetchall()!=[(SCHEMA,)]:raise ValueError('Schéma non qualifié ; attendu 0002')
        tables={}
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
            rows=[]
            for row in conn.execute('SELECT * FROM "'+name.replace('"','""')+'"'):
                rows.append([{'blob_sha256':hashlib.sha256(v).hexdigest()} if isinstance(v,bytes) else v for v in row])
            normalized=sorted(json.dumps(row,ensure_ascii=False,sort_keys=True) for row in rows)
            tables[name]={'nombre':len(rows),'sha256':hashlib.sha256(dump(normalized).encode()).hexdigest()}
        for archive,expected in conn.execute('SELECT archive,sha256 FROM exports'):
            if hashlib.sha256(archive).hexdigest()!=expected:raise ValueError('Archive export corrompue')
    engine=make_engine('sqlite:///'+path.as_posix())
    try:
        with transaction(engine) as conn:
            views=[view(conn,did) for did in conn.execute(select(dossiers.c.id).order_by(dossiers.c.id)).scalars()]
        return {'schema':SCHEMA,'tables':tables,'dossiers':[{
            'id':v['dossier']['id'],'revision':v['dossier_revision'],'lots_sources':len(v['sources']),
            'elements_sources':len(v['donnees']['factures'])+len(v['donnees']['paiements']),
            'decisions':len(v['decisions']),'affectations':len(v['affectations']),
            'totaux':v['resultats']['totaux'],'exports':v['exports']} for v in views]}
    finally:engine.dispose()


def assets(base):
    paths=[]
    for folder in ['frontend/dist','frontend/public/identite']:
        root=base/folder
        if not root.is_dir():raise ValueError(f'Fichiers préparés absents : {root}')
        for path in sorted(root.rglob('*')):
            if path.is_symlink():raise ValueError('Les liens symboliques ne sont pas acceptés dans le kit')
            if path.is_file():paths.append(path)
    for required in ['frontend/dist/index.html','frontend/dist/build-info.json',
                     'frontend/public/identite/logo-LN-IA.png','frontend/public/identite/prof-el-hisse.png']:
        if not (base/required).is_file():raise ValueError(f'Fichier requis absent : {required}')
    return paths


def verify(base, compatible=True):
    manifest=json.loads((base/'sauvegarde.json').read_text(encoding='utf-8'))
    if manifest['format']!='LN-IA-sauvegarde-1':raise ValueError('Format de sauvegarde inconnu')
    required={'data/atelier.sqlite3',*[p.relative_to(base).as_posix() for p in assets(base)]}
    if set(manifest['fichiers'])!=required:raise ValueError('Inventaire incomplet ou chemin non autorisé')
    actual={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file()}
    if actual!=required|{'sauvegarde.json'}:raise ValueError('Fichiers supplémentaires ou manquants dans la sauvegarde')
    for name,expected in manifest['fichiers'].items():
        path=base/name
        if path.is_symlink() or not path.resolve().is_relative_to(base):raise ValueError('Chemin de sauvegarde invalide')
        if sha(path)!=expected:raise ValueError(f'Empreinte incorrecte : {name}')
    if compatible and (manifest['code_sha256']!=code_hashes() or manifest['dependances']!=dependencies()
                       or manifest['python']!=platform.python_version()):
        raise ValueError('Version incompatible : utiliser la copie de code et l’environnement qualifiés pour cette sauvegarde')
    if summary(base/'data/atelier.sqlite3')!=manifest['etat']:raise ValueError('État restauré différent de l’inventaire métier')
    return manifest


def stage_for(destination):
    if destination.exists():raise ValueError('Destination déjà existante ; choisir un nouvel emplacement')
    destination.parent.mkdir(parents=True,exist_ok=True)
    stage=destination.parent/(destination.name+'.preparation-'+str(uuid4()))
    stage.mkdir()
    return stage


def cleanup(stage, destination):
    # Seul le répertoire temporaire créé ici peut être supprimé, jamais la destination utilisateur.
    if stage.parent.resolve()!=destination.parent.resolve() or not stage.name.startswith(destination.name+'.preparation-'):
        raise ValueError('Nettoyage hors périmètre refusé')
    if stage.exists():shutil.rmtree(stage)


def backup(database, destination, base):
    if destination.is_relative_to(base/'frontend') or destination==database:raise ValueError('Destination de sauvegarde invalide')
    stage=stage_for(destination)
    try:
        (stage/'data').mkdir()
        # BEGIN IMMEDIATE bloque les écrivains, laisse la connexion de backup lire.
        with closing(sqlite3.connect(database.as_uri()+'?mode=rw',uri=True,timeout=15)) as guard:
            guard.execute('BEGIN IMMEDIATE')
            paths=assets(base);before={p.relative_to(base).as_posix():sha(p) for p in paths}
            with closing(connect(database)) as source, closing(sqlite3.connect(stage/'data/atelier.sqlite3')) as target:source.backup(target)
            for path in paths:
                output=stage/path.relative_to(base);output.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,output)
            if {p.relative_to(base).as_posix():sha(p) for p in assets(base)}!=before:raise ValueError('Fichiers modifiés pendant la sauvegarde ; recommencer hors préparation du kit')
            for name,digest in before.items():
                if sha(stage/name)!=digest:raise ValueError('Copie associée incohérente')
            guard.rollback()
        manifest={'format':'LN-IA-sauvegarde-1','date':datetime.now(timezone.utc).isoformat(),
                  'python':platform.python_version(),'dependances':dependencies(),'code_sha256':code_hashes(),
                  'etat':summary(stage/'data/atelier.sqlite3')}
        manifest['fichiers']={p.relative_to(stage).as_posix():sha(p) for p in sorted(stage.rglob('*')) if p.is_file()}
        (stage/'sauvegarde.json').write_text(dump(manifest),encoding='utf-8')
        verify(stage);stage.rename(destination)
        return {'sauvegarde':str(destination),'etat':manifest['etat']}
    finally:cleanup(stage,destination)


def restore(source,destination):
    manifest=verify(source)
    stage=stage_for(destination)
    try:
        for name in [*manifest['fichiers'],'sauvegarde.json']:
            out=stage/name;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/name,out)
        verify(stage)
        (stage/'sauvegarde.json').rename(stage/'reprise.json')
        stage.rename(destination)
        return {'restauration':str(destination),'etat':manifest['etat']}
    finally:cleanup(stage,destination)


def diagnostic(database,base,port):
    with socket.socket() as sock:
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        try:sock.bind(('127.0.0.1',port))
        except OSError:raise ValueError(f'Port {port} occupé : fermer votre ancienne instance ou choisir -Port avec un autre numéro. Aucun processus arrêté.')
    paths=assets(base)
    if base!=ROOT:
        restored=json.loads((base/'reprise.json').read_text(encoding='utf-8'))
        if restored['code_sha256']!=code_hashes() or restored['dependances']!=dependencies() or restored['python']!=platform.python_version():
            raise ValueError('Copie restaurée incompatible avec le code préparé')
        for name,digest in restored['fichiers'].items():
            if name=='data/atelier.sqlite3':continue  # La base de reprise peut évoluer après restauration.
            if not name.startswith(('frontend/dist/','frontend/public/identite/')) or '..' in Path(name).parts:
                raise ValueError('Chemin de reprise invalide')
            if sha(base/name)!=digest:raise ValueError('Fichier de reprise modifié : '+name)
    delivery=ROOT/'livraison/manifest.json'
    if not delivery.is_file():raise ValueError('Manifeste de livraison absent ; préparer le kit')
    manifest=json.loads(delivery.read_text(encoding='utf-8'))
    if manifest['code_sha256']!=code_hashes() or manifest['dependances']!=dependencies() or manifest['python']!=platform.python_version():
        raise ValueError('Code ou environnement modifié depuis la qualification du kit ; préparer de nouveau le kit')
    if base==ROOT:
        for name,digest in manifest['fichiers_exploitation'].items():
            if sha(ROOT/name)!=digest:raise ValueError('Fichier de livraison modifié : '+name)
    return {'statut':'prêt','python':platform.python_version(),'dependances':dependencies(),
            'base':str(database),'interface':str(base/'frontend/dist'),'port':port,
            'fichiers_associes':len(paths),'etat':summary(database)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['diagnostic','backup','restore','verify'])
    parser.add_argument('--database',type=Path,default=ROOT/'data/atelier.sqlite3')
    parser.add_argument('--base',type=Path,default=ROOT)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--destination',type=Path)
    parser.add_argument('--port',type=int,default=8000)
    args=parser.parse_args()
    try:
        base=args.base.resolve();database=args.database.resolve()
        if args.action=='diagnostic':result=diagnostic(database,base,args.port)
        elif args.action=='backup':result=backup(database,args.destination.resolve(),base)
        elif args.action=='restore':result=restore(args.source.resolve(),args.destination.resolve())
        else:result=verify(args.source.resolve())
        print(dump(result))
    except (ValueError,OSError,sqlite3.Error,KeyError,TypeError) as exc:
        print('Échec du kit : '+str(exc),file=sys.stderr);return 1
    return 0


if __name__=='__main__':sys.exit(main())
