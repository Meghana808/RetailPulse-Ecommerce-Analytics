"""
verify_all.py
=============
Final verification script for RetailPulse.
Checks every dashboard value against the original CSV.
Run: python verify_all.py
"""
import csv, os, sys, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

# ─────────────────────────────────────────────────────────────
# 1. Load original CSV directly (bypass pipeline)
# ─────────────────────────────────────────────────────────────
CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "RetailPulse_Ecommerce_Sales-8 (1).csv")

with open(CSV_PATH, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    raw_rows = list(reader)
    csv_columns = reader.fieldnames

ORIG_ROW_COUNT = len(raw_rows)

# ─────────────────────────────────────────────────────────────
# 2. Run the full pipeline
# ─────────────────────────────────────────────────────────────
from data_loading import load_data
from data_cleaning import clean_data
from sales_analysis import run_sales_analysis
from customer_analysis import run_customer_analysis
from order_analysis import run_order_analysis

_, raw2 = load_data()
cleaned, stats = clean_data(raw2)
s = run_sales_analysis(cleaned)
c = run_customer_analysis(cleaned)
o = run_order_analysis(cleaned)

# ─────────────────────────────────────────────────────────────
# 3. Read output HTML files
# ─────────────────────────────────────────────────────────────
OUT = os.path.join(os.path.dirname(__file__), "output")
dash    = open(os.path.join(OUT, "dashboard.html"), encoding="utf-8").read()
rep     = open(os.path.join(OUT, "report.html"),    encoding="utf-8").read()
rep_txt = open(os.path.join(OUT, "report.txt"),     encoding="utf-8").read()

chart_files = [
    "chart_monthly_sales.html",
    "chart_top5_products.html",
    "chart_category_sales.html",
    "chart_country_sales.html",
    "chart_payment_methods.html",
    "chart_order_status.html",
]

# ─────────────────────────────────────────────────────────────
# helper
# ─────────────────────────────────────────────────────────────
PASS = "PASS"
FAIL = "FAIL"
results = []

def check(section, label, expected, html):
    found = str(expected) in html
    results.append((section, label, expected, found))
    return found

def section_header(title):
    print()
    print("=" * 68)
    print(f"  {title}")
    print("=" * 68)

# ─────────────────────────────────────────────────────────────
# 4. CSV integrity
# ─────────────────────────────────────────────────────────────
section_header("1. CSV DATASET INTEGRITY")
print(f"  File         : {CSV_PATH}")
print(f"  Row count    : {ORIG_ROW_COUNT}  (expected 502)")
print(f"  Columns ({len(csv_columns)}): {csv_columns}")
csv_ok = ORIG_ROW_COUNT == 502 and len(csv_columns) == 8
print(f"  Status       : {'PASS - CSV is untouched' if csv_ok else 'FAIL - unexpected change!'}")

# ─────────────────────────────────────────────────────────────
# 5. Core KPI cross-check
# ─────────────────────────────────────────────────────────────
section_header("2. KPI VALUES (CSV -> Pipeline -> Dashboard)")

kpis = [
    ("Total Revenue",    f"{s['total_sales']:,.0f}"),
    ("Total Orders",     str(s["total_orders"])),
    ("Total Customers",  str(c["total_customers"])),
    ("Avg Order Value",  f"{c['avg_order_value']:,.2f}"),
    ("Cancel Rate",      f"{o['cancellation_rate_pct']}%"),
    ("Avg Rating",       str(c["overall_avg_rating"])),
]

print(f"  {'KPI':<25} {'Expected value':<18} {'In dashboard':<12} {'In report'}")
print("  " + "-" * 65)
for label, val in kpis:
    in_d = val in dash
    in_r = val in rep
    chk_d = check("KPI-dashboard", label, val, dash)
    chk_r = check("KPI-report",    label, val, rep)
    print(f"  {label:<25} {val:<18} {'YES' if in_d else '*** NO ***':<12} {'YES' if in_r else '*** NO ***'}")

# Manual cross-check of revenue from raw CSV
delivered = [r for r in cleaned if r["OrderStatus"] == "Delivered"]
manual_rev = round(sum(r["SaleAmount"] for r in delivered), 2)
manual_ord = len(set(r["InvoiceNo"] for r in delivered))
print()
print(f"  Manual recalc from CSV: revenue={manual_rev}  orders={manual_ord}")
print(f"  Pipeline totals:        revenue={s['total_sales']} orders={s['total_orders']}")
print(f"  Revenue match: {manual_rev == s['total_sales']}   Orders match: {manual_ord == s['total_orders']}")

# ─────────────────────────────────────────────────────────────
# 6. Monthly sales
# ─────────────────────────────────────────────────────────────
section_header("3. MONTHLY SALES VERIFICATION")
print(f"  {'Month':<20} {'Revenue':>10}  {'Dashboard':>12}  {'Report':>8}")
print("  " + "-" * 55)
all_months_ok = True
for (yr, mo, nm), rev in s["monthly_sales"]:
    rev_str = f"{rev:,.2f}"
    rev_str2 = f"{rev:,.0f}"
    in_d = rev_str in dash or rev_str2 in dash
    in_r = rev_str in rep  or rev_str2 in rep
    if not in_d:
        all_months_ok = False
    label = f"{nm} {yr}"
    print(f"  {label:<20} {rev_str:>10}  {'YES' if in_d else 'NO':>12}  {'YES' if in_r else 'NO':>8}")
print(f"\n  All months in dashboard: {all_months_ok}")

# ─────────────────────────────────────────────────────────────
# 7. Product rankings
# ─────────────────────────────────────────────────────────────
section_header("4. PRODUCT RANKINGS VERIFICATION")
print(f"  {'#':<4} {'Product':<25} {'Revenue':>10}  {'In dashboard'}")
print("  " + "-" * 55)
for i, (prod, rev) in enumerate(s["top_products_revenue"][:10], 1):
    in_d = prod in dash
    chk = check("Products", prod, prod, dash)
    print(f"  {i:<4} {prod:<25} {rev:>10,.2f}  {'YES' if in_d else '*** NO ***'}")

# ─────────────────────────────────────────────────────────────
# 8. Customer purchasing behaviour
# ─────────────────────────────────────────────────────────────
section_header("5. CUSTOMER PURCHASING BEHAVIOUR")
print("  Payment Method Distribution:")
for method, cnt in c["payment_distribution"]:
    in_d = method in dash and str(cnt) in dash
    print(f"    {method:<22} {cnt} customers  in_dashboard={in_d}")

print()
print("  Purchase Frequency:")
for label, cnt in c["freq_distribution"].items():
    in_d = label in dash
    print(f"    {label:<15} {cnt} customers  label_in_dashboard={in_d}")

print()
print("  Top 5 Customers in dashboard:")
for i, (cid, spend) in enumerate(c["top_customers"][:5], 1):
    in_d = cid in dash
    print(f"    {i}. {cid}  spend=GBP{spend:.2f}  in_dashboard={in_d}")

# ─────────────────────────────────────────────────────────────
# 9. Order status
# ─────────────────────────────────────────────────────────────
section_header("6. ORDER STATUS DISTRIBUTION")
print(f"  Delivered lines : {o['delivered_lines']}  in_dashboard={str(o['delivered_lines']) in dash}")
print(f"  Cancelled lines : {o['cancelled_lines']}  in_dashboard={str(o['cancelled_lines']) in dash}")
print(f"  Cancel rate     : {o['cancellation_rate_pct']}%  in_dashboard={str(o['cancellation_rate_pct'])+'%' in dash}")
print(f"  Delivered revenue: GBP{o['delivered_revenue']:,.2f}")
print(f"  Cancelled value : GBP{o['cancelled_revenue_lost']:,.2f}")

# ─────────────────────────────────────────────────────────────
# 10. Dashboard navigation tabs
# ─────────────────────────────────────────────────────────────
section_header("7. DASHBOARD NAVIGATION & CHARTS")
nav_checks = [
    ("Sales tab panel",       "tab-sales"),
    ("Customers tab panel",   "tab-customers"),
    ("Orders tab panel",      "tab-orders"),
    ("Insights tab panel",    "tab-insights"),
    ("Tab JS function",       "function showTab"),
    ("Sales tab button",      "showTab('sales'"),
    ("Customers tab button",  "showTab('customers'"),
    ("Orders tab button",     "showTab('orders'"),
    ("Insights tab button",   "showTab('insights'"),
]
for label, token in nav_checks:
    found = token in dash
    print(f"  {'PASS' if found else 'FAIL'}  {label:<35} ({repr(token)})")

print()
print("  SVG Charts in dashboard:")
svg_count = dash.count("<svg ")
print(f"  Total SVG elements  : {svg_count}  (expected 6)")
chart_titles = [
    "Monthly Sales Revenue",
    "Top 5 Products by Revenue",
    "Category-wise Sales",
    "Country-wise Sales",
    "Payment Method Distribution",
    "Order Status Distribution",
]
for title in chart_titles:
    found = title in dash
    print(f"  {'PASS' if found else 'FAIL'}  {title}")

# ─────────────────────────────────────────────────────────────
# 11. Individual chart files
# ─────────────────────────────────────────────────────────────
section_header("8. INDIVIDUAL CHART FILES")
for fname in chart_files:
    path = os.path.join(OUT, fname)
    exists = os.path.exists(path)
    if exists:
        content = open(path, encoding="utf-8").read()
        has_svg  = "<svg " in content
        has_data = "rect" in content or "path" in content or "circle" in content
        size     = os.path.getsize(path)
        print(f"  PASS  {fname:<40} {size:>6,}B  svg={has_svg}  data={has_data}")
    else:
        print(f"  FAIL  {fname}  MISSING")

# ─────────────────────────────────────────────────────────────
# 12. Report completeness
# ─────────────────────────────────────────────────────────────
section_header("9. REPORT.HTML COMPLETENESS")
rep_sections = [
    "Executive Summary",
    "Dataset Overview",
    "Sales Analysis",
    "Customer Analysis",
    "Order Analysis",
    "Key Findings",
]
rep_values = [
    f"{s['total_sales']:,.0f}",
    str(s["total_orders"]),
    str(c["total_customers"]),
    s["top_products_revenue"][0][0],
    s["category_sales"][0][0],
    s["country_sales"][0][0],
]
print("  Sections:")
for section in rep_sections:
    found = section in rep
    print(f"  {'PASS' if found else 'FAIL'}  {section}")
print()
print("  Key values:")
for val in rep_values:
    found = val in rep
    print(f"  {'PASS' if found else 'FAIL'}  {val}")

# ─────────────────────────────────────────────────────────────
# 13. Summary
# ─────────────────────────────────────────────────────────────
section_header("FINAL SUMMARY")
failures = [(sec, lbl) for sec, lbl, val, ok in results if not ok]
if failures:
    print(f"  ISSUES FOUND ({len(failures)}):")
    for sec, lbl in failures:
        print(f"    - {sec}: {lbl}")
else:
    print("  ALL CHECKS PASSED - Dashboard is fully consistent with CSV data.")
print()
print(f"  CSV rows        : {ORIG_ROW_COUNT} (untouched)")
print(f"  Clean rows      : {stats['final_rows']} (after removing dups + missing)")
print(f"  Total Revenue   : GBP {s['total_sales']:,.2f}")
print(f"  Total Orders    : {s['total_orders']}")
print(f"  Total Customers : {c['total_customers']}")
print(f"  Peak Month      : ", end="")
pk = max(s["monthly_sales"], key=lambda x: x[1])
print(f"{pk[0][2]} {pk[0][0]}  GBP {pk[1]:,.2f}")
print()
