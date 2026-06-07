import pandas as pd
import numpy as np
from pathlib import Path


# -----------------------------
# File paths
# -----------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

PATIENTS_FILE = BASE_DIR / "data" / "raw" / "patients.csv"
APPOINTMENTS_FILE = BASE_DIR / "data" / "raw" / "appointments.csv"
TREATMENTS_FILE = BASE_DIR / "data" / "raw" / "treatments.csv"

PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


# -----------------------------
# 1. Load CSV files
# -----------------------------
def load_data():
    patients_df = pd.read_csv(PATIENTS_FILE)
    appointments_df = pd.read_csv(APPOINTMENTS_FILE)
    treatments_df = pd.read_csv(TREATMENTS_FILE)

    print("Data loaded successfully")
    return patients_df, appointments_df, treatments_df


# -----------------------------
# 2. Normalize patient records
# Strip whitespace, fix casing, standardize dates
# -----------------------------
def normalize_patients(patients_df):
    patients_df["patient_name"] = patients_df["patient_name"].astype(str).str.strip().str.title()
    patients_df["gender"] = patients_df["gender"].astype(str).str.strip().str.upper()

    patients_df["dob"] = pd.to_datetime(
        patients_df["dob"],
        errors="coerce"
    )

    return patients_df


# -----------------------------
# 3. Clean appointment dates
# -----------------------------
def normalize_appointments(appointments_df):
    appointments_df["start_time"] = pd.to_datetime(
        appointments_df["start_time"],
        errors="coerce"
    )

    appointments_df["end_time"] = pd.to_datetime(
        appointments_df["end_time"],
        errors="coerce"
    )

    return appointments_df


# -----------------------------
# 4. Clean treatment fields
# -----------------------------
def normalize_treatments(treatments_df):
    treatments_df["treatment_type"] = treatments_df["treatment_type"].astype(str).str.strip().str.title()

    treatments_df["duration_minutes"] = pd.to_numeric(
        treatments_df["duration_minutes"],
        errors="coerce"
    )

    treatments_df["cost"] = pd.to_numeric(
        treatments_df["cost"],
        errors="coerce"
    )

    return treatments_df


# -----------------------------
# 5. Remove duplicates and invalid rows
# -----------------------------
def remove_duplicates_and_invalid_rows(patients_df, appointments_df, treatments_df):
    patients_df = patients_df.drop_duplicates(subset=["patient_id"])
    appointments_df = appointments_df.drop_duplicates(subset=["appointment_id"])
    treatments_df = treatments_df.drop_duplicates(subset=["treatment_id"])

    patients_df = patients_df.dropna(subset=["patient_id", "patient_name", "dob"])
    appointments_df = appointments_df.dropna(
        subset=["appointment_id", "patient_id", "doctor_id", "start_time", "end_time"]
    )
    treatments_df = treatments_df.dropna(
        subset=["treatment_id", "appointment_id", "treatment_type", "duration_minutes", "cost"]
    )

    return patients_df, appointments_df, treatments_df


# -----------------------------
# 6. Calculate visit duration
# appointment_end - appointment_start
# -----------------------------
def calculate_visit_duration(appointments_df):
    appointments_df["visit_duration_minutes"] = (
        appointments_df["end_time"] - appointments_df["start_time"]
    ).dt.total_seconds() / 60

    appointments_df = appointments_df[
        appointments_df["visit_duration_minutes"] > 0
    ]

    return appointments_df


# -----------------------------
# 7. Merge datasets
# Appointments → Patients
# Treatments → Appointments
# -----------------------------
def merge_datasets(patients_df, appointments_df, treatments_df):
    appointments_patients_df = appointments_df.merge(
        patients_df,
        on="patient_id",
        how="inner"
    )

    full_healthcare_df = treatments_df.merge(
        appointments_patients_df,
        on="appointment_id",
        how="inner"
    )

    return appointments_patients_df, full_healthcare_df


# -----------------------------
# 8. Treatment cost summaries
# Per patient and per visit
# -----------------------------
def calculate_cost_summaries(full_healthcare_df):
    cost_per_patient = full_healthcare_df.groupby("patient_id")["cost"].sum().reset_index()
    cost_per_patient.rename(
        columns={"cost": "total_treatment_cost_per_patient"},
        inplace=True
    )

    cost_per_visit = full_healthcare_df.groupby("appointment_id")["cost"].sum().reset_index()
    cost_per_visit.rename(
        columns={"cost": "total_treatment_cost_per_visit"},
        inplace=True
    )

    return cost_per_patient, cost_per_visit


# -----------------------------
# 9. NumPy statistical summaries
# -----------------------------
def calculate_numpy_statistics(full_healthcare_df, appointments_df, treatments_df):
    average_treatment_cost = np.mean(full_healthcare_df["cost"])
    median_visit_duration = np.median(appointments_df["visit_duration_minutes"])
    std_treatment_duration = np.std(treatments_df["duration_minutes"])

    stats_report = {
        "average_treatment_cost": round(float(average_treatment_cost), 2),
        "median_visit_duration": round(float(median_visit_duration), 2),
        "std_treatment_duration": round(float(std_treatment_duration), 2)
    }

    print("Average treatment cost:", stats_report["average_treatment_cost"])
    print("Median visit duration:", stats_report["median_visit_duration"])
    print("Standard deviation treatment duration:", stats_report["std_treatment_duration"])

    return stats_report


