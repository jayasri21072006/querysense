"""
QuerySense Dataset Generator — Shipments
=========================================
Generates 100,000 shipments linked to orders.
"""

import logging
import random
from datetime import timedelta

import pandas as pd

from config import (
    CARRIERS,
    NUM_SHIPMENTS,
    OUTPUT_DIR,
    RANDOM_SEED,
)

logger = logging.getLogger(__name__)
random.seed(RANDOM_SEED)


def generate_shipments(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Generate shipments DataFrame — one shipment per order (for top N orders)."""
    logger.info("Generating %d shipments ...", NUM_SHIPMENTS)

    # Select orders that have shipment records (non-cancelled preferred)
    non_cancelled = orders_df[orders_df["status"] != "Cancelled"]
    if len(non_cancelled) >= NUM_SHIPMENTS:
        order_pool = non_cancelled.sample(n=NUM_SHIPMENTS, random_state=RANDOM_SEED).reset_index(drop=True)
    else:
        order_pool = orders_df.sample(n=NUM_SHIPMENTS, random_state=RANDOM_SEED).reset_index(drop=True)

    rows: list[dict] = []
    for i in range(len(order_pool)):
        row = order_pool.iloc[i]
        oid = int(row["order_id"])
        order_date = pd.to_datetime(row["order_date"])
        status = row["status"]

        carrier = random.choice(CARRIERS)

        # Dispatch 0-2 days after order
        dispatch_date = order_date + timedelta(days=random.randint(0, 2))

        # Delivery 2-15 days after dispatch (None if Pending)
        if status == "Delivered" or status == "Returned":
            delivery_days = random.randint(2, 15)
            delivery_date = dispatch_date + timedelta(days=delivery_days)
            delivery_str = delivery_date.strftime("%Y-%m-%d")
        else:
            delivery_str = None

        shipping_cost = round(random.uniform(3.0, 150.0), 2)

        rows.append(
            {
                "shipment_id": i + 1,
                "order_id": oid,
                "carrier": carrier,
                "dispatch_date": dispatch_date.strftime("%Y-%m-%d"),
                "delivery_date": delivery_str,
                "shipping_cost": shipping_cost,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "shipments.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Shipments saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Run via create_database.py")
