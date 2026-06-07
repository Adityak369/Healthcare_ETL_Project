import pandas as pd
from pathlib import Path


# -----------------------------
# File paths
# -----------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

PATIENTS_FILE = BASE_DIR / "data" / "raw" / "patients.csv"
APPOINTMENTS_FILE = BASE_DIR / "data" / "raw" / "appointments.csv"
TREATMENTS_FILE = BASE_DIR / "data" / "raw" / "treatments.csv"
REPORT_FILE = BASE_DIR / "reports" / "data_quality_report_extract.csv"


# -----------------------------
# Required schemas
# -----------------------------
REQUIRED_COLUMNS = {
    "patients": ["patient_id", "patient_name", "dob", "gender"],
    "appointments": ["appointment_id", "patient_id", "doctor_id", "start_time", "end_time"],
    "treatments": ["treatment_id", "appointment_id", "treatment_type", "duration_minutes", "cost"]
}


# -----------------------------
# 1. Load CSV files
# -----------------------------
def load_csv_files():
    patients_df = pd.read_csv(PATIENTS_FILE)
    appointments_df = pd.read_csv(APPOINTMENTS_FILE)
    treatments_df = pd.read_csv(TREATMENTS_FILE)

    print("CSV files loaded successfully")
    print("Patients rows:", len(patients_df))
    print("Appointments rows:", len(appointments_df))
    print("Treatments rows:", len(treatments_df))

    return patients_df, appointments_df, treatments_df


# -----------------------------
# 2. Validate schema - missing columns
# -----------------------------
def validate_schema(df, table_name):
    required_cols = REQUIRED_COLUMNS[table_name]
    missing_cols = []

    for col in required_cols:
        if col not in df.columns:
            missing_cols.append(col)

    if missing_cols:
        print(f"{table_name} missing columns:", missing_cols)
    else:
        print(f"{table_name} schema validation passed")

    return missing_cols


# -----------------------------
# 3. Validate incorrect data types
# -----------------------------
def validate_data_types(patients_df, appointments_df, treatments_df):
    print("\n--- Data Type Validation ---")

    datatype_report = {
        "invalid_patient_id": int(pd.to_numeric(patients_df["patient_id"], errors="coerce").isnull().sum()),
        "invalid_appointment_id": int(pd.to_numeric(appointments_df["appointment_id"], errors="coerce").isnull().sum()),
        "invalid_appointment_patient_id": int(pd.to_numeric(appointments_df["patient_id"], errors="coerce").isnull().sum()),
        "invalid_doctor_id": int(pd.to_numeric(appointments_df["doctor_id"], errors="coerce").isnull().sum()),
        "invalid_treatment_id": int(pd.to_numeric(treatments_df["treatment_id"], errors="coerce").isnull().sum()),
        "invalid_treatment_appointment_id": int(pd.to_numeric(treatments_df["appointment_id"], errors="coerce").isnull().sum()),
        "invalid_duration_minutes": int(pd.to_numeric(treatments_df["duration_minutes"], errors="coerce").isnull().sum()),
        "invalid_cost": int(pd.to_numeric(treatments_df["cost"], errors="coerce").isnull().sum()),
        "invalid_dob": int(pd.to_datetime(patients_df["dob"], errors="coerce").isnull().sum()),
        "invalid_start_time": int(pd.to_datetime(appointments_df["start_time"], errors="coerce").isnull().sum()),
        "invalid_end_time": int(pd.to_datetime(appointments_df["end_time"], errors="coerce").isnull().sum())
    }

    for key, value in datatype_report.items():
        print(key, ":", value)

    return datatype_report


# -----------------------------
# 4. Identify null patient IDs
# -----------------------------
def check_null_patient_ids(patients_df, appointments_df):
    null_patient_ids_patients = int(patients_df["patient_id"].isnull().sum())
    null_patient_ids_appointments = int(appointments_df["patient_id"].isnull().sum())

    print("Null patient_id in patients:", null_patient_ids_patients)
    print("Null patient_id in appointments:", null_patient_ids_appointments)

    return {
        "null_patient_ids_patients": null_patient_ids_patients,
        "null_patient_ids_appointments": null_patient_ids_appointments
    }


# -----------------------------
# 5. Detect duplicates
# -----------------------------
def detect_duplicates(patients_df, appointments_df, treatments_df):
    duplicate_patients = int(patients_df.duplicated(subset=["patient_id"]).sum())
    duplicate_appointments = int(appointments_df.duplicated(subset=["appointment_id"]).sum())
    duplicate_treatments = int(treatments_df.duplicated(subset=["treatment_id"]).sum())

    print("Duplicate patients:", duplicate_patients)
    print("Duplicate appointments:", duplicate_appointments)
    print("Duplicate treatments:", duplicate_treatments)

    return {
        "duplicate_patients": duplicate_patients,
        "duplicate_appointments": duplicate_appointments,
        "duplicate_treatments": duplicate_treatments
    }


