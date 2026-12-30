
import duckdb
import pytest

from warehouse.local.flight_loader import load_flights
from warehouse.local.analytics import build_analytics
from warehouse.local.generators.flight_fixtures import generate_flight_fixtures


@pytest.fixture
def warehouse(tmp_path):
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
    build_analytics(database)

    yield database
