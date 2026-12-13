"""add role scope

Revision ID: 841a5976095c
Revises: a362123a1ea6
Create Date: 2026-11-22 23:01:58.275188

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '841a5976095c'
down_revision: Union[str, Sequence[str], None] = 'a362123a1ea6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "roles",
        sa.Column(
            "scope",
            sa.String(length=20),
            nullable=False,
            server_default="hospital",
        ),
    )

    op.create_check_constraint(
        "ck_roles_scope",
        "roles",
        "scope IN ('platform', 'hospital')",
    )

    op.alter_column(
        "roles",
        "scope",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_roles_scope",
        "roles",
        type_="check",
    )

    op.drop_column("roles", "scope")