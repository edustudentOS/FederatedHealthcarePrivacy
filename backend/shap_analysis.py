
from pathlib import Path

import numpy as np
import pandas as pd
import shap
import matplotlib.pyplot as plt

from sklearn.base import clone
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier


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

print("DATA SHAPE:", X.shape)
print("UNIQUE PATIENTS:", groups.nunique())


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
# 4. Random Forest model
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

print("\nTRAINING ROWS:", len(X_train))
print("VALIDATION ROWS:", len(X_val))


# --------------------------------------------------
# 6. Train model
# --------------------------------------------------

print("\nTraining Random Forest...")

model.fit(X_train, y_train)

print("Training completed.")


# --------------------------------------------------
# 7. Transform validation data
# --------------------------------------------------

print("\nTransforming validation data...")

fitted_preprocessor = model.named_steps["preprocessor"]
rf_model = model.named_steps["classifier"]

X_val_transformed = fitted_preprocessor.transform(X_val)

if hasattr(X_val_transformed, "toarray"):
    X_val_transformed = X_val_transformed.toarray()

feature_names = fitted_preprocessor.get_feature_names_out()

X_val_transformed = pd.DataFrame(
    X_val_transformed,
    columns=feature_names,
    index=X_val.index,
)

print("TRANSFORMED SHAPE:", X_val_transformed.shape)


# --------------------------------------------------
# 8. Calculate SHAP values
# --------------------------------------------------

print("\nCalculating SHAP values...")

explainer = shap.TreeExplainer(rf_model)

# Use a representative validation sample for efficiency
sample_size = min(1500, len(X_val_transformed))

X_shap = X_val_transformed.sample(
    n=sample_size,
    random_state=42,
)

shap_output = explainer.shap_values(X_shap)

# Support different SHAP output formats
if isinstance(shap_output, list):
    shap_values = shap_output[1]

else:
    shap_values = np.asarray(shap_output)

    if shap_values.ndim == 3:
        # Samples x features x classes
        shap_values = shap_values[:, :, 1]

print("SHAP VALUES SHAPE:", shap_values.shape)

assert shap_values.shape == X_shap.shape


# --------------------------------------------------
# 9. Save SHAP feature importance
# --------------------------------------------------

importance_df = pd.DataFrame({
    "feature": X_shap.columns,
    "mean_abs_shap": np.abs(shap_values).mean(axis=0),
})

importance_df = importance_df.sort_values(
    by="mean_abs_shap",
    ascending=False,
)

print("\nTOP 15 SHAP FEATURES")

print(importance_df.head(15).to_string(index=False))


# --------------------------------------------------
# 10. Create results directory
# --------------------------------------------------

results_dir = Path("results")
results_dir.mkdir(exist_ok=True)


# --------------------------------------------------
# 11. SHAP Summary Plot
# --------------------------------------------------

print("\nGenerating SHAP summary plot...")

shap.summary_plot(
    shap_values,
    X_shap,
    max_display=20,
    show=False,
)

plt.title("SHAP Summary - Readmission Prediction")
plt.tight_layout()

plt.savefig(
    results_dir / "shap_summary.png",
    dpi=300,
    bbox_inches="tight",
)

plt.close()


# --------------------------------------------------
# 12. SHAP Bar Plot
# --------------------------------------------------

print("\nGenerating SHAP bar plot...")

shap.summary_plot(
    shap_values,
    X_shap,
    plot_type="bar",
    max_display=20,
    show=False,
)

plt.title("SHAP Feature Importance")
plt.tight_layout()

plt.savefig(
    results_dir / "shap_bar.png",
    dpi=300,
    bbox_inches="tight",
)

plt.close()


# --------------------------------------------------
# 13. Individual Patient Explanation
# --------------------------------------------------

print("\nGenerating individual explanation...")

expected_value = explainer.expected_value

if isinstance(expected_value, (list, np.ndarray)):
    expected_value = np.asarray(expected_value).flatten()[1]

patient_index = 0

patient_explanation = shap.Explanation(
    values=shap_values[patient_index],
    base_values=float(expected_value),
    data=X_shap.iloc[patient_index].values,
    feature_names=X_shap.columns.tolist(),
)

shap.plots.waterfall(
    patient_explanation,
    max_display=15,
    show=False,
)

plt.title("Individual Readmission Prediction")
plt.tight_layout()

plt.savefig(
    results_dir / "shap_patient_explanation.png",
    dpi=300,
    bbox_inches="tight",
)

plt.close()


# --------------------------------------------------
# 14. Save CSV
# --------------------------------------------------

importance_df.to_csv(
    results_dir / "shap_feature_importance.csv",
    index=False,
)

print("\nSHAP ANALYSIS COMPLETED")

print("\nFILES SAVED:")
print("1. results/shap_summary.png")
print("2. results/shap_bar.png")
print("3. results/shap_patient_explanation.png")
print("4. results/shap_feature_importance.csv")
