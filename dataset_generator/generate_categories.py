"""
QuerySense Dataset Generator — Categories
==========================================
Generates the categories table.
"""

import logging
import pandas as pd

from config import CATEGORY_NAMES, OUTPUT_DIR

logger = logging.getLogger(__name__)


def generate_categories() -> pd.DataFrame:
    """Generate categories DataFrame with sequential IDs."""
    logger.info("Generating %d categories ...", len(CATEGORY_NAMES))

    data: list[dict] = [
        {"category_id": idx + 1, "category_name": name}
        for idx, name in enumerate(CATEGORY_NAMES)
    ]

    df = pd.DataFrame(data)
    csv_path = OUTPUT_DIR / "categories.csv"
    df.to_csv(csv_path, index=False)
    logger.info("✓ Categories saved → %s  (%d rows)", csv_path.name, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    df = generate_categories()
    print(df.head(10))
