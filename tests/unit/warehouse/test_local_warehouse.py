
import pytest

from warehouse.local.connection import get_connection

def test_staging_and_warehouse_row_counts(warehouse):
    con = get_connection(warehouse)
    assert con.execute(
        "SELECT COUNT(*) FROM airline_staging.flights"
    ).fetchone()[0] == 100
    assert con.execute(
        "SELECT COUNT(*) FROM airline_warehouse.flights"
    ).fetchone()[0] == 100
    con.close()


def test_no_duplicate_flight_ids(warehouse):
    con = get_connection(warehouse)
    duplicates = con.execute("""
        SELECT COUNT(*) FROM (
            SELECT flight_id
            FROM airline_warehouse.flights
            GROUP BY flight_id
            HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    con.close()

    assert duplicates == 0


def test_analytics_tables_populated(warehouse):
    con = get_connection(warehouse)

    for table in (
        "airline_performance",
        "route_performance",
        "monthly_revenue",
    ):
        count = con.execute(
            f"SELECT COUNT(*) FROM airline_analytics.{table}"
        ).fetchone()[0]
        assert count > 0

    con.close()


def test_profit_calculation(warehouse):
    con = get_connection(warehouse)

    mismatches = con.execute("""
        SELECT COUNT(*)
        FROM airline_warehouse.flights
        WHERE ABS(profit - (ticket_revenue - operating_cost)) > 0.01
    """).fetchone()[0]

    con.close()
    assert mismatches == 0


def test_monthly_revenue_reconciliation(warehouse):
    con = get_connection(warehouse)

    warehouse_revenue = con.execute("""
        SELECT ROUND(SUM(ticket_revenue), 2)
        FROM airline_warehouse.flights
    """).fetchone()[0]

    monthly_revenue = con.execute("""
        SELECT ROUND(SUM(total_revenue), 2)
        FROM airline_analytics.monthly_revenue
    """).fetchone()[0]

    con.close()
    assert warehouse_revenue == monthly_revenue
