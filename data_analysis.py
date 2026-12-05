"""
data_analysis.py
----------------
RetailPulse – Quick data inspection script.
Uses Python's built-in csv module (pandas is blocked by Application Control).

Run:  python src/data_analysis.py
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE_DIR  = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_FILE = os.path.join(BASE_DIR, "data", "RetailPulse_Ecommerce_Sales-8 (1).csv")

# ── Load the CSV dataset ──────────────────────────────────────────────────────
with open(DATA_FILE, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    fieldnames = reader.fieldnames

# ── Display first 10 records ─────────────────────────────────────────────────
print("FIRST 10 RECORDS")
print("-" * 60)
print(" | ".join(f"{col[:11]:<11}" for col in fieldnames))
print("-" * 60)
for row in rows[:10]:
    print(" | ".join(f"{str(row[col])[:11]:<11}" for col in fieldnames))

# ── Display total rows and columns ────────────────────────────────────────────
print("\nDATASET SIZE")
print(f"  Rows    : {len(rows)}")
print(f"  Columns : {len(fieldnames)}")

# ── Display column names ──────────────────────────────────────────────────────
print("\nCOLUMN NAMES")
for i, col in enumerate(fieldnames, 1):
    print(f"  {i}. {col}")

# ── Basic statistical summary ─────────────────────────────────────────────────
print("\nSTATISTICAL SUMMARY")
numeric_cols = ["Quantity", "UnitPrice"]
for col in numeric_cols:
    vals = []
    for row in rows:
        try:
            vals.append(float(row[col]))
        except (ValueError, KeyError):
            pass
    if vals:
        print(f"\n  {col}")
        print(f"    Count : {len(vals)}")
        print(f"    Min   : {min(vals):.2f}")
        print(f"    Max   : {max(vals):.2f}")
        print(f"    Mean  : {sum(vals)/len(vals):.2f}")

# ── Missing values ────────────────────────────────────────────────────────────
print("\nMISSING VALUES")
for col in fieldnames:
    missing = sum(1 for row in rows if not row[col].strip())
    if missing:
        print(f"  {col:<20}: {missing} missing")
    else:
        print(f"  {col:<20}: none")

print("\nNote: This script uses Python's built-in csv module.")
print("Run 'python src/main.py' for the full analytics pipeline.")
