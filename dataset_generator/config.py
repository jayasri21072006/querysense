"""
QuerySense Dataset Generator — Configuration
=============================================
Central configuration for all data generation parameters.
All constants, sizes, paths, and domain values are defined here.
"""

import os
from pathlib import Path
from datetime import date

# ──────────────────────────────────────────────
# Paths
# ──────────────────────────────────────────────
BASE_DIR: Path = Path(__file__).resolve().parent
OUTPUT_DIR: Path = BASE_DIR / "output"
DB_PATH: Path = OUTPUT_DIR / "enterprise_demo.db"

# Ensure output directory exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ──────────────────────────────────────────────
# Random seed for reproducibility
# ──────────────────────────────────────────────
RANDOM_SEED: int = 42

# ──────────────────────────────────────────────
# Data sizes
# ──────────────────────────────────────────────
NUM_CATEGORIES: int = 30
NUM_SUPPLIERS: int = 250
NUM_CUSTOMERS: int = 10_000
NUM_PRODUCTS: int = 5_000
NUM_WAREHOUSES: int = 20
NUM_ORDERS: int = 100_000
NUM_ORDER_ITEMS: int = 300_000
NUM_PAYMENTS: int = 100_000
NUM_SHIPMENTS: int = 100_000
NUM_REVIEWS: int = 50_000

# ──────────────────────────────────────────────
# Batch sizes (for memory-efficient generation)
# ──────────────────────────────────────────────
BATCH_SIZE: int = 10_000

# ──────────────────────────────────────────────
# Date ranges
# ──────────────────────────────────────────────
SIGNUP_START_DATE: date = date(2023, 1, 1)
SIGNUP_END_DATE: date = date(2026, 6, 30)
ORDER_START_DATE: date = date(2023, 3, 1)
ORDER_END_DATE: date = date(2026, 6, 30)

# ──────────────────────────────────────────────
# Countries used across all generators
# ──────────────────────────────────────────────
COUNTRIES: list[str] = [
    "India", "USA", "Canada", "Germany", "France",
    "UK", "Australia", "Japan", "Singapore", "Brazil",
    "UAE", "Italy",
]

# Country → weight for customer distribution
COUNTRY_WEIGHTS: dict[str, float] = {
    "India": 0.25,
    "USA": 0.20,
    "Canada": 0.07,
    "Germany": 0.08,
    "France": 0.06,
    "UK": 0.08,
    "Australia": 0.05,
    "Japan": 0.06,
    "Singapore": 0.03,
    "Brazil": 0.05,
    "UAE": 0.03,
    "Italy": 0.04,
}

# Country → representative cities
COUNTRY_CITIES: dict[str, list[str]] = {
    "India": ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad"],
    "USA": ["New York", "Los Angeles", "Chicago", "Houston", "Phoenix", "San Francisco", "Seattle", "Boston"],
    "Canada": ["Toronto", "Vancouver", "Montreal", "Calgary", "Ottawa", "Edmonton"],
    "Germany": ["Berlin", "Munich", "Hamburg", "Frankfurt", "Cologne", "Stuttgart"],
    "France": ["Paris", "Lyon", "Marseille", "Toulouse", "Nice", "Bordeaux"],
    "UK": ["London", "Manchester", "Birmingham", "Leeds", "Glasgow", "Edinburgh"],
    "Australia": ["Sydney", "Melbourne", "Brisbane", "Perth", "Adelaide"],
    "Japan": ["Tokyo", "Osaka", "Yokohama", "Nagoya", "Kyoto", "Fukuoka"],
    "Singapore": ["Singapore"],
    "Brazil": ["São Paulo", "Rio de Janeiro", "Brasília", "Salvador", "Curitiba"],
    "UAE": ["Dubai", "Abu Dhabi", "Sharjah"],
    "Italy": ["Rome", "Milan", "Naples", "Turin", "Florence", "Bologna"],
}

# Country → representative states / provinces
COUNTRY_STATES: dict[str, list[str]] = {
    "India": ["Maharashtra", "Karnataka", "Tamil Nadu", "Telangana", "Delhi", "Gujarat", "West Bengal"],
    "USA": ["California", "New York", "Texas", "Illinois", "Washington", "Massachusetts", "Florida"],
    "Canada": ["Ontario", "British Columbia", "Quebec", "Alberta"],
    "Germany": ["Bavaria", "Berlin", "Hesse", "Hamburg", "Baden-Württemberg"],
    "France": ["Île-de-France", "Auvergne-Rhône-Alpes", "Provence-Alpes-Côte d'Azur", "Occitanie"],
    "UK": ["England", "Scotland", "Wales", "Northern Ireland"],
    "Australia": ["New South Wales", "Victoria", "Queensland", "Western Australia"],
    "Japan": ["Tokyo", "Osaka", "Kanagawa", "Aichi", "Kyoto"],
    "Singapore": ["Central Region"],
    "Brazil": ["São Paulo", "Rio de Janeiro", "Federal District", "Bahia", "Paraná"],
    "UAE": ["Dubai", "Abu Dhabi", "Sharjah"],
    "Italy": ["Lazio", "Lombardy", "Campania", "Piedmont", "Tuscany"],
}

