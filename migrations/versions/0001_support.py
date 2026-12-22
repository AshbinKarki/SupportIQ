"""Adopt the original unversioned local schema, or create it on a fresh database."""
import sqlalchemy as sa
from alembic import op
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

revision = "0001_support"
down_revision = None


def upgrade():
    meta = sa.MetaData()
    sa.Table("accounts", meta, sa.Column("id", sa.String(36), primary_key=True),
             sa.Column("token_hash", sa.String(64), nullable=False, unique=True))
    sa.Table("tickets", meta, sa.Column("id", sa.String(36), primary_key=True),
             sa.Column("owner", sa.ForeignKey("accounts.id"), nullable=False, index=True),
             sa.Column("request_id", sa.String(80), nullable=False),
             sa.Column("subject", sa.String(240), nullable=False),
             sa.Column("status", sa.String(20), nullable=False), sa.UniqueConstraint("owner", "request_id"))
    sa.Table("ticket_events", meta, sa.Column("id", sa.Integer, primary_key=True),
             sa.Column("ticket_id", sa.ForeignKey("tickets.id"), nullable=False, index=True),
             sa.Column("description", sa.Text, nullable=False), sa.Column("created", sa.DateTime(timezone=True)))
    sa.Table("chat_turns", meta, sa.Column("id", sa.Integer, primary_key=True),
             sa.Column("owner", sa.ForeignKey("accounts.id"), nullable=False, index=True),
             sa.Column("request_id", sa.String(80), nullable=False),
             sa.Column("result", sa.JSON, nullable=False), sa.UniqueConstraint("owner", "request_id"))
    sa.Table("escalations", meta, sa.Column("ticket_id", sa.ForeignKey("tickets.id"), primary_key=True),
             sa.Column("team", sa.String(64), nullable=False), sa.Column("state", sa.String(16), nullable=False))
    conn = op.get_bind()
    meta.create_all(conn, checkfirst=True)
    def include(obj, name, kind, reflected, other):
        return kind != "table" or name in meta.tables
    ctx = MigrationContext.configure(conn, opts={"include_object": include})
    if compare_metadata(ctx, meta):
        raise RuntimeError("Existing ticket database schema differs from SupportIQ baseline")
