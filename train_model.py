import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib

# Load dataset
data = pd.read_csv("dataset/disease_symptoms.csv")

# Features and target
X = data.drop("disease", axis=1)
y = data["disease"]

# Train model
model = RandomForestClassifier()

model.fit(X, y)

# Save trained model
joblib.dump(model, "cdss_model.pkl")

print("Model trained and saved successfully.")