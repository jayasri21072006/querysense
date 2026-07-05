"""
QuerySense Dataset Generator — Customers
=========================================
Generates 10,000 customers with realistic demographics,
geographic distribution, and segment allocation.
"""

import logging
import random
from datetime import timedelta

import numpy as np
import pandas as pd
from faker import Faker

from config import (
    COUNTRIES,
    COUNTRY_CITIES,
    COUNTRY_STATES,
    COUNTRY_WEIGHTS,
    CUSTOMER_SEGMENTS,
    NUM_CUSTOMERS,
    OUTPUT_DIR,
    RANDOM_SEED,
    SEGMENT_WEIGHTS,
    SIGNUP_END_DATE,
    SIGNUP_START_DATE,
)

logger = logging.getLogger(__name__)
fake = Faker()
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# Pre-compute country list and weights as parallel arrays
_COUNTRY_LIST = list(COUNTRY_WEIGHTS.keys())
_WEIGHT_LIST = [COUNTRY_WEIGHTS[c] for c in _COUNTRY_LIST]


def _random_signup_date() -> str:
    """Return a random date between SIGNUP_START_DATE and SIGNUP_END_DATE."""
    delta_days = (SIGNUP_END_DATE - SIGNUP_START_DATE).days
    offset = random.randint(0, delta_days)
    return (SIGNUP_START_DATE + timedelta(days=offset)).isoformat()


def generate_customers() -> pd.DataFrame:
    """Generate customers DataFrame with geographic and segment diversity."""
    logger.info("Generating %d customers ...", NUM_CUSTOMERS)

    rows: list[dict] = []

    # Pre-draw countries and segments in bulk for speed
    countries = random.choices(_COUNTRY_LIST, weights=_WEIGHT_LIST, k=NUM_CUSTOMERS)
    segments = random.choices(CUSTOMER_SEGMENTS, weights=SEGMENT_WEIGHTS, k=NUM_CUSTOMERS)

    for i in range(NUM_CUSTOMERS):
        cid = i + 1
        country = countries[i]
        segment = segments[i]
        city = random.choice(COUNTRY_CITIES.get(country, ["Unknown"]))
        state = random.choice(COUNTRY_STATES.get(country, ["Unknown"]))
        gender = random.choice(["Male", "Female", "Non-Binary"])

        # Age distribution: younger skew for Regular, broader for Enterprise
        if segment == "Enterprise":
            age = random.randint(30, 65)
        elif segment == "Premium":
            age = random.randint(25, 55)
        else:
            age = random.randint(18, 60)

        rows.append(
            {
                "customer_id": cid,
                "full_name": fake.name(),
                "email": fake.unique.email(),
                "phone": fake.phone_number(),
                "gender": gender,
                "age": age,
                "country": country,
                "state": state,
                "city": city,
                "signup_date": _random_signup_date(),
                "customer_segment": segment,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "customers.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Customers saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = generate_customers()
    print(df.head(10))
    print("\nSegment distribution:")
    print(df["customer_segment"].value_counts())
