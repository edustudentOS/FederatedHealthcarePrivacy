import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ResearchDataset(Base):
    __tablename__ = "research_datasets"
    __table_args__ = (
        UniqueConstraint(
            "hospital_id", "name", "version", name="uq_research_dataset_version"
        ),
        CheckConstraint("record_count > 0", name="ck_research_dataset_records_positive"),
        CheckConstraint("feature_count > 0", name="ck_research_dataset_features_positive"),
        CheckConstraint(
            "validation_status IN ('NOT_VALIDATED', 'PASSED')",
            name="ck_research_dataset_validation_status",
        ),
        Index("ix_research_datasets_hospital_created", "hospital_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    source: Mapped[str] = mapped_column(String(300), nullable=False)
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False)
    feature_count: Mapped[int] = mapped_column(Integer, nullable=False)
    target_definition: Mapped[str] = mapped_column(Text, nullable=False)
    patient_grouping_key: Mapped[str] = mapped_column(String(150), nullable=False)
    quality_checks: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    preprocessing_version: Mapped[str] = mapped_column(String(100), nullable=False)
    access_classification: Mapped[str] = mapped_column(String(40), nullable=False)
    local_artifact_reference: Mapped[str] = mapped_column(String(500), nullable=False)
    validation_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="NOT_VALIDATED"
    )
    validation_results: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )


class ResearchExperiment(Base):
    __tablename__ = "research_experiments"
    __table_args__ = (
        CheckConstraint(
            "status IN ('DRAFT', 'CANCELLED')",
            name="ck_research_experiment_status",
        ),
        CheckConstraint(
            "prediction_horizon IN ('7d', '30d')",
            name="ck_research_experiment_horizon",
        ),
        Index("ix_research_experiments_hospital_created", "hospital_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    hospital_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("hospitals.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("research_datasets.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    model_architecture: Mapped[str] = mapped_column(String(150), nullable=False)
    prediction_horizon: Mapped[str] = mapped_column(String(10), nullable=False)
    evaluation_protocol: Mapped[str] = mapped_column(Text, nullable=False)
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    metrics: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
