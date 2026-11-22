
from pathlib import Path
import json

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    classification_report,
)

# Project paths
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
CLIENT_DIR = BASE_DIR / "clients"
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Load training data from all three simulated hospitals
hospital_datasets = []

for hospital_id in range(1, 4):
    file_path = CLIENT_DIR / f"hospital_{hospital_id}.csv"
    hospital_df = pd.read_csv(file_path)
    hospital_datasets.append(hospital_df)
    print(f"Loaded Hospital {hospital_id}: {len(hospital_df)} rows")

# Combine training datasets for the centralized baseline
combined_df = pd.concat(hospital_datasets, ignore_index=True)

X_train = combined_df.drop(columns=["target"])
y_train = combined_df["target"]

# Use the same held-out test set as the local baseline
test_df = pd.read_csv(BASE_DIR / "test_data.csv")
X_test = test_df.drop(columns=["target"])
y_test = test_df["target"]

# Train centralized model
model = LogisticRegression(max_iter=2000)
model.fit(X_train, y_train)

# Evaluate model
y_pred = model.predict(X_test)
y_prob = model.predict_proba(X_test)[:, 1]

metrics = {
    "model": "Centralized Logistic Regression",
    "training_data": "Combined data from Hospitals 1, 2, and 3",
    "training_samples": int(len(combined_df)),
    "test_samples": int(len(test_df)),
    "accuracy": float(accuracy_score(y_test, y_pred)),
    "precision": float(
        precision_score(y_test, y_pred, zero_division=0)
    ),
    "recall": float(
        recall_score(y_test, y_pred, zero_division=0)
    ),
    "f1_score": float(
        f1_score(y_test, y_pred, zero_division=0)
    ),
    "roc_auc": float(roc_auc_score(y_test, y_prob)),
}

# Save metrics and classification report
metrics_path = RESULTS_DIR / "centralized_metrics.json"
with open(metrics_path, "w", encoding="utf-8") as file:
    json.dump(metrics, file, indent=4)

report = classification_report(y_test, y_pred, zero_division=0)
report_path = RESULTS_DIR / "centralized_report.txt"
report_path.write_text(report, encoding="utf-8")

print("\nCENTRALIZED MODEL RESULTS")
print("-" * 35)

for name, value in metrics.items():
    if isinstance(value, float):
        print(f"{name}: {value:.4f}")
    else:
        print(f"{name}: {value}")

print("\nClassification report:")
print(report)
print(f"Metrics saved to: {metrics_path}")
