import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "healthcare.db"


def run_checks():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    print("Checking tables...")

    tables = ["dim_patient", "dim_doctor", "dim_appointment", "fact_treatment"]

    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"{table}: {count} rows")

    print("\nChecking indexes...")

    cursor.execute("""
        SELECT name, tbl_name
        FROM sqlite_master
        WHERE type = 'index'
    """)

    indexes = cursor.fetchall()

    for index in indexes:
        print(index)

    print("\nChecking orphan treatments...")

    cursor.execute("""
        SELECT COUNT(*)
        FROM fact_treatment ft
        LEFT JOIN dim_appointment da
        ON ft.appointment_id = da.appointment_id
        WHERE da.appointment_id IS NULL
    """)

    orphan_treatments = cursor.fetchone()[0]
    print("Orphan treatments:", orphan_treatments)

    print("\nChecking duplicate appointment IDs...")

    cursor.execute("""
        SELECT appointment_id, COUNT(*)
        FROM dim_appointment
        GROUP BY appointment_id
        HAVING COUNT(*) > 1
    """)

    duplicate_appointments = cursor.fetchall()
    print("Duplicate appointment IDs:", duplicate_appointments)

    print("\nChecking invalid appointment durations...")

    cursor.execute("""
        SELECT COUNT(*)
        FROM dim_appointment
        WHERE visit_duration_minutes <= 0
    """)

    invalid_durations = cursor.fetchone()[0]
    print("Invalid appointment durations:", invalid_durations)

    conn.close()

    print("\nSQLite Load verification completed")


if __name__ == "__main__":
    run_checks()