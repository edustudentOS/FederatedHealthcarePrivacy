
from pathlib import Path
import json
import joblib

import numpy as np
import pandas as pd

from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    classification_report,
)

# --------------------------------------------------
# 1. Load data
# --------------------------------------------------

train = pd.read_csv("data/processed/train_readmission.csv")
test = pd.read_csv("data/processed/test_readmission.csv")

TARGET = "readmit_30d"
GROUP = "patient_nbr"
THRESHOLD = 0.50

print("TRAIN SHAPE:", train.shape)
print("TEST SHAPE:", test.shape)

# Verify patient separation
assert set(train[GROUP]).isdisjoint(set(test[GROUP])), (
    "ERROR: Patient overlap detected!"
)

print("Patient separation: VERIFIED")

# --------------------------------------------------
# 2. Prepare features
# --------------------------------------------------

drop_columns = ["encounter_id", GROUP, TARGET]

X_train = train.drop(columns=drop_columns)
y_train = train[TARGET].astype(int)

X_test = test.drop(columns=drop_columns)
y_test = test[TARGET].astype(int)

assert list(X_train.columns) == list(X_test.columns)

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

assert set(categorical_features + numerical_features) == set(X_train.columns)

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
# 4. Final Random Forest model
# --------------------------------------------------

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", RandomForestClassifier(
        n_estimators=300,
        max_depth=15,
        min_samples_leaf=10,
        class_weight="balanced_subsample",
        random_state=42,
        n_jobs=-1,
    )),
])

# --------------------------------------------------
# 5. Train on complete training dataset
# --------------------------------------------------

print("\nTraining final Random Forest model...")

model.fit(X_train, y_train)

print("Training completed.")

# --------------------------------------------------
# 6. Test prediction
# --------------------------------------------------

probabilities = model.predict_proba(X_test)[:, 1]

predictions = (
    probabilities >= THRESHOLD
).astype(int)

# --------------------------------------------------
# 7. Final test metrics
# --------------------------------------------------

accuracy = accuracy_score(y_test, predictions)

precision = precision_score(
    y_test, predictions, zero_division=0
)

recall = recall_score(
    y_test, predictions, zero_division=0
)

f1 = f1_score(
    y_test, predictions, zero_division=0
)

roc_auc = roc_auc_score(y_test, probabilities)

pr_auc = average_precision_score(y_test, probabilities)

cm = confusion_matrix(y_test, predictions)

print("\nFINAL RANDOM FOREST TEST RESULTS")

print(f"Threshold: {THRESHOLD:.4f}")
print(f"Accuracy:  {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1-score:  {f1:.4f}")
print(f"ROC-AUC:   {roc_auc:.4f}")
print(f"PR-AUC:    {pr_auc:.4f}")

print("\nCLASSIFICATION REPORT")
print(classification_report(
    y_test,
    predictions,
    zero_division=0
))

print("\nCONFUSION MATRIX")
print(cm)

# --------------------------------------------------
# 8. Save results
# --------------------------------------------------

results_dir = Path("results")
results_dir.mkdir(exist_ok=True)

results = {
    "model": "RandomForest",
    "threshold": THRESHOLD,
    "accuracy": float(accuracy),
    "precision": float(precision),
    "recall": float(recall),
    "f1_score": float(f1),
    "roc_auc": float(roc_auc),
    "pr_auc": float(pr_auc),
    "confusion_matrix": cm.tolist(),
}

with open(
    results_dir / "random_forest_test_results.json", "w"
) as f:
    json.dump(results, f, indent=4)

pd.DataFrame(
    cm,
    index=["Actual_0", "Actual_1"],
    columns=["Predicted_0", "Predicted_1"],
).to_csv(results_dir / "random_forest_confusion_matrix.csv")

predictions_df = pd.DataFrame({
    "actual": y_test.to_numpy(),
    "predicted": predictions,
    "readmission_probability": probabilities,
})

predictions_df.to_csv(
    results_dir / "random_forest_test_predictions.csv",
    index=False,
)

joblib.dump(
    model,
    results_dir / "random_forest_model.joblib",
)

print("\nAll Random Forest test results saved successfully.")
