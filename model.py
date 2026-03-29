# AI-Powered Clinical Decision Support System (CDSS)

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib


# -----------------------------------------
# Step 1: Create Sample Dataset
# -----------------------------------------

data = {
    "fever": [1,1,1,1,0,0,1,0,1,0,1,1],
    "cough": [1,1,0,1,1,0,1,0,1,0,1,1],
    "fatigue": [1,1,1,1,0,0,1,0,1,0,1,1],
    "headache": [1,1,1,0,0,0,1,0,1,0,1,1],
    "nausea": [1,1,0,0,0,0,0,0,1,0,1,0],
    "vomiting": [0,1,0,0,0,0,0,0,1,0,1,0],
    "diarrhea": [0,1,0,0,0,0,0,0,1,0,1,0],
    "sore_throat": [0,0,1,1,0,1,0,0,0,1,0,1],
    "chest_pain": [0,0,0,1,0,0,1,0,0,0,1,1],
    "chills": [1,1,0,1,0,0,1,0,1,0,1,1],
    "body_pain": [1,1,1,1,0,0,1,0,1,0,1,1],
    "loss_of_appetite": [1,1,0,1,0,0,1,0,1,0,1,1],

    "disease": [
        "Malaria",
        "Typhoid",
        "Flu",
        "Pneumonia",
        "Healthy",
        "Healthy",
        "Malaria",
        "Healthy",
        "Typhoid",
        "Healthy",
        "Pneumonia",
        "Flu"
    ]
}

df = pd.DataFrame(data)


# -----------------------------------------
# Step 2: Features and Target
# -----------------------------------------

X = df.drop("disease", axis=1)
y = df["disease"]


# -----------------------------------------
# Step 3: Train Model
# -----------------------------------------

model = RandomForestClassifier()

model.fit(X, y)


# -----------------------------------------
# Step 4: Save Model
# -----------------------------------------

joblib.dump(model, "cdss_model.pkl")


# -----------------------------------------
# Treatment & Medication Knowledge Base
# -----------------------------------------

treatments = {

    "Malaria": {
        "treatment": "Immediate antimalarial therapy",
        "medication": "Artemisinin-based combination therapy (ACT)"
    },

    "Typhoid": {
        "treatment": "Antibiotic treatment and hydration",
        "medication": "Ciprofloxacin or Azithromycin"
    },

    "Flu": {
        "treatment": "Rest and fluids",
        "medication": "Paracetamol and antiviral medication"
    },

    "Pneumonia": {
        "treatment": "Hospital evaluation and antibiotics",
        "medication": "Amoxicillin or Azithromycin"
    },

    "Healthy": {
        "treatment": "No treatment needed",
        "medication": "None"
    }
}


# -----------------------------------------
# Risk Level Function
# -----------------------------------------

def get_risk_level(confidence):

    if confidence > 80:
        return "CRITICAL"

    elif confidence > 50:
        return "MEDIUM"

    else:
        return "LOW"


# -----------------------------------------
# Prediction Function
# -----------------------------------------

def predict_disease_risk(
        fever, cough, fatigue, headache,
        nausea, vomiting, diarrhea, sore_throat,
        chest_pain, chills, body_pain, loss_of_appetite):

    model = joblib.load("cdss_model.pkl")

    symptoms = pd.DataFrame([{
        "fever": fever,
        "cough": cough,
        "fatigue": fatigue,
        "headache": headache,
        "nausea": nausea,
        "vomiting": vomiting,
        "diarrhea": diarrhea,
        "sore_throat": sore_throat,
        "chest_pain": chest_pain,
        "chills": chills,
        "body_pain": body_pain,
        "loss_of_appetite": loss_of_appetite
    }])

    prediction = model.predict(symptoms)[0]

    probability = model.predict_proba(symptoms)

    confidence = max(probability[0]) * 100

    risk = get_risk_level(confidence)

    treatment = treatments[prediction]["treatment"]
    medication = treatments[prediction]["medication"]

    return {
        "disease": prediction,
        "confidence": round(confidence, 2),
        "risk_level": risk,
        "treatment": treatment,
        "medication": medication
    }

# Test prediction
result = predict_disease_risk(
    fever=1, cough=1, fatigue=1, headache=1,
    nausea=1, vomiting=1, diarrhea=1, sore_throat=0,
    chest_pain=0, chills=1, body_pain=1, loss_of_appetite=1
)

print("Disease     :", result["disease"])
print("Confidence  :", result["confidence"], "%")
print("Risk Level  :", result["risk_level"])
print("Treatment   :", result["treatment"])
print("Medication  :", result["medication"])