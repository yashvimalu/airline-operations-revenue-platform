
from pathlib import Path

from warehouse.local.connection import (
    get_connection,
    initialize_schemas,
    DEFAULT_DATABASE,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "fixtures" / "demo_flights"


def load_flights(
    source_path: str | Path = DEFAULT_SOURCE,
    database_path: str | Path = DEFAULT_DATABASE,
) -> int:
    source = Path(source_path).resolve()

    if not source.exists() or not list(source.rglob("*.parquet")):
        raise FileNotFoundError(f"No Parquet files found: {source}")

    connection = get_connection(database_path)

    try:
        initialize_schemas(connection)

        connection.execute(f"""
            CREATE OR REPLACE TABLE airline_staging.flights AS
            SELECT *
            FROM read_parquet(
                '{source.as_posix()}/**/*.parquet',
                hive_partitioning = true
            )
        """)

        return connection.execute(
            "SELECT COUNT(*) FROM airline_staging.flights"
        ).fetchone()[0]

    finally:
        connection.close()
