"""
QuerySense Dataset Generator — Main Orchestrator
==================================================
Run this single script to generate all datasets, export CSVs,
and build the enterprise_demo.db SQLite database.

Usage:
    python create_database.py
"""

import logging
import sqlite3
import sys
import time
from pathlib import Path

import pandas as pd

# ── Local generator imports ──────────────────────────────────
from config import DB_PATH, LOG_DATE_FORMAT, LOG_FORMAT, OUTPUT_DIR
from generate_categories import generate_categories
from generate_customers import generate_customers
from generate_order_items import generate_order_items
from generate_orders import generate_orders
from generate_payments import generate_payments
from generate_products import generate_products
from generate_reviews import generate_reviews
from generate_shipments import generate_shipments
from generate_suppliers import generate_suppliers
from generate_warehouses import generate_warehouses

# ── Logging setup ────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("QuerySense.DatasetGenerator")


# ══════════════════════════════════════════════════════════════
# SQLite schema
# ══════════════════════════════════════════════════════════════

DDL_STATEMENTS: list[str] = [
    # ── categories ─────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS categories (
        category_id   INTEGER PRIMARY KEY,
        category_name TEXT    NOT NULL
    );
    """,

    # ── suppliers ──────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS suppliers (
        supplier_id   INTEGER PRIMARY KEY,
        company_name  TEXT    NOT NULL,
        country       TEXT    NOT NULL,
        contact_email TEXT    NOT NULL
    );
    """,

    # ── customers ──────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS customers (
        customer_id      INTEGER PRIMARY KEY,
        full_name        TEXT    NOT NULL,
        email            TEXT    NOT NULL UNIQUE,
        phone            TEXT,
        gender           TEXT,
        age              INTEGER,
        country          TEXT,
        state            TEXT,
        city             TEXT,
        signup_date      TEXT,
        customer_segment TEXT    CHECK(customer_segment IN ('Regular','Premium','Enterprise'))
    );
    """,

    # ── products ───────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS products (
        product_id     INTEGER PRIMARY KEY,
        category_id    INTEGER NOT NULL REFERENCES categories(category_id),
        supplier_id    INTEGER NOT NULL REFERENCES suppliers(supplier_id),
        product_name   TEXT    NOT NULL,
        brand          TEXT,
        price          REAL    NOT NULL,
        cost_price     REAL,
        stock_quantity INTEGER DEFAULT 0,
        rating         REAL,
        is_active      BOOLEAN DEFAULT 1
    );
    """,

    # ── warehouses ─────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS warehouses (
        warehouse_id   INTEGER PRIMARY KEY,
        warehouse_name TEXT    NOT NULL,
        country        TEXT    NOT NULL,
        city           TEXT    NOT NULL
    );
    """,

    # ── orders ─────────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS orders (
        order_id         INTEGER PRIMARY KEY,
        customer_id      INTEGER NOT NULL REFERENCES customers(customer_id),
        warehouse_id     INTEGER NOT NULL REFERENCES warehouses(warehouse_id),
        order_date       TEXT    NOT NULL,
        status           TEXT    CHECK(status IN ('Pending','Delivered','Cancelled','Returned')),
        payment_status   TEXT,
        shipping_country TEXT,
        total_amount     REAL
    );
    """,

    # ── order_items ────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS order_items (
        order_item_id INTEGER PRIMARY KEY,
        order_id      INTEGER NOT NULL REFERENCES orders(order_id),
        product_id    INTEGER NOT NULL REFERENCES products(product_id),
        quantity      INTEGER NOT NULL,
        unit_price    REAL    NOT NULL,
        discount      REAL    DEFAULT 0
    );
    """,

    # ── payments ───────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS payments (
        payment_id     INTEGER PRIMARY KEY,
        order_id       INTEGER NOT NULL REFERENCES orders(order_id),
        payment_method TEXT    CHECK(payment_method IN ('UPI','Credit Card','Debit Card','Net Banking','PayPal')),
        amount         REAL    NOT NULL,
        payment_date   TEXT
    );
    """,

    # ── shipments ──────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS shipments (
        shipment_id   INTEGER PRIMARY KEY,
        order_id      INTEGER NOT NULL REFERENCES orders(order_id),
        carrier       TEXT,
        dispatch_date TEXT,
        delivery_date TEXT,
        shipping_cost REAL
    );
    """,

    # ── reviews ────────────────────────────────────────────
    """
    CREATE TABLE IF NOT EXISTS reviews (
        review_id   INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
        product_id  INTEGER NOT NULL REFERENCES products(product_id),
        rating      INTEGER CHECK(rating BETWEEN 1 AND 5),
        review      TEXT,
        review_date TEXT
    );
    """,
]

INDEX_STATEMENTS: list[str] = [
    # Performance indexes for common query patterns
    "CREATE INDEX IF NOT EXISTS idx_products_category    ON products(category_id);",
    "CREATE INDEX IF NOT EXISTS idx_products_supplier    ON products(supplier_id);",
    "CREATE INDEX IF NOT EXISTS idx_products_brand       ON products(brand);",
    "CREATE INDEX IF NOT EXISTS idx_products_active      ON products(is_active);",
    "CREATE INDEX IF NOT EXISTS idx_orders_customer      ON orders(customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_orders_warehouse     ON orders(warehouse_id);",
    "CREATE INDEX IF NOT EXISTS idx_orders_date          ON orders(order_date);",
    "CREATE INDEX IF NOT EXISTS idx_orders_status        ON orders(status);",
    "CREATE INDEX IF NOT EXISTS idx_order_items_order    ON order_items(order_id);",
    "CREATE INDEX IF NOT EXISTS idx_order_items_product  ON order_items(product_id);",
    "CREATE INDEX IF NOT EXISTS idx_payments_order       ON payments(order_id);",
    "CREATE INDEX IF NOT EXISTS idx_payments_method      ON payments(payment_method);",
    "CREATE INDEX IF NOT EXISTS idx_shipments_order      ON shipments(order_id);",
    "CREATE INDEX IF NOT EXISTS idx_reviews_customer     ON reviews(customer_id);",
    "CREATE INDEX IF NOT EXISTS idx_reviews_product      ON reviews(product_id);",
    "CREATE INDEX IF NOT EXISTS idx_customers_segment    ON customers(customer_segment);",
    "CREATE INDEX IF NOT EXISTS idx_customers_country    ON customers(country);",
]


def _insert_df(conn: sqlite3.Connection, table_name: str, df: pd.DataFrame,
               batch_size: int = 5000) -> None:
    """Insert a DataFrame into a SQLite table in batches."""
    total = len(df)
    inserted = 0
    for start in range(0, total, batch_size):
        chunk = df.iloc[start:start + batch_size]
        chunk.to_sql(table_name, conn, if_exists="append", index=False)
        inserted += len(chunk)
    logger.info("  → Inserted %d rows into [%s]", inserted, table_name)


def build_database(dataframes: dict[str, pd.DataFrame]) -> None:
    """Create SQLite database, tables, indexes, and insert all data."""
    logger.info("=" * 60)
    logger.info("Building SQLite database → %s", DB_PATH.name)
    logger.info("=" * 60)

    # Remove existing DB if present
    if DB_PATH.exists():
        DB_PATH.unlink()
        logger.info("Removed existing database.")

    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")

    # Create tables
    for ddl in DDL_STATEMENTS:
        conn.execute(ddl)
    conn.commit()
    logger.info("✓ Tables created.")

    # Insert data (order matters for FK integrity)
    insert_order = [
        ("categories", dataframes["categories"]),
        ("suppliers", dataframes["suppliers"]),
        ("customers", dataframes["customers"]),
        ("products", dataframes["products"]),
        ("warehouses", dataframes["warehouses"]),
        ("orders", dataframes["orders"]),
        ("order_items", dataframes["order_items"]),
        ("payments", dataframes["payments"]),
        ("shipments", dataframes["shipments"]),
        ("reviews", dataframes["reviews"]),
    ]

    for table_name, df in insert_order:
        _insert_df(conn, table_name, df)
    conn.commit()

    # Create indexes
    for idx_sql in INDEX_STATEMENTS:
        conn.execute(idx_sql)
    conn.commit()
    logger.info("✓ Indexes created.")

    # Verify
    logger.info("")
    logger.info("=" * 60)
    logger.info("DATABASE VERIFICATION")
    logger.info("=" * 60)
    cursor = conn.cursor()
    for table_name, _ in insert_order:
        cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
        count = cursor.fetchone()[0]
        logger.info("  %-15s → %10s rows", table_name, f"{count:,}")

    # DB file size
    db_size_mb = DB_PATH.stat().st_size / (1024 * 1024)
    logger.info("")
    logger.info("  Database size  → %.2f MB", db_size_mb)

    conn.close()


def main() -> None:
    """Main entry point — generates all data and builds the database."""
    start_time = time.time()

    logger.info("╔══════════════════════════════════════════════════════════╗")
    logger.info("║   QuerySense — Enterprise Dataset Generator             ║")
    logger.info("║   Generating production-quality synthetic retail data    ║")
    logger.info("╚══════════════════════════════════════════════════════════╝")
    logger.info("")

    # ── Step 1: Independent tables ───────────────────────────
    logger.info("─── Phase 1: Independent Tables ───")
    categories_df = generate_categories()
    suppliers_df = generate_suppliers()
    customers_df = generate_customers()
    warehouses_df = generate_warehouses()

    # ── Step 2: Products (depends on categories + suppliers) ─
    logger.info("")
    logger.info("─── Phase 2: Products ───")
    products_df = generate_products(
        num_categories=len(categories_df),
        num_suppliers=len(suppliers_df),
    )

    # ── Step 3: Orders (depends on customers + warehouses) ───
    logger.info("")
    logger.info("─── Phase 3: Orders ───")
    orders_df = generate_orders(customers_df)

    # ── Step 4: Order items (depends on orders + products) ───
    logger.info("")
    logger.info("─── Phase 4: Order Items ───")
    order_items_df = generate_order_items(products_df, orders_df)

    # ── Step 5: Payments & Shipments (depend on orders) ──────
    logger.info("")
    logger.info("─── Phase 5: Payments & Shipments ───")
    payments_df = generate_payments(orders_df)
    shipments_df = generate_shipments(orders_df)

    # ── Step 6: Reviews (depend on customers + products) ─────
    logger.info("")
    logger.info("─── Phase 6: Reviews ───")
    reviews_df = generate_reviews(customers_df, products_df, order_items_df)

    # ── Step 7: Build SQLite database ────────────────────────
    logger.info("")
    dataframes: dict[str, pd.DataFrame] = {
        "categories": categories_df,
        "suppliers": suppliers_df,
        "customers": customers_df,
        "products": products_df,
        "warehouses": warehouses_df,
        "orders": orders_df,
        "order_items": order_items_df,
        "payments": payments_df,
        "shipments": shipments_df,
        "reviews": reviews_df,
    }
    build_database(dataframes)

    # ── Summary ──────────────────────────────────────────────
    elapsed = time.time() - start_time
    logger.info("")
    logger.info("╔══════════════════════════════════════════════════════════╗")
    logger.info("║   ✅  GENERATION COMPLETE                               ║")
    logger.info("╠══════════════════════════════════════════════════════════╣")
    logger.info("║   Output directory : %-35s  ║", str(OUTPUT_DIR))
    logger.info("║   SQLite database  : %-35s  ║", DB_PATH.name)
    logger.info("║   Time elapsed     : %-35s  ║", f"{elapsed:.1f} seconds")
    logger.info("╚══════════════════════════════════════════════════════════╝")

    # CSV file summary
    logger.info("")
    logger.info("CSV files generated:")
    for csv_file in sorted(OUTPUT_DIR.glob("*.csv")):
        size_kb = csv_file.stat().st_size / 1024
        logger.info("  %-25s → %8.1f KB", csv_file.name, size_kb)


if __name__ == "__main__":
    main()
