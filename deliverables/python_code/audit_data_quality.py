import sqlite3
import pandas as pd
from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent.parent

DB_FILE = BASE_DIR / "healthcare.db"

RAW_PATIENTS_FILE = BASE_DIR / "data" / "raw" / "patients.csv"
RAW_APPOINTMENTS_FILE = BASE_DIR / "data" / "raw" / "appointments.csv"
RAW_TREATMENTS_FILE = BASE_DIR / "data" / "raw" / "treatments.csv"

CLEAN_PATIENTS_FILE = BASE_DIR / "data" / "processed" / "clean_patients.csv"
CLEAN_APPOINTMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_appointments.csv"
CLEAN_TREATMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_treatments.csv"


def connect_database():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    print("Connected to SQLite database")
    return conn


def create_audit_table(conn):
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS etl_audit_log (
            audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
            audit_timestamp TEXT NOT NULL,
            rows_extracted INTEGER NOT NULL,
            rows_transformed INTEGER NOT NULL,
            rows_loaded INTEGER NOT NULL,
            invalid_or_missing_rows INTEGER NOT NULL,
            duplicate_patients INTEGER NOT NULL,
            duplicate_appointments INTEGER NOT NULL,
            duplicate_treatments INTEGER NOT NULL,
            orphan_treatments INTEGER NOT NULL,
            duplicate_appointment_ids INTEGER NOT NULL,
            invalid_appointment_durations INTEGER NOT NULL,
            audit_status TEXT NOT NULL
        )
    """)

    conn.commit()
    print("etl_audit_log table created successfully")


def calculate_python_audit_metrics():
    raw_patients_df = pd.read_csv(RAW_PATIENTS_FILE)
    raw_appointments_df = pd.read_csv(RAW_APPOINTMENTS_FILE)
    raw_treatments_df = pd.read_csv(RAW_TREATMENTS_FILE)

    clean_patients_df = pd.read_csv(CLEAN_PATIENTS_FILE)
    clean_appointments_df = pd.read_csv(CLEAN_APPOINTMENTS_FILE)
    clean_treatments_df = pd.read_csv(CLEAN_TREATMENTS_FILE)

    rows_extracted = (
        len(raw_patients_df)
        + len(raw_appointments_df)
        + len(raw_treatments_df)
    )

    rows_transformed = (
        len(clean_patients_df)
        + len(clean_appointments_df)
        + len(clean_treatments_df)
    )

    invalid_or_missing_rows = rows_extracted - rows_transformed

    duplicate_patients = raw_patients_df.duplicated(subset=["patient_id"]).sum()
    duplicate_appointments = raw_appointments_df.duplicated(subset=["appointment_id"]).sum()
    duplicate_treatments = raw_treatments_df.duplicated(subset=["treatment_id"]).sum()

    metrics = {
        "rows_extracted": int(rows_extracted),
        "rows_transformed": int(rows_transformed),
        "invalid_or_missing_rows": int(invalid_or_missing_rows),
        "duplicate_patients": int(duplicate_patients),
        "duplicate_appointments": int(duplicate_appointments),
        "duplicate_treatments": int(duplicate_treatments)
    }

    print("Python audit metrics calculated")

    return metrics


def calculate_sql_audit_metrics(conn):
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*)
        FROM dim_patient
    """)
    dim_patient_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM dim_appointment
    """)
    dim_appointment_count = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM fact_treatment
    """)
    fact_treatment_count = cursor.fetchone()[0]

    rows_loaded = dim_patient_count + dim_appointment_count + fact_treatment_count

    cursor.execute("""
        SELECT COUNT(*)
        FROM fact_treatment ft
        LEFT JOIN dim_appointment da
            ON ft.appointment_id = da.appointment_id
        WHERE da.appointment_id IS NULL
    """)
    orphan_treatments = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM (
            SELECT appointment_id
            FROM dim_appointment
            GROUP BY appointment_id
            HAVING COUNT(*) > 1
        )
    """)
    duplicate_appointment_ids = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*)
        FROM dim_appointment
        WHERE visit_duration_minutes <= 0
           OR visit_duration_minutes IS NULL
    """)
    invalid_appointment_durations = cursor.fetchone()[0]

    sql_metrics = {
        "rows_loaded": int(rows_loaded),
        "orphan_treatments": int(orphan_treatments),
        "duplicate_appointment_ids": int(duplicate_appointment_ids),
        "invalid_appointment_durations": int(invalid_appointment_durations)
    }

    print("SQL audit metrics calculated")

    return sql_metrics


def insert_audit_log(conn, python_metrics, sql_metrics):
    cursor = conn.cursor()

    if (
        sql_metrics["orphan_treatments"] == 0
        and sql_metrics["duplicate_appointment_ids"] == 0
        and sql_metrics["invalid_appointment_durations"] == 0
    ):
        audit_status = "PASSED"
    else:
        audit_status = "FAILED"

    cursor.execute("""
        INSERT INTO etl_audit_log (
            audit_timestamp,
            rows_extracted,
            rows_transformed,
            rows_loaded,
            invalid_or_missing_rows,
            duplicate_patients,
            duplicate_appointments,
            duplicate_treatments,
            orphan_treatments,
            duplicate_appointment_ids,
            invalid_appointment_durations,
            audit_status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        python_metrics["rows_extracted"],
        python_metrics["rows_transformed"],
        sql_metrics["rows_loaded"],
        python_metrics["invalid_or_missing_rows"],
        python_metrics["duplicate_patients"],
        python_metrics["duplicate_appointments"],
        python_metrics["duplicate_treatments"],
        sql_metrics["orphan_treatments"],
        sql_metrics["duplicate_appointment_ids"],
        sql_metrics["invalid_appointment_durations"],
        audit_status
    ))

    conn.commit()

    print("Audit log inserted into etl_audit_log")
    print("Audit Status:", audit_status)


def display_latest_audit_log(conn):
    query = """
        SELECT *
        FROM etl_audit_log
        ORDER BY audit_id DESC
        LIMIT 1
    """

    latest_audit_df = pd.read_sql_query(query, conn)

    print("\nLatest Audit Log:")
    print(latest_audit_df)


def run_audit():
    conn = connect_database()

    create_audit_table(conn)

    python_metrics = calculate_python_audit_metrics()
    sql_metrics = calculate_sql_audit_metrics(conn)

    insert_audit_log(conn, python_metrics, sql_metrics)

    display_latest_audit_log(conn)

    conn.close()

    print("\nData Quality & Auditing completed successfully")


if __name__ == "__main__":
    run_audit()