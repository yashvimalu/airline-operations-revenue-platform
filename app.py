
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent
DB_PATH = PROJECT_ROOT / "data" / "warehouse" / "airline.duckdb"

st.set_page_config(
    page_title="Airline Intelligence",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# --------------------------------------------------
# Styling
# --------------------------------------------------

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }
    [data-testid="stMetric"] {
        background: #f4f7fb;
        border: 1px solid #e5eaf1;
        padding: 16px;
        border-radius: 12px;
    }
    h1, h2, h3 {
        color: #17324d;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# Database
# --------------------------------------------------

if not DB_PATH.exists():
    st.error(f"DuckDB database not found: {DB_PATH}")
    st.info("Run the local warehouse pipeline first.")
    st.stop()


@st.cache_data(ttl=60)
def query_data(sql, params=()):
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        return con.execute(sql, params).df()


# --------------------------------------------------
# Header
# --------------------------------------------------

st.title("✈️ Airline Operations & Revenue Intelligence")
st.caption(
    "Monitor flight operations, airline performance, "
    "route efficiency and revenue trends."
)

st.divider()


# --------------------------------------------------
# Sidebar filters
# --------------------------------------------------

st.sidebar.title("Dashboard Filters")

airlines = query_data("""
    SELECT DISTINCT airline_code
    FROM airline_warehouse.flights
    ORDER BY airline_code
""")["airline_code"].dropna().tolist()

years = query_data("""
    SELECT DISTINCT flight_year
    FROM airline_warehouse.flights
    ORDER BY flight_year DESC
""")["flight_year"].dropna().tolist()

selected_airline = st.sidebar.selectbox(
    "Airline",
    ["All Airlines"] + airlines,
)

selected_year = st.sidebar.selectbox(
    "Flight Year",
    ["All Years"] + years,
)

st.sidebar.divider()
st.sidebar.caption("Data source: Local DuckDB warehouse")
st.sidebar.caption("Financial figures use synthetic demo data.")


def build_filters():
    conditions = []
    params = []

    if selected_airline != "All Airlines":
        conditions.append("airline_code = ?")
        params.append(selected_airline)

    if selected_year != "All Years":
        conditions.append("flight_year = ?")
        params.append(selected_year)

    where = (
        "WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    return where, tuple(params)


where_clause, filter_params = build_filters()


# --------------------------------------------------
# Operational KPIs
# --------------------------------------------------

metrics = query_data(f"""
    SELECT
        COUNT(*) AS total_flights,
        COUNT(*) FILTER (
            WHERE flight_status = 'COMPLETED'
        ) AS completed_flights,
        COUNT(*) FILTER (
            WHERE flight_status = 'CANCELLED'
        ) AS cancelled_flights,
        ROUND(
            100.0 * COUNT(*) FILTER (
                WHERE flight_status = 'COMPLETED'
            ) / NULLIF(COUNT(*), 0),
            2
        ) AS completion_rate,
        ROUND(AVG(departure_delay_minutes), 2)
            AS avg_departure_delay,
        SUM(ticket_revenue) AS total_revenue,
        SUM(profit) AS total_profit
    FROM airline_warehouse.flights
    {where_clause}
""", filter_params).iloc[0]


st.subheader("Operations Overview")

k1, k2, k3, k4 = st.columns(4)

k1.metric(
    "Total Flights",
    f"{int(metrics['total_flights'] or 0):,}",
)

k2.metric(
    "Completed Flights",
    f"{int(metrics['completed_flights'] or 0):,}",
)

k3.metric(
    "Completion Rate",
    f"{metrics['completion_rate'] or 0:.1f}%",
)

k4.metric(
    "Cancelled Flights",
    f"{int(metrics['cancelled_flights'] or 0):,}",
)

k5, k6, k7 = st.columns(3)

k5.metric(
    "Avg Departure Delay",
    f"{metrics['avg_departure_delay'] or 0:.1f} min",
)

k6.metric(
    "Total Revenue",
    f"₹{metrics['total_revenue'] or 0:,.0f}",
)

k7.metric(
    "Total Profit",
    f"₹{metrics['total_profit'] or 0:,.0f}",
)

st.divider()


# --------------------------------------------------
# Revenue Analytics
# --------------------------------------------------

st.subheader("Revenue Analytics")

monthly = query_data(f"""
    SELECT
        flight_year,
        flight_month,
        SUM(total_revenue) AS revenue,
        SUM(total_cost) AS operating_cost,
        SUM(total_profit) AS profit
    FROM airline_analytics.monthly_revenue
    {where_clause}
    GROUP BY flight_year, flight_month
    ORDER BY flight_year, flight_month
""", filter_params)

if not monthly.empty:
    monthly["month"] = (
        monthly["flight_year"].astype(str)
        + "-"
        + monthly["flight_month"].astype(str).str.zfill(2)
    )

    left, right = st.columns(2)

    with left:
        st.markdown("#### Monthly Revenue")
        st.line_chart(
            monthly,
            x="month",
            y="revenue",
        )

    with right:
        st.markdown("#### Revenue vs Operating Cost")
        chart_data = monthly.set_index("month")[
            ["revenue", "operating_cost"]
        ]
        st.bar_chart(chart_data)
else:
    st.info("No monthly revenue data for these filters.")

with st.expander("View monthly revenue details"):
    st.dataframe(
        monthly,
        use_container_width=True,
        hide_index=True,
    )

st.divider()


# --------------------------------------------------
# Airline Performance
# --------------------------------------------------

st.subheader("Airline Performance")

airline_where = ""
airline_params = ()

if selected_airline != "All Airlines":
    airline_where = "WHERE airline_code = ?"
    airline_params = (selected_airline,)

airline_data = query_data(f"""
    SELECT
        airline_code,
        total_flights,
        cancelled_flights,
        completion_rate_pct,
        avg_departure_delay_minutes,
        total_revenue,
        total_profit
    FROM airline_analytics.airline_performance
    {airline_where}
    ORDER BY total_revenue DESC
""", airline_params)

if not airline_data.empty:
    left, right = st.columns([1, 1])

    with left:
        st.markdown("#### Flights by Airline")
        st.bar_chart(
            airline_data,
            x="airline_code",
            y="total_flights",
        )

    with right:
        st.markdown("#### Profit by Airline")
        st.bar_chart(
            airline_data,
            x="airline_code",
            y="total_profit",
        )

    st.dataframe(
        airline_data,
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No airline performance data available.")

st.divider()


# --------------------------------------------------
# Route Analytics
# --------------------------------------------------

st.subheader("Route Performance")

st.caption(
    "Route aggregates are shown across all airlines and years "
    "because the current route model does not contain those dimensions."
)

route_data = query_data("""
    SELECT
        origin_airport,
        destination_airport,
        total_flights,
        avg_arrival_delay_minutes,
        total_revenue
    FROM airline_analytics.route_performance
    ORDER BY total_flights DESC
""")

if not route_data.empty:
    route_data["route"] = (
        route_data["origin_airport"]
        + " → "
        + route_data["destination_airport"]
    )

    left, right = st.columns(2)

    with left:
        st.markdown("#### Busiest Routes")
        st.bar_chart(
            route_data.head(10),
            x="route",
            y="total_flights",
        )

    with right:
        st.markdown("#### Average Arrival Delay by Route")
        st.bar_chart(
            route_data.head(10),
            x="route",
            y="avg_arrival_delay_minutes",
        )

    st.dataframe(
        route_data.drop(columns=["route"]),
        use_container_width=True,
        hide_index=True,
    )
else:
    st.info("No route performance data available.")


# --------------------------------------------------
# Footer
# --------------------------------------------------

st.divider()

st.caption(
    "Airline Operations & Revenue Intelligence Platform | "
    "Python • PySpark • DuckDB • Streamlit"
)