# -----------------------------
# 6. Detect orphan appointments
# -----------------------------
def detect_orphan_appointments(patients_df, appointments_df):
    valid_patient_ids = set(patients_df["patient_id"].dropna())

    orphan_appointments = appointments_df[
        ~appointments_df["patient_id"].isin(valid_patient_ids)
    ]

    print("Orphan appointments:", len(orphan_appointments))

    return orphan_appointments


# -----------------------------
# 7. Detect orphan treatments
# -----------------------------
def detect_orphan_treatments(appointments_df, treatments_df):
    valid_appointment_ids = set(appointments_df["appointment_id"].dropna())

    orphan_treatments = treatments_df[
        ~treatments_df["appointment_id"].isin(valid_appointment_ids)
    ]

    print("Orphan treatments:", len(orphan_treatments))

    return orphan_treatments


# -----------------------------
# 8. Detect invalid dates
# -----------------------------
def detect_invalid_dates(patients_df, appointments_df):
    invalid_dob = int(pd.to_datetime(patients_df["dob"], errors="coerce").isnull().sum())
    invalid_start_time = int(pd.to_datetime(appointments_df["start_time"], errors="coerce").isnull().sum())
    invalid_end_time = int(pd.to_datetime(appointments_df["end_time"], errors="coerce").isnull().sum())

    print("Invalid DOB values:", invalid_dob)
    print("Invalid appointment start_time values:", invalid_start_time)
    print("Invalid appointment end_time values:", invalid_end_time)

    return {
        "invalid_patient_dob": invalid_dob,
        "invalid_appointment_start_time": invalid_start_time,
        "invalid_appointment_end_time": invalid_end_time
    }


# -----------------------------
# 9. Generate data quality report
# -----------------------------
def generate_data_quality_report(
    patients_df,
    appointments_df,
    treatments_df,
    missing_schema_report,
    datatype_report,
    null_id_report,
    duplicate_report,
    orphan_appointments,
    orphan_treatments,
    invalid_date_report
):
    report = {
        "patients_missing_values": str(patients_df.isnull().sum().to_dict()),
        "appointments_missing_values": str(appointments_df.isnull().sum().to_dict()),
        "treatments_missing_values": str(treatments_df.isnull().sum().to_dict()),

        "patients_missing_columns": str(missing_schema_report["patients"]),
        "appointments_missing_columns": str(missing_schema_report["appointments"]),
        "treatments_missing_columns": str(missing_schema_report["treatments"]),

        "duplicate_patients": duplicate_report["duplicate_patients"],
        "duplicate_appointments": duplicate_report["duplicate_appointments"],
        "duplicate_treatments": duplicate_report["duplicate_treatments"],

        "null_patient_ids_patients": null_id_report["null_patient_ids_patients"],
        "null_patient_ids_appointments": null_id_report["null_patient_ids_appointments"],

        "orphan_appointments": len(orphan_appointments),
        "orphan_treatments": len(orphan_treatments),

        "invalid_patient_dob": invalid_date_report["invalid_patient_dob"],
        "invalid_appointment_start_time": invalid_date_report["invalid_appointment_start_time"],
        "invalid_appointment_end_time": invalid_date_report["invalid_appointment_end_time"],

        "invalid_patient_id": datatype_report["invalid_patient_id"],
        "invalid_appointment_id": datatype_report["invalid_appointment_id"],
        "invalid_appointment_patient_id": datatype_report["invalid_appointment_patient_id"],
        "invalid_doctor_id": datatype_report["invalid_doctor_id"],
        "invalid_treatment_id": datatype_report["invalid_treatment_id"],
        "invalid_treatment_appointment_id": datatype_report["invalid_treatment_appointment_id"],
        "invalid_duration_minutes": datatype_report["invalid_duration_minutes"],
        "invalid_cost": datatype_report["invalid_cost"],
        "invalid_dob": datatype_report["invalid_dob"],
        "invalid_start_time": datatype_report["invalid_start_time"],
        "invalid_end_time": datatype_report["invalid_end_time"]
    }

    report_df = pd.DataFrame([report])
    report_df.to_csv(REPORT_FILE, index=False)

    print("Data quality report saved as reports/data_quality_report_extract.csv")


# -----------------------------
# Main execution
# -----------------------------
if __name__ == "__main__":
    patients_df, appointments_df, treatments_df = load_csv_files()

    missing_schema_report = {
        "patients": validate_schema(patients_df, "patients"),
        "appointments": validate_schema(appointments_df, "appointments"),
        "treatments": validate_schema(treatments_df, "treatments")
    }

    datatype_report = validate_data_types(patients_df, appointments_df, treatments_df)

    null_id_report = check_null_patient_ids(patients_df, appointments_df)

    duplicate_report = detect_duplicates(patients_df, appointments_df, treatments_df)

    orphan_appointments = detect_orphan_appointments(patients_df, appointments_df)

    orphan_treatments = detect_orphan_treatments(appointments_df, treatments_df)

    invalid_date_report = detect_invalid_dates(patients_df, appointments_df)

    generate_data_quality_report(
        patients_df,
        appointments_df,
        treatments_df,
        missing_schema_report,
        datatype_report,
        null_id_report,
        duplicate_report,
        orphan_appointments,
        orphan_treatments,
        invalid_date_report
    )

    print("Extract phase completed successfully")