"""Schéma initial A2, définition figée indépendante des modèles futurs."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("dossiers", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("titre", sa.String(), nullable=False), sa.Column("date_situation", sa.String(), nullable=False),
        sa.Column("devise", sa.String(), nullable=False), sa.Column("processing_mode", sa.String(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False), sa.CheckConstraint("revision >= 1"), sa.CheckConstraint("devise = 'MAD'"))
    op.create_table("sources", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False), sa.Column("contenu", sa.JSON(), nullable=False),
        sa.UniqueConstraint("id", "dossier_id"))
    op.create_table("enregistrements", sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), primary_key=True),
        sa.Column("rid", sa.String(), primary_key=True), sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("type", sa.String(), nullable=False), sa.Column("source_id", sa.String(), nullable=False),
        sa.Column("contenu", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["source_id","dossier_id"], ["sources.id","sources.dossier_id"]),
        sa.CheckConstraint("revision >= 1"), sa.CheckConstraint("type IN ('facture','paiement')"))
    op.create_table("decisions", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), nullable=False), sa.Column("rid", sa.String(), nullable=False),
        sa.Column("record_revision", sa.Integer(), nullable=False), sa.Column("etat", sa.String(), nullable=False),
        sa.Column("contenu", sa.JSON(), nullable=False), sa.Column("controles", sa.JSON(), nullable=False), sa.Column("date", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["dossier_id","rid","record_revision"], ["enregistrements.dossier_id","enregistrements.rid","enregistrements.revision"]),
        sa.CheckConstraint("etat IN ('active','a_revoir','remplacee')"))
    op.create_table("affectations", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), nullable=False), sa.Column("piece_id", sa.String(), nullable=False),
        sa.Column("facture_revision", sa.Integer(), nullable=False), sa.Column("mouvement_id", sa.String(), nullable=False),
        sa.Column("paiement_revision", sa.Integer(), nullable=False), sa.Column("etat", sa.String(), nullable=False),
        sa.Column("contenu", sa.JSON(), nullable=False), sa.Column("date", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(["dossier_id","piece_id","facture_revision"], ["enregistrements.dossier_id","enregistrements.rid","enregistrements.revision"]),
        sa.ForeignKeyConstraint(["dossier_id","mouvement_id","paiement_revision"], ["enregistrements.dossier_id","enregistrements.rid","enregistrements.revision"]),
        sa.CheckConstraint("etat IN ('active','a_revoir','revoquee')"))
    op.create_table("evenements_audit", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False), sa.Column("action", sa.String(), nullable=False),
        sa.Column("acteur", sa.String(), nullable=False), sa.Column("motif", sa.String(), nullable=False),
        sa.Column("date", sa.String(), nullable=False), sa.Column("avant", sa.JSON()), sa.Column("apres", sa.JSON()))
    op.create_table("commandes", sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), primary_key=True),
        sa.Column("cle", sa.String(), primary_key=True), sa.Column("empreinte", sa.String(), nullable=False), sa.Column("reponse", sa.JSON(), nullable=False))
    op.create_table("traces_pedagogiques", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), nullable=False),
        sa.Column("contenu", sa.JSON(), nullable=False), sa.Column("date", sa.String(), nullable=False))


def downgrade():
    for name in ["traces_pedagogiques", "commandes", "evenements_audit", "affectations", "decisions", "enregistrements", "sources", "dossiers"]:
        op.drop_table(name)
