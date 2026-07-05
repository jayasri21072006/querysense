"""
QuerySense Dataset Generator — Order Items
============================================
Generates 300,000 order items linked to orders and products.
Ensures 150 products receive zero orders for test coverage.
"""

import logging
import random

import numpy as np
import pandas as pd

from config import (
    BATCH_SIZE,
    NUM_ORDER_ITEMS,
    NUM_ORDERS,
    NUM_PRODUCTS,
    OUTPUT_DIR,
    RANDOM_SEED,
    ZERO_ORDER_PRODUCTS,
)

logger = logging.getLogger(__name__)
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)


def generate_order_items(products_df: pd.DataFrame,
                         orders_df: pd.DataFrame) -> pd.DataFrame:
    """Generate order_items DataFrame with FK integrity and zero-order products."""
    logger.info("Generating %d order items ...", NUM_ORDER_ITEMS)

    num_products = len(products_df)
    product_prices: dict[int, float] = dict(
        zip(products_df["product_id"], products_df["price"])
    )

    # Reserve product IDs that must never appear in any order item
    all_product_ids = set(products_df["product_id"].tolist())
    # Pick the last ZERO_ORDER_PRODUCTS IDs as the "never ordered" set
    never_ordered_ids = set(sorted(all_product_ids, reverse=True)[:ZERO_ORDER_PRODUCTS])
    orderable_ids = sorted(all_product_ids - never_ordered_ids)

    # Popularity-weighted product selection (power-law)
    weights = np.array([1.0 / (i ** 0.5) for i in range(1, len(orderable_ids) + 1)])
    weights /= weights.sum()

    # Pre-draw product selections
    product_draws = np.random.choice(orderable_ids, size=NUM_ORDER_ITEMS, replace=True, p=weights)

    # Assign order items round-robin across orders, then fill remaining randomly
    order_ids_list = orders_df["order_id"].tolist()
    num_orders = len(order_ids_list)

    # Each order gets at least 1 item; remainder distributed randomly
    order_assignments: list[int] = []
    # First pass: one item per order
    order_assignments.extend(order_ids_list)
    # Fill remainder
    remaining = NUM_ORDER_ITEMS - len(order_assignments)
    if remaining > 0:
        extra = np.random.choice(order_ids_list, size=remaining, replace=True)
        order_assignments.extend(extra.tolist())
    # Truncate if needed
    order_assignments = order_assignments[:NUM_ORDER_ITEMS]
    random.shuffle(order_assignments)

    rows: list[dict] = []
    for i in range(NUM_ORDER_ITEMS):
        pid = int(product_draws[i])
        oid = order_assignments[i]
        unit_price = product_prices.get(pid, 50.0)
        quantity = random.choices(
            [1, 2, 3, 4, 5, 10, 20],
            weights=[0.40, 0.25, 0.15, 0.08, 0.05, 0.04, 0.03],
            k=1
        )[0]
        discount = round(random.choices(
            [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30],
            weights=[0.45, 0.15, 0.15, 0.10, 0.08, 0.04, 0.03],
            k=1
        )[0], 2)

        rows.append(
            {
                "order_item_id": i + 1,
                "order_id": oid,
                "product_id": pid,
                "quantity": quantity,
                "unit_price": unit_price,
                "discount": discount,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "order_items.csv"
    df.to_csv(csv_path, index=False)

    actual_never = never_ordered_ids - set(df["product_id"].unique())
    logger.info("✓ Order items saved → %s  (%d rows)", csv_path.name, len(df))
    logger.info("  Products with zero orders: %d (target: %d)", len(actual_never), ZERO_ORDER_PRODUCTS)
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Run via create_database.py")
