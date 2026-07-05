# QuerySense — Enterprise Dataset Generator

Production-quality synthetic enterprise retail database generator for the **QuerySense** NL-to-SQL engine.

## Overview

This module generates a realistic relational database with **10 interconnected tables**, complete foreign-key integrity, and realistic data distributions suitable for testing complex SQL queries, analytics dashboards, and conversational AI-powered SQL translation.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate everything with one command
python create_database.py
```

This single command will:
1. Generate all 10 datasets (~660K+ rows total)
2. Export each table as a CSV file
3. Build `enterprise_demo.db` (SQLite)
4. Print row counts and a completion summary

## Output

All files are saved to `output/`:

| File | Rows | Description |
|------|------|-------------|
| `categories.csv` | 30 | Product categories |
| `suppliers.csv` | 250 | Supplier companies |
| `customers.csv` | 10,000 | Customer profiles with segments |
| `products.csv` | 5,000 | Products with pricing and brands |
| `warehouses.csv` | 20 | Warehouse locations |
| `orders.csv` | 100,000 | Orders with seasonal trends |
| `order_items.csv` | 300,000 | Line items per order |
| `payments.csv` | 100,000 | Payment records |
| `shipments.csv` | 100,000 | Shipment tracking |
| `reviews.csv` | 50,000 | Product reviews |
| `enterprise_demo.db` | — | SQLite database with all tables |

## Database Schema

```
categories ─────┐
                 ├──→ products ──→ order_items ←── orders ←── customers
suppliers ──────┘                                    │
                                                     ├──→ payments
warehouses ──→ orders                                ├──→ shipments
                                                     │
customers ──→ reviews ←── products
```

### Relationships

- **Products** → Categories (many-to-one)
- **Products** → Suppliers (many-to-one)
- **Orders** → Customers (many-to-one)
- **Orders** → Warehouses (many-to-one)
- **Order Items** → Orders (many-to-one)
- **Order Items** → Products (many-to-one)
- **Payments** → Orders (many-to-one)
- **Shipments** → Orders (many-to-one)
- **Reviews** → Customers (many-to-one)
- **Reviews** → Products (many-to-one)

## Special Test Cases

The generator intentionally creates edge cases for comprehensive query testing:

| Test Case | Details |
|-----------|---------|
| Products with zero orders | 150 products never purchased |
| Cancelled orders | 50+ orders with `Cancelled` status |
| Returned orders | 100+ orders with `Returned` status |
| Heavy buyers | 80+ customers with 50+ purchases |
| One-time buyers | 500+ customers with exactly 1 purchase |
| High-value orders | Orders worth over $100,000 |
| Low-value orders | Orders under $10 |
| Discontinued products | Products marked `is_active = False` |
| Low-stock products | Products with stock quantity ≤ 5 |
| Rating range | Product ratings from 1.0 to 5.0 |

## Supported Query Patterns

The database is designed to support complex SQL queries including:

- Top selling products
- Country-wise / monthly / yearly revenue
- Customer lifetime value (CLV)
- Products never ordered
- Average order value
- Warehouse & supplier performance
- Revenue by category
- Profit margin analysis
- Repeat customer analysis
- Order frequency analysis
- Most / least reviewed products
- Customer segmentation analytics
- Window functions (ranking, running totals)
- Multi-table JOINs and subqueries

## Configuration

All generation parameters are centralized in [`config.py`](config.py):

- Data sizes (rows per table)
- Country distributions and weights
- Customer segment ratios
- Seasonal order weights
- Price ranges per category
- Random seed for reproducibility

## Regenerating Data

To regenerate with different parameters:

1. Edit `config.py` (change `NUM_CUSTOMERS`, `RANDOM_SEED`, etc.)
2. Run `python create_database.py`

The output directory is wiped and rebuilt each run.

## Tech Stack

- **Python 3.11+**
- **Faker** — realistic names, emails, phones
- **Pandas** — data manipulation and CSV export
- **NumPy** — statistical distributions
- **SQLite3** — embedded database (stdlib)

## Performance

Generation completes in **under 5 minutes** on typical hardware. Uses:
- Batch inserts for SQLite
- Vectorized NumPy operations
- Pre-computed weight arrays

---

*Built for the QuerySense NL-to-SQL engine.*
