
from warehouse.local.connection import (
    get_connection,
    initialize_schemas,
    DEFAULT_DATABASE,
)


def build_analytics(database_path=DEFAULT_DATABASE) -> None:
    connection = get_connection(database_path)

    try:
        initialize_schemas(connection)

        connection.execute("""
            CREATE OR REPLACE TABLE airline_warehouse.flights AS
            SELECT
                *,
                CASE
                    WHEN flight_status = 'CANCELLED' THEN NULL
                    ELSE date_diff(
                        'minute',
                        scheduled_departure,
                        actual_departure
                    )
                END AS departure_delay_minutes,
                CASE
                    WHEN flight_status = 'CANCELLED' THEN NULL
                    ELSE date_diff(
                        'minute',
                        scheduled_arrival,
                        actual_arrival
                    )
                END AS arrival_delay_minutes,
                ticket_revenue - operating_cost AS profit
            FROM airline_staging.flights
        """)

        connection.execute("""
            CREATE OR REPLACE TABLE airline_analytics.airline_performance AS
            SELECT
                airline_code,
                COUNT(*) AS total_flights,
                COUNT(*) FILTER (
                    WHERE flight_status = 'CANCELLED'
                ) AS cancelled_flights,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE flight_status = 'COMPLETED'
                    ) / NULLIF(COUNT(*), 0), 2
                ) AS completion_rate_pct,
                ROUND(AVG(departure_delay_minutes), 2)
                    AS avg_departure_delay_minutes,
                ROUND(SUM(ticket_revenue), 2) AS total_revenue,
                ROUND(SUM(profit), 2) AS total_profit
            FROM airline_warehouse.flights
            GROUP BY airline_code
        """)

        connection.execute("""
            CREATE OR REPLACE TABLE airline_analytics.route_performance AS
            SELECT
                origin_airport,
                destination_airport,
                COUNT(*) AS total_flights,
                ROUND(AVG(arrival_delay_minutes), 2)
                    AS avg_arrival_delay_minutes,
                ROUND(SUM(ticket_revenue), 2) AS total_revenue
            FROM airline_warehouse.flights
            GROUP BY origin_airport, destination_airport
        """)

        connection.execute("""
            CREATE OR REPLACE TABLE airline_analytics.monthly_revenue AS
            SELECT
                flight_year,
                flight_month,
                airline_code,
                COUNT(*) AS total_flights,
                ROUND(SUM(ticket_revenue), 2) AS total_revenue,
                ROUND(SUM(operating_cost), 2) AS total_cost,
                ROUND(SUM(profit), 2) AS total_profit
            FROM airline_warehouse.flights
            GROUP BY flight_year, flight_month, airline_code
        """)

    finally:
        connection.close()
