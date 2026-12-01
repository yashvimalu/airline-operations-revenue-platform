from pathlib import Path

import duckdb


DEFAULT_DATABASE = Path(
    "data/warehouse/airline.duckdb"
)


def get_connection(
    database_path: str | Path = DEFAULT_DATABASE,
) -> duckdb.DuckDBPyConnection:
    """Create a local analytical database connection."""

    if str(database_path) == ":memory:":
        return duckdb.connect(":memory:")

    path = Path(database_path)

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    return duckdb.connect(str(path))


def initialize_schemas(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """Initialize local warehouse schemas."""

    schemas = (
        "airline_staging",
        "airline_warehouse",
        "airline_analytics",
    )

    for schema in schemas:

        connection.execute(
            f"CREATE SCHEMA IF NOT EXISTS {schema}"
        )