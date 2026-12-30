
from datetime import datetime, timezone
from pathlib import Path
import shutil

import duckdb

from airflow.sdk import dag, task


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_ROOT / "data" / "fixtures" / "demo_flights"


@dag(
    dag_id="airline_operations_pipeline",
    description="Generate flight data, load DuckDB and build analytics",
    start_date=datetime(2025, 1, 1, tzinfo=timezone.utc),
    schedule=None,
    catchup=False,
    tags=["airline", "data-engineering", "local"],
)
def airline_operations_pipeline():

    @task
    def generate_flight_data():
        from warehouse.local.generators.flight_fixtures import (
            generate_flight_fixtures,
        )

        df = generate_flight_fixtures(count=1000, seed=42)

        if FIXTURE_PATH.exists():
            shutil.rmtree(FIXTURE_PATH)

        FIXTURE_PATH.mkdir(parents=True, exist_ok=True)

        connection = duckdb.connect(":memory:")

        try:
            connection.register("flights_df", df)

            connection.execute(f"""
                COPY flights_df TO '{FIXTURE_PATH.as_posix()}'
                (
                    FORMAT PARQUET,
                    PARTITION_BY (flight_year, flight_month)
                )
            """)
        finally:
            connection.close()

        return len(df)

    @task
    def load_staging():
        from warehouse.local.flight_loader import load_flights

        return load_flights()

    @task
    def build_warehouse():
        from warehouse.local.analytics import build_analytics

        build_analytics()

        return "Warehouse and analytics tables created successfully"

    generated = generate_flight_data()
    loaded = load_staging()
    analytics = build_warehouse()

    generated >> loaded >> analytics


airline_operations_pipeline()