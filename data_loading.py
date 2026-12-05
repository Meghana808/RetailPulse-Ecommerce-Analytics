"""
data_loading.py
---------------
Step 1: Load and inspect the RetailPulse CSV dataset using Python's built-in csv module.
(pandas is unavailable due to Windows Application Control blocking its DLL)
"""

import csv
import os

# ── Path configuration ──────────────────────────────────────────────────────
BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# CSV may live in data/ subdirectory OR directly in the project root
_CANDIDATES = [
    os.path.join(BASE_DIR, "data", "RetailPulse_Ecommerce_Sales-8 (1).csv"),
    os.path.join(BASE_DIR, "RetailPulse_Ecommerce_Sales-8 (1).csv"),
]
DATA_FILE = next((p for p in _CANDIDATES if os.path.exists(p)), _CANDIDATES[0])


def load_data(filepath=DATA_FILE):
    """Read CSV and return (fieldnames, list-of-dicts)."""
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames
    return fieldnames, rows


def display_summary(fieldnames, rows):
    """Print the first 10 records, row/column counts, and column names."""

    print("=" * 65)
    print("  RETAILPULSE – DATA LOADING SUMMARY")
    print("=" * 65)

    # Total rows and columns
    print(f"\n📊 Total Rows    : {len(rows)}")
    print(f"📋 Total Columns : {len(fieldnames)}")

    # Column names
    print("\n🗂  Column Names:")
    for i, col in enumerate(fieldnames, 1):
        print(f"   {i:>2}. {col}")

    # First 10 records
    print("\n📄 First 10 Records:")
    print("-" * 65)

    # Header
    header = " | ".join(f"{col[:12]:<12}" for col in fieldnames)
    print(header)
    print("-" * 65)

    for row in rows[:10]:
        line = " | ".join(f"{str(row[col])[:12]:<12}" for col in fieldnames)
        print(line)

    print("-" * 65)
    print()


if __name__ == "__main__":
    fieldnames, rows = load_data()
    display_summary(fieldnames, rows)
