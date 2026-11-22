
from pathlib import Path

import pandas as pd
from sklearn.datasets import load_diabetes
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler


# Project paths
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR
CLIENT_DIR = DATA_DIR / "clients"

CLIENT_DIR.mkdir(parents=True, exist_ok=True)

# Load a public sample healthcare-related dataset
dataset = load_diabetes(as_frame=True)
X = dataset.data
y = dataset.target

# Convert the continuous target into a binary label.
# This creates an educational high/low target, NOT a diagnosis.
threshold = y.median()
y_binary = (y > threshold).astype(int)

# Split off a shared evaluation dataset first
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y_binary,
    test_size=0.20,
    random_state=42,
    stratify=y_binary,
)

# Fit preprocessing only on training data
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

train_df = pd.DataFrame(
    X_train_scaled, columns=X.columns
)
train_df["target"] = y_train.reset_index(drop=True)

test_df = pd.DataFrame(
    X_test_scaled, columns=X.columns
)
test_df["target"] = y_test.reset_index(drop=True)

# Split training records among three simulated hospitals
hospital_datasets = [
    train_df.iloc[:len(train_df) // 3].copy(),
    train_df.iloc[len(train_df) // 3:2 * (len(train_df) // 3)].copy(),
    train_df.iloc[2 * (len(train_df) // 3):].copy(),
]

for index, hospital_df in enumerate(hospital_datasets, start=1):
    path = CLIENT_DIR / f"hospital_{index}.csv"
    hospital_df.to_csv(path, index=False)
    print(f"Hospital {index}: {len(hospital_df)} training rows saved")

test_path = DATA_DIR / "test_data.csv"
test_df.to_csv(test_path, index=False)

print(f"\nShared test set: {len(test_df)} rows")
print(f"Features: {len(X.columns)}")
print("Dataset preparation completed.")
print("Educational target: above-median vs. at-or-below-median.")
