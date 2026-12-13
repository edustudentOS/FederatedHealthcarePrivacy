
"""protect audit logs from updates and deletes

Revision ID: 00ea7ea1735e
Revises: e580da511017
"""

from typing import Sequence, Union

from alembic import op


revision: str = "00ea7ea1735e"
down_revision: Union[str, Sequence[str], None] = "e580da511017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION prevent_audit_log_modification()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION
                'Audit logs are immutable. UPDATE and DELETE are prohibited.';
        END;
        $$ LANGUAGE plpgsql;
    """)

    op.execute("""
        CREATE TRIGGER trg_audit_logs_immutable
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW
        EXECUTE FUNCTION prevent_audit_log_modification();
    """)


def downgrade() -> None:
    op.execute("""
        DROP TRIGGER IF EXISTS trg_audit_logs_immutable
        ON audit_logs;
    """)

    op.execute("""
        DROP FUNCTION IF EXISTS prevent_audit_log_modification();
    """)
