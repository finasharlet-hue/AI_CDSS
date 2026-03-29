import sqlite3
from model import predict_disease_risk

# -----------------------------
# Database Connection
# -----------------------------

conn = sqlite3.connect("patients.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS diagnosis_history(
id INTEGER PRIMARY KEY AUTOINCREMENT,
patient_name TEXT,
disease TEXT,
confidence REAL
)
""")

conn.commit()


# -----------------------------
# Add Patient
# -----------------------------

def add_patient():

    name = input("Enter patient name: ")
    age = input("Enter age: ")
    gender = input("Enter gender: ")
    allergies = input("Enter allergies: ")
    genetic = input("Enter genetic conditions: ")
    past = input("Enter past diagnosis: ")

    cursor.execute("""
    INSERT INTO patients(name,age,gender,allergies,genetic_condition,past_diagnosis)
    VALUES(?,?,?,?,?,?)
    """,(name,age,gender,allergies,genetic,past))

    conn.commit()

    print("✅ Patient added successfully.")


# -----------------------------
# Search Patient
# -----------------------------

def search_patient():

    name = input("Enter patient name: ")

    cursor.execute("SELECT * FROM patients WHERE name=?",(name,))

    result = cursor.fetchone()

    if result:
        print("\nPatient Found")
        print("---------------------")
        print("ID:",result[0])
        print("Name:",result[1])
        print("Age:",result[2])
        print("Gender:",result[3])
        print("Allergies:",result[4])
        print("Genetic Condition:",result[5])
        print("Past Diagnosis:",result[6])
    else:
        print("❌ Patient not found")


# -----------------------------
# Run AI Diagnosis
# -----------------------------

def run_diagnosis():

    name = input("Enter patient name for diagnosis: ")

    print("\nEnter Symptoms (1 = Yes, 0 = No)\n")

    symptoms = {
        "fever": int(input("Fever: ")),
        "cough": int(input("Cough: ")),
        "fatigue": int(input("Fatigue: ")),
        "headache": int(input("Headache: ")),
        "nausea": int(input("Nausea: ")),
        "vomiting": int(input("Vomiting: ")),
        "diarrhea": int(input("Diarrhea: ")),
        "sore_throat": int(input("Sore throat: ")),
        "chest_pain": int(input("Chest pain: ")),
        "chills": int(input("Chills: ")),
        "body_pain": int(input("Body pain: ")),
        "loss_of_appetite": int(input("Loss of appetite: "))
    }

    disease, confidence = predict_disease_risk(symptoms)

    print("\n====== AI CLINICAL DIAGNOSIS REPORT ======")
    print("Patient:", name)
    print("Predicted Disease:", disease)
    print("Confidence:", confidence,"%")
    print("==========================================")

    cursor.execute("""
    INSERT INTO diagnosis_history(patient_name,disease,confidence)
    VALUES(?,?,?)
    """,(name,disease,confidence))

    conn.commit()


# -----------------------------
# View Diagnosis History
# -----------------------------

def view_history():

    cursor.execute("SELECT * FROM diagnosis_history")

    records = cursor.fetchall()

    for r in records:

        print("\nRecord ID:",r[0])
        print("Patient:",r[1])
        print("Disease:",r[2])
        print("Confidence:",r[3],"%")
        print("---------------------------")


# -----------------------------
# Main Menu
# -----------------------------

while True:

    print("\nAI Clinical Decision Support System")
    print("-----------------------------------")
    print("1. Add Patient")
    print("2. Search Patient")
    print("3. Run AI Diagnosis")
    print("4. View Diagnosis History")
    print("5. Exit")

    choice = input("Choose an option: ")

    if choice == "1":
        add_patient()

    elif choice == "2":
        search_patient()

    elif choice == "3":
        run_diagnosis()

    elif choice == "4":
        view_history()

    elif choice == "5":
        print("System closed.")
        break

    else:
        print("Invalid option")