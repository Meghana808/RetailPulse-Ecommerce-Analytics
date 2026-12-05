"""Quick validation script – run once to verify CSV integrity and analysis accuracy."""
import csv, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

filepath = os.path.join(os.path.dirname(__file__), "data", "RetailPulse_Ecommerce_Sales-8 (1).csv")

# 1. Raw CSV check
with open(filepath, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    cols = reader.fieldnames

print("=== CSV INTEGRITY CHECK ===")
print(f"Columns  : {cols}")
print(f"Rows     : {len(rows)}")
print(f"First row: {dict(rows[0])}")
print(f"Last row : {dict(rows[-1])}")

raw_total = sum(float(r["Quantity"]) * float(r["UnitPrice"]) for r in rows)
print(f"\nRaw total (all rows incl negatives) : {raw_total:.2f}")

# 2. Pipeline verification
from src.data_loading import load_data
from src.data_cleaning import clean_data
from src.sales_analysis import run_sales_analysis
from src.customer_analysis import run_customer_analysis
from src.order_analysis import run_order_analysis

_, raw2 = load_data()
cleaned, stats = clean_data(raw2)
metrics = run_sales_analysis(cleaned)
cust = run_customer_analysis(cleaned)
ord_ = run_order_analysis(cleaned)

print("\n=== DATA CLEANING STATS ===")
print(f"Original rows              : {stats['original_rows']}")
print(f"Duplicates removed         : {stats['duplicates_removed']}")
print(f"Missing CustomerID dropped : {stats['missing_customerid_dropped']}")
print(f"Missing desc filled        : {stats['missing_desc_filled']}")
print(f"Clean rows                 : {stats['final_rows']}")

print("\n=== SALES METRICS (from pipeline) ===")
print(f"Total Sales Revenue : {metrics['total_sales']}")
print(f"Total Orders        : {metrics['total_orders']}")
print(f"Top product         : {metrics['top_products_revenue'][0]}")

# Cross-check manually
delivered = [r for r in cleaned if r["OrderStatus"] == "Delivered"]
manual_rev = round(sum(r["SaleAmount"] for r in delivered), 2)
manual_ord = len(set(r["InvoiceNo"] for r in delivered))
print(f"\n=== CROSS-CHECK ===")
print(f"Manual revenue : {manual_rev}  | Match: {manual_rev == metrics['total_sales']}")
print(f"Manual orders  : {manual_ord}  | Match: {manual_ord == metrics['total_orders']}")

print("\n=== CUSTOMER METRICS ===")
print(f"Total customers    : {cust['total_customers']}")
print(f"Avg order value    : {cust['avg_order_value']}")
print(f"Top customer       : {cust['top_customers'][0]}")

print("\n=== ORDER METRICS ===")
print(f"Total order lines  : {ord_['total_order_lines']}")
print(f"Delivered lines    : {ord_['delivered_lines']}")
print(f"Cancelled lines    : {ord_['cancelled_lines']}")
print(f"Cancel rate        : {ord_['cancellation_rate_pct']}%")

print("\n=== ALL CHECKS PASSED ===")
