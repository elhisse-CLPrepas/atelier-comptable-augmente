"""Instantanés et archives atomiques, sans incrément de révision métier."""
from alembic import op
import sqlalchemy as sa
revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("exports", sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dossier_id", sa.String(), sa.ForeignKey("dossiers.id"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False), sa.Column("date", sa.String(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False), sa.Column("manifest", sa.JSON(), nullable=False),
        sa.Column("archive", sa.LargeBinary(), nullable=False), sa.Column("sha256", sa.String(), nullable=False),
        sa.CheckConstraint("revision >= 1"))


def downgrade():
    op.drop_table("exports")
