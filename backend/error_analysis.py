
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)

# --------------------------------------------------
# 1. Configuration
# --------------------------------------------------

RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

PREDICTION_FILE = (
    RESULTS_DIR / "random_forest_test_predictions.csv"
)

THRESHOLD = 0.50

# --------------------------------------------------
# 2. Load saved predictions
# --------------------------------------------------

if not PREDICTION_FILE.exists():
    raise FileNotFoundError(
        f"Prediction file not found: {PREDICTION_FILE}"
    )

df = pd.read_csv(PREDICTION_FILE)

print("DATA SHAPE:", df.shape)
print("COLUMNS:", df.columns.tolist())

# --------------------------------------------------
# 3. Identify actual and predicted columns
# --------------------------------------------------

actual_candidates = [
    "actual",
    "y_true",
    "actual_readmission",
    "readmit_30d",
]

probability_candidates = [
    "probability",
    "probabilities",
    "readmission_probability",
    "predicted_probability",
    "y_prob",
]

prediction_candidates = [
    "predicted",
    "prediction",
    "y_pred",
    "predicted_class",
]

actual_col = next(
    (c for c in actual_candidates if c in df.columns),
    None,
)

prob_col = next(
    (c for c in probability_candidates if c in df.columns),
    None,
)

pred_col = next(
    (c for c in prediction_candidates if c in df.columns),
    None,
)

if actual_col is None:
    raise ValueError(
        "Actual target column not found. Check CSV columns."
    )

if prob_col is None and pred_col is None:
    raise ValueError(
        "Prediction or probability column not found."
    )

y_true = df[actual_col].astype(int)

if prob_col is not None:
    probabilities = df[prob_col].astype(float)
    y_pred = (probabilities >= THRESHOLD).astype(int)
else:
    y_pred = df[pred_col].astype(int)
    probabilities = None

# --------------------------------------------------
# --------------------------------------------------
# 4. Error classification
# --------------------------------------------------

df["actual"] = y_true
df["predicted"] = y_pred

df["error_type"] = np.select(
    [
        (y_true == 1) & (y_pred == 1),
        (y_true == 0) & (y_pred == 0),
        (y_true == 0) & (y_pred == 1),
        (y_true == 1) & (y_pred == 0),
    ],
    [
        "True Positive",
        "True Negative",
        "False Positive",
        "False Negative",
    ],
    default="Unknown"
)

print("\nERROR CLASSIFICATION")
print(df["error_type"].value_counts())


# --------------------------------------------------
# 5. Confusion matrix
# --------------------------------------------------

tn, fp, fn, tp = confusion_matrix(
    y_true,
    y_pred,
    labels=[0, 1],
).ravel()

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_true, y_pred))

print("\nERROR COUNTS")
print("True Positives :", tp)
print("True Negatives :", tn)
print("False Positives:", fp)
print("False Negatives:", fn)

# --------------------------------------------------
# 6. Performance metrics
# --------------------------------------------------

metrics = {
    "threshold": THRESHOLD,
    "accuracy": (tp + tn) / len(y_true),
    "precision": precision_score(
        y_true, y_pred, zero_division=0
    ),
    "recall": recall_score(
        y_true, y_pred, zero_division=0
    ),
    "f1_score": f1_score(
        y_true, y_pred, zero_division=0
    ),
    "false_positive_rate": (
        fp / (fp + tn) if (fp + tn) else 0
    ),
    "false_negative_rate": (
        fn / (fn + tp) if (fn + tp) else 0
    ),
}

print("\nPERFORMANCE METRICS")

for name, value in metrics.items():
    print(f"{name}: {value:.4f}")

print("\nCLASSIFICATION REPORT")

print(
    classification_report(
        y_true,
        y_pred,
        zero_division=0,
    )
)

# --------------------------------------------------
# 7. Extract incorrect predictions
# --------------------------------------------------

false_positives = df[
    df["error_type"] == "False Positive"
].copy()

false_negatives = df[
    df["error_type"] == "False Negative"
].copy()

false_positives.to_csv(
    RESULTS_DIR / "false_positives.csv",
    index=False,
)

false_negatives.to_csv(
    RESULTS_DIR / "false_negatives.csv",
    index=False,
)

print("\nINCORRECT PREDICTIONS")
print("False Positives:", len(false_positives))
print("False Negatives:", len(false_negatives))

# --------------------------------------------------
# 8. Error distribution
# --------------------------------------------------

error_counts = df["error_type"].value_counts()

print("\nERROR DISTRIBUTION")
print(error_counts)

plt.figure(figsize=(9, 5))

error_counts.plot(
    kind="bar",
    edgecolor="black",
)

plt.title("Random Forest Prediction Error Distribution")
plt.xlabel("Prediction Type")
plt.ylabel("Number of Patients")
plt.xticks(rotation=20)
plt.tight_layout()

plt.savefig(
    RESULTS_DIR / "error_distribution.png",
    dpi=300,
)

plt.close()

# --------------------------------------------------
# 9. Probability analysis
# --------------------------------------------------

if probabilities is not None:

    plt.figure(figsize=(9, 5))

    for label, name in [
        (0, "Not Readmitted"),
        (1, "Readmitted"),
    ]:

        plt.hist(
            probabilities[y_true == label],
            bins=30,
            alpha=0.5,
            label=name,
        )

    plt.axvline(
        THRESHOLD,
        linestyle="--",
        label="Decision Threshold",
    )

    plt.title("Predicted Probability Distribution")
    plt.xlabel("Readmission Probability")
    plt.ylabel("Number of Patients")
    plt.legend()
    plt.tight_layout()

    plt.savefig(
        RESULTS_DIR / "error_probability_distribution.png",
        dpi=300,
    )

    plt.close()

# --------------------------------------------------
# 10. Feature analysis of errors
# --------------------------------------------------

important_features = [
    "number_inpatient",
    "number_emergency",
    "number_outpatient",
    "time_in_hospital",
    "num_medications",
    "number_diagnoses",
    "age",
]

available_features = [
    feature
    for feature in important_features
    if feature in df.columns
]

if available_features:

    error_analysis = df.groupby(
        "error_type"
    )[available_features].mean()

    print("\nAVERAGE FEATURE VALUES BY ERROR TYPE")
    print(error_analysis.round(3))

    error_analysis.to_csv(
        RESULTS_DIR / "error_feature_analysis.csv"
    )

# --------------------------------------------------
# 11. Save complete error report
# --------------------------------------------------

df.to_csv(
    RESULTS_DIR / "complete_error_analysis.csv",
    index=False,
)

pd.DataFrame([metrics]).to_csv(
    RESULTS_DIR / "error_metrics.csv",
    index=False,
)

print("\nERROR ANALYSIS COMPLETED")

print("\nFILES SAVED:")

files = [
    "false_positives.csv",
    "false_negatives.csv",
    "error_distribution.png",
    "error_probability_distribution.png",
    "error_feature_analysis.csv",
    "complete_error_analysis.csv",
    "error_metrics.csv",
]

for file in files:
    path = RESULTS_DIR / file
    if path.exists():
        print(f"- {path}")
