
import duckdb
import pytest

from warehouse.local.connection import get_connection
from warehouse.local.flight_loader import load_flights
from warehouse.local.analytics import build_analytics
from warehouse.local.data_quality import run_data_quality_checks
from warehouse.local.generators.flight_fixtures import generate_flight_fixtures


@pytest.fixture
def quality_warehouse(tmp_path):
    source = tmp_path / "parquet"
    source.mkdir()

    database = tmp_path / "airline.duckdb"

    df = generate_flight_fixtures(100, seed=42)

    con = duckdb.connect(":memory:")
    con.register("flights_df", df)

    con.execute(f"""
        COPY flights_df TO '{source.as_posix()}'
        (FORMAT PARQUET, PARTITION_BY (flight_year, flight_month))
    """)

    con.close()

    load_flights(source, database)

    return database


def test_data_quality_passes_for_valid_data(quality_warehouse):
    result = run_data_quality_checks(quality_warehouse)

    assert result["total_rows"] == 100
    assert result["quality_status"] == "PASS"

    for metric, value in result.items():
        if metric not in ("total_rows", "quality_status"):
            assert value == 0


def test_data_quality_summary_is_persisted(quality_warehouse):
    run_data_quality_checks(quality_warehouse)

    con = get_connection(quality_warehouse)

    result = con.execute("""
        SELECT total_rows, quality_status
        FROM airline_analytics.data_quality_summary
    """).fetchone()

    con.close()

    assert result == (100, "PASS")



def test_data_quality_detects_duplicate_flight_ids(quality_warehouse):
    con = get_connection(quality_warehouse)

    con.execute("""
        INSERT INTO airline_staging.flights
        SELECT *
        FROM airline_staging.flights
        LIMIT 1
    """)

    con.close()

    result = run_data_quality_checks(quality_warehouse)

    assert result["duplicate_flight_ids"] == 1
    assert result["quality_status"] == "FAIL"


def test_data_quality_detects_invalid_airport_routes(quality_warehouse):
    con = get_connection(quality_warehouse)

    con.execute("""
        UPDATE airline_staging.flights
        SET destination_airport = origin_airport
        WHERE flight_id = (
            SELECT flight_id
            FROM airline_staging.flights
            LIMIT 1
        )
    """)

    con.close()

    result = run_data_quality_checks(quality_warehouse)

    assert result["invalid_airport_routes"] == 1
    assert result["quality_status"] == "FAIL"
