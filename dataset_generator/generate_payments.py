"""
QuerySense Dataset Generator — Payments
========================================
Generates 100,000 payments linked to orders.
"""

import logging
import random
from datetime import timedelta

import pandas as pd

from config import (
    NUM_PAYMENTS,
    OUTPUT_DIR,
    PAYMENT_METHODS,
    PAYMENT_METHOD_WEIGHTS,
    RANDOM_SEED,
)

logger = logging.getLogger(__name__)
random.seed(RANDOM_SEED)


def generate_payments(orders_df: pd.DataFrame) -> pd.DataFrame:
    """Generate payments DataFrame — one payment per order (for top N orders)."""
    logger.info("Generating %d payments ...", NUM_PAYMENTS)

    # Pick orders that get a payment record
    order_pool = orders_df.sample(n=min(NUM_PAYMENTS, len(orders_df)),
                                  random_state=RANDOM_SEED).reset_index(drop=True)

    rows: list[dict] = []
    for i in range(len(order_pool)):
        row = order_pool.iloc[i]
        oid = int(row["order_id"])
        order_date = pd.to_datetime(row["order_date"])

        # Payment happens 0-3 days after order
        payment_date = order_date + timedelta(days=random.randint(0, 3))

        method = random.choices(PAYMENT_METHODS, weights=PAYMENT_METHOD_WEIGHTS, k=1)[0]
        amount = float(row["total_amount"])

        rows.append(
            {
                "payment_id": i + 1,
                "order_id": oid,
                "payment_method": method,
                "amount": round(amount, 2),
                "payment_date": payment_date.strftime("%Y-%m-%d"),
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "payments.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Payments saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Run via create_database.py")
