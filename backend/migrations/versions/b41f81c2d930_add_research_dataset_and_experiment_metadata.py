"""add research dataset and experiment metadata

Revision ID: b41f81c2d930
Revises: 00ea7ea1735e
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "b41f81c2d930"
down_revision: Union[str, Sequence[str], None] = "00ea7ea1735e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "research_datasets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hospital_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("source", sa.String(length=300), nullable=False),
        sa.Column("version", sa.String(length=100), nullable=False),
        sa.Column("checksum_sha256", sa.String(length=64), nullable=False),
        sa.Column("record_count", sa.Integer(), nullable=False),
        sa.Column("feature_count", sa.Integer(), nullable=False),
        sa.Column("target_definition", sa.Text(), nullable=False),
        sa.Column("patient_grouping_key", sa.String(length=150), nullable=False),
        sa.Column("quality_checks", sa.JSON(), nullable=False),
        sa.Column("preprocessing_version", sa.String(length=100), nullable=False),
        sa.Column("access_classification", sa.String(length=40), nullable=False),
        sa.Column("local_artifact_reference", sa.String(length=500), nullable=False),
        sa.Column("validation_status", sa.String(length=20), nullable=False),
        sa.Column("validation_results", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("record_count > 0", name="ck_research_dataset_records_positive"),
        sa.CheckConstraint("feature_count > 0", name="ck_research_dataset_features_positive"),
        sa.CheckConstraint(
            "validation_status IN ('NOT_VALIDATED', 'PASSED')",
            name="ck_research_dataset_validation_status",
        ),
        sa.ForeignKeyConstraint(["hospital_id"], ["hospitals.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("hospital_id", "name", "version", name="uq_research_dataset_version"),
    )
    op.create_index("ix_research_datasets_hospital_id", "research_datasets", ["hospital_id"])
    op.create_index("ix_research_datasets_owner_user_id", "research_datasets", ["owner_user_id"])
    op.create_index("ix_research_datasets_hospital_created", "research_datasets", ["hospital_id", "created_at"])

    op.create_table(
        "research_experiments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("hospital_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=True),
        sa.Column("dataset_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("model_architecture", sa.String(length=150), nullable=False),
        sa.Column("prediction_horizon", sa.String(length=10), nullable=False),
        sa.Column("evaluation_protocol", sa.Text(), nullable=False),
        sa.Column("configuration", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("metrics", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'CANCELLED')", name="ck_research_experiment_status"
        ),
        sa.CheckConstraint(
            "prediction_horizon IN ('7d', '30d')", name="ck_research_experiment_horizon"
        ),
        sa.ForeignKeyConstraint(["hospital_id"], ["hospitals.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["owner_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["dataset_id"], ["research_datasets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_research_experiments_hospital_id", "research_experiments", ["hospital_id"])
    op.create_index("ix_research_experiments_owner_user_id", "research_experiments", ["owner_user_id"])
    op.create_index("ix_research_experiments_dataset_id", "research_experiments", ["dataset_id"])
    op.create_index("ix_research_experiments_hospital_created", "research_experiments", ["hospital_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_research_experiments_hospital_created", table_name="research_experiments")
    op.drop_index("ix_research_experiments_dataset_id", table_name="research_experiments")
    op.drop_index("ix_research_experiments_owner_user_id", table_name="research_experiments")
    op.drop_index("ix_research_experiments_hospital_id", table_name="research_experiments")
    op.drop_table("research_experiments")
    op.drop_index("ix_research_datasets_hospital_created", table_name="research_datasets")
    op.drop_index("ix_research_datasets_owner_user_id", table_name="research_datasets")
    op.drop_index("ix_research_datasets_hospital_id", table_name="research_datasets")
    op.drop_table("research_datasets")
