
import random
from datetime import datetime, timedelta, timezone

import pandas as pd


AIRLINES = ["AI", "6E", "SG", "QP"]
AIRPORTS = ["DEL", "BOM", "BLR", "MAA", "HYD", "CCU", "GOI", "PNQ"]
AIRCRAFT = ["A320", "A321", "B737", "B787"]
STATUSES = ["COMPLETED", "DELAYED", "CANCELLED"]


def generate_flight_fixtures(
    count: int = 1000,
    seed: int = 42,
) -> pd.DataFrame:
    if count <= 0:
        raise ValueError("count must be positive")

    rng = random.Random(seed)
    records = []

    start = datetime(2025, 1, 1, tzinfo=timezone.utc)

    for i in range(count):
        origin, destination = rng.sample(AIRPORTS, 2)
        scheduled_departure = start + timedelta(
            minutes=rng.randint(0, 730 * 24 * 60)
        )

        duration = rng.randint(60, 300)
        delay = rng.randint(-10, 120)
        status = rng.choices(
            STATUSES,
            weights=[75, 20, 5],
        )[0]

        actual_departure = (
            None if status == "CANCELLED"
            else scheduled_departure + timedelta(minutes=delay)
        )

        scheduled_arrival = scheduled_departure + timedelta(
            minutes=duration
        )

        actual_arrival = (
            None if status == "CANCELLED"
            else actual_departure + timedelta(
                minutes=duration + rng.randint(-5, 45)
            )
        )

        aircraft = rng.choice(AIRCRAFT)
        capacity = {
            "A320": 180,
            "A321": 220,
            "B737": 189,
            "B787": 256,
        }[aircraft]

        passengers = rng.randint(50, capacity)
        ticket_revenue = round(passengers * rng.uniform(2500, 9000), 2)
        operating_cost = round(rng.uniform(150000, 500000), 2)

        records.append({
            "flight_id": i + 1,
            "flight_number": f"{rng.choice(AIRLINES)}{rng.randint(100, 9999)}",
            "airline_code": rng.choice(AIRLINES),
            "origin_airport": origin,
            "destination_airport": destination,
            "scheduled_departure": scheduled_departure,
            "actual_departure": actual_departure,
            "scheduled_arrival": scheduled_arrival,
            "actual_arrival": actual_arrival,
            "flight_status": status,
            "aircraft_type": aircraft,
            "capacity": capacity,
            "passengers": passengers,
            "ticket_revenue": ticket_revenue,
            "operating_cost": operating_cost,
            "flight_date": scheduled_departure.date(),
            "flight_year": scheduled_departure.year,
            "flight_month": scheduled_departure.month,
        })

    return pd.DataFrame(records)
    