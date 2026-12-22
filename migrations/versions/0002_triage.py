"""Persist reported impact, rule-based priority and model suggestions."""
import sqlalchemy as sa
from alembic import op

revision = "0002_triage"
down_revision = "0001_support"


def upgrade():
    op.create_table("ticket_triage",
                    sa.Column("ticket_id", sa.String(36), sa.ForeignKey("tickets.id"), primary_key=True),
                    sa.Column("impact", sa.String(32), nullable=False),
                    sa.Column("priority", sa.String(16), nullable=False),
                    sa.Column("category", sa.String(64), nullable=False))
