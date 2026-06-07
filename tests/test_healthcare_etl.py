import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_FOLDER = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_FOLDER))

import pandas as pd
from utils import calculate_visit_duration, aggregate_treatment_costs, remove_duplicates


def test_visit_duration_computation():
    start_time = "2026-01-01 10:00:00"
    end_time = "2026-01-01 11:30:00"

    duration = calculate_visit_duration(start_time, end_time)

    assert duration == 90


def test_treatment_cost_aggregation():
    treatments_df = pd.DataFrame({
        "appointment_id": [1, 1, 2],
        "cost": [100, 200, 300]
    })

    result = aggregate_treatment_costs(treatments_df)

    appointment_1_cost = result[result["appointment_id"] == 1]["cost"].iloc[0]

    assert appointment_1_cost == 300


def test_patient_duplicates_detection():
    patients_df = pd.DataFrame({
        "patient_id": [1, 1, 2],
        "patient_name": ["John", "John", "Mary"]
    })

    result = remove_duplicates(patients_df, "patient_id")

    assert len(result) == 2