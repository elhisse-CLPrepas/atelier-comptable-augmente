"""API locale et interface A3. Les routes d'exports seront livrées au jalon A4."""
import logging
import os
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from app.export_service import ExportService
from app.schemas.exports import ExportCommand
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from starlette.exceptions import HTTPException
from sqlalchemy import text, select
from sqlalchemy.exc import OperationalError
from app.storage import make_engine, default_url, transaction, dossiers
from app.service import Service, Problem
from app.schemas.commands import CreateDossier, Mission, Import, Correct, Decide, Affect, Extraction, Command

MAX_BODY = 1_048_576


def create_app(database_url=None):
    app = FastAPI(title="Atelier comptable LN-IA", version="0.1.0a2")
    service = Service(make_engine(database_url or default_url()))
    exporter = ExportService(service.engine)
    app.state.service = service

    def error(request, status, message, fields=None, revision=None):
        return JSONResponse(status_code=status, content=dict(request_id=request.state.request_id,
            dossier_revision=revision, processing_mode="donnees_structurees",
            erreur=message, champs=fields or []))

    @app.middleware("http")
    async def local_boundary(request: Request, call_next):
        request.state.request_id = str(uuid4())
        # Host et Origin : protège les mutations locales contre une page externe.
        host = request.headers.get("host", "")
        if host.split(":")[0] not in {"127.0.0.1", "localhost", "testserver"}:
            return error(request, 400, "Hôte local attendu")
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            origin = request.headers.get("origin")
            if origin and origin not in {"http://" + host, "https://" + host}:
                return error(request, 403, "Origine externe refusée")
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return error(request, 415, "Contenu JSON requis")
            data = bytearray()
            async for chunk in request.stream():
                data.extend(chunk)
                if len(data) > MAX_BODY:
                    return error(request, 413, "Requête limitée à 1 Mio")
            request._body = bytes(data)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    @app.exception_handler(Problem)
    async def business_error(request, exc):
        return error(request, exc.status, exc.message, revision=exc.revision)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return error(request, exc.status_code, str(exc.detail))

    @app.exception_handler(ValueError)
    async def value_error(request, exc):
        return error(request, 422, str(exc))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        fields = [dict(champ=list(e["loc"]), message=e["msg"], type=e["type"]) for e in exc.errors()]
        return error(request, 422, "Entrée invalide", fields)

    @app.exception_handler(OperationalError)
    async def database_error(request, exc):
        logging.getLogger("atelier.technique").error("database_error request_id=%s", request.state.request_id)
        return error(request, 503, "Base indisponible ; aucune commande validée, réessayer après diagnostic")

    def response(request, value):
        return {**value, "request_id": request.state.request_id}

    @app.get("/api/v1/sante")
    def health(request: Request):
        with transaction(service.engine) as conn:
            schema = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
        if schema != "0002":
            raise Problem(503, "Schéma de base à migrer")
        return response(request, dict(statut="disponible", version="0.1.0a2", schema=schema,
                                      dossier_revision=None, processing_mode="donnees_structurees"))

    @app.post("/api/v1/dossiers", status_code=201)
    def create(body: CreateDossier, request: Request):
        return response(request, service.create(body))

    @app.get("/api/v1/dossiers")
    def list_dossiers(request: Request):
        with transaction(service.engine) as conn:
            items = [dict(r) for r in conn.execute(select(dossiers).order_by(dossiers.c.titre, dossiers.c.id)).mappings()]
        return response(request, dict(dossiers=items, dossier_revision=None, processing_mode="donnees_structurees"))

    @app.get("/api/v1/dossiers/{did}")
    def read(did: str, request: Request):
        return response(request, service.read(did))

    @app.patch("/api/v1/dossiers/{did}")
    def mission(did: str, body: Mission, request: Request):
        return response(request, service.mutate(did, "mission", body))

    @app.post("/api/v1/dossiers/{did}/sources")
    def sources(did: str, body: Import, request: Request):
        return response(request, service.mutate(did, "importer", body))

    @app.patch("/api/v1/dossiers/{did}/enregistrements/{rid}")
    def correct(did: str, rid: str, body: Correct, request: Request):
        return response(request, service.mutate(did, "corriger", body, rid))

    @app.post("/api/v1/dossiers/{did}/decisions")
    def decide(did: str, body: Decide, request: Request):
        return response(request, service.mutate(did, "decider", body))

    @app.post("/api/v1/dossiers/{did}/affectations")
    def affect(did: str, body: Affect, request: Request):
        return response(request, service.mutate(did, "affecter", body))

    @app.post("/api/v1/dossiers/{did}/extractions")
    def extraction(did: str, body: Extraction, request: Request):
        return response(request, service.mutate(did, "extraction", body))

    @app.post("/api/v1/dossiers/{did}/controles")
    def check(did: str, body: Command, request: Request):
        value = service.read(did)
        if value["dossier_revision"] != body.expected_revision:
            raise Problem(409, "Révision dépassée", value["dossier_revision"])
        return response(request, value)

    @app.post('/api/v1/dossiers/{did}/exports')
    def export_dossier(did: str,body: ExportCommand,request: Request):
        return response(request,exporter.create(did,body))

    @app.get('/api/v1/dossiers/{did}/exports/{eid}')
    def download(did: str,eid: str,fichier: str|None=None):
        content,meta=exporter.download(did,eid,fichier)
        suffix=Path(fichier).suffix if fichier else '.zip'
        mime={'.xlsx':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
              '.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
              '.json':'application/json','.zip':'application/zip','.md':'text/markdown'}.get(suffix,'application/octet-stream')
        name=Path(fichier).name if fichier else f'dossier-comptable-ln-ia-{eid}.zip'
        return Response(content,media_type=mime,headers={'Content-Disposition':f'attachment; filename="{name}"',
            'X-Dossier-Revision':str(meta['revision']),'X-Export-Etat':'courant' if meta['courant'] else 'historique',
            'ETag':'"'+meta['sha256']+'"','Cache-Control':'private, no-store'})

    dist = Path(os.getenv('ATELIER_STATIC_DIR', str(Path(__file__).resolve().parents[2] / 'frontend/dist')))
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=dist, html=True), name="interface")
    return app


app = create_app()
