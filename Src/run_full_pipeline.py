import subprocess
import sys


def run_step(step_name, command):
    print("\n" + "=" * 60)
    print(f"RUNNING: {step_name}")
    print("=" * 60)

    result = subprocess.run(command, shell=True)

    if result.returncode != 0:
        print(f"\nFAILED: {step_name}")
        sys.exit(1)

    print(f"\nCOMPLETED: {step_name}")


if __name__ == "__main__":

    run_step(
        "Generate Sample Data",
        "python Src/generate_data.py"
    )

    run_step(
        "Extract Phase",
        "python Src/extract_healthcare.py"
    )

    run_step(
        "Transform Phase",
        "python Src/transform_healthcare.py"
    )

    run_step(
        "OOP ETL Pipeline",
        "python Src/healthcare_etl_oop.py"
    )

    run_step(
        "Unit Tests",
        "python -m pytest tests/test_healthcare_etl.py"
    )

    run_step(
        "Load SQLite",
        "python Src/load_sqlite.py"
    )

    run_step(
        "SQL Analytics",
        "python Src/run_analytics.py"
    )

    run_step(
        "Data Quality Audit",
        "python Src/audit_data_quality.py"
    )

    run_step(
        "Performance Optimization",
        "python Src/performance_optimization.py"
    )

    print("\n" + "=" * 60)
    print("HEALTHCARE ETL PROJECT COMPLETED SUCCESSFULLY")
    print("=" * 60)