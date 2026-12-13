import json
from pathlib import Path

from fastapi import APIRouter, Depends
from app.api.deps import require_permission
from app.models.user import User


router = APIRouter(prefix="/analytics", tags=["Research analytics"])


@router.get("/research")
def research_analytics(
    current_user: User = Depends(require_permission("analytics:read")),
):
    artifact_path = (
        Path(__file__).resolve().parents[4]
        / "results"
        / "grouped_model_summary.json"
    )
    try:
        metrics = json.loads(artifact_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        metrics = []
    if not isinstance(metrics, list):
        metrics = []

    return {
        "target": "readmit_30d",
        "prediction_horizon": "30d",
        "evaluation_population": (
            "Eligible diabetes encounters in the training partition; patient_nbr groups "
            "are kept separate across five StratifiedGroupKFold folds."
        ),
        "sample_count": None,
        "sample_count_note": "The grouped summary artifact does not persist an evaluation count.",
        "evaluation_protocol": "Five-fold patient-grouped out-of-fold evaluation",
        "models": metrics,
        "source_artifact": "results/grouped_model_summary.json",
        "artifact_linked_to_experiment": False,
        "clinical_validation": False,
        "available_horizons": ["30d"],
    }
