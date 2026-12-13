import json
from pathlib import Path
import re
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_permission, user_has_permission
from app.database import get_db
from app.models.hospital import Hospital
from app.models.research import ResearchDataset, ResearchExperiment
from app.models.user import User
from app.schemas.research import (
    ResearchDatasetCreate,
    ResearchDatasetResponse,
    ResearchExperimentCreate,
    ResearchExperimentResponse,
)
from app.services.audit_service import create_audit_log


router = APIRouter(prefix="/research", tags=["Research workspace"])


def _is_platform_admin(db: Session, user: User) -> bool:
    return user_has_permission(db, user.id, "platform:manage")


def _dataset_for_user(
    db: Session, dataset_id: UUID, user: User, platform_admin: bool
) -> ResearchDataset:
    statement = select(ResearchDataset).where(ResearchDataset.id == dataset_id)
    if not platform_admin:
        statement = statement.where(ResearchDataset.hospital_id == user.hospital_id)
    dataset = db.scalar(statement)
    if dataset is None:
        raise HTTPException(status_code=404, detail="Research dataset not found")
    return dataset


def _experiment_for_user(
    db: Session, experiment_id: UUID, user: User, platform_admin: bool
) -> ResearchExperiment:
    statement = select(ResearchExperiment).where(
        ResearchExperiment.id == experiment_id
    )
    if not platform_admin:
        statement = statement.where(
            ResearchExperiment.hospital_id == user.hospital_id
        )
    experiment = db.scalar(statement)
    if experiment is None:
        raise HTTPException(status_code=404, detail="Research experiment not found")
    return experiment


@router.get("/summary")
def research_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    platform_admin = _is_platform_admin(db, current_user)
    dataset_filter = (
        [] if platform_admin else [ResearchDataset.hospital_id == current_user.hospital_id]
    )
    experiment_filter = (
        []
        if platform_admin
        else [ResearchExperiment.hospital_id == current_user.hospital_id]
    )
    dataset_count = db.scalar(
        select(func.count(ResearchDataset.id)).where(*dataset_filter)
    ) or 0
    experiment_count = db.scalar(
        select(func.count(ResearchExperiment.id)).where(*experiment_filter)
    ) or 0
    status_rows = db.execute(
        select(ResearchExperiment.status, func.count(ResearchExperiment.id))
        .where(*experiment_filter)
        .group_by(ResearchExperiment.status)
    ).all()

    reference_result = None
    artifact_path = Path(__file__).resolve().parents[4] / "results" / "grouped_model_summary.json"
    try:
        artifact_rows = json.loads(artifact_path.read_text(encoding="utf-8"))
        reference_result = next(
            (
                {
                    "model": row.get("model"),
                    "prediction_horizon": "30d",
                    "target": "readmit_30d",
                    "roc_auc": row.get("roc_auc"),
                    "pr_auc": row.get("pr_auc"),
                    "precision_at_050": row.get("precision_at_050"),
                    "recall_at_050": row.get("recall_at_050"),
                    "f1_at_050": row.get("f1_at_050"),
                    "evaluation_protocol": "Five-fold patient-grouped out-of-fold evaluation",
                    "linked_experiment_id": None,
                    "source_artifact": "results/grouped_model_summary.json",
                }
                for row in artifact_rows
                if row.get("model", "").lower() == "randomforest"
            ),
            None,
        )
    except (OSError, json.JSONDecodeError, TypeError, AttributeError):
        reference_result = None

    return {
        "research_context": {
            "dataset": "UCI Diabetes 130-US Hospitals for Years 1999–2008",
            "target": "readmit_30d",
            "patient_grouping_identifier": "patient_nbr",
            "research_horizons": ["7d", "30d"],
        },
        "registered_dataset_count": dataset_count,
        "registered_experiment_count": experiment_count,
        "experiments_by_status": {
            status_name: count for status_name, count in status_rows
        },
        "reference_result": reference_result,
        "reference_result_note": (
            "Research artifact only; it is not linked to a registered experiment or a clinical validation."
        ),
    }


@router.get("/datasets", response_model=list[ResearchDatasetResponse])
def list_research_datasets(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    statement = select(ResearchDataset).order_by(ResearchDataset.created_at.desc())
    if not _is_platform_admin(db, current_user):
        statement = statement.where(
            ResearchDataset.hospital_id == current_user.hospital_id
        )
    return db.scalars(statement).all()


@router.post(
    "/datasets",
    response_model=ResearchDatasetResponse,
    status_code=status.HTTP_201_CREATED,
)
def register_research_dataset(
    request: ResearchDatasetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("research:manage")),
):
    platform_admin = _is_platform_admin(db, current_user)
    hospital_id = request.hospital_id or current_user.hospital_id
    if not platform_admin and hospital_id != current_user.hospital_id:
        raise HTTPException(status_code=403, detail="Cannot register metadata for another hospital")
    if hospital_id is None:
        raise HTTPException(status_code=422, detail="Select a hospital for this dataset")
    hospital = db.get(Hospital, hospital_id)
    if hospital is None or not hospital.is_active:
        raise HTTPException(status_code=422, detail="Selected hospital does not exist or is inactive")
    duplicate = db.scalar(
        select(ResearchDataset.id).where(
            ResearchDataset.hospital_id == hospital_id,
            ResearchDataset.name == request.name.strip(),
            ResearchDataset.version == request.version.strip(),
        )
    )
    if duplicate:
        raise HTTPException(
            status_code=409,
            detail="A dataset with this name and version is already registered",
        )

    dataset = ResearchDataset(
        hospital_id=hospital_id,
        owner_user_id=current_user.id,
        name=request.name.strip(),
        source=request.source.strip(),
        version=request.version.strip(),
        checksum_sha256=request.checksum_sha256.lower(),
        record_count=request.record_count,
        feature_count=request.feature_count,
        target_definition=request.target_definition.strip(),
        patient_grouping_key=request.patient_grouping_key.strip(),
        quality_checks=[check.strip() for check in request.quality_checks],
        preprocessing_version=request.preprocessing_version.strip(),
        access_classification=request.access_classification,
        local_artifact_reference=request.local_artifact_reference.strip(),
    )
    try:
        db.add(dataset)
        db.flush()
        create_audit_log(
            db=db,
            action="RESEARCH_DATASET_REGISTERED",
            actor_user_id=current_user.id,
            hospital_id=current_user.hospital_id,
            resource_type="RESEARCH_DATASET",
            resource_id=str(dataset.id),
            details={"name": dataset.name, "version": dataset.version},
        )
        db.commit()
        db.refresh(dataset)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A dataset with this name and version is already registered",
        ) from exc
    except Exception:
        db.rollback()
        raise
    return dataset


@router.get("/datasets/{dataset_id}", response_model=ResearchDatasetResponse)
def get_research_dataset(
    dataset_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    return _dataset_for_user(
        db, dataset_id, current_user, _is_platform_admin(db, current_user)
    )


@router.post("/datasets/{dataset_id}/validate")
def validate_research_dataset_metadata(
    dataset_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("research:manage")),
):
    dataset = _dataset_for_user(
        db, dataset_id, current_user, _is_platform_admin(db, current_user)
    )
    checks = {
        "sha256_checksum_format": bool(
            re.fullmatch(r"[0-9a-f]{64}", dataset.checksum_sha256)
        ),
        "positive_record_and_feature_counts": (
            dataset.record_count > 0 and dataset.feature_count > 0
        ),
        "target_definition_present": bool(dataset.target_definition.strip()),
        "patient_grouping_key_present": bool(dataset.patient_grouping_key.strip()),
        "local_reference_only": dataset.local_artifact_reference.startswith("local://"),
    }
    result: dict[str, Any] = {
        "status": "PASSED" if all(checks.values()) else "FAILED",
        "checks": checks,
        "data_contents_inspected": False,
        "quality_check_notes_are_researcher_supplied": True,
    }
    if not all(checks.values()):
        raise HTTPException(
            status_code=422,
            detail={"message": "Research dataset metadata validation failed", "results": result},
        )

    if dataset.validation_status != "PASSED":
        dataset.validation_status = "PASSED"
        dataset.validation_results = result
        try:
            create_audit_log(
                db=db,
                action="RESEARCH_DATASET_METADATA_VALIDATED",
                actor_user_id=current_user.id,
                hospital_id=dataset.hospital_id,
                resource_type="RESEARCH_DATASET",
                resource_id=str(dataset.id),
                details={"validation_status": "PASSED"},
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
    return {"dataset_id": str(dataset.id), **(dataset.validation_results or result)}


def _experiment_dict(experiment: ResearchExperiment) -> dict[str, Any]:
    return {
        "id": experiment.id,
        "hospital_id": experiment.hospital_id,
        "owner_user_id": experiment.owner_user_id,
        "dataset_id": experiment.dataset_id,
        "name": experiment.name,
        "model_architecture": experiment.model_architecture,
        "prediction_horizon": experiment.prediction_horizon,
        "evaluation_protocol": experiment.evaluation_protocol,
        "configuration": experiment.configuration,
        "status": experiment.status,
        "metrics": experiment.metrics,
        "created_at": experiment.created_at,
        "updated_at": experiment.updated_at,
    }


@router.post(
    "/experiments",
    response_model=ResearchExperimentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_research_experiment_draft(
    request: ResearchExperimentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("research:manage")),
):
    platform_admin = _is_platform_admin(db, current_user)
    dataset = _dataset_for_user(db, request.dataset_id, current_user, platform_admin)
    if dataset.validation_status != "PASSED":
        raise HTTPException(
            status_code=409,
            detail="Dataset registration metadata must pass validation before creating an experiment",
        )
    if request.prediction_horizon == "30d" and "30" not in dataset.target_definition:
        raise HTTPException(
            status_code=422,
            detail="The selected dataset metadata does not identify a 30-day target",
        )
    if request.prediction_horizon == "7d" and "7" not in dataset.target_definition:
        raise HTTPException(
            status_code=422,
            detail="The selected dataset metadata does not identify a 7-day target",
        )
    if len(json.dumps(request.configuration, ensure_ascii=False)) > 50_000:
        raise HTTPException(status_code=413, detail="Experiment configuration is too large")

    experiment = ResearchExperiment(
        hospital_id=dataset.hospital_id,
        owner_user_id=current_user.id,
        dataset_id=dataset.id,
        name=request.name.strip(),
        model_architecture=request.model_architecture.strip(),
        prediction_horizon=request.prediction_horizon,
        evaluation_protocol=request.evaluation_protocol.strip(),
        configuration=request.configuration,
        status="DRAFT",
    )
    try:
        db.add(experiment)
        db.flush()
        create_audit_log(
            db=db,
            action="RESEARCH_EXPERIMENT_DRAFT_CREATED",
            actor_user_id=current_user.id,
            hospital_id=experiment.hospital_id,
            resource_type="RESEARCH_EXPERIMENT",
            resource_id=str(experiment.id),
            details={
                "name": experiment.name,
                "dataset_id": str(dataset.id),
                "prediction_horizon": experiment.prediction_horizon,
            },
        )
        db.commit()
        db.refresh(experiment)
    except Exception:
        db.rollback()
        raise
    return _experiment_dict(experiment)


@router.get("/experiments", response_model=list[ResearchExperimentResponse])
def list_research_experiments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    statement = select(ResearchExperiment).order_by(ResearchExperiment.created_at.desc())
    if not _is_platform_admin(db, current_user):
        statement = statement.where(
            ResearchExperiment.hospital_id == current_user.hospital_id
        )
    return db.scalars(statement).all()


@router.get(
    "/experiments/{experiment_id}", response_model=ResearchExperimentResponse
)
def get_research_experiment(
    experiment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    return _experiment_for_user(
        db,
        experiment_id,
        current_user,
        _is_platform_admin(db, current_user),
    )


@router.get("/experiments/{experiment_id}/metrics")
def get_research_experiment_metrics(
    experiment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("analytics:read")),
):
    experiment = _experiment_for_user(
        db,
        experiment_id,
        current_user,
        _is_platform_admin(db, current_user),
    )
    return {
        "experiment_id": str(experiment.id),
        "status": experiment.status,
        "metrics": experiment.metrics,
        "message": (
            None
            if experiment.metrics is not None
            else "No metrics have been recorded; this draft has not run."
        ),
    }


@router.post("/experiments/{experiment_id}/cancel")
def cancel_research_experiment(
    experiment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("research:manage")),
):
    experiment = _experiment_for_user(
        db,
        experiment_id,
        current_user,
        _is_platform_admin(db, current_user),
    )
    if experiment.status != "DRAFT":
        raise HTTPException(
            status_code=409,
            detail="Only draft experiments can be cancelled; no training executor is connected",
        )
    experiment.status = "CANCELLED"
    try:
        create_audit_log(
            db=db,
            action="RESEARCH_EXPERIMENT_CANCELLED",
            actor_user_id=current_user.id,
            hospital_id=experiment.hospital_id,
            resource_type="RESEARCH_EXPERIMENT",
            resource_id=str(experiment.id),
            details={"previous_status": "DRAFT"},
        )
        db.commit()
        db.refresh(experiment)
    except Exception:
        db.rollback()
        raise
    return _experiment_dict(experiment)
