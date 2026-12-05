"""
order_analysis.py
-----------------
Step 5: Order Analysis – delivered, cancelled, and returned orders.

Encoding in this dataset:
  - InvoiceNo starting with 'C' + negative Quantity → Cancelled order
  - Delivered  = all other valid orders
  - Returned   = subset of cancelled orders where the cancellation is a known
                 return (identified by negative quantity on a previously invoiced item)
"""

import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_loading import load_data
from data_cleaning import clean_data


def run_order_analysis(rows):
    """Return dict with order-status breakdown and details."""

    delivered  = [r for r in rows if r["OrderStatus"] == "Delivered"]
    cancelled  = [r for r in rows if r["OrderStatus"] == "Cancelled"]

    # In this dataset, cancelled rows with negative Quantity are returns/refunds
    returned   = [r for r in cancelled if r["Quantity"] < 0]
    pure_cancel = [r for r in cancelled if r["Quantity"] >= 0]

    # Unique invoices per status
    delivered_invoices  = set(r["InvoiceNo"] for r in delivered)
    cancelled_invoices  = set(r["InvoiceNo"] for r in cancelled)
    returned_invoices   = set(r["InvoiceNo"] for r in returned)

    total_all_invoices = len(delivered_invoices | cancelled_invoices)

    # Revenue impact
    delivered_revenue = round(sum(r["SaleAmount"] for r in delivered), 2)
    cancelled_revenue = round(sum(abs(r["SaleAmount"]) for r in cancelled), 2)
    returned_revenue  = round(sum(abs(r["SaleAmount"]) for r in returned), 2)

    # Cancellation rate
    cancel_rate = round(len(cancelled_invoices) / total_all_invoices * 100, 1) if total_all_invoices else 0

    # Country-wise cancellations
    country_cancel = defaultdict(int)
    for r in cancelled:
        country_cancel[r["Country"]] += 1
    country_cancel = sorted(country_cancel.items(), key=lambda x: x[1], reverse=True)

    # Product-wise cancellations
    product_cancel = defaultdict(int)
    for r in cancelled:
        desc = r["Description"] or r["StockCode"]
        product_cancel[desc] += 1
    product_cancel = sorted(product_cancel.items(), key=lambda x: x[1], reverse=True)

    # Monthly order counts
    month_orders = defaultdict(int)
    month_cancel = defaultdict(int)
    for r in delivered:
        if r["Month"]:
            key = (r["Year"], r["Month"], r["MonthName"])
            month_orders[key] += 1
    for r in cancelled:
        if r["Month"]:
            key = (r["Year"], r["Month"], r["MonthName"])
            month_cancel[key] += 1

    monthly_breakdown = {}
    all_keys = set(month_orders) | set(month_cancel)
    for key in sorted(all_keys, key=lambda k: (k[0], k[1])):
        monthly_breakdown[key] = {
            "delivered": month_orders.get(key, 0),
            "cancelled": month_cancel.get(key, 0),
        }

    return {
        "total_order_lines"      : len(rows),
        "total_invoices"         : total_all_invoices,
        "delivered_lines"        : len(delivered),
        "delivered_invoices"     : len(delivered_invoices),
        "delivered_revenue"      : delivered_revenue,
        "cancelled_lines"        : len(cancelled),
        "cancelled_invoices"     : len(cancelled_invoices),
        "cancelled_revenue_lost" : cancelled_revenue,
        "returned_lines"         : len(returned),
        "returned_invoices"      : len(returned_invoices),
        "returned_revenue"       : returned_revenue,
        "cancellation_rate_pct"  : cancel_rate,
        "country_cancellations"  : country_cancel,
        "product_cancellations"  : product_cancel,
        "monthly_breakdown"      : monthly_breakdown,
    }


def print_order_report(metrics):
    print("=" * 60)
    print("  ORDER ANALYSIS")
    print("=" * 60)

    print(f"\n  Total Order Lines     : {metrics['total_order_lines']}")
    print(f"  Total Unique Invoices  : {metrics['total_invoices']}")

    print(f"\n  Delivered")
    print(f"   Lines      : {metrics['delivered_lines']}")
    print(f"   Invoices   : {metrics['delivered_invoices']}")
    print(f"   Revenue    : {metrics['delivered_revenue']:,.2f}")

    print(f"\n  Cancelled")
    print(f"   Lines      : {metrics['cancelled_lines']}")
    print(f"   Invoices   : {metrics['cancelled_invoices']}")
    print(f"   Value Lost : {metrics['cancelled_revenue_lost']:,.2f}")
    print(f"   Cancel Rate: {metrics['cancellation_rate_pct']}%")

    print(f"\n  Returned (subset of cancelled with negative quantity)")
    print(f"   Lines      : {metrics['returned_lines']}")
    print(f"   Invoices   : {metrics['returned_invoices']}")
    print(f"   Value      : {metrics['returned_revenue']:,.2f}")

    if metrics["product_cancellations"]:
        print("\n  Cancelled Products:")
        for prod, cnt in metrics["product_cancellations"]:
            print(f"   {prod:<25} : {cnt}")

    print("\n  Monthly Order Breakdown:")
    print(f"   {'Month':<18} {'Delivered':>10} {'Cancelled':>10}")
    print("   " + "-" * 40)
    for (year, month, name), data in metrics["monthly_breakdown"].items():
        label = f"{name} {year}"
        print(f"   {label:<18} {data['delivered']:>10} {data['cancelled']:>10}")
    print()


if __name__ == "__main__":
    _, raw = load_data()
    cleaned, _ = clean_data(raw)
    metrics = run_order_analysis(cleaned)
    print_order_report(metrics)
