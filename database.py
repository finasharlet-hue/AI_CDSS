import sqlite3

def connect():
    return sqlite3.connect("cdss.db")


def create_tables():

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age INTEGER,
        gender TEXT,
        allergies TEXT,
        genetic_condition TEXT,
        past_diagnosis TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS diagnosis_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT,
        disease TEXT,
        confidence REAL
    )
    """)

    conn.commit()
    conn.close()


def add_patient(name, age, gender, allergies, genetic_condition, past_diagnosis):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO patients(name,age,gender,allergies,genetic_condition,past_diagnosis)
    VALUES(?,?,?,?,?,?)
    """,(name,age,gender,allergies,genetic_condition,past_diagnosis))

    conn.commit()
    conn.close()

    print("Patient added successfully.")


def search_patient(name):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM patients WHERE name=?", (name,))
    result = cursor.fetchone()

    conn.close()

    return result


def save_diagnosis(name, disease, confidence):

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO diagnosis_history(patient_name,disease,confidence)
    VALUES(?,?,?)
    """,(name,disease,confidence))

    conn.commit()
    conn.close()

    print("Diagnosis saved successfully.")


def view_history():

    conn = connect()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM diagnosis_history")

    rows = cursor.fetchall()

    for row in rows:
        print(row)

    conn.close()

# This part tells Python to actually RUN the code when you call it in terminal
if __name__ == "__main__":
    # 1. Setup the database and tables
    create_tables()
    print("Database initialized.")

    # 2. Add a test patient
    add_patient("John Doe", 30, "Male", "Peanuts", "None", "Asthma")

    # 3. View the history (it will be empty at first unless you save a diagnosis)
    save_diagnosis("John Doe", "Seasonal Allergies", 0.95)
    view_history()
