CREATE TABLE IF NOT EXISTS dim_patient (
    patient_id INTEGER PRIMARY KEY,
    patient_name TEXT NOT NULL,
    dob TEXT NOT NULL,
    gender TEXT
);

CREATE TABLE IF NOT EXISTS dim_doctor (
    doctor_id INTEGER PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS dim_appointment (
    appointment_id INTEGER PRIMARY KEY,
    patient_id INTEGER NOT NULL,
    doctor_id INTEGER NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    visit_duration_minutes REAL NOT NULL,
    FOREIGN KEY (patient_id) REFERENCES dim_patient(patient_id),
    FOREIGN KEY (doctor_id) REFERENCES dim_doctor(doctor_id)
);

CREATE TABLE IF NOT EXISTS fact_treatment (
    treatment_id INTEGER PRIMARY KEY,
    appointment_id INTEGER NOT NULL,
    treatment_type TEXT NOT NULL,
    duration_minutes REAL NOT NULL,
    cost REAL NOT NULL,
    FOREIGN KEY (appointment_id) REFERENCES dim_appointment(appointment_id)
);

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
);

CREATE INDEX IF NOT EXISTS idx_dim_patient_patient_id
ON dim_patient(patient_id);

CREATE INDEX IF NOT EXISTS idx_dim_appointment_appointment_id
ON dim_appointment(appointment_id);

CREATE INDEX IF NOT EXISTS idx_fact_treatment_treatment_id
ON fact_treatment(treatment_id);

CREATE INDEX IF NOT EXISTS idx_fact_treatment_appointment_id
ON fact_treatment(appointment_id);