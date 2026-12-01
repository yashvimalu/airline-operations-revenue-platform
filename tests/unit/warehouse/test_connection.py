from warehouse.local.connection import (
    get_connection,
    initialize_schemas,
)


def test_in_memory_connection():

    with get_connection(":memory:") as connection:

        result = connection.execute(
            "SELECT 1"
        ).fetchone()

        assert result == (1,)


def test_persistent_connection(tmp_path):

    database = tmp_path / "test.duckdb"

    with get_connection(database) as connection:

        connection.execute(
            "CREATE TABLE test_table (id INTEGER)"
        )

        connection.execute(
            "INSERT INTO test_table VALUES (1)"
        )

    assert database.exists()

    with get_connection(database) as connection:

        result = connection.execute(
            "SELECT id FROM test_table"
        ).fetchone()

        assert result == (1,)


def test_schema_initialization():

    with get_connection(":memory:") as connection:

        initialize_schemas(connection)

        rows = connection.execute(
            """
            SELECT schema_name
            FROM information_schema.schemata
            """
        ).fetchall()

        schemas = {row[0] for row in rows}

        assert {
            "airline_staging",
            "airline_warehouse",
            "airline_analytics",
        }.issubset(schemas)


def test_schema_initialization_is_repeatable():

    with get_connection(":memory:") as connection:

        initialize_schemas(connection)
        initialize_schemas(connection)

        result = connection.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.schemata
            WHERE schema_name IN (
                'airline_staging',
                'airline_warehouse',
                'airline_analytics'
            )
            """
        ).fetchone()

        assert result == (3,)