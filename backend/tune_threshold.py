
from pathlib import Path
import json

import numpy as np
import pandas as pd

from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
)

# Load training data only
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

# Patient-grouped validation split
cv = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=42,
)

train_idx, val_idx = next(cv.split(X, y, groups))

X_train = X.iloc[train_idx]
X_val = X.iloc[val_idx]
y_train = y.iloc[train_idx]
y_val = y.iloc[val_idx]

# Explicit feature classification
categorical_features = [
    "age", "gender", "race",
    "admission_type_id", "admission_source_id",
    "diag_1", "diag_2", "diag_3",
    "max_glu_serum", "A1Cresult",
    "diabetesMed", "change",
]

numerical_features = [
    "time_in_hospital", "num_lab_procedures",
    "num_procedures", "num_medications",
    "number_outpatient", "number_emergency",
    "number_inpatient", "number_diagnoses",
]

assert set(categorical_features + numerical_features) == set(X.columns)

# Preprocessing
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

# Model
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42,
    )),
])

print("Training on training fold...")
model.fit(X_train, y_train)

# Validation probabilities
probabilities = model.predict_proba(X_val)[:, 1]

# Search thresholds without touching test data
thresholds = np.arange(0.05, 0.96, 0.01)
results = []

for threshold in thresholds:
    predictions = (probabilities >= threshold).astype(int)

    precision = precision_score(
        y_val, predictions, zero_division=0
    )
    recall = recall_score(
        y_val, predictions, zero_division=0
    )
    f1 = f1_score(
        y_val, predictions, zero_division=0
    )

    results.append({
        "threshold": round(float(threshold), 2),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
    })

results_df = pd.DataFrame(results)

# Select threshold with maximum validation F1
best = results_df.loc[results_df["f1"].idxmax()]

best_threshold = float(best["threshold"])
best_predictions = (
    probabilities >= best_threshold
).astype(int)

print("\nBEST VALIDATION THRESHOLD")
print(f"Threshold: {best_threshold:.2f}")
print(f"Precision: {best['precision']:.4f}")
print(f"Recall:    {best['recall']:.4f}")
print(f"F1-score:  {best['f1']:.4f}")

print("\nVALIDATION ROC-AUC:",
      round(roc_auc_score(y_val, probabilities), 4))

print("VALIDATION PR-AUC:",
      round(average_precision_score(y_val, probabilities), 4))

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_val, best_predictions))

# Save threshold and validation metrics
Path("results").mkdir(exist_ok=True)

output = {
    "threshold": best_threshold,
    "validation_precision": float(best["precision"]),
    "validation_recall": float(best["recall"]),
    "validation_f1": float(best["f1"]),
    "validation_roc_auc": float(
        roc_auc_score(y_val, probabilities)
    ),
    "validation_pr_auc": float(
        average_precision_score(y_val, probabilities)
    ),
}

with open("results/readmission_threshold.json", "w") as f:
    json.dump(output, f, indent=4)

results_df.to_csv(
    "results/threshold_search.csv",
    index=False,
)

print("\nThreshold and validation results saved.")


print("\nTHRESHOLD COMPARISON")


# Evaluate a few thresholds for comparison 

for threshold in [0.30, 0.40, 0.50, 0.55, 0.57, 0.60, 0.70]:
    predictions = (probabilities >= threshold).astype(int)

    precision = precision_score(
        y_val, predictions, zero_division=0
    )
    recall = recall_score(
        y_val, predictions, zero_division=0
    )
    f1 = f1_score(
        y_val, predictions, zero_division=0
    )

    print(
        f"Threshold={threshold:.2f} | "
        f"Precision={precision:.4f} | "
        f"Recall={recall:.4f} | "
        f"F1={f1:.4f}"
    )
