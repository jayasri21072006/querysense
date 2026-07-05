"""
QuerySense Dataset Generator — Reviews
=======================================
Generates 50,000 product reviews from customers with realistic
rating distributions and review text.
"""

import logging
import random

import numpy as np
import pandas as pd
from faker import Faker

from config import (
    NUM_REVIEWS,
    OUTPUT_DIR,
    RANDOM_SEED,
    ORDER_START_DATE,
    ORDER_END_DATE,
)
from datetime import timedelta

logger = logging.getLogger(__name__)
fake = Faker()
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# Review templates by rating bucket
_POSITIVE_REVIEWS: list[str] = [
    "Excellent product! Highly recommend it.",
    "Amazing quality, exceeded my expectations.",
    "Best purchase I've made this year. Worth every penny.",
    "Super fast delivery and great packaging.",
    "Love this product! Will buy again.",
    "Outstanding build quality and performance.",
    "Great value for money. Very satisfied.",
    "Fantastic product, exactly as described.",
    "Premium quality, works perfectly.",
    "Top-notch product with great features.",
    "Absolutely love it! Five stars all the way.",
    "Perfect for my needs. Couldn't be happier.",
]

_NEUTRAL_REVIEWS: list[str] = [
    "Decent product. Does what it's supposed to.",
    "Average quality but acceptable for the price.",
    "It's okay. Nothing special but not bad either.",
    "Works fine. Delivery was a bit slow.",
    "Good enough for everyday use.",
    "Met my basic expectations. Could be better.",
    "Fair product. Some features could be improved.",
    "Satisfactory purchase overall.",
]

_NEGATIVE_REVIEWS: list[str] = [
    "Poor quality. Broke after a week of use.",
    "Not as described. Very disappointed.",
    "Terrible experience. Would not recommend.",
    "Product arrived damaged. Waste of money.",
    "Very low quality for the price charged.",
    "Doesn't work properly. Returning it.",
    "Extremely dissatisfied. Avoid this product.",
    "Customer support was unhelpful. Bad experience.",
]

_TOTAL_DAYS: int = (ORDER_END_DATE - ORDER_START_DATE).days


def generate_reviews(customers_df: pd.DataFrame,
                     products_df: pd.DataFrame,
                     order_items_df: pd.DataFrame) -> pd.DataFrame:
    """Generate reviews DataFrame linked to customers and products they bought."""
    logger.info("Generating %d reviews ...", NUM_REVIEWS)

    # Build set of (customer_id, product_id) pairs from order items + orders
    # We need customers who actually bought products for realistic reviews
    ordered_products = set(order_items_df["product_id"].unique())
    customer_ids = customers_df["customer_id"].tolist()
    product_ids_list = sorted(ordered_products)

    rows: list[dict] = []
    seen_pairs: set[tuple[int, int]] = set()

    for i in range(1, NUM_REVIEWS + 1):
        # Pick a random customer and a product they could have bought
        cid = random.choice(customer_ids)
        pid = random.choice(product_ids_list)

        # Avoid duplicate (customer, product) reviews if possible
        pair = (cid, pid)
        attempts = 0
        while pair in seen_pairs and attempts < 5:
            cid = random.choice(customer_ids)
            pid = random.choice(product_ids_list)
            pair = (cid, pid)
            attempts += 1
        seen_pairs.add(pair)

        # Rating distribution: skewed toward positive (realistic)
        rating = random.choices(
            [1, 2, 3, 4, 5],
            weights=[0.05, 0.08, 0.15, 0.32, 0.40],
            k=1
        )[0]

        # Review text matched to rating
        if rating >= 4:
            review_text = random.choice(_POSITIVE_REVIEWS)
        elif rating == 3:
            review_text = random.choice(_NEUTRAL_REVIEWS)
        else:
            review_text = random.choice(_NEGATIVE_REVIEWS)

        # Review date: random within order date range
        offset = random.randint(0, _TOTAL_DAYS)
        review_date = (ORDER_START_DATE + timedelta(days=offset)).isoformat()

        rows.append(
            {
                "review_id": i,
                "customer_id": cid,
                "product_id": pid,
                "rating": rating,
                "review": review_text,
                "review_date": review_date,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "reviews.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Reviews saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Run via create_database.py")
