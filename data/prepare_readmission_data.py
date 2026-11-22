
from pathlib import Path
import json

import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

# Project paths
ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = ROOT / "data" / "raw" / "diabetic_data.csv"
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

# 1. Load original dataset
df = pd.read_csv(RAW_FILE)

# 2. Identify diabetes-related encounters
diagnosis_cols = ["diag_1", "diag_2", "diag_3"]

diabetes_mask = (
    df[diagnosis_cols]
    .astype(str)
    .apply(lambda col: col.str.startswith("250"))
    .any(axis=1)
)

cohort = df.loc[diabetes_mask].copy()

# 3. Exclude specified discharge dispositions
cohort["discharge_disposition_id"] = pd.to_numeric(
    cohort["discharge_disposition_id"],
    errors="coerce"
)

excluded_dispositions = [11, 13, 14, 19, 20, 21]

cohort = cohort[
    ~cohort["discharge_disposition_id"].isin(
        excluded_dispositions
    )
].copy()

# 4. Create binary 30-day readmission target
cohort["readmit_30d"] = (
    cohort["readmitted"] == "<30"
).astype(int)

# 5. Select initial discharge-time features
feature_cols = [
    "age",
    "gender",
    "race",
    "admission_type_id",
    "admission_source_id",
    "time_in_hospital",
    "num_lab_procedures",
    "num_procedures",
    "num_medications",
    "number_outpatient",
    "number_emergency",
    "number_inpatient",
    "diag_1",
    "diag_2",
    "diag_3",
    "number_diagnoses",
    "max_glu_serum",
    "A1Cresult",
    "diabetesMed",
    "change",
]

# Keep identifiers for auditing and patient-level splitting.
# They must never be used as model features.
data = cohort[
    ["encounter_id", "patient_nbr"]
    + feature_cols
    + ["readmit_30d"]
].copy()

# 6. Convert '?' missing markers to actual missing values
data = data.replace("?", pd.NA)

# 7. Split by patient, not by encounter
X = data[feature_cols]
y = data["readmit_30d"]
groups = data["patient_nbr"]

splitter = StratifiedGroupKFold(
    n_splits=5,
    shuffle=True,
    random_state=RANDOM_STATE
)

train_idx, test_idx = next(
    splitter.split(X, y, groups)
)

train_data = data.iloc[train_idx].copy()
test_data = data.iloc[test_idx].copy()

# 8. Verify no patient overlap
train_patients = set(train_data["patient_nbr"])
test_patients = set(test_data["patient_nbr"])

assert train_patients.isdisjoint(test_patients)

# 9. Save processed datasets
train_data.to_csv(
    OUTPUT_DIR / "train_readmission.csv",
    index=False
)

test_data.to_csv(
    OUTPUT_DIR / "test_readmission.csv",
    index=False
)

# 10. Save dataset audit information
audit = {
    "raw_dataset_rows": int(len(df)),
    "diabetes_encounters_before_exclusion": int(diabetes_mask.sum()),
    "eligible_encounters": int(len(data)),
    "unique_patients": int(data["patient_nbr"].nunique()),
    "train_encounters": int(len(train_data)),
    "test_encounters": int(len(test_data)),
    "train_unique_patients": int(train_data["patient_nbr"].nunique()),
    "test_unique_patients": int(test_data["patient_nbr"].nunique()),
    "train_positive_rate": float(train_data["readmit_30d"].mean()),
    "test_positive_rate": float(test_data["readmit_30d"].mean()),
    "patient_overlap": len(train_patients & test_patients),
    "features": feature_cols,
    "target": "readmit_30d",
    "positive_label": "readmitted == '<30'",
    "negative_label": "readmitted in ['>30', 'NO']",
    "split_method": "StratifiedGroupKFold",
    "random_state": RANDOM_STATE,
}

with open(OUTPUT_DIR / "dataset_audit.json", "w") as f:
    json.dump(audit, f, indent=4)

print("PREPROCESSING COMPLETE")
print(json.dumps(audit, indent=4))