# -----------------------------
# 10. Flag frequent visits
# threshold: more than 3 visits per month
# -----------------------------
def flag_frequent_visits(appointments_df):
    appointments_df["appointment_month"] = appointments_df["start_time"].dt.to_period("M").astype(str)

    monthly_visits = appointments_df.groupby(
        ["patient_id", "appointment_month"]
    ).size().reset_index(name="monthly_visit_count")

    monthly_visits["frequent_visit_flag"] = monthly_visits["monthly_visit_count"] > 3

    return monthly_visits


# -----------------------------
# 11. Detect overlapping appointments
# -----------------------------
def detect_overlapping_appointments(appointments_df):
    appointments_sorted = appointments_df.sort_values(
        by=["patient_id", "start_time"]
    )

    appointments_sorted["previous_end_time"] = appointments_sorted.groupby("patient_id")["end_time"].shift(1)

    overlapping_appointments = appointments_sorted[
        appointments_sorted["start_time"] < appointments_sorted["previous_end_time"]
    ]

    print("Overlapping appointments:", len(overlapping_appointments))

    return overlapping_appointments


# -----------------------------
# 12. Identify high-cost treatment outliers
# Using NumPy: cost > mean + 2 * standard deviation
# -----------------------------
def identify_high_cost_treatments(treatments_df):
    mean_cost = np.mean(treatments_df["cost"])
    std_cost = np.std(treatments_df["cost"])

    outlier_threshold = mean_cost + (2 * std_cost)

    high_cost_treatments = treatments_df[
        treatments_df["cost"] > outlier_threshold
    ]

    print("High-cost treatment outliers:", len(high_cost_treatments))

    return high_cost_treatments


# -----------------------------
# 13. Monthly appointment and treatment counts
# -----------------------------
def aggregate_monthly_counts(appointments_df, full_healthcare_df):
    appointments_df["appointment_month"] = appointments_df["start_time"].dt.to_period("M").astype(str)
    full_healthcare_df["appointment_month"] = full_healthcare_df["start_time"].dt.to_period("M").astype(str)

    monthly_appointments = appointments_df.groupby(
        "appointment_month"
    ).size().reset_index(name="appointment_count")

    monthly_treatments = full_healthcare_df.groupby(
        "appointment_month"
    ).size().reset_index(name="treatment_count")

    monthly_summary = monthly_appointments.merge(
        monthly_treatments,
        on="appointment_month",
        how="left"
    )

    return monthly_summary


# -----------------------------
# 14. Save transformed outputs
# -----------------------------
def save_outputs(
    patients_df,
    appointments_df,
    treatments_df,
    full_healthcare_df,
    cost_per_patient,
    cost_per_visit,
    monthly_visits,
    overlapping_appointments,
    high_cost_treatments,
    monthly_summary,
    stats_report
):
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    patients_df.to_csv(PROCESSED_DIR / "clean_patients.csv", index=False)
    appointments_df.to_csv(PROCESSED_DIR / "clean_appointments.csv", index=False)
    treatments_df.to_csv(PROCESSED_DIR / "clean_treatments.csv", index=False)

    full_healthcare_df.to_csv(PROCESSED_DIR / "merged_healthcare_data.csv", index=False)

    cost_per_patient.to_csv(REPORTS_DIR / "cost_per_patient.csv", index=False)
    cost_per_visit.to_csv(REPORTS_DIR / "cost_per_visit.csv", index=False)

    monthly_visits.to_csv(REPORTS_DIR / "frequent_visit_flags.csv", index=False)
    overlapping_appointments.to_csv(REPORTS_DIR / "overlapping_appointments.csv", index=False)
    high_cost_treatments.to_csv(REPORTS_DIR / "high_cost_treatments.csv", index=False)
    monthly_summary.to_csv(REPORTS_DIR / "monthly_summary.csv", index=False)

    pd.DataFrame([stats_report]).to_csv(
        REPORTS_DIR / "transform_statistics_report.csv",
        index=False
    )

    print("Transform output files saved successfully")


# -----------------------------
# Main execution
# -----------------------------
if __name__ == "__main__":
    patients_df, appointments_df, treatments_df = load_data()

    patients_df = normalize_patients(patients_df)
    appointments_df = normalize_appointments(appointments_df)
    treatments_df = normalize_treatments(treatments_df)

    patients_df, appointments_df, treatments_df = remove_duplicates_and_invalid_rows(
        patients_df,
        appointments_df,
        treatments_df
    )

    appointments_df = calculate_visit_duration(appointments_df)

    appointments_patients_df, full_healthcare_df = merge_datasets(
        patients_df,
        appointments_df,
        treatments_df
    )

    cost_per_patient, cost_per_visit = calculate_cost_summaries(
        full_healthcare_df
    )

    stats_report = calculate_numpy_statistics(
        full_healthcare_df,
        appointments_df,
        treatments_df
    )

    monthly_visits = flag_frequent_visits(
        appointments_df
    )

    overlapping_appointments = detect_overlapping_appointments(
        appointments_df
    )

    high_cost_treatments = identify_high_cost_treatments(
        treatments_df
    )

    monthly_summary = aggregate_monthly_counts(
        appointments_df,
        full_healthcare_df
    )

    save_outputs(
        patients_df,
        appointments_df,
        treatments_df,
        full_healthcare_df,
        cost_per_patient,
        cost_per_visit,
        monthly_visits,
        overlapping_appointments,
        high_cost_treatments,
        monthly_summary,
        stats_report
    )

    print("Transform phase completed successfully")