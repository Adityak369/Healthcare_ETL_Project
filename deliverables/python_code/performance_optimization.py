import sqlite3
import pandas as pd
import numpy as np
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DB_FILE = BASE_DIR / "healthcare.db"

CLEAN_TREATMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_treatments.csv"
CLEAN_APPOINTMENTS_FILE = BASE_DIR / "data" / "processed" / "clean_appointments.csv"

REPORTS_DIR = BASE_DIR / "reports"


def optimize_python_memory():
    treatments_df = pd.read_csv(CLEAN_TREATMENTS_FILE)
    appointments_df = pd.read_csv(CLEAN_APPOINTMENTS_FILE)

    before_memory = treatments_df.memory_usage(deep=True).sum() + appointments_df.memory_usage(deep=True).sum()

    treatments_df["treatment_type"] = treatments_df["treatment_type"].astype("category")
    appointments_df["doctor_id"] = appointments_df["doctor_id"].astype("category")

    after_memory = treatments_df.memory_usage(deep=True).sum() + appointments_df.memory_usage(deep=True).sum()

    memory_report = {
        "before_memory_bytes": int(before_memory),
        "after_memory_bytes": int(after_memory),
        "memory_saved_bytes": int(before_memory - after_memory)
    }

    pd.DataFrame([memory_report]).to_csv(
        REPORTS_DIR / "memory_optimization_report.csv",
        index=False
    )

    print("Python memory optimization completed")
    print(memory_report)


def vectorized_numpy_computations():
    appointments_df = pd.read_csv(CLEAN_APPOINTMENTS_FILE)
    treatments_df = pd.read_csv(CLEAN_TREATMENTS_FILE)

    visit_durations = appointments_df["visit_duration_minutes"].to_numpy()
    treatment_costs = treatments_df["cost"].to_numpy()
    treatment_durations = treatments_df["duration_minutes"].to_numpy()

    vectorized_report = {
        "average_visit_duration": round(float(np.mean(visit_durations)), 2),
        "median_visit_duration": round(float(np.median(visit_durations)), 2),
        "average_treatment_cost": round(float(np.mean(treatment_costs)), 2),
        "max_treatment_cost": round(float(np.max(treatment_costs)), 2),
        "std_treatment_duration": round(float(np.std(treatment_durations)), 2)
    }

    pd.DataFrame([vectorized_report]).to_csv(
        REPORTS_DIR / "vectorized_numpy_report.csv",
        index=False
    )

    print("Vectorized NumPy computations completed")
    print(vectorized_report)


def connect_database():
    conn = sqlite3.connect(DB_FILE)
    conn.execute("PRAGMA foreign_keys = ON")
    print("Connected to SQLite database")
    return conn


def create_sql_indexes(conn):
    cursor = conn.cursor()

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_patient_key
        ON dim_patient(patient_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_appointment_patient_key
        ON dim_appointment(patient_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_appointment_doctor_key
        ON dim_appointment(doctor_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_appointment_key
        ON dim_appointment(appointment_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_treatment_key
        ON fact_treatment(treatment_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_treatment_appointment_key
        ON fact_treatment(appointment_id)
    """)

    conn.commit()

    print("SQL indexes created successfully")


def create_monthly_partition_table(conn):
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS fact_treatment_monthly_partition AS
        SELECT
            ft.treatment_id,
            ft.appointment_id,
            da.patient_id,
            da.doctor_id,
            substr(da.start_time, 1, 7) AS treatment_month,
            ft.treatment_type,
            ft.duration_minutes,
            ft.cost
        FROM fact_treatment ft
        JOIN dim_appointment da
            ON ft.appointment_id = da.appointment_id
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_fact_treatment_month
        ON fact_treatment_monthly_partition(treatment_month)
    """)

    conn.commit()

    print("Monthly partition-style table created successfully")


def optimize_join_query(conn):
    optimized_query = """
        SELECT
            p.patient_id,
            p.patient_name,
            COUNT(a.appointment_id) AS total_visits,
            COUNT(ft.treatment_id) AS total_treatments,
            ROUND(SUM(ft.cost), 2) AS total_cost
        FROM dim_patient p
        JOIN dim_appointment a
            ON p.patient_id = a.patient_id
        JOIN fact_treatment ft
            ON a.appointment_id = ft.appointment_id
        GROUP BY p.patient_id, p.patient_name
        ORDER BY total_cost DESC
    """

    query_plan = pd.read_sql_query(
        "EXPLAIN QUERY PLAN " + optimized_query,
        conn
    )

    result_df = pd.read_sql_query(optimized_query, conn)

    query_plan.to_csv(
        REPORTS_DIR / "optimized_join_query_plan.csv",
        index=False
    )

    result_df.to_csv(
        REPORTS_DIR / "optimized_join_results.csv",
        index=False
    )

    print("Optimized join query completed")


def run_performance_optimization():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    optimize_python_memory()
    vectorized_numpy_computations()

    conn = connect_database()

    create_sql_indexes(conn)
    create_monthly_partition_table(conn)
    optimize_join_query(conn)

    conn.close()

    print("Performance & Optimization completed successfully")


if __name__ == "__main__":
    run_performance_optimization()