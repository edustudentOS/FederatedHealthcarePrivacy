
from pathlib import Path
import pandas as pd

from sklearn.model_selection import StratifiedGroupKFold

# Load training data only
train = pd.read_csv(
    Path("data/processed") / "train_readmission.csv"
)

TARGET = "readmit_30d"
GROUP = "patient_nbr"

# Separate features, target and patient groups
X = train.drop(columns=[
    "encounter_id",
    "patient_nbr",
    TARGET,
])

y = train[TARGET].astype(int)
groups = train[GROUP]

# Create 5-fold patient-grouped validation split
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

train_patients = set(groups.iloc[train_idx])
val_patients = set(groups.iloc[val_idx])

print("TRAINING SHAPE:", X_train.shape)
print("VALIDATION SHAPE:", X_val.shape)

print("\nTRAINING TARGET COUNTS:")
print(y_train.value_counts())

print("\nVALIDATION TARGET COUNTS:")
print(y_val.value_counts())

print("\nTRAINING POSITIVE RATE:", round(y_train.mean(), 4))
print("VALIDATION POSITIVE RATE:", round(y_val.mean(), 4))

print("\nTRAINING UNIQUE PATIENTS:", len(train_patients))
print("VALIDATION UNIQUE PATIENTS:", len(val_patients))

print("\nPATIENT OVERLAP:", len(train_patients & val_patients))

assert len(train_patients & val_patients) == 0
assert set(y_train.unique()) == {0, 1}
assert set(y_val.unique()) == {0, 1}

print("\nSUCCESS: Patient-grouped validation split verified.")
