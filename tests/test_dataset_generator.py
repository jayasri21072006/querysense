from pathlib import Path
import subprocess
import sys


def test_dataset_generator_creates_csvs_and_sqlite():
    repo_root = Path(__file__).resolve().parents[1]
    generator_dir = repo_root / "dataset_generator"
    output_dir = generator_dir / "output"
    db_path = output_dir / "enterprise_demo.db"

    for csv_path in output_dir.glob("*.csv"):
        csv_path.unlink()
    if db_path.exists():
        db_path.unlink()

    result = subprocess.run(
        [sys.executable, "create_database.py"],
        cwd=generator_dir,
        capture_output=True,
        text=True,
        timeout=1800,
    )

    assert result.returncode == 0, result.stderr or result.stdout
    assert db_path.exists(), result.stdout
    assert "GENERATION COMPLETE" in result.stdout or "GENERATION COMPLETE" in result.stderr

    expected_files = [
        "categories.csv",
        "suppliers.csv",
        "customers.csv",
        "products.csv",
        "warehouses.csv",
        "orders.csv",
        "order_items.csv",
        "payments.csv",
        "shipments.csv",
        "reviews.csv",
    ]
    for file_name in expected_files:
        assert (output_dir / file_name).exists(), file_name
