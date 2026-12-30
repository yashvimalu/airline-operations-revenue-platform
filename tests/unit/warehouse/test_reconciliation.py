
from warehouse.local.connection import get_connection
from warehouse.local.reconciliation import reconcile_warehouse


def test_reconciliation_passes_for_valid_warehouse(warehouse):
    result = reconcile_warehouse(warehouse)

    assert result["staging_count"] == 100
    assert result["warehouse_count"] == 100
    assert result["row_count_difference"] == 0
    assert result["revenue_difference"] == 0
    assert result["cost_difference"] == 0
    assert result["profit_difference"] == 0
    assert result["monthly_revenue_difference"] == 0
    assert result["duplicate_count"] == 0
    assert result["reconciliation_status"] == "PASS"


def test_reconciliation_report_is_persisted(warehouse):
    reconcile_warehouse(warehouse)

    con = get_connection(warehouse)

    result = con.execute("""
        SELECT
            staging_count,
            warehouse_count,
            reconciliation_status
        FROM airline_analytics.reconciliation_summary
    """).fetchone()

    con.close()

    assert result == (100, 100, "PASS")


def test_reconciliation_detects_duplicate_flights(warehouse):
    con = get_connection(warehouse)

    con.execute("""
        INSERT INTO airline_warehouse.flights
        SELECT *
        FROM airline_warehouse.flights
        LIMIT 1
    """)

    con.close()

    result = reconcile_warehouse(warehouse)

    assert result["duplicate_count"] == 1
    assert result["reconciliation_status"] == "FAIL"
