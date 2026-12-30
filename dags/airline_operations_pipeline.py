
from datetime import datetime, timezone
from pathlib import Path
import shutil

import duckdb

from airflow.sdk import dag, task


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = PROJECT_ROOT / "data" / "fixtures" / "demo_flights"


@dag(
    dag_id="airline_operations_pipeline",
    description="Generate, validate, load and reconcile airline data",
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
    def validate_flight_data():
        from warehouse.local.connection import (
            DEFAULT_DATABASE,
            get_connection,
        )

        connection = get_connection(DEFAULT_DATABASE)

        try:
            checks = {
                "total_rows": """
                    SELECT COUNT(*)
                    FROM airline_staging.flights
                """,
                "null_flight_ids": """
                    SELECT COUNT(*)
                    FROM airline_staging.flights
                    WHERE flight_id IS NULL
                """,
                "duplicate_flight_ids": """
                    SELECT COUNT(*)
                    FROM (
                        SELECT flight_id
                        FROM airline_staging.flights
                        GROUP BY flight_id
                        HAVING COUNT(*) > 1
                    )
                """,
                "invalid_airport_routes": """
                    SELECT COUNT(*)
                    FROM airline_staging.flights
                    WHERE origin_airport IS NULL
                       OR destination_airport IS NULL
                       OR origin_airport = destination_airport
                """,
                "invalid_statuses": """
                    SELECT COUNT(*)
                    FROM airline_staging.flights
                    WHERE flight_status NOT IN (
                        'COMPLETED', 'DELAYED', 'CANCELLED'
                    )
                    OR flight_status IS NULL
                """,
                "invalid_passenger_counts": """
                    SELECT COUNT(*)
                    FROM airline_staging.flights
                    WHERE passengers IS NULL
                       OR capacity IS NULL
                       OR passengers < 0
                       OR capacity <= 0
                       OR passengers > capacity
                """,
            }

            results = {
                name: connection.execute(query).fetchone()[0]
                for name, query in checks.items()
            }

            print(f"Flight data quality results: {results}")

            if results["total_rows"] == 0:
                raise ValueError("Staging table contains no flight records")

            failures = {
                name: count
                for name, count in results.items()
                if name != "total_rows" and count > 0
            }

            if failures:
                raise ValueError(
                    f"Flight data quality validation failed: {failures}"
                )

            return results

        finally:
            connection.close()


    @task
    def generate_data_quality_report():
        from warehouse.local.data_quality import run_data_quality_checks

        results = run_data_quality_checks()

        if results["quality_status"] != "PASS":
            raise ValueError(
                f"Data quality report failed: {results}"
            )

        return results

    @task
    def build_warehouse():
        from warehouse.local.analytics import build_analytics

        build_analytics()

        return "Warehouse and analytics tables created successfully"

    @task
    def reconcile_warehouse():
        from warehouse.local.connection import (
            DEFAULT_DATABASE,
            get_connection,
        )

        connection = get_connection(DEFAULT_DATABASE)

        try:
            staging_count = connection.execute("""
                SELECT COUNT(*)
                FROM airline_staging.flights
            """).fetchone()[0]

            warehouse_count = connection.execute("""
                SELECT COUNT(*)
                FROM airline_warehouse.flights
            """).fetchone()[0]

            duplicate_count = connection.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT flight_id
                    FROM airline_warehouse.flights
                    GROUP BY flight_id
                    HAVING COUNT(*) > 1
                )
            """).fetchone()[0]

            result = {
                "staging_count": staging_count,
                "warehouse_count": warehouse_count,
                "duplicate_count": duplicate_count,
            }

            print(f"Warehouse reconciliation: {result}")

            if staging_count != warehouse_count:
                raise ValueError(
                    f"Staging and warehouse counts differ: {result}"
                )

            if duplicate_count > 0:
                raise ValueError(
                    f"Duplicate flight IDs found in warehouse: {result}"
                )

            return result

        finally:
            connection.close()


    generated = generate_flight_data()
    loaded = load_staging()
    validated = validate_flight_data()
    analytics = build_warehouse()
    quality_report = generate_data_quality_report()
    reconciled = reconcile_warehouse()

    generated >> loaded >> validated >> analytics
    analytics >> quality_report >> reconciled



airline_operations_pipeline()
