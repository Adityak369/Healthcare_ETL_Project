import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "healthcare.db"


def check_optimization():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    print("Checking indexes:")

    cursor.execute("""
        SELECT name, tbl_name
        FROM sqlite_master
        WHERE type = 'index'
        ORDER BY tbl_name, name
    """)

    indexes = cursor.fetchall()

    for index in indexes:
        print(index)

    print("\nChecking monthly partition table:")

    cursor.execute("""
        SELECT COUNT(*)
        FROM fact_treatment_monthly_partition
    """)

    partition_count = cursor.fetchone()[0]

    print("fact_treatment_monthly_partition rows:", partition_count)

    print("\nChecking treatment month values:")

    cursor.execute("""
        SELECT treatment_month, COUNT(*)
        FROM fact_treatment_monthly_partition
        GROUP BY treatment_month
        ORDER BY treatment_month
        LIMIT 10
    """)

    months = cursor.fetchall()

    for month in months:
        print(month)

    conn.close()

    print("\nPerformance optimization check completed")


if __name__ == "__main__":
    check_optimization()