"""
QuerySense Dataset Generator — Suppliers
=========================================
Generates realistic supplier companies across 12 countries.
"""

import logging
import random

import pandas as pd
from faker import Faker

from config import (
    COUNTRIES,
    NUM_SUPPLIERS,
    OUTPUT_DIR,
    RANDOM_SEED,
)

logger = logging.getLogger(__name__)
fake = Faker()
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)

# Supplier-style company suffixes
_SUPPLIER_SUFFIXES: list[str] = [
    "Technologies", "Solutions", "Electronics", "Systems", "Industries",
    "Components", "Global", "Manufacturing", "Enterprises", "Corp",
    "Ltd", "Inc", "Distribution", "Supply Co", "Hardware",
]


def _company_name() -> str:
    """Generate a realistic B2B supplier company name."""
    base = fake.last_name()
    suffix = random.choice(_SUPPLIER_SUFFIXES)
    return f"{base} {suffix}"


def generate_suppliers() -> pd.DataFrame:
    """Generate suppliers DataFrame."""
    logger.info("Generating %d suppliers ...", NUM_SUPPLIERS)

    rows: list[dict] = []
    used_names: set[str] = set()

    for i in range(1, NUM_SUPPLIERS + 1):
        # Guarantee unique company names
        name = _company_name()
        while name in used_names:
            name = _company_name()
        used_names.add(name)

        country = random.choice(COUNTRIES)
        domain = name.lower().replace(" ", "").replace(".", "")[:20]
        email = f"contact@{domain}.com"

        rows.append(
            {
                "supplier_id": i,
                "company_name": name,
                "country": country,
                "contact_email": email,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "suppliers.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Suppliers saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = generate_suppliers()
    print(df.head(10))
