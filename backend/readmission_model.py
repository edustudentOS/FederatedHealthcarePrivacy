
from pathlib import Path
import json

import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    classification_report,
    confusion_matrix,
)

# Dataset paths
DATA_DIR = Path("data/processed")
RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

# Load datasets
train = pd.read_csv(DATA_DIR / "train_readmission.csv")
test = pd.read_csv(DATA_DIR / "test_readmission.csv")

TARGET = "readmit_30d"

# Remove identifiers and target from features
DROP_COLUMNS = [
    "encounter_id",
    "patient_nbr",
    TARGET,
]

X_train = train.drop(columns=DROP_COLUMNS)
y_train = train[TARGET].astype(int)

X_test = test.drop(columns=DROP_COLUMNS)
y_test = test[TARGET].astype(int)

# Identify categorical and numerical columns

# Explicit feature classification
categorical_features = [
    "age",
    "gender",
    "race",
    "admission_type_id",
    "admission_source_id",
    "diag_1",
    "diag_2",
    "diag_3",
    "max_glu_serum",
    "A1Cresult",
    "diabetesMed",
    "change",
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

# Verify that every feature is accounted for
assert set(categorical_features + numerical_features) == set(X_train.columns), (
    "Feature classification mismatch. Check the dataset columns."
)

print("Categorical features:", categorical_features)
print("Numerical features:", numerical_features)


# Preprocessing pipelines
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

# Complete model pipeline
model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        random_state=42,
    )),
])

# Train only on training data
print("\nTraining centralized baseline...")
model.fit(X_train, y_train)

# Evaluate on untouched test data
predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

metrics = {
    "accuracy": accuracy_score(y_test, predictions),
    "precision": precision_score(
        y_test, predictions, zero_division=0
    ),
    "recall": recall_score(
        y_test, predictions, zero_division=0
    ),
    "f1_score": f1_score(
        y_test, predictions, zero_division=0
    ),
    "roc_auc": roc_auc_score(y_test, probabilities),
    "pr_auc": average_precision_score(y_test, probabilities),
}

print("\nCENTRALIZED BASELINE RESULTS")
for name, value in metrics.items():
    print(f"{name}: {value:.4f}")

print("\nCLASSIFICATION REPORT")
print(classification_report(
    y_test, predictions, zero_division=0
))

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_test, predictions))

# Save metrics
with open(RESULTS_DIR / "readmission_baseline_metrics.json", "w") as f:
    json.dump(metrics, f, indent=4)

print("\nMetrics saved successfully.")
