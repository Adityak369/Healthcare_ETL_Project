import sqlite3
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "healthcare.db"
REPORTS_DIR = BASE_DIR / "reports"


QUERIES = {
    "most_common_treatments": """
        SELECT
            treatment_type,
            COUNT(*) AS treatment_count
        FROM fact_treatment
        GROUP BY treatment_type
        ORDER BY treatment_count DESC;
    """,

    "average_visits_per_patient": """
        SELECT
            ROUND(COUNT(*) * 1.0 / COUNT(DISTINCT patient_id), 2) AS average_visits_per_patient
        FROM dim_appointment;
    """,

    "monthly_appointment_trends": """
        SELECT
            substr(start_time, 1, 7) AS appointment_month,
            COUNT(*) AS appointment_count
        FROM dim_appointment
        GROUP BY substr(start_time, 1, 7)
        ORDER BY appointment_month;
    """,

    "total_cost_per_patient": """
        SELECT
            p.patient_id,
            p.patient_name,
            ROUND(SUM(ft.cost), 2) AS total_cost
        FROM dim_patient p
        JOIN dim_appointment a
            ON p.patient_id = a.patient_id
        JOIN fact_treatment ft
            ON a.appointment_id = ft.appointment_id
        GROUP BY p.patient_id, p.patient_name
        ORDER BY total_cost DESC;
    """,

    "average_treatment_duration_by_type": """
        SELECT
            treatment_type,
            ROUND(AVG(duration_minutes), 2) AS average_duration_minutes
        FROM fact_treatment
        GROUP BY treatment_type
        ORDER BY average_duration_minutes DESC;
    """,

    "patients_with_overlapping_appointments": """
        SELECT
            a1.patient_id,
            p.patient_name,
            a1.appointment_id AS appointment_1,
            a2.appointment_id AS appointment_2,
            a1.start_time AS appointment_1_start,
            a1.end_time AS appointment_1_end,
            a2.start_time AS appointment_2_start,
            a2.end_time AS appointment_2_end
        FROM dim_appointment a1
        JOIN dim_appointment a2
            ON a1.patient_id = a2.patient_id
            AND a1.appointment_id < a2.appointment_id
            AND a1.start_time < a2.end_time
            AND a2.start_time < a1.end_time
        JOIN dim_patient p
            ON a1.patient_id = p.patient_id
        ORDER BY a1.patient_id;
    """,

    "patients_with_frequent_visits": """
        SELECT
            patient_id,
            substr(start_time, 1, 7) AS appointment_month,
            COUNT(*) AS monthly_visit_count
        FROM dim_appointment
        GROUP BY patient_id, substr(start_time, 1, 7)
        HAVING COUNT(*) > 3
        ORDER BY monthly_visit_count DESC;
    """,

    "treatments_per_doctor": """
        SELECT
            a.doctor_id,
            COUNT(ft.treatment_id) AS treatment_count
        FROM dim_appointment a
        JOIN fact_treatment ft
            ON a.appointment_id = ft.appointment_id
        GROUP BY a.doctor_id
        ORDER BY treatment_count DESC;
    """,

    "treatment_cost_outliers_top_1_percent": """
        SELECT
            treatment_id,
            appointment_id,
            treatment_type,
            cost
        FROM fact_treatment
        WHERE cost >= (
            SELECT cost
            FROM fact_treatment
            ORDER BY cost DESC
            LIMIT 1 OFFSET (
                SELECT CAST(COUNT(*) * 0.01 AS INTEGER)
                FROM fact_treatment
            )
        )
        ORDER BY cost DESC;
    """,

    "cohort_analysis": """
        SELECT
            substr(p.dob, 1, 7) AS patient_cohort_month,
            COUNT(DISTINCT p.patient_id) AS patient_count,
            COUNT(ft.treatment_id) AS total_treatments,
            ROUND(COUNT(ft.treatment_id) * 1.0 / COUNT(DISTINCT p.patient_id), 2) AS treatments_per_patient
        FROM dim_patient p
        LEFT JOIN dim_appointment a
            ON p.patient_id = a.patient_id
        LEFT JOIN fact_treatment ft
            ON a.appointment_id = ft.appointment_id
        GROUP BY substr(p.dob, 1, 7)
        ORDER BY patient_cohort_month;
    """
}


def run_analytics():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_FILE)

    for query_name, query in QUERIES.items():
        df = pd.read_sql_query(query, conn)

        output_file = REPORTS_DIR / f"{query_name}.csv"
        df.to_csv(output_file, index=False)

        print(f"{query_name}: {len(df)} rows saved")

    conn.close()

    print("SQL analytics completed successfully")


if __name__ == "__main__":
    run_analytics()