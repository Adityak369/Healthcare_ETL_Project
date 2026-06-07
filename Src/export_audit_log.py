import sqlite3
import pandas as pd
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_FILE = BASE_DIR / "healthcare.db"
DELIVERABLE_REPORTS_DIR = BASE_DIR / "deliverables" / "reports"


def export_audit_log():
    conn = sqlite3.connect(DB_FILE)

    query = """
        SELECT *
        FROM etl_audit_log
        ORDER BY audit_id DESC
    """

    audit_df = pd.read_sql_query(query, conn)

    DELIVERABLE_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    audit_df.to_csv(
        DELIVERABLE_REPORTS_DIR / "etl_audit_log.csv",
        index=False
    )

    conn.close()

    print("etl_audit_log.csv exported to deliverables/reports")


if __name__ == "__main__":
    export_audit_log()