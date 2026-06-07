import sqlite3
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DB_FILE = BASE_DIR / "healthcare.db"

CLEAN_PATIENTS_FILE = BASE_DIR / "data" / "processed" / "clean_patients.csv"
CLEAN_APPOINTMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_appointments.csv"
CLEAN_TREATMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_treatments.csv"


def connect_database():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    print("Connected to SQLite database")
    return conn


def create_tables(conn):
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_patient (
            patient_id INTEGER PRIMARY KEY,
            patient_name TEXT NOT NULL,
            dob TEXT NOT NULL,
            gender TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_doctor (
            doctor_id INTEGER PRIMARY KEY
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dim_appointment (
            appointment_id INTEGER PRIMARY KEY,
            patient_id INTEGER NOT NULL,
            doctor_id INTEGER NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            visit_duration_minutes REAL NOT NULL,
            FOREIGN KEY (patient_id) REFERENCES dim_patient(patient_id),
            FOREIGN KEY (doctor_id) REFERENCES dim_doctor(doctor_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fact_treatment (
            treatment_id INTEGER PRIMARY KEY,
            appointment_id INTEGER NOT NULL,
            treatment_type TEXT NOT NULL,
            duration_minutes REAL NOT NULL,
            cost REAL NOT NULL,
            FOREIGN KEY (appointment_id) REFERENCES dim_appointment(appointment_id)
        )
    """)

    conn.commit()
    print("Tables created successfully")


def create_indexes(conn):
    cursor = conn.cursor()

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_dim_patient_patient_id
        ON dim_patient(patient_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_dim_appointment_appointment_id
        ON dim_appointment(appointment_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fact_treatment_treatment_id
        ON fact_treatment(treatment_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fact_treatment_appointment_id
        ON fact_treatment(appointment_id)
    """)

    conn.commit()
    print("Indexes created successfully")


def load_clean_data():
    patients_df = pd.read_csv(CLEAN_PATIENTS_FILE)
    appointments_df = pd.read_csv(CLEAN_APPOINTMENTS_FILE)
    treatments_df = pd.read_csv(CLEAN_TREATMENTS_FILE)

    print("Clean CSV files loaded successfully")

    return patients_df, appointments_df, treatments_df


def prepare_data(patients_df, appointments_df, treatments_df):
    patients_df = patients_df[["patient_id", "patient_name", "dob", "gender"]]

    doctors_df = appointments_df[["doctor_id"]].drop_duplicates()

    appointments_df = appointments_df[
        [
            "appointment_id",
            "patient_id",
            "doctor_id",
            "start_time",
            "end_time",
            "visit_duration_minutes"
        ]
    ]

    treatments_df = treatments_df[
        [
            "treatment_id",
            "appointment_id",
            "treatment_type",
            "duration_minutes",
            "cost"
        ]
    ]

    # remove orphan appointments
    appointments_df = appointments_df[
        appointments_df["patient_id"].isin(patients_df["patient_id"])
    ]

    # remove orphan treatments
    treatments_df = treatments_df[
        treatments_df["appointment_id"].isin(appointments_df["appointment_id"])
    ]

    return patients_df, doctors_df, appointments_df, treatments_df


def upsert_dim_patient(conn, patients_df):
    cursor = conn.cursor()

    for _, row in patients_df.iterrows():
        cursor.execute("""
            INSERT INTO dim_patient (
                patient_id,
                patient_name,
                dob,
                gender
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(patient_id) DO UPDATE SET
                patient_name = excluded.patient_name,
                dob = excluded.dob,
                gender = excluded.gender
        """, (
            int(row["patient_id"]),
            row["patient_name"],
            str(row["dob"]),
            row["gender"]
        ))

    conn.commit()
    print("dim_patient loaded using upsert")


def upsert_dim_doctor(conn, doctors_df):
    cursor = conn.cursor()

    for _, row in doctors_df.iterrows():
        cursor.execute("""
            INSERT INTO dim_doctor (
                doctor_id
            )
            VALUES (?)
            ON CONFLICT(doctor_id) DO NOTHING
        """, (
            int(row["doctor_id"]),
        ))

    conn.commit()
    print("dim_doctor loaded using upsert")


def upsert_dim_appointment(conn, appointments_df):
    cursor = conn.cursor()

    for _, row in appointments_df.iterrows():
        cursor.execute("""
            INSERT INTO dim_appointment (
                appointment_id,
                patient_id,
                doctor_id,
                start_time,
                end_time,
                visit_duration_minutes
            )
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(appointment_id) DO UPDATE SET
                patient_id = excluded.patient_id,
                doctor_id = excluded.doctor_id,
                start_time = excluded.start_time,
                end_time = excluded.end_time,
                visit_duration_minutes = excluded.visit_duration_minutes
        """, (
            int(row["appointment_id"]),
            int(row["patient_id"]),
            int(row["doctor_id"]),
            str(row["start_time"]),
            str(row["end_time"]),
            float(row["visit_duration_minutes"])
        ))

    conn.commit()
    print("dim_appointment loaded using upsert")


def load_fact_treatment(conn, treatments_df):
    cursor = conn.cursor()

    for _, row in treatments_df.iterrows():
        cursor.execute("""
            INSERT INTO fact_treatment (
                treatment_id,
                appointment_id,
                treatment_type,
                duration_minutes,
                cost
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(treatment_id) DO UPDATE SET
                appointment_id = excluded.appointment_id,
                treatment_type = excluded.treatment_type,
                duration_minutes = excluded.duration_minutes,
                cost = excluded.cost
        """, (
            int(row["treatment_id"]),
            int(row["appointment_id"]),
            row["treatment_type"],
            float(row["duration_minutes"]),
            float(row["cost"])
        ))

    conn.commit()
    print("fact_treatment loaded successfully")


def verify_load(conn):
    cursor = conn.cursor()

    tables = [
        "dim_patient",
        "dim_doctor",
        "dim_appointment",
        "fact_treatment"
    ]

    print("\nRow counts:")

    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(table, ":", count)


def run_load():
    conn = connect_database()

    create_tables(conn)
    create_indexes(conn)

    patients_df, appointments_df, treatments_df = load_clean_data()

    patients_df, doctors_df, appointments_df, treatments_df = prepare_data(
        patients_df,
        appointments_df,
        treatments_df
    )

    upsert_dim_patient(conn, patients_df)
    upsert_dim_doctor(conn, doctors_df)
    upsert_dim_appointment(conn, appointments_df)
    load_fact_treatment(conn, treatments_df)

    verify_load(conn)

    conn.close()

    print("\nSQLite Load phase completed successfully")


if __name__ == "__main__":
    run_load()