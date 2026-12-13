"""grant API runtime access to research metadata tables

Revision ID: d29a73f4c801
Revises: b41f81c2d930
"""

from typing import Sequence, Union

from alembic import op

from app.core.config import settings


revision: str = "d29a73f4c801"
down_revision: Union[str, Sequence[str], None] = "b41f81c2d930"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _runtime_role() -> str:
    return op.get_bind().dialect.identifier_preparer.quote(settings.DB_USER)


def upgrade() -> None:
    role = _runtime_role()
    op.execute(
        f"GRANT SELECT, INSERT ON TABLE research_datasets, research_experiments TO {role}"
    )
    op.execute(
        f"GRANT UPDATE (validation_status, validation_results) ON TABLE research_datasets TO {role}"
    )
    op.execute(
        f"GRANT UPDATE (status, updated_at) ON TABLE research_experiments TO {role}"
    )


def downgrade() -> None:
    role = _runtime_role()
    op.execute(
        f"REVOKE SELECT, INSERT ON TABLE research_datasets, research_experiments FROM {role}"
    )
    op.execute(
        f"REVOKE UPDATE (validation_status, validation_results) ON TABLE research_datasets FROM {role}"
    )
    op.execute(
        f"REVOKE UPDATE (status, updated_at) ON TABLE research_experiments FROM {role}"
    )
