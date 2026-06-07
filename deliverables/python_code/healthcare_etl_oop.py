import pandas as pd
import numpy as np
import logging
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

LOG_FILE = BASE_DIR / "logs" / "etl_pipeline.log"
METRICS_FILE = BASE_DIR / "reports" / "etl_metrics.csv"

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"


logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class HealthcareETL:
    def __init__(self, patients_file, appointments_file, treatments_file):
        self.patients_file = patients_file
        self.appointments_file = appointments_file
        self.treatments_file = treatments_file

        self.patients_df = None
        self.appointments_df = None
        self.treatments_df = None
        self.full_healthcare_df = None

        self.metrics = {
            "patients_rows_extracted": 0,
            "appointments_rows_extracted": 0,
            "treatments_rows_extracted": 0,
            "patients_rows_transformed": 0,
            "appointments_rows_transformed": 0,
            "treatments_rows_transformed": 0,
            "invalid_records": 0,
            "rows_loaded": 0
        }

    def extract(self):
        logging.info("Extract step started")

        try:
            self.patients_df = pd.read_csv(self.patients_file)
            self.appointments_df = pd.read_csv(self.appointments_file)
            self.treatments_df = pd.read_csv(self.treatments_file)

            self.metrics["patients_rows_extracted"] = len(self.patients_df)
            self.metrics["appointments_rows_extracted"] = len(self.appointments_df)
            self.metrics["treatments_rows_extracted"] = len(self.treatments_df)

            logging.info("Extract step completed successfully")
            print("Extract completed")

        except Exception as e:
            logging.error(f"Extract failed: {e}")
            print("Extract failed:", e)

    def validate(self):
        logging.info("Validation step started")

        invalid_patients = self.patients_df.isnull().sum().sum()
        invalid_appointments = self.appointments_df.isnull().sum().sum()
        invalid_treatments = self.treatments_df.isnull().sum().sum()

        self.metrics["invalid_records"] = int(
            invalid_patients + invalid_appointments + invalid_treatments
        )

        logging.info("Validation step completed")
        print("Validation completed")

    def transform(self):
        logging.info("Transform step started")

        self.patients_df["patient_name"] = self.patients_df["patient_name"].astype(str).str.strip().str.title()
        self.patients_df["gender"] = self.patients_df["gender"].astype(str).str.strip().str.upper()
        self.patients_df["dob"] = pd.to_datetime(self.patients_df["dob"], errors="coerce")

        self.appointments_df["start_time"] = pd.to_datetime(self.appointments_df["start_time"], errors="coerce")
        self.appointments_df["end_time"] = pd.to_datetime(self.appointments_df["end_time"], errors="coerce")

        self.treatments_df["duration_minutes"] = pd.to_numeric(
            self.treatments_df["duration_minutes"],
            errors="coerce"
        )

        self.treatments_df["cost"] = pd.to_numeric(
            self.treatments_df["cost"],
            errors="coerce"
        )

        self.patients_df = self.patients_df.drop_duplicates(subset=["patient_id"])
        self.appointments_df = self.appointments_df.drop_duplicates(subset=["appointment_id"])
        self.treatments_df = self.treatments_df.drop_duplicates(subset=["treatment_id"])

        self.patients_df = self.patients_df.dropna(subset=["patient_id", "patient_name", "dob"])
        self.appointments_df = self.appointments_df.dropna(
            subset=["appointment_id", "patient_id", "doctor_id", "start_time", "end_time"]
        )
        self.treatments_df = self.treatments_df.dropna(
            subset=["treatment_id", "appointment_id", "duration_minutes", "cost"]
        )

        self.appointments_df["visit_duration_minutes"] = (
            self.appointments_df["end_time"] - self.appointments_df["start_time"]
        ).dt.total_seconds() / 60

        self.appointments_df = self.appointments_df[
            self.appointments_df["visit_duration_minutes"] > 0
        ]

        self.metrics["patients_rows_transformed"] = len(self.patients_df)
        self.metrics["appointments_rows_transformed"] = len(self.appointments_df)
        self.metrics["treatments_rows_transformed"] = len(self.treatments_df)

        logging.info("Transform step completed")
        print("Transform completed")

    def enrich(self):
        logging.info("Enrich step started")

        appointments_patients_df = self.appointments_df.merge(
            self.patients_df,
            on="patient_id",
            how="inner"
        )

        self.full_healthcare_df = self.treatments_df.merge(
            appointments_patients_df,
            on="appointment_id",
            how="inner"
        )

        average_treatment_cost = np.mean(self.full_healthcare_df["cost"])
        median_visit_duration = np.median(self.appointments_df["visit_duration_minutes"])
        std_treatment_duration = np.std(self.treatments_df["duration_minutes"])

        stats_report = {
            "average_treatment_cost": round(float(average_treatment_cost), 2),
            "median_visit_duration": round(float(median_visit_duration), 2),
            "std_treatment_duration": round(float(std_treatment_duration), 2)
        }

        pd.DataFrame([stats_report]).to_csv(
            REPORTS_DIR / "oop_statistics_report.csv",
            index=False
        )

        logging.info("Enrich step completed")
        print("Enrich completed")

    def load(self, db_connection=None):
        logging.info("Load step started")

        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

        self.patients_df.to_csv(PROCESSED_DIR / "oop_clean_patients.csv", index=False)
        self.appointments_df.to_csv(PROCESSED_DIR / "oop_clean_appointments.csv", index=False)
        self.treatments_df.to_csv(PROCESSED_DIR / "oop_clean_treatments.csv", index=False)
        self.full_healthcare_df.to_csv(PROCESSED_DIR / "oop_merged_healthcare_data.csv", index=False)

        self.metrics["rows_loaded"] = len(self.full_healthcare_df)

        logging.info("Load step completed")
        print("Load completed")

    def save_metrics(self):
        pd.DataFrame([self.metrics]).to_csv(METRICS_FILE, index=False)
        print("ETL metrics saved")

    def run(self):
        logging.info("ETL pipeline started")

        self.extract()
        self.validate()
        self.transform()
        self.enrich()
        self.load()
        self.save_metrics()

        logging.info("ETL pipeline completed")
        print("Healthcare ETL pipeline completed successfully")


if __name__ == "__main__":
    etl = HealthcareETL(
        patients_file=RAW_DIR / "patients.csv",
        appointments_file=RAW_DIR / "appointments.csv",
        treatments_file=RAW_DIR / "treatments.csv"
    )

    etl.run()