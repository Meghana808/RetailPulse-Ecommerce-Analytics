"""
data_cleaning.py
----------------
Step 2: Clean and standardise the RetailPulse dataset.

Cleaning steps performed:
  1. Remove fully duplicate rows (same InvoiceNo + StockCode combination).
  2. Fill missing Description using StockCode lookup from existing rows.
  3. Drop rows where CustomerID is empty (guest/anonymous orders, unusable).
  4. Convert Quantity and UnitPrice to numbers; drop rows that cannot convert.
  5. Flag cancelled orders (InvoiceNo starts with 'C') as negative-quantity rows.
  6. Derive SaleAmount = Quantity × UnitPrice.
  7. Parse InvoiceDate to extract Year, Month, MonthName.
  8. Standardise Country capitalisation.
"""

import csv
import os
import datetime
from collections import defaultdict

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CANDIDATES = [
    os.path.join(BASE_DIR, "data", "RetailPulse_Ecommerce_Sales-8 (1).csv"),
    os.path.join(BASE_DIR, "RetailPulse_Ecommerce_Sales-8 (1).csv"),
]
DATA_FILE = next((p for p in _CANDIDATES if os.path.exists(p)), _CANDIDATES[0])

MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]


# ─────────────────────────────────────────────────────────────────────────────
def load_raw(filepath=DATA_FILE):
    with open(filepath, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
    return rows


def clean_data(rows):
    """Return cleaned list-of-dicts plus a dict of cleaning stats."""
    stats = {
        "original_rows": len(rows),
        "duplicates_removed": 0,
        "missing_desc_filled": 0,
        "missing_customerid_dropped": 0,
        "bad_numeric_dropped": 0,
        "final_rows": 0,
    }

    # ── 1. Remove duplicate InvoiceNo + StockCode rows ──────────────────────
    seen = set()
    deduped = []
    for row in rows:
        key = (row["InvoiceNo"].strip(), row["StockCode"].strip())
        if key not in seen:
            seen.add(key)
            deduped.append(row)
        else:
            stats["duplicates_removed"] += 1
    rows = deduped

    # ── 2. Build StockCode → Description lookup from non-empty rows ─────────
    code_to_desc = {}
    for row in rows:
        sc   = row["StockCode"].strip()
        desc = row["Description"].strip()
        if sc and desc:
            code_to_desc[sc] = desc

    # Fill missing descriptions
    for row in rows:
        if not row["Description"].strip():
            sc = row["StockCode"].strip()
            if sc in code_to_desc:
                row["Description"] = code_to_desc[sc]
                stats["missing_desc_filled"] += 1

    # ── 3. Drop rows with missing CustomerID ────────────────────────────────
    before = len(rows)
    rows = [r for r in rows if r["CustomerID"].strip()]
    stats["missing_customerid_dropped"] = before - len(rows)

    # ── 4. Convert numeric fields; drop bad rows ─────────────────────────────
    cleaned = []
    for row in rows:
        try:
            qty   = float(row["Quantity"].strip())
            price = float(row["UnitPrice"].strip())
        except ValueError:
            stats["bad_numeric_dropped"] += 1
            continue

        # Standardise Country
        row["Country"] = row["Country"].strip().title()

        # Derive OrderStatus from InvoiceNo prefix
        inv = row["InvoiceNo"].strip()
        if inv.upper().startswith("C"):
            row["OrderStatus"] = "Cancelled"
        else:
            row["OrderStatus"] = "Delivered"

        # Derive SaleAmount
        row["Quantity"]    = qty
        row["UnitPrice"]   = price
        row["SaleAmount"]  = round(qty * price, 2)

        # Parse InvoiceDate
        date_str = row["InvoiceDate"].strip()
        try:
            dt = datetime.datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            dt = None

        if dt:
            row["Year"]      = dt.year
            row["Month"]     = dt.month
            row["MonthName"] = MONTH_NAMES[dt.month]
            row["Day"]       = dt.day
        else:
            row["Year"]      = None
            row["Month"]     = None
            row["MonthName"] = "Unknown"
            row["Day"]       = None

        cleaned.append(row)

    stats["final_rows"] = len(cleaned)
    return cleaned, stats


def print_cleaning_report(stats):
    print("=" * 55)
    print("  DATA CLEANING REPORT")
    print("=" * 55)
    print(f"  Original rows            : {stats['original_rows']}")
    print(f"  Duplicates removed       : {stats['duplicates_removed']}")
    print(f"  Missing descriptions filled : {stats['missing_desc_filled']}")
    print(f"  Missing CustomerID dropped  : {stats['missing_customerid_dropped']}")
    print(f"  Bad numeric rows dropped    : {stats['bad_numeric_dropped']}")
    print(f"  ─────────────────────────────")
    print(f"  Clean rows available     : {stats['final_rows']}")
    print("=" * 55)
    print()


def check_missing_values(rows_raw):
    """Count missing values per column in the raw dataset."""
    if not rows_raw:
        return {}
    missing = defaultdict(int)
    fieldnames = list(rows_raw[0].keys())
    for row in rows_raw:
        for col in fieldnames:
            if not row[col].strip():
                missing[col] += 1
    return dict(missing)


if __name__ == "__main__":
    raw   = load_raw()
    missing = check_missing_values(raw)
    print("\n🔍 Missing Values per Column (raw data):")
    for col, count in missing.items():
        status = f"  ⚠  {count} missing" if count else "  ✓  none"
        print(f"   {col:<20}{status}")

    cleaned, stats = clean_data(raw)
    print_cleaning_report(stats)
    print(f"Sample cleaned row: {cleaned[0]}")
