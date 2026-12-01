"""add role to users

Revision ID: 30cb5be3d398
Revises: 217ef2427db1
Create Date: 2026-12-01 13:25:21.032088

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '30cb5be3d398'
down_revision: Union[str, Sequence[str], None] = '217ef2427db1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("role", sa.String(20), nullable=False, server_default="customer"),
    )
    op.create_check_constraint(
        "ck_users_role",
        "users",
        "role IN ('customer', 'admin')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.drop_column("users", "role")