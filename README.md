# Healthcare ETL Capstone Project

## Project Overview

This project builds an ETL pipeline for healthcare patient visit and treatment data. The pipeline extracts raw CSV files, validates data quality, transforms and enriches records, loads clean data into a SQLite database, and runs SQL analytics for reporting.

## Technology Used

- Python
- Pandas
- NumPy
- SQLite
- Pytest
- Logging

## Project Architecture

The project follows this flow:

1. Generate sample healthcare CSV data
2. Extract raw patient, appointment, and treatment data
3. Validate schema, missing values, duplicates, invalid dates, and orphan records
4. Transform and normalize records
5. Calculate visit duration and treatment cost metrics
6. Load clean data into SQLite dimension and fact tables
7. Run SQL analytics queries
8. Save audit results and performance reports

## Folder Structure

```text
Healthcare_ETL_Project
├── src
├── data
│   ├── raw
│   └── processed
├── reports
├── logs
├── tests
├── sql
├── deliverables
└── healthcare.db