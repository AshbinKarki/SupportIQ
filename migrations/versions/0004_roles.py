"""Optional operations analyst role; all new sessions remain requesters."""
import sqlalchemy as sa
from alembic import op

revision = "0004_roles"
down_revision = "0003_tools"


def upgrade():
    op.create_table("account_roles", sa.Column("owner", sa.String(36), sa.ForeignKey("accounts.id"),
                                              primary_key=True),
                    sa.Column("role", sa.String(32), primary_key=True),
                    sa.CheckConstraint("role IN ('operations_analyst')", name="known_role"))
