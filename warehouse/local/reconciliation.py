
from warehouse.local.connection import (
    DEFAULT_DATABASE,
    get_connection,
    initialize_schemas,
)


def reconcile_warehouse(database_path=DEFAULT_DATABASE) -> dict:
    """Compare staging, warehouse and analytics data."""

    connection = get_connection(database_path)

    try:
        initialize_schemas(connection)

        staging = connection.execute("""
            SELECT
                COUNT(*) AS row_count,
                ROUND(COALESCE(SUM(ticket_revenue), 0), 2),
                ROUND(COALESCE(SUM(operating_cost), 0), 2),
                ROUND(
                    COALESCE(SUM(ticket_revenue - operating_cost), 0),
                    2
                )
            FROM airline_staging.flights
        """).fetchone()

        warehouse = connection.execute("""
            SELECT
                COUNT(*) AS row_count,
                ROUND(COALESCE(SUM(ticket_revenue), 0), 2),
                ROUND(COALESCE(SUM(operating_cost), 0), 2),
                ROUND(COALESCE(SUM(profit), 0), 2)
            FROM airline_warehouse.flights
        """).fetchone()

        duplicate_count = connection.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT flight_id
                FROM airline_warehouse.flights
                GROUP BY flight_id
                HAVING COUNT(*) > 1
            )
        """).fetchone()[0]

        monthly_revenue = connection.execute("""
            SELECT ROUND(COALESCE(SUM(total_revenue), 0), 2)
            FROM airline_analytics.monthly_revenue
        """).fetchone()[0]

        result = {
            "staging_count": staging[0],
            "warehouse_count": warehouse[0],
            "row_count_difference": staging[0] - warehouse[0],
            "staging_revenue": staging[1],
            "warehouse_revenue": warehouse[1],
            "revenue_difference": round(staging[1] - warehouse[1], 2),
            "staging_cost": staging[2],
            "warehouse_cost": warehouse[2],
            "cost_difference": round(staging[2] - warehouse[2], 2),
            "staging_profit": staging[3],
            "warehouse_profit": warehouse[3],
            "profit_difference": round(staging[3] - warehouse[3], 2),
            "monthly_revenue": monthly_revenue,
            "monthly_revenue_difference": round(
                warehouse[1] - monthly_revenue, 2
            ),
            "duplicate_count": duplicate_count,
        }

        checks_passed = (
            result["staging_count"] > 0
            and result["row_count_difference"] == 0
            and result["revenue_difference"] == 0
            and result["cost_difference"] == 0
            and result["profit_difference"] == 0
            and result["monthly_revenue_difference"] == 0
            and result["duplicate_count"] == 0
        )

        result["reconciliation_status"] = (
            "PASS" if checks_passed else "FAIL"
        )

        connection.execute("""
            CREATE OR REPLACE TABLE
                airline_analytics.reconciliation_summary AS
            SELECT
                CURRENT_TIMESTAMP AS checked_at,
                ? AS staging_count,
                ? AS warehouse_count,
                ? AS row_count_difference,
                ? AS staging_revenue,
                ? AS warehouse_revenue,
                ? AS revenue_difference,
                ? AS staging_cost,
                ? AS warehouse_cost,
                ? AS cost_difference,
                ? AS staging_profit,
                ? AS warehouse_profit,
                ? AS profit_difference,
                ? AS monthly_revenue,
                ? AS monthly_revenue_difference,
                ? AS duplicate_count,
                ? AS reconciliation_status
        """, [
            result["staging_count"],
            result["warehouse_count"],
            result["row_count_difference"],
            result["staging_revenue"],
            result["warehouse_revenue"],
            result["revenue_difference"],
            result["staging_cost"],
            result["warehouse_cost"],
            result["cost_difference"],
            result["staging_profit"],
            result["warehouse_profit"],
            result["profit_difference"],
            result["monthly_revenue"],
            result["monthly_revenue_difference"],
            result["duplicate_count"],
            result["reconciliation_status"],
        ])

        print(f"Warehouse reconciliation: {result}")

        return result

    finally:
        connection.close()
