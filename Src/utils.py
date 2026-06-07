import pandas as pd


def validate_schema(df, required_columns):
    missing_columns = []

    for col in required_columns:
        if col not in df.columns:
            missing_columns.append(col)

    return missing_columns


def handle_missing_values(df, required_columns):
    return df.dropna(subset=required_columns)


def remove_duplicates(df, key_column):
    return df.drop_duplicates(subset=[key_column])


def calculate_visit_duration(start_time, end_time):
    start_time = pd.to_datetime(start_time, errors="coerce")
    end_time = pd.to_datetime(end_time, errors="coerce")

    if pd.isnull(start_time) or pd.isnull(end_time):
        return None

    duration = (end_time - start_time).total_seconds() / 60
    return duration


def aggregate_treatment_costs(treatments_df):
    treatments_df["cost"] = pd.to_numeric(treatments_df["cost"], errors="coerce")

    result = treatments_df.groupby("appointment_id")["cost"].sum().reset_index()

    return result