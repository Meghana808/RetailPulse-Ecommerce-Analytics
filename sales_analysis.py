"""
sales_analysis.py
-----------------
Step 3: Sales Analysis – total sales, top products, categories, country-wise, monthly.
"""

import os
import sys
from collections import defaultdict

# Allow running this file directly
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_loading import load_data
from data_cleaning import clean_data, check_missing_values

# ── Product → Category mapping (derived from product names) ─────────────────
CATEGORY_MAP = {
    "Wireless Mouse"   : "Electronics",
    "USB-C Cable"      : "Electronics",
    "Bluetooth Speaker": "Electronics",
    "Headphones"       : "Electronics",
    "Keyboard"         : "Electronics",
    "Laptop Stand"     : "Accessories",
    "Phone Holder"     : "Accessories",
    "Backpack"         : "Bags & Travel",
    "Travel Mug"       : "Kitchen & Travel",
    "Water Bottle"     : "Kitchen & Travel",
    "Notebook Set"     : "Stationery",
    "Desk Lamp"        : "Home & Office",
}


def get_category(description):
    return CATEGORY_MAP.get(description.strip(), "Other")


def run_sales_analysis(rows):
    """
    Accepts cleaned rows. Returns a dict of all sales metrics.
    Only delivered (non-cancelled) rows are used for revenue metrics.
    """
    delivered = [r for r in rows if r["OrderStatus"] == "Delivered"]

    # ── Total Sales & Orders ─────────────────────────────────────────────────
    total_sales  = round(sum(r["SaleAmount"] for r in delivered), 2)
    total_orders = len(set(r["InvoiceNo"] for r in delivered))

    # ── Best-selling products by revenue ─────────────────────────────────────
    product_sales   = defaultdict(float)
    product_qty     = defaultdict(float)
    for r in delivered:
        desc = r["Description"] or r["StockCode"]
        product_sales[desc]  = round(product_sales[desc]  + r["SaleAmount"], 2)
        product_qty[desc]    = round(product_qty[desc]    + r["Quantity"],   2)

    top_products_revenue = sorted(product_sales.items(), key=lambda x: x[1], reverse=True)
    top_products_qty     = sorted(product_qty.items(),   key=lambda x: x[1], reverse=True)

    # ── Category-wise sales ──────────────────────────────────────────────────
    category_sales = defaultdict(float)
    for r in delivered:
        cat = get_category(r["Description"])
        category_sales[cat] = round(category_sales[cat] + r["SaleAmount"], 2)
    category_sales = sorted(category_sales.items(), key=lambda x: x[1], reverse=True)

    # ── Country-wise sales ───────────────────────────────────────────────────
    country_sales = defaultdict(float)
    for r in delivered:
        country_sales[r["Country"]] = round(country_sales[r["Country"]] + r["SaleAmount"], 2)
    country_sales = sorted(country_sales.items(), key=lambda x: x[1], reverse=True)

    # ── Monthly sales ─────────────────────────────────────────────────────────
    month_sales = defaultdict(float)
    for r in delivered:
        if r["Month"]:
            key = (r["Year"], r["Month"], r["MonthName"])
            month_sales[key] = round(month_sales[key] + r["SaleAmount"], 2)
    monthly_sales = sorted(month_sales.items(), key=lambda x: (x[0][0], x[0][1]))

    return {
        "total_sales"          : total_sales,
        "total_orders"         : total_orders,
        "top_products_revenue" : top_products_revenue,
        "top_products_qty"     : top_products_qty,
        "category_sales"       : category_sales,
        "country_sales"        : country_sales,
        "monthly_sales"        : monthly_sales,
    }


def print_sales_report(metrics):
    print("=" * 60)
    print("  SALES ANALYSIS")
    print("=" * 60)

    print(f"\n💰 Total Sales Revenue  : £{metrics['total_sales']:>10,.2f}")
    print(f"📦 Total Orders         : {metrics['total_orders']:>10,}")

    print("\n🏆 Top 10 Products by Revenue:")
    print(f"   {'Product':<25} {'Revenue (£)':>12}")
    print("   " + "-" * 38)
    for prod, rev in metrics["top_products_revenue"][:10]:
        print(f"   {prod:<25} {rev:>12,.2f}")

    print("\n📦 Top 10 Products by Quantity Sold:")
    print(f"   {'Product':<25} {'Units Sold':>12}")
    print("   " + "-" * 38)
    for prod, qty in metrics["top_products_qty"][:10]:
        print(f"   {prod:<25} {qty:>12,.0f}")

    print("\n🗂  Category-wise Sales:")
    print(f"   {'Category':<22} {'Revenue (£)':>12}")
    print("   " + "-" * 35)
    for cat, rev in metrics["category_sales"]:
        print(f"   {cat:<22} {rev:>12,.2f}")

    print("\n🌍 Country-wise Sales:")
    print(f"   {'Country':<22} {'Revenue (£)':>12}")
    print("   " + "-" * 35)
    for country, rev in metrics["country_sales"]:
        print(f"   {country:<22} {rev:>12,.2f}")

    print("\n📅 Monthly Sales:")
    print(f"   {'Month':<18} {'Revenue (£)':>12}")
    print("   " + "-" * 31)
    for (year, month, name), rev in metrics["monthly_sales"]:
        label = f"{name} {year}"
        print(f"   {label:<18} {rev:>12,.2f}")
    print()


if __name__ == "__main__":
    _, raw = load_data()
    cleaned, _ = clean_data(raw)
    metrics = run_sales_analysis(cleaned)
    print_sales_report(metrics)
