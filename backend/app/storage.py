"""Schéma SQLite A2 et transactions explicites ; aucun create_all au démarrage."""
from contextlib import contextmanager
from pathlib import Path
import os
from sqlalchemy import (MetaData, Table, Column, String, Integer, JSON, ForeignKey,
                        ForeignKeyConstraint, CheckConstraint, UniqueConstraint, LargeBinary, create_engine, event)

metadata = MetaData()
dossiers = Table("dossiers", metadata,
    Column("id", String, primary_key=True), Column("titre", String, nullable=False),
    Column("date_situation", String, nullable=False), Column("devise", String, nullable=False),
    Column("processing_mode", String, nullable=False), Column("revision", Integer, nullable=False),
    CheckConstraint("revision >= 1"), CheckConstraint("devise = 'MAD'"))
sources = Table("sources", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", ForeignKey("dossiers.id"), nullable=False),
    Column("sha256", String, nullable=False), Column("contenu", JSON, nullable=False),
    UniqueConstraint("id", "dossier_id"))
enregistrements = Table("enregistrements", metadata,
    Column("dossier_id", ForeignKey("dossiers.id"), primary_key=True),
    Column("rid", String, primary_key=True), Column("revision", Integer, primary_key=True),
    Column("type", String, nullable=False), Column("source_id", String, nullable=False),
    Column("contenu", JSON, nullable=False), CheckConstraint("revision >= 1"),
    ForeignKeyConstraint(["source_id", "dossier_id"], ["sources.id", "sources.dossier_id"]),
    CheckConstraint("type IN ('facture', 'paiement')"))
decisions = Table("decisions", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", String, nullable=False),
    Column("rid", String, nullable=False), Column("record_revision", Integer, nullable=False),
    Column("etat", String, nullable=False), Column("contenu", JSON, nullable=False),
    Column("controles", JSON, nullable=False), Column("date", String, nullable=False),
    ForeignKeyConstraint(["dossier_id", "rid", "record_revision"],
                         ["enregistrements.dossier_id", "enregistrements.rid", "enregistrements.revision"]),
    CheckConstraint("etat IN ('active','a_revoir','remplacee')"))
affectations = Table("affectations", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", String, nullable=False),
    Column("piece_id", String, nullable=False), Column("facture_revision", Integer, nullable=False),
    Column("mouvement_id", String, nullable=False), Column("paiement_revision", Integer, nullable=False),
    Column("etat", String, nullable=False), Column("contenu", JSON, nullable=False),
    Column("date", String, nullable=False),
    ForeignKeyConstraint(["dossier_id", "piece_id", "facture_revision"],
                         ["enregistrements.dossier_id", "enregistrements.rid", "enregistrements.revision"]),
    ForeignKeyConstraint(["dossier_id", "mouvement_id", "paiement_revision"],
                         ["enregistrements.dossier_id", "enregistrements.rid", "enregistrements.revision"]),
    CheckConstraint("etat IN ('active','a_revoir','revoquee')"))
audit = Table("evenements_audit", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", ForeignKey("dossiers.id"), nullable=False),
    Column("revision", Integer, nullable=False), Column("action", String, nullable=False),
    Column("acteur", String, nullable=False), Column("motif", String, nullable=False),
    Column("date", String, nullable=False), Column("avant", JSON), Column("apres", JSON))
commandes = Table("commandes", metadata,
    Column("dossier_id", ForeignKey("dossiers.id"), primary_key=True), Column("cle", String, primary_key=True),
    Column("empreinte", String, nullable=False), Column("reponse", JSON, nullable=False))
traces = Table("traces_pedagogiques", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", ForeignKey("dossiers.id"), nullable=False),
    Column("contenu", JSON, nullable=False), Column("date", String, nullable=False))

exports = Table("exports", metadata,
    Column("id", String, primary_key=True), Column("dossier_id", ForeignKey("dossiers.id"), nullable=False),
    Column("revision", Integer, nullable=False), Column("date", String, nullable=False),
    Column("snapshot", JSON, nullable=False), Column("manifest", JSON, nullable=False),
    Column("archive", LargeBinary, nullable=False), Column("sha256", String, nullable=False),
    CheckConstraint("revision >= 1"))

ROOT = Path(__file__).resolve().parents[2]


def default_url():
    path = ROOT / "data/atelier.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    return os.getenv("ATELIER_DATABASE_URL", "sqlite:///" + path.as_posix())


def make_engine(url):
    if not url.startswith("sqlite:///"):
        raise ValueError("Seule SQLite est qualifiée au palier A")
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 15})
    @event.listens_for(engine, "connect")
    def setup(dbapi, _):
        dbapi.isolation_level = None
        dbapi.execute("PRAGMA foreign_keys=ON")
        dbapi.execute("PRAGMA busy_timeout=15000")
    return engine


@contextmanager
def transaction(engine, *, write=False):
    with engine.connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
