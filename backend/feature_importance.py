
from pathlib import Path

import pandas as pd

from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance


# --------------------------------------------------
# 1. Load training data only
# --------------------------------------------------

train = pd.read_csv("data/processed/train_readmission.csv")

TARGET = "readmit_30d"
GROUP = "patient_nbr"

X = train.drop(columns=[
    "encounter_id",
    GROUP,
    TARGET,
])

y = train[TARGET].astype(int)
groups = train[GROUP]

# --------------------------------------------------
# 2. Feature definitions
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

assert set(categorical_features + numerical_features) == set(X.columns)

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
# 4. Random Forest
# --------------------------------------------------

classifier = RandomForestClassifier(
    n_estimators=300,
    max_depth=15,
    min_samples_leaf=10,
    class_weight="balanced_subsample",
    random_state=42,
    n_jobs=-1,
)

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", classifier),
])

# --------------------------------------------------
# 5. Patient-grouped validation split
# --------------------------------------------------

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

assert set(groups.iloc[train_idx]).isdisjoint(
    set(groups.iloc[val_idx])
)

print("Training rows:", len(X_train))
print("Validation rows:", len(X_val))

# --------------------------------------------------
# 6. Train model
# --------------------------------------------------

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

print("Training completed.")

# --------------------------------------------------
# 7. Permutation importance
# --------------------------------------------------

print("\nCalculating permutation importance...")

importance = permutation_importance(
    model,
    X_val,
    y_val,
    scoring="average_precision",
    n_repeats=5,
    random_state=42,
    n_jobs=1,
)

importance_df = pd.DataFrame({
    "feature": X.columns,
    "importance_mean": importance.importances_mean,
    "importance_std": importance.importances_std,
})

importance_df = importance_df.sort_values(
    by="importance_mean",
    ascending=False,
)

# --------------------------------------------------
# 8. Display results
# --------------------------------------------------

print("\nTOP 15 IMPORTANT FEATURES")

print(
    importance_df.head(15).to_string(index=False)
)

# --------------------------------------------------
# 9. Save results
# --------------------------------------------------

results_dir = Path("results")
results_dir.mkdir(exist_ok=True)

importance_df.to_csv(
    results_dir / "random_forest_feature_importance.csv",
    index=False,
)

print("\nFeature importance saved successfully.")
