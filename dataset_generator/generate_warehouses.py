"""
QuerySense Dataset Generator — Warehouses
==========================================
Generates 20 warehouses across target countries.
"""

import logging
import random

import pandas as pd

from config import (
    COUNTRIES,
    COUNTRY_CITIES,
    NUM_WAREHOUSES,
    OUTPUT_DIR,
    RANDOM_SEED,
)

logger = logging.getLogger(__name__)
random.seed(RANDOM_SEED)

# Warehouse name templates
_WH_TEMPLATES: list[str] = [
    "{city} Central Hub",
    "{city} Distribution Center",
    "{city} Fulfillment Center",
    "{city} Logistics Park",
    "{city} Mega Warehouse",
]


def generate_warehouses() -> pd.DataFrame:
    """Generate warehouses DataFrame."""
    logger.info("Generating %d warehouses ...", NUM_WAREHOUSES)

    rows: list[dict] = []
    used_names: set[str] = set()

    for i in range(1, NUM_WAREHOUSES + 1):
        country = COUNTRIES[i % len(COUNTRIES)]
        city = random.choice(COUNTRY_CITIES.get(country, ["Metro"]))
        template = random.choice(_WH_TEMPLATES)
        name = template.format(city=city)

        # Ensure unique
        while name in used_names:
            city = random.choice(COUNTRY_CITIES.get(country, ["Metro"]))
            name = template.format(city=city)
        used_names.add(name)

        rows.append(
            {
                "warehouse_id": i,
                "warehouse_name": name,
                "country": country,
                "city": city,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "warehouses.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Warehouses saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = generate_warehouses()
    print(df)
