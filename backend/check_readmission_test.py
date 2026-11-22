
import pandas as pd

train = pd.read_csv("data/processed/train_readmission.csv")
test = pd.read_csv("data/processed/test_readmission.csv")

TARGET = "readmit_30d"
GROUP = "patient_nbr"

print("TRAIN SHAPE:", train.shape)
print("TEST SHAPE:", test.shape)

# Check patient separation
train_patients = set(train[GROUP].dropna().unique())
test_patients = set(test[GROUP].dropna().unique())

overlap = train_patients.intersection(test_patients)

print("\nTRAIN UNIQUE PATIENTS:", len(train_patients))
print("TEST UNIQUE PATIENTS:", len(test_patients))
print("PATIENT OVERLAP:", len(overlap))

# Compare feature columns
excluded = ["encounter_id", "patient_nbr", TARGET]

train_features = set(train.drop(columns=excluded).columns)
test_features = set(test.drop(columns=excluded).columns)

print("\nFEATURES ONLY IN TRAIN:")
print(sorted(train_features - test_features))

print("\nFEATURES ONLY IN TEST:")
print(sorted(test_features - train_features))

print("\nTRAIN TARGET COUNTS:")
print(train[TARGET].value_counts().sort_index())

print("\nTEST TARGET COUNTS:")
print(test[TARGET].value_counts().sort_index())

if overlap:
    print("\nERROR: Patient overlap detected.")
elif train_features != test_features:
    print("\nERROR: Feature mismatch detected.")
else:
    print("\nSUCCESS: Patient separation and feature columns verified.")
