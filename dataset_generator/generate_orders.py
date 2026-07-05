"""
QuerySense Dataset Generator — Orders
======================================
Generates 100,000 orders with seasonal trends, customer segment-aware
spending, and special test cases (high-value, low-value, cancelled, returned).
"""

import logging
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd

from config import (
    CANCELLED_ORDERS,
    COUNTRIES,
    COUNTRY_WEIGHTS,
    HIGH_VALUE_ORDER_MIN,
    LOW_VALUE_ORDER_MAX,
    NUM_CUSTOMERS,
    NUM_ORDERS,
    NUM_WAREHOUSES,
    ONE_TIME_BUYERS,
    HIGH_PURCHASE_CUSTOMERS,
    ORDER_END_DATE,
    ORDER_START_DATE,
    ORDER_STATUSES,
    ORDER_STATUS_WEIGHTS,
    OUTPUT_DIR,
    RANDOM_SEED,
    RETURNED_ORDERS,
    SEASONAL_WEIGHTS,
)

logger = logging.getLogger(__name__)
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# Pre-compute date range
_TOTAL_DAYS: int = (ORDER_END_DATE - ORDER_START_DATE).days


def _weighted_random_date() -> date:
    """Return a random order date biased by seasonal weights."""
    day_offset = random.randint(0, _TOTAL_DAYS)
    d = ORDER_START_DATE + timedelta(days=day_offset)
    month_weight = SEASONAL_WEIGHTS.get(d.month, 1.0)
    # Accept/reject sampling
    if random.random() < month_weight / 1.30:  # 1.30 is max weight
        return d
    return _weighted_random_date()


def _build_customer_order_plan(num_customers: int, num_orders: int) -> list[int]:
    """
    Build a list of customer_ids (length = num_orders) that ensures:
    - HIGH_PURCHASE_CUSTOMERS customers get 50+ orders each
    - ONE_TIME_BUYERS customers get exactly 1 order
    - Remaining orders distributed with a power-law skew
    """
    plan: list[int] = []

    # 1. Heavy buyers: each gets 50-120 orders
    heavy_ids = list(range(1, HIGH_PURCHASE_CUSTOMERS + 1))
    for cid in heavy_ids:
        count = random.randint(50, 120)
        plan.extend([cid] * count)

    # 2. One-time buyers
    one_time_start = HIGH_PURCHASE_CUSTOMERS + 1
    one_time_ids = list(range(one_time_start, one_time_start + ONE_TIME_BUYERS))
    plan.extend(one_time_ids)

    # 3. Remaining orders from remaining customers
    remaining_needed = num_orders - len(plan)
    remaining_ids = list(range(one_time_start + ONE_TIME_BUYERS, num_customers + 1))

    if remaining_needed > 0 and remaining_ids:
        # Power-law: some customers buy more often
        weights = np.array([1.0 / (i ** 0.3) for i in range(1, len(remaining_ids) + 1)])
        weights /= weights.sum()
        sampled = np.random.choice(remaining_ids, size=remaining_needed, replace=True, p=weights)
        plan.extend(sampled.tolist())

    # Truncate or pad if needed
    if len(plan) > num_orders:
        plan = plan[:num_orders]
    elif len(plan) < num_orders:
        extra = random.choices(range(1, num_customers + 1), k=num_orders - len(plan))
        plan.extend(extra)

    random.shuffle(plan)
    return plan


def generate_orders(customers_df: pd.DataFrame) -> pd.DataFrame:
    """Generate orders DataFrame."""
    logger.info("Generating %d orders ...", NUM_ORDERS)

    num_customers = len(customers_df)
    customer_segments: dict[int, str] = dict(
        zip(customers_df["customer_id"], customers_df["customer_segment"])
    )

    country_list = list(COUNTRY_WEIGHTS.keys())
    country_wts = list(COUNTRY_WEIGHTS.values())

    # Build customer → order assignment
    customer_plan = _build_customer_order_plan(num_customers, NUM_ORDERS)

    rows: list[dict] = []

    for i in range(NUM_ORDERS):
        oid = i + 1
        cid = customer_plan[i]
        wid = random.randint(1, NUM_WAREHOUSES)
        order_date = _weighted_random_date()
        shipping_country = random.choices(country_list, weights=country_wts, k=1)[0]

        # Status
        status = random.choices(ORDER_STATUSES, weights=ORDER_STATUS_WEIGHTS, k=1)[0]

        # Total amount — segment-aware
        segment = customer_segments.get(cid, "Regular")
        if segment == "Enterprise":
            total = round(random.uniform(500, 200000), 2)
        elif segment == "Premium":
            total = round(random.uniform(50, 15000), 2)
        else:
            total = round(random.uniform(5, 5000), 2)

        # Payment status derived from order status
        if status == "Delivered":
            payment_status = "Paid"
        elif status == "Cancelled":
            payment_status = random.choice(["Refunded", "Failed"])
        elif status == "Returned":
            payment_status = "Refunded"
        else:
            payment_status = random.choice(["Paid", "Pending"])

        rows.append(
            {
                "order_id": oid,
                "customer_id": cid,
                "warehouse_id": wid,
                "order_date": order_date.isoformat(),
                "status": status,
                "payment_status": payment_status,
                "shipping_country": shipping_country,
                "total_amount": total,
            }
        )

    df = pd.DataFrame(rows)

    # ── Enforce special test cases ────────────────────────────────
    # Guarantee minimum cancelled orders
    cancelled_mask = df["status"] == "Cancelled"
    deficit = CANCELLED_ORDERS - cancelled_mask.sum()
    if deficit > 0:
        eligible = df.index[df["status"] == "Delivered"][:deficit]
        df.loc[eligible, "status"] = "Cancelled"
        df.loc[eligible, "payment_status"] = "Refunded"

    # Guarantee minimum returned orders
    returned_mask = df["status"] == "Returned"
    deficit = RETURNED_ORDERS - returned_mask.sum()
    if deficit > 0:
        eligible = df.index[df["status"] == "Delivered"][:deficit]
        df.loc[eligible, "status"] = "Returned"
        df.loc[eligible, "payment_status"] = "Refunded"

    # Guarantee some orders > $100,000
    high_mask = df["total_amount"] >= HIGH_VALUE_ORDER_MIN
    if high_mask.sum() < 20:
        sample_idx = df.sample(20, random_state=RANDOM_SEED).index
        df.loc[sample_idx, "total_amount"] = np.random.uniform(
            100_000, 250_000, size=len(sample_idx)
        ).round(2)

    # Guarantee some orders < $10
    low_mask = df["total_amount"] <= LOW_VALUE_ORDER_MAX
    if low_mask.sum() < 50:
        sample_idx = df.sample(50, random_state=RANDOM_SEED + 1).index
        df.loc[sample_idx, "total_amount"] = np.random.uniform(
            1, 10, size=len(sample_idx)
        ).round(2)

    csv_path = OUTPUT_DIR / "orders.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Orders saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    # Quick test with dummy customers
    cust = pd.DataFrame({
        "customer_id": range(1, NUM_CUSTOMERS + 1),
        "customer_segment": random.choices(["Regular", "Premium", "Enterprise"],
                                           weights=[0.7, 0.2, 0.1], k=NUM_CUSTOMERS),
    })
    df = generate_orders(cust)
    print(df["status"].value_counts())
