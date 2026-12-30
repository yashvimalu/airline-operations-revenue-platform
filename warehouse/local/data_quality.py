
from warehouse.local.connection import (
    DEFAULT_DATABASE,
    get_connection,
    initialize_schemas,
)


def run_data_quality_checks(database_path=DEFAULT_DATABASE) -> dict:
    """Run staging data quality checks and persist a summary."""

    connection = get_connection(database_path)

    try:
        initialize_schemas(connection)

        query = """
            SELECT
                COUNT(*) AS total_rows,

                COUNT(*) FILTER (
                    WHERE flight_id IS NULL
                ) AS null_flight_ids,

                COUNT(*) - COUNT(DISTINCT flight_id)
                    AS duplicate_flight_ids,

                COUNT(*) FILTER (
                    WHERE airline_code IS NULL
                       OR origin_airport IS NULL
                       OR destination_airport IS NULL
                       OR scheduled_departure IS NULL
                       OR scheduled_arrival IS NULL
                       OR flight_status IS NULL
                ) AS null_required_fields,

                COUNT(*) FILTER (
                    WHERE origin_airport = destination_airport
                       OR origin_airport IS NULL
                       OR destination_airport IS NULL
                ) AS invalid_airport_routes,

                COUNT(*) FILTER (
                    WHERE flight_status IS NULL
                       OR flight_status NOT IN (
                           'COMPLETED', 'DELAYED', 'CANCELLED'
                       )
                ) AS invalid_statuses,

                COUNT(*) FILTER (
                    WHERE passengers IS NULL
                       OR capacity IS NULL
                       OR passengers < 0
                       OR capacity <= 0
                       OR passengers > capacity
                ) AS invalid_passenger_counts,

                COUNT(*) FILTER (
                    WHERE scheduled_departure IS NOT NULL
                      AND scheduled_arrival IS NOT NULL
                      AND scheduled_arrival <= scheduled_departure
                ) AS invalid_schedule_times

            FROM airline_staging.flights
        """

        row = connection.execute(query).fetchone()

        columns = [
            "total_rows",
            "null_flight_ids",
            "duplicate_flight_ids",
            "null_required_fields",
            "invalid_airport_routes",
            "invalid_statuses",
            "invalid_passenger_counts",
            "invalid_schedule_times",
        ]

        results = dict(zip(columns, row))

        failure_metrics = [
            column for column in columns
            if column != "total_rows"
        ]

        results["quality_status"] = (
            "PASS"
            if results["total_rows"] > 0
            and all(results[column] == 0 for column in failure_metrics)
            else "FAIL"
        )

        connection.execute("""
            CREATE OR REPLACE TABLE
                airline_analytics.data_quality_summary AS
            SELECT
                CURRENT_TIMESTAMP AS checked_at,
                ? AS total_rows,
                ? AS null_flight_ids,
                ? AS duplicate_flight_ids,
                ? AS null_required_fields,
                ? AS invalid_airport_routes,
                ? AS invalid_statuses,
                ? AS invalid_passenger_counts,
                ? AS invalid_schedule_times,
                ? AS quality_status
        """, [
            results[column] for column in columns
        ] + [results["quality_status"]])

        print(f"Data quality report: {results}")

        return results

    finally:
        connection.close()
