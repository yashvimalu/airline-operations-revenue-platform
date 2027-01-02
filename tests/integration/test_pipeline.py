
import duckdb

from warehouse.local.generators.flight_fixtures import (
    generate_flight_fixtures,
)
from warehouse.local.flight_loader import load_flights
from warehouse.local.analytics import build_analytics
from warehouse.local.data_quality import run_data_quality_checks
from warehouse.local.reconciliation import reconcile_warehouse


def test_complete_airline_pipeline(tmp_path):
    # 1. Generate synthetic flight data
    flights = generate_flight_fixtures(count=1000, seed=42)

    parquet_path = tmp_path / "parquet"
    parquet_path.mkdir()

    database_path = tmp_path / "airline_test.duckdb"

    # 2. Write partitioned Parquet fixtures
    connection = duckdb.connect(":memory:")

    try:
        connection.register("flights_df", flights)

        connection.execute(f"""
            COPY flights_df TO '{parquet_path.as_posix()}'
            (
                FORMAT PARQUET,
                PARTITION_BY (flight_year, flight_month)
            )
        """)
    finally:
        connection.close()

    # 3. Load data into staging
    loaded_count = load_flights(
        source_path=parquet_path,
        database_path=database_path,
    )

    assert loaded_count == len(flights)

    # 4. Build warehouse and analytics tables
    build_analytics(database_path=database_path)

    # 5. Run data quality checks
    quality = run_data_quality_checks(
        database_path=database_path
    )

    assert quality["quality_status"] == "PASS"
    assert quality["total_rows"] == len(flights)

    # 6. Reconcile staging, warehouse and analytics
    reconciliation = reconcile_warehouse(
        database_path=database_path
    )

    assert reconciliation["reconciliation_status"] == "PASS"
    assert reconciliation["staging_count"] == len(flights)
    assert reconciliation["warehouse_count"] == len(flights)
    assert reconciliation["duplicate_count"] == 0


def test_pipeline_detects_duplicate_flight_ids(tmp_path):
    flights = generate_flight_fixtures(count=100, seed=42)

    # Introduce a duplicate flight ID
    flights.loc[1, "flight_id"] = flights.loc[0, "flight_id"]

    parquet_path = tmp_path / "parquet"
    parquet_path.mkdir()
    database_path = tmp_path / "airline_test.duckdb"

    connection = duckdb.connect(":memory:")
    try:
        connection.register("flights_df", flights)
        connection.execute(f"""
            COPY flights_df TO '{parquet_path.as_posix()}'
            (FORMAT PARQUET, PARTITION_BY (flight_year, flight_month))
        """)
    finally:
        connection.close()

    load_flights(parquet_path, database_path)
    build_analytics(database_path)

    quality = run_data_quality_checks(database_path)

    assert quality["quality_status"] == "FAIL"
    assert quality["duplicate_flight_ids"] == 1


def test_pipeline_detects_invalid_airport_routes(tmp_path):
    flights = generate_flight_fixtures(count=100, seed=42)

    flights.loc[0, "destination_airport"] = flights.loc[0, "origin_airport"]

    parquet_path = tmp_path / "parquet"
    parquet_path.mkdir()
    database_path = tmp_path / "airline_test.duckdb"

    connection = duckdb.connect(":memory:")
    try:
        connection.register("flights_df", flights)
        connection.execute(f"""
            COPY flights_df TO '{parquet_path.as_posix()}'
            (FORMAT PARQUET, PARTITION_BY (flight_year, flight_month))
        """)
    finally:
        connection.close()

    load_flights(parquet_path, database_path)
    build_analytics(database_path)

    quality = run_data_quality_checks(database_path)

    assert quality["quality_status"] == "FAIL"
    assert quality["invalid_airport_routes"] == 1
