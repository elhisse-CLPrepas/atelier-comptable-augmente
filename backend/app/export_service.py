"""Archive et reçu enregistrés atomiquement dans SQLite, sans révision métier supplémentaire."""
import hashlib
from io import BytesIO
import zipfile
from sqlalchemy import select, insert
from app import storage as db
from app.service import dossier, view, event, uid, now, fingerprint, Problem
from app.export_files import build, review


class ExportService:
    def __init__(self,engine):self.engine=engine

    def create(self,did,body):
        payload=body.model_dump()
        digest=fingerprint(dict(action='exporter',contenu=payload))
        with db.transaction(self.engine,write=True) as conn:
            mission=dossier(conn,did)
            previous=conn.execute(select(db.commandes).where(db.commandes.c.dossier_id==did,db.commandes.c.cle==body.idempotency_key)).mappings().first()
            if previous:
                if previous['empreinte']!=digest:raise Problem(409,"Clé d'idempotence utilisée avec un autre contenu",mission['revision'])
                return {**previous['reponse'],'replayed':True}
            if body.expected_revision!=mission['revision']:raise Problem(409,'Révision dépassée pour cet export',mission['revision'])
            snapshot=view(conn,did)
            snapshot.pop('exports',None)
            snapshot.update(export_id=uid(),date_export=now())
            snapshot['relecture']=review(snapshot,body)
            archive,manifest=build(snapshot)
            sha=hashlib.sha256(archive).hexdigest()
            conn.execute(insert(db.exports).values(id=snapshot['export_id'],dossier_id=did,revision=mission['revision'],
                date=snapshot['date_export'],snapshot=snapshot,manifest=manifest,archive=archive,sha256=sha))
            receipt=dict(export_id=snapshot['export_id'],dossier_revision=mission['revision'],processing_mode='donnees_structurees',
                sha256=sha,manifest=manifest,url=f"/api/v1/dossiers/{did}/exports/{snapshot['export_id']}")
            conn.execute(insert(db.commandes).values(dossier_id=did,cle=body.idempotency_key,empreinte=digest,reponse=receipt))
            event(conn,did,mission['revision'],'exporter',body.acteur,body.motif,
                dict(dossier_revision=mission['revision']),dict(export_id=snapshot['export_id'],sha256=sha))
            return receipt

    def download(self,did,eid,filename=None):
        with db.transaction(self.engine) as conn:
            mission=dossier(conn,did)
            row=conn.execute(select(db.exports).where(db.exports.c.dossier_id==did,db.exports.c.id==eid)).mappings().first()
            if row is None:raise Problem(404,'Export introuvable dans ce dossier')
            data=row['archive']
            if hashlib.sha256(data).hexdigest()!=row['sha256']:raise Problem(500,"Empreinte de l'archive non conforme")
            if filename:
                if filename not in row['manifest']['fichiers'] and filename!='manifest.json':
                    raise Problem(404,"Fichier absent de l'export")
                with zipfile.ZipFile(BytesIO(data)) as z:data=z.read(filename)
            return data,dict(revision=row['revision'],courant=row['revision']==mission['revision'],sha256=hashlib.sha256(data).hexdigest())
