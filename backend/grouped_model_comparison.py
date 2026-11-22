
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)


# --------------------------------------------------
# 1. Load training data only
# --------------------------------------------------

train = pd.read_csv("data/processed/train_readmission.csv")

TARGET = "readmit_30d"
GROUP = "patient_nbr"

X = train.drop(columns=[
    "encounter_id",
    "patient_nbr",
    TARGET,
])

y = train[TARGET].astype(int)
groups = train[GROUP]

print("DATA SHAPE:", X.shape)
print("UNIQUE PATIENTS:", groups.nunique())
print("POSITIVE RATE:", round(y.mean(), 4))


# --------------------------------------------------
# 2. Define features
# --------------------------------------------------

categorical_features = [
    "age", "gender", "race",
    "admission_type_id", "admission_source_id",
    "diag_1", "diag_2", "diag_3",
    "max_glu_serum", "A1Cresult",
    "diabetesMed", "change",
]

numerical_features = [
    "time_in_hospital",
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "number_diagnoses",
]

assert set(categorical_features + numerical_features) == set(X.columns), (
    "Feature list does not match the dataset columns."
)


# --------------------------------------------------
# 3. Preprocessing
# --------------------------------------------------

numeric_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
])

categorical_pipeline = Pipeline([
    ("imputer", SimpleImputer(strategy="most_frequent")),
    ("encoder", OneHotEncoder(handle_unknown="ignore")),
])

preprocessor = ColumnTransformer([
    ("numeric", numeric_pipeline, numerical_features),
    ("categorical", categorical_pipeline, categorical_features),
])


# --------------------------------------------------
# 4. Candidate models
# --------------------------------------------------

models = {
    "LogisticRegression": LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42,
    ),

    "RandomForest": RandomForestClassifier(
        n_estimators=300,
        max_depth=15,
        min_samples_leaf=10,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    ),
}


# --------------------------------------------------
# 5. Five-fold patient-grouped OOF predictions
# --------------------------------------------------

cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

all_oof = {}
fold_results = []

for model_name, classifier in models.items():

    print(f"\nRunning: {model_name}")

    oof_probabilities = np.full(len(X), np.nan)

    for fold, (train_idx, val_idx) in enumerate(
        cv.split(X, y, groups), start=1
    ):

        X_train = X.iloc[train_idx]
        X_val = X.iloc[val_idx]

        y_train = y.iloc[train_idx]
        y_val = y.iloc[val_idx]

        train_groups = set(groups.iloc[train_idx])
        val_groups = set(groups.iloc[val_idx])

        assert train_groups.isdisjoint(val_groups), (
            f"Patient overlap in fold {fold}"
        )

        pipeline = Pipeline([
            ("preprocessor", clone(preprocessor)),
            ("classifier", clone(classifier)),
        ])

        pipeline.fit(X_train, y_train)

        probabilities = pipeline.predict_proba(X_val)[:, 1]

        oof_probabilities[val_idx] = probabilities

        fold_results.append({
            "model": model_name,
            "fold": fold,
            "train_rows": len(train_idx),
            "validation_rows": len(val_idx),
            "train_patients": len(train_groups),
            "validation_patients": len(val_groups),
            "precision_at_0.50": precision_score(
                y_val, probabilities >= 0.50,
                zero_division=0
            ),
            "recall_at_0.50": recall_score(
                y_val, probabilities >= 0.50,
                zero_division=0
            ),
            "f1_at_0.50": f1_score(
                y_val, probabilities >= 0.50,
                zero_division=0
            ),
        })

        print(
            f"Fold {fold}/5 completed | "
            f"Train: {len(train_idx)} | "
            f"Validation: {len(val_idx)}"
        )

    assert not np.isnan(oof_probabilities).any()

    all_oof[model_name] = oof_probabilities


# --------------------------------------------------
# 6. Evaluate OOF predictions and select thresholds
# --------------------------------------------------

thresholds = np.arange(0.10, 0.91, 0.01)

summary = []
threshold_results = []

for model_name, probabilities in all_oof.items():

    best_threshold = 0.50
    best_f1 = -1.0

    for threshold in thresholds:

        predictions = (probabilities >= threshold).astype(int)

        precision = precision_score(
            y, predictions, zero_division=0
        )
        recall = recall_score(
            y, predictions, zero_division=0
        )
        f1 = f1_score(
            y, predictions, zero_division=0
        )

        threshold_results.append({
            "model": model_name,
            "threshold": float(threshold),
            "precision": float(precision),
            "recall": float(recall),
            "f1": float(f1),
        })

        if f1 > best_f1:
            best_f1 = float(f1)
            best_threshold = float(threshold)

    predictions_050 = (probabilities >= 0.50).astype(int)
    best_predictions = (
        probabilities >= best_threshold
    ).astype(int)

    summary.append({
        "model": model_name,
        "roc_auc": float(roc_auc_score(y, probabilities)),
        "pr_auc": float(average_precision_score(y, probabilities)),

        "precision_at_050": float(
            precision_score(y, predictions_050, zero_division=0)
        ),
        "recall_at_050": float(
            recall_score(y, predictions_050, zero_division=0)
        ),
        "f1_at_050": float(
            f1_score(y, predictions_050, zero_division=0)
        ),

        "best_threshold": best_threshold,
        "best_precision": float(
            precision_score(y, best_predictions, zero_division=0)
        ),
        "best_recall": float(
            recall_score(y, best_predictions, zero_division=0)
        ),
        "best_f1": best_f1,
    })

    print(f"\n{model_name}")
    print("Selected threshold:", round(best_threshold, 2))
    print("OOF threshold-selection F1:", round(best_f1, 4))
    print("OOF ROC-AUC:", round(
        roc_auc_score(y, probabilities), 4
    ))
    print("OOF PR-AUC:", round(
        average_precision_score(y, probabilities), 4
    ))
    print("OOF confusion matrix:")
    print(confusion_matrix(y, best_predictions))

    
# --------------------------------------------------
# 7. Save results
# --------------------------------------------------

results_dir = Path("results")
results_dir.mkdir(exist_ok=True)

summary_df = pd.DataFrame(summary)
fold_df = pd.DataFrame(fold_results)
threshold_df = pd.DataFrame(threshold_results)

summary_df.to_csv(
    results_dir / "grouped_model_summary.csv",
    index=False,
)

fold_df.to_csv(
    results_dir / "grouped_fold_metrics.csv",
    index=False,
)

threshold_df.to_csv(
    results_dir / "grouped_threshold_search.csv",
    index=False,
)

oof_df = pd.DataFrame({
    "actual": y.to_numpy(),
    "patient_nbr": groups.to_numpy(),
    **all_oof,
})

oof_df.to_csv(
    results_dir / "grouped_oof_predictions.csv",
    index=False,
)

with open(
    results_dir / "grouped_model_summary.json", "w"
) as f:
    json.dump(summary, f, indent=4)

print("\nFINAL MODEL COMPARISON")
print(summary_df.to_string(index=False))

print("\nAll grouped cross-validation results saved.")
