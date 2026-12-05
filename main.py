"""
main.py
-------
RetailPulse – Master runner script.
Run this file to execute the full analytics pipeline in sequence.

Usage:
    python src/main.py

Output files will be saved to the output/ folder.
"""

import os
import sys
import time
import io

# Ensure src/ is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Fix Windows console encoding so ASCII output never crashes
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def separator(title):
    print("\n" + "=" * 65)
    print(f"  {title}")
    print("=" * 65)


def main():
    start = time.time()

    print("=" * 60)
    print("  RETAILPULSE - E-Commerce Analytics Pipeline")
    print("=" * 60)

    # ── Step 1: Data Loading ──────────────────────────────────────────────────
    separator("STEP 1 - DATA LOADING")
    from data_loading import load_data, display_summary
    fieldnames, raw = load_data()
    display_summary(fieldnames, raw)

    # ── Step 2: Data Cleaning ─────────────────────────────────────────────────
    separator("STEP 2 - DATA CLEANING")
    from data_cleaning import clean_data, check_missing_values, print_cleaning_report
    missing = check_missing_values(raw)
    print("Missing Values per Column (raw data):")
    for col, count in missing.items():
        status = f"  ⚠  {count} missing" if count else "  OK  none"
        print(f"   {col:<20}{status}")
    cleaned, stats = clean_data(raw)
    print_cleaning_report(stats)

    # ── Step 3: Sales Analysis ────────────────────────────────────────────────
    separator("STEP 3 – SALES ANALYSIS")
    from sales_analysis import run_sales_analysis, print_sales_report
    sales = run_sales_analysis(cleaned)
    print_sales_report(sales)

    # ── Step 4: Customer Analysis ─────────────────────────────────────────────
    separator("STEP 4 – CUSTOMER ANALYSIS")
    from customer_analysis import run_customer_analysis, print_customer_report
    customers = run_customer_analysis(cleaned)
    print_customer_report(customers)

    # ── Step 5: Order Analysis ────────────────────────────────────────────────
    separator("STEP 5 – ORDER ANALYSIS")
    from order_analysis import run_order_analysis, print_order_report
    orders = run_order_analysis(cleaned)
    print_order_report(orders)

    # ── Step 6: Visualizations ────────────────────────────────────────────────
    separator("STEP 6 – GENERATING CHARTS")
    from visualization import generate_all_charts
    chart_paths = generate_all_charts(cleaned)

    # ── Step 7: Dashboard ─────────────────────────────────────────────────────
    separator("STEP 7 – GENERATING DASHBOARD")
    from generate_dashboard import build_dashboard
    dashboard_path = build_dashboard(cleaned)

    # ── Step 8: Report ────────────────────────────────────────────────────────
    separator("STEP 8 – GENERATING REPORT")
    from generate_report import save_reports
    txt_path, html_path = save_reports(raw, cleaned, stats, sales, customers, orders)

    # ── Summary ───────────────────────────────────────────────────────────────
    elapsed = round(time.time() - start, 2)
    print("\n" + "=" * 60)
    print("  PIPELINE COMPLETE")
    print("=" * 60)
    print(f"  Total Revenue   : GBP {sales['total_sales']:>10,.2f}")
    print(f"  Total Orders    : {sales['total_orders']:>13,}")
    print(f"  Customers       : {customers['total_customers']:>13,}")
    print(f"  Completed in    : {elapsed:>10.2f}s")
    print("-" * 60)
    print("  OUTPUT FILES:")
    print("  output/dashboard.html  <- Open in browser (main demo)")
    print("  output/report.html     <- Formatted HTML report")
    print("  output/report.txt      <- Plain text report")
    print("  output/chart_*.html    <- Individual chart pages")
    print("=" * 60)
    print()

    # Attempt to open dashboard in browser automatically
    try:
        import webbrowser
        webbrowser.open(f"file:///{dashboard_path.replace(chr(92), '/')}")
        print("Dashboard opened in your default browser.")
    except Exception:
        print(f"Open manually: {dashboard_path}")


if __name__ == "__main__":
    main()
