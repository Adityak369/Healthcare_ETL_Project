# Healthcare Star Schema ERD

```mermaid
erDiagram
    dim_patient ||--o{ dim_appointment : has
    dim_doctor ||--o{ dim_appointment : handles
    dim_appointment ||--o{ fact_treatment : contains

    dim_patient {
        INTEGER patient_id PK
        TEXT patient_name
        TEXT dob
        TEXT gender
    }

    dim_doctor {
        INTEGER doctor_id PK
    }

    dim_appointment {
        INTEGER appointment_id PK
        INTEGER patient_id FK
        INTEGER doctor_id FK
        TEXT start_time
        TEXT end_time
        REAL visit_duration_minutes
    }

    fact_treatment {
        INTEGER treatment_id PK
        INTEGER appointment_id FK
        TEXT treatment_type
        REAL duration_minutes
        REAL cost
    }

    etl_audit_log {
        INTEGER audit_id PK
        TEXT audit_timestamp
        INTEGER rows_extracted
        INTEGER rows_transformed
        INTEGER rows_loaded
        INTEGER invalid_or_missing_rows
        INTEGER duplicate_patients
        INTEGER duplicate_appointments
        INTEGER duplicate_treatments
        INTEGER orphan_treatments
        INTEGER duplicate_appointment_ids
        INTEGER invalid_appointment_durations
        TEXT audit_status
    }