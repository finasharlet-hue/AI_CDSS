"""Train the compact MLP diagnosis model (727 diseases, 377 symptoms)."""
import os
import time
import joblib
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

DATA = "dataset/Final_Augmented_dataset_Diseases_and_Symptoms.csv"
OUT = "cdss_model.pkl"

t0 = time.time()
data = pd.read_csv(DATA)
print(f"Loaded dataset: {data.shape}")

# Remove exact duplicates
data = data.drop_duplicates()
print(f"After removing duplicates: {data.shape}")

# Keep diseases with at least 2 samples so the stratified split works
counts = data["diseases"].value_counts()
valid = counts[counts >= 2].index
data = data[data["diseases"].isin(valid)]
print(f"Unique diseases kept: {data['diseases'].nunique()}")

X = data.drop("diseases", axis=1).astype("float32")
y = data["diseases"]
print(f"Total samples: {len(data)}, symptoms: {len(X.columns)}")

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# A small MLP is fast to predict, ~1 MB on disk, and beats a 100-tree
# Random Forest (which stored probabilities for 727 classes per leaf and
# grew to 1.1 GB).
model = MLPClassifier(
    hidden_layer_sizes=(64,),
    activation="relu",
    solver="adam",
    batch_size=2048,
    learning_rate_init=1e-3,
    max_iter=20,
    early_stopping=False,
    random_state=42,
    verbose=True,
)
model.fit(X_train, y_train)

accuracy = accuracy_score(y_test, model.predict(X_test))
print(f"Training time: {time.time() - t0:.0f}s")
print(f"Test Accuracy: {accuracy:.4f}")

joblib.dump(model, OUT, compress=3)
print(f"Saved {OUT}: {os.path.getsize(OUT) / 1e6:.1f} MB")
print(f"Can classify {len(model.classes_)} diseases from {len(X.columns)} symptoms")
