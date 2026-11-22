
from pathlib import Path
import json

import pandas as pd
import matplotlib.pyplot as plt

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    roc_auc_score,
)
from sklearn.dummy import DummyClassifier


# Project paths
BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent
RESULTS_DIR = PROJECT_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_PATH = BASE_DIR / "clients" / "hospital_1.csv"
TEST_PATH = BASE_DIR / "test_data.csv"

# Load one hospital's data for the initial baseline
train_df = pd.read_csv(TRAIN_PATH)
test_df = pd.read_csv(TEST_PATH)

X_train = train_df.drop(columns=["target"])
y_train = train_df["target"]

X_test = test_df.drop(columns=["target"])
y_test = test_df["target"]

# Train the baseline model
model = LogisticRegression(max_iter=2000)
model.fit(X_train, y_train)

# Generate predictions
y_pred = model.predict(X_test)
y_prob = model.predict_proba(X_test)[:, 1]

# Calculate evaluation metrics
metrics = {
    "model": "Logistic Regression",
    "training_data": "Hospital 1 only",
    "accuracy": float(accuracy_score(y_test, y_pred)),
    "precision": float(precision_score(y_test, y_pred, zero_division=0)),
    "recall": float(recall_score(y_test, y_pred, zero_division=0)),
    "f1_score": float(f1_score(y_test, y_pred, zero_division=0)),
    "roc_auc": float(roc_auc_score(y_test, y_prob)),
}

# Save metrics
metrics_path = RESULTS_DIR / "baseline_metrics.json"
with open(metrics_path, "w", encoding="utf-8") as file:
    json.dump(metrics, file, indent=4)

# Save the detailed classification report
report = classification_report(
    y_test, y_pred, zero_division=0
)
report_path = RESULTS_DIR / "baseline_report.txt"
report_path.write_text(report, encoding="utf-8")

# Save the confusion matrix image
cm = confusion_matrix(y_test, y_pred)
fig, ax = plt.subplots()
display = ax.imshow(cm)
ax.set_title("Baseline Logistic Regression")
ax.set_xlabel("Predicted label")
ax.set_ylabel("Actual label")
ax.set_xticks([0, 1], labels=["At/below median", "Above median"])
ax.set_yticks([0, 1], labels=["At/below median", "Above median"])

for i in range(2):
    for j in range(2):
        ax.text(j, i, str(cm[i, j]), ha="center", va="center")

fig.colorbar(display, ax=ax)
fig.tight_layout()
fig.savefig(RESULTS_DIR / "baseline_confusion_matrix.png", dpi=150)
plt.close(fig)

print("\nBASELINE MODEL RESULTS")
print("-" * 35)
for name, value in metrics.items():
    if isinstance(value, float):
        print(f"{name}: {value:.4f}")
    else:
        print(f"{name}: {value}")

print("\nClassification report:")
print(report)
print(f"Metrics saved to: {metrics_path}")
print(f"Confusion matrix saved to: {RESULTS_DIR / 'baseline_confusion_matrix.png'}")