# ──────────────────────────────────────────────
# Customer segments
# ──────────────────────────────────────────────
CUSTOMER_SEGMENTS: list[str] = ["Regular", "Premium", "Enterprise"]
SEGMENT_WEIGHTS: list[float] = [0.70, 0.20, 0.10]

# ──────────────────────────────────────────────
# Order statuses & payment statuses
# ──────────────────────────────────────────────
ORDER_STATUSES: list[str] = ["Pending", "Delivered", "Cancelled", "Returned"]
ORDER_STATUS_WEIGHTS: list[float] = [0.10, 0.78, 0.05, 0.07]

PAYMENT_STATUSES: list[str] = ["Paid", "Pending", "Failed", "Refunded"]

# ──────────────────────────────────────────────
# Payment methods
# ──────────────────────────────────────────────
PAYMENT_METHODS: list[str] = ["UPI", "Credit Card", "Debit Card", "Net Banking", "PayPal"]
PAYMENT_METHOD_WEIGHTS: list[float] = [0.30, 0.25, 0.20, 0.15, 0.10]

# ──────────────────────────────────────────────
# Shipping carriers
# ──────────────────────────────────────────────
CARRIERS: list[str] = [
    "FedEx", "DHL", "UPS", "BlueDart", "Delhivery",
    "Royal Mail", "USPS", "Canada Post", "Australia Post", "Japan Post",
]

# ──────────────────────────────────────────────
# Category names
# ──────────────────────────────────────────────
CATEGORY_NAMES: list[str] = [
    "Laptops", "Smartphones", "Tablets", "Monitors", "Keyboards",
    "Mice & Trackpads", "Headphones", "Speakers", "Printers", "Scanners",
    "Networking Equipment", "Storage Devices", "Office Chairs", "Desks",
    "Office Supplies", "Stationery", "Enterprise Software", "Cloud Services",
    "Security Systems", "Cameras", "Projectors", "Cables & Adapters",
    "Batteries & Power", "Wearables", "Smart Home", "Server Hardware",
    "Graphic Cards", "RAM & Memory", "Processors", "Cooling Systems",
]

# ──────────────────────────────────────────────
# Brands (per category tier)
# ──────────────────────────────────────────────
PREMIUM_BRANDS: list[str] = [
    "Apple", "Samsung", "Sony", "Dell", "HP", "Lenovo", "Microsoft",
    "LG", "Bose", "Asus", "Acer", "Logitech", "Razer", "Corsair",
    "Intel", "AMD", "NVIDIA", "Cisco", "IBM", "Oracle",
]

MID_BRANDS: list[str] = [
    "Anker", "JBL", "Philips", "Epson", "Canon", "BenQ", "TP-Link",
    "Western Digital", "Seagate", "Kingston", "SanDisk", "HyperX",
    "Belkin", "Netgear", "Brother", "Zebra", "Steelcase", "Herman Miller",
]

BUDGET_BRANDS: list[str] = [
    "AmazonBasics", "Boat", "Redgear", "Portronics", "Zebronics",
    "Mi", "Realme", "Hoco", "Ugreen", "Baseus", "Oraimo", "pTron",
]

# ──────────────────────────────────────────────
# Special test-case thresholds
# ──────────────────────────────────────────────
ZERO_ORDER_PRODUCTS: int = 150
CANCELLED_ORDERS: int = 50       # minimum guaranteed
RETURNED_ORDERS: int = 100       # minimum guaranteed
HIGH_PURCHASE_CUSTOMERS: int = 80  # customers with 50+ purchases
ONE_TIME_BUYERS: int = 500          # customers with exactly 1 purchase
HIGH_VALUE_ORDER_MIN: float = 100_000.0
LOW_VALUE_ORDER_MAX: float = 10.0

# ──────────────────────────────────────────────
# Seasonal weights (month index 1-12)
# Higher weight → more orders generated in that month
# ──────────────────────────────────────────────
SEASONAL_WEIGHTS: dict[int, float] = {
    1: 0.80,   # January  – post-holiday dip
    2: 0.75,   # February
    3: 0.85,   # March    – Q1 end push
    4: 0.90,   # April
    5: 0.85,   # May
    6: 0.95,   # June     – mid-year sales
    7: 1.00,   # July     – Prime-style events
    8: 0.90,   # August   – back-to-school
    9: 0.95,   # September
    10: 1.10,  # October  – festive / pre-holiday
    11: 1.30,  # November – Black Friday
    12: 1.20,  # December – Christmas / year-end
}

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────
LOG_FORMAT: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_DATE_FORMAT: str = "%Y-%m-%d %H:%M:%S"
