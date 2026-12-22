"""Record bounded tool metadata, never raw prompts or credentials."""
import sqlalchemy as sa
from alembic import op

revision = "0003_tools"
down_revision = "0002_triage"


def upgrade():
    op.create_table("tool_runs", sa.Column("id", sa.Integer, primary_key=True),
                    sa.Column("owner", sa.String(36), sa.ForeignKey("accounts.id"), nullable=False, index=True),
                    sa.Column("tool", sa.String(40), nullable=False),
                    sa.Column("outcome", sa.String(24), nullable=False),
                    sa.Column("elapsed_ms", sa.Float, nullable=False),
                    sa.Column("created", sa.DateTime(timezone=True), nullable=False))
