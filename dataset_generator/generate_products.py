"""
QuerySense Dataset Generator — Products
========================================
Generates 5,000 products with realistic pricing, brands, categories,
and special cases (discontinued, low-stock, enterprise software, etc.).
"""

import logging
import random

import numpy as np
import pandas as pd
from faker import Faker

from config import (
    BUDGET_BRANDS,
    CATEGORY_NAMES,
    MID_BRANDS,
    NUM_CATEGORIES,
    NUM_PRODUCTS,
    NUM_SUPPLIERS,
    OUTPUT_DIR,
    PREMIUM_BRANDS,
    RANDOM_SEED,
    ZERO_ORDER_PRODUCTS,
)

logger = logging.getLogger(__name__)
fake = Faker()
Faker.seed(RANDOM_SEED)
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)

# Category-aware price ranges (min, max)
_PRICE_RANGES: dict[str, tuple[float, float]] = {
    "Laptops": (400, 3500),
    "Smartphones": (150, 1800),
    "Tablets": (200, 1500),
    "Monitors": (120, 2000),
    "Enterprise Software": (5000, 250000),
    "Cloud Services": (500, 50000),
    "Server Hardware": (2000, 80000),
    "Graphic Cards": (200, 4000),
    "Processors": (100, 3000),
    "RAM & Memory": (30, 600),
    "Office Supplies": (1, 50),
    "Stationery": (0.50, 30),
    "Cables & Adapters": (3, 80),
    "Batteries & Power": (5, 150),
}
_DEFAULT_PRICE_RANGE: tuple[float, float] = (20, 800)

# Product name templates per category
_PRODUCT_TEMPLATES: dict[str, list[str]] = {
    "Laptops": ["{brand} ProBook {n}", "{brand} UltraSlim {n}", "{brand} WorkStation {n}", "{brand} EliteBook {n}"],
    "Smartphones": ["{brand} Galaxy S{n}", "{brand} Pixel {n}", "{brand} Nova {n}", "{brand} Edge {n}"],
    "Tablets": ["{brand} Tab S{n}", "{brand} Pad Pro {n}", "{brand} Surface Go {n}"],
    "Monitors": ["{brand} UltraWide {n}\"", "{brand} CrystalView {n}\"", "{brand} ProDisplay {n}\""],
    "Keyboards": ["{brand} MechKey {n}", "{brand} SilentType {n}", "{brand} ErgoBoard {n}"],
    "Mice & Trackpads": ["{brand} AirMouse {n}", "{brand} PrecisionPad {n}"],
    "Headphones": ["{brand} SonicPro {n}", "{brand} QuietComfort {n}", "{brand} BassBoost {n}"],
    "Speakers": ["{brand} SoundBar {n}", "{brand} HomePod {n}", "{brand} BlastBox {n}"],
    "Enterprise Software": ["{brand} ERP Suite v{n}", "{brand} Analytics Platform v{n}", "{brand} CRM Enterprise v{n}"],
    "Cloud Services": ["{brand} CloudPro Plan {n}", "{brand} SaaS Platform {n}"],
    "Server Hardware": ["{brand} RackServer R{n}", "{brand} BladeServer B{n}"],
    "Office Supplies": ["{brand} Paper Ream {n}pk", "{brand} Binder Set {n}", "{brand} Sticky Notes {n}pk"],
    "Stationery": ["{brand} Gel Pen {n}pk", "{brand} Marker Set {n}", "{brand} Notebook A{n}"],
}
_DEFAULT_TEMPLATES: list[str] = ["{brand} Pro {n}", "{brand} Elite {n}", "{brand} Lite {n}"]


def _pick_brand(category_name: str) -> str:
    """Choose a brand appropriate for the category."""
    if category_name in ("Enterprise Software", "Cloud Services", "Server Hardware"):
        return random.choice(PREMIUM_BRANDS[:10])
    tier = random.choices(["premium", "mid", "budget"], weights=[0.35, 0.40, 0.25])[0]
    if tier == "premium":
        return random.choice(PREMIUM_BRANDS)
    elif tier == "mid":
        return random.choice(MID_BRANDS)
    return random.choice(BUDGET_BRANDS)


def _product_name(category_name: str, brand: str, idx: int) -> str:
    """Generate a realistic product name."""
    templates = _PRODUCT_TEMPLATES.get(category_name, _DEFAULT_TEMPLATES)
    template = random.choice(templates)
    n = random.randint(1, 99) * 10 + (idx % 10)
    return template.format(brand=brand, n=n)


def generate_products(num_categories: int = NUM_CATEGORIES,
                      num_suppliers: int = NUM_SUPPLIERS) -> pd.DataFrame:
    """Generate products DataFrame."""
    logger.info("Generating %d products ...", NUM_PRODUCTS)

    rows: list[dict] = []
    used_names: set[str] = set()

    for i in range(1, NUM_PRODUCTS + 1):
        cat_id = random.randint(1, num_categories)
        cat_name = CATEGORY_NAMES[cat_id - 1]
        sup_id = random.randint(1, num_suppliers)
        brand = _pick_brand(cat_name)

        name = _product_name(cat_name, brand, i)
        attempt = 0
        while name in used_names and attempt < 20:
            name = _product_name(cat_name, brand, i + attempt)
            attempt += 1
        # If still colliding, append product id
        if name in used_names:
            name = f"{name} #{i}"
        used_names.add(name)

        lo, hi = _PRICE_RANGES.get(cat_name, _DEFAULT_PRICE_RANGE)
        price = round(random.uniform(lo, hi), 2)
        # Cost price is 40-85% of sale price
        margin = random.uniform(0.40, 0.85)
        cost_price = round(price * margin, 2)

        # Stock quantity — some products are low stock, some discontinued
        if i <= 80:
            stock = 0  # discontinued
            is_active = False
        elif i <= 150:
            stock = random.randint(1, 5)  # low stock
            is_active = True
        else:
            stock = random.randint(10, 5000)
            is_active = random.choices([True, False], weights=[0.95, 0.05])[0]

        rating = round(random.uniform(1.0, 5.0), 1)

        rows.append(
            {
                "product_id": i,
                "category_id": cat_id,
                "supplier_id": sup_id,
                "product_name": name,
                "brand": brand,
                "price": price,
                "cost_price": cost_price,
                "stock_quantity": stock,
                "rating": rating,
                "is_active": is_active,
            }
        )

    df = pd.DataFrame(rows)
    csv_path = OUTPUT_DIR / "products.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Products saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = generate_products()
    print(df.head(10))
    print(f"\nDiscontinued products (is_active=False): {(~df['is_active']).sum()}")
    print(f"Low stock (stock ≤ 5): {(df['stock_quantity'] <= 5).sum()}")
