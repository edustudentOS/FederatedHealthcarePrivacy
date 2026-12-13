from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResearchDatasetCreate(BaseModel):
    hospital_id: UUID | None = None
    name: str = Field(min_length=2, max_length=200)
    source: str = Field(min_length=2, max_length=300)
    version: str = Field(min_length=1, max_length=100)
    checksum_sha256: str = Field(pattern=r"^[0-9a-fA-F]{64}$")
    record_count: int = Field(gt=0)
    feature_count: int = Field(gt=0)
    target_definition: str = Field(min_length=2, max_length=2000)
    patient_grouping_key: str = Field(min_length=1, max_length=150)
    quality_checks: list[str] = Field(default_factory=list, max_length=30)
    preprocessing_version: str = Field(min_length=1, max_length=100)
    access_classification: Literal["public", "deidentified", "restricted", "synthetic"]
    local_artifact_reference: str = Field(
        min_length=9,
        max_length=500,
        pattern=r"^local://[^\s]+$",
    )


class ResearchDatasetResponse(BaseModel):
    id: UUID
    hospital_id: UUID
    owner_user_id: UUID | None
    name: str
    source: str
    version: str
    checksum_sha256: str
    record_count: int
    feature_count: int
    target_definition: str
    patient_grouping_key: str
    quality_checks: list[str]
    preprocessing_version: str
    access_classification: str
    local_artifact_reference: str
    validation_status: str
    validation_results: dict[str, Any] | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ResearchExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    dataset_id: UUID
    model_architecture: str = Field(min_length=2, max_length=150)
    prediction_horizon: Literal["7d", "30d"]
    evaluation_protocol: str = Field(min_length=2, max_length=3000)
    configuration: dict[str, Any] = Field(default_factory=dict)

    @field_validator("configuration")
    @classmethod
    def reject_patient_data_fields(cls, value: dict[str, Any]) -> dict[str, Any]:
        prohibited = (
            "patient",
            "raw_record",
            "raw_data",
            "record",
            "row_data",
            "medical_record_number",
            "mrn",
            "date_of_birth",
            "email",
            "phone",
            "address",
        )

        def inspect(item: Any) -> None:
            if isinstance(item, dict):
                for key, nested in item.items():
                    normalized = str(key).lower()
                    if any(term in normalized for term in prohibited):
                        raise ValueError(
                            "Experiment configuration must contain parameters only, not patient-level data"
                        )
                    inspect(nested)
            elif isinstance(item, list):
                for nested in item:
                    inspect(nested)

        inspect(value)
        return value


class ResearchExperimentResponse(BaseModel):
    id: UUID
    hospital_id: UUID
    owner_user_id: UUID | None
    dataset_id: UUID
    name: str
    model_architecture: str
    prediction_horizon: str
    evaluation_protocol: str
    configuration: dict[str, Any]
    status: str
    metrics: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
