"""
generate_report.py
------------------
Step 8: Generate a text summary report (output/report.txt) and
        a formatted HTML report (output/report.html).
"""

import os
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_loading import load_data
from data_cleaning import clean_data, check_missing_values
from sales_analysis import run_sales_analysis
from customer_analysis import run_customer_analysis
from order_analysis import run_order_analysis

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def generate_text_report(raw, cleaned, clean_stats, sales, customers, orders):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = []
    lines.append("=" * 68)
    lines.append("   RETAILPULSE – E-COMMERCE SALES & CUSTOMER INSIGHTS")
    lines.append("   ANALYTICS REPORT")
    lines.append(f"   Generated: {now}")
    lines.append("=" * 68)

    # Section 1: Dataset Overview
    lines.append("\n1. DATASET OVERVIEW")
    lines.append("-" * 40)
    lines.append(f"   Raw rows              : {clean_stats['original_rows']}")
    lines.append(f"   Columns               : 8 (InvoiceNo, StockCode, Description,")
    lines.append(f"                             Quantity, InvoiceDate, UnitPrice,")
    lines.append(f"                             CustomerID, Country)")
    lines.append(f"   Duplicates removed    : {clean_stats['duplicates_removed']}")
    lines.append(f"   Missing CustomerID    : {clean_stats['missing_customerid_dropped']} rows dropped")
    lines.append(f"   Missing Description   : {clean_stats['missing_desc_filled']} rows filled automatically")
    lines.append(f"   Clean rows            : {clean_stats['final_rows']}")

    # Section 2: Sales Analysis
    lines.append("\n2. SALES ANALYSIS")
    lines.append("-" * 40)
    lines.append(f"   Total Revenue         : £{sales['total_sales']:,.2f}")
    lines.append(f"   Total Orders          : {sales['total_orders']:,}")
    lines.append(f"   Average Order Value   : £{customers['avg_order_value']:,.2f}")

    lines.append("\n   Top 5 Products by Revenue:")
    for i, (prod, rev) in enumerate(sales["top_products_revenue"][:5], 1):
        lines.append(f"     {i}. {prod:<25} £{rev:>10,.2f}")

    lines.append("\n   Category-wise Sales:")
    for cat, rev in sales["category_sales"]:
        lines.append(f"     {cat:<22} £{rev:>10,.2f}")

    lines.append("\n   Country-wise Sales:")
    for country, rev in sales["country_sales"]:
        lines.append(f"     {country:<22} £{rev:>10,.2f}")

    lines.append("\n   Monthly Sales Summary:")
    for (year, month, name), rev in sales["monthly_sales"]:
        lines.append(f"     {name:<12} {year}  £{rev:>10,.2f}")

    # Peak month
    if sales["monthly_sales"]:
        (py, pm, pname), prev = max(sales["monthly_sales"], key=lambda x: x[1])
        lines.append(f"\n   Peak Month : {pname} {py} (£{prev:,.2f})")

    # Section 3: Customer Analysis
    lines.append("\n3. CUSTOMER ANALYSIS")
    lines.append("-" * 40)
    lines.append(f"   Total Unique Customers: {customers['total_customers']}")
    lines.append(f"   Avg Order Value       : £{customers['avg_order_value']:,.2f}")
    lines.append(f"   Overall Avg Rating    : {customers['overall_avg_rating']}/5 (inferred)")

    lines.append("\n   Payment Method Distribution:")
    for method, count in customers["payment_distribution"]:
        lines.append(f"     {method:<22} {count} customers")

    lines.append("\n   Purchase Frequency:")
    for label, count in customers["freq_distribution"].items():
        lines.append(f"     {label:<14} {count} customers")

    lines.append("\n   Top 5 Customers by Spend:")
    for cid, spend in customers["top_customers"][:5]:
        lines.append(f"     {cid:<14} £{spend:>10,.2f}")

    # Section 4: Order Analysis
    lines.append("\n4. ORDER ANALYSIS")
    lines.append("-" * 40)
    lines.append(f"   Total Order Lines     : {orders['total_order_lines']}")
    lines.append(f"   Unique Invoices       : {orders['total_invoices']}")
    lines.append(f"   Delivered Lines       : {orders['delivered_lines']}")
    lines.append(f"   Delivered Revenue     : £{orders['delivered_revenue']:,.2f}")
    lines.append(f"   Cancelled Lines       : {orders['cancelled_lines']}")
    lines.append(f"   Value Lost (cancels)  : £{orders['cancelled_revenue_lost']:,.2f}")
    lines.append(f"   Returned Lines        : {orders['returned_lines']}")
    lines.append(f"   Cancellation Rate     : {orders['cancellation_rate_pct']}%")

    # Section 5: Key Findings
    lines.append("\n5. KEY FINDINGS & RECOMMENDATIONS")
    lines.append("-" * 40)

    top_prod     = sales["top_products_revenue"][0] if sales["top_products_revenue"] else ("N/A", 0)
    top_cat      = sales["category_sales"][0] if sales["category_sales"] else ("N/A", 0)
    top_country  = sales["country_sales"][0] if sales["country_sales"] else ("N/A", 0)
    top_payment  = customers["payment_distribution"][0] if customers["payment_distribution"] else ("N/A", 0)

    lines.append(f"""
   FINDING 1 – Top-Selling Product
   {top_prod[0]} is the best-selling product by revenue (£{top_prod[1]:,.2f}).
   Recommendation: Increase stock levels and promote through targeted ads.

   FINDING 2 – Leading Category
   {top_cat[0]} is the highest-revenue category (£{top_cat[1]:,.2f}).
   Recommendation: Expand product range in this category to capitalise on demand.

   FINDING 3 – Geographic Strength
   {top_country[0]} generates the most revenue (£{top_country[1]:,.2f}).
   Recommendation: Invest in localised marketing and faster shipping options.

   FINDING 4 – Low Cancellation Rate
   At only {orders['cancellation_rate_pct']}% cancellation rate, order fulfilment is performing well.
   Recommendation: Maintain current operations and investigate the {orders['cancelled_lines']} cancelled line items.

   FINDING 5 – Payment Preferences
   {top_payment[0]} is the preferred payment method.
   Recommendation: Ensure seamless {top_payment[0]} checkout experience.

   FINDING 6 – Customer Loyalty Opportunity
   {customers['rating_buckets']['5+ orders']['count']} customers have made 5+ orders.
   Recommendation: Introduce a loyalty rewards programme to increase repeat purchases.

   FINDING 7 – Average Order Value
   At £{customers['avg_order_value']:.2f} AOV, cross-selling and product bundling could
   significantly increase per-order revenue.""")

    lines.append("\n" + "=" * 68)
    lines.append("   END OF REPORT")
    lines.append("=" * 68)

    return "\n".join(lines)


def generate_html_report(raw, cleaned, clean_stats, sales, customers, orders):
    now = datetime.datetime.now().strftime("%d %B %Y, %H:%M")

    top_prod     = sales["top_products_revenue"][0] if sales["top_products_revenue"] else ("N/A", 0)
    top_cat      = sales["category_sales"][0] if sales["category_sales"] else ("N/A", 0)
    top_country  = sales["country_sales"][0] if sales["country_sales"] else ("N/A", 0)
    top_payment  = customers["payment_distribution"][0] if customers["payment_distribution"] else ("N/A", 0)
    if sales["monthly_sales"]:
        (py, pm, pname), prev = max(sales["monthly_sales"], key=lambda x: x[1])
        peak_month_str = f"{pname} {py} (£{prev:,.2f})"
    else:
        peak_month_str = "N/A"

    product_rows = "".join(
        f"<tr><td>{i}</td><td>{p}</td><td>£{r:,.2f}</td></tr>"
        for i, (p, r) in enumerate(sales["top_products_revenue"][:10], 1)
    )
    cat_rows = "".join(
        f"<tr><td>{c_}</td><td>£{r:,.2f}</td></tr>"
        for c_, r in sales["category_sales"]
    )
    country_rows = "".join(
        f"<tr><td>{c_}</td><td>£{r:,.2f}</td></tr>"
        for c_, r in sales["country_sales"]
    )
    monthly_rows = "".join(
        f"<tr><td>{name} {year}</td><td>£{r:,.2f}</td></tr>"
        for (year, month, name), r in sales["monthly_sales"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>RetailPulse – Analytics Report</title>
<style>
  body{{font-family:-apple-system,"Segoe UI",sans-serif;background:#f7f8fa;
       color:#1f2328;font-size:14px;line-height:1.7;margin:0;padding:0}}
  .page{{max-width:860px;margin:32px auto;background:#fff;padding:40px 48px;
         border:1px solid #e5e7eb;border-radius:12px}}
  h1{{font-size:1.5rem;font-weight:700;color:#1f2328;margin-bottom:4px}}
  .meta{{font-size:.82rem;color:#57606a;margin-bottom:32px}}
  h2{{font-size:1rem;font-weight:700;color:#3b82d4;margin:28px 0 10px;
      padding-bottom:6px;border-bottom:2px solid #e5e7eb}}
  h3{{font-size:.9rem;font-weight:600;margin:16px 0 6px}}
  table{{width:100%;border-collapse:collapse;margin:10px 0 20px;font-size:.85rem}}
  th{{background:#f0f4f8;text-align:left;padding:8px 12px;font-weight:600;
      color:#57606a;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;
      border-bottom:1px solid #e5e7eb}}
  td{{padding:8px 12px;border-bottom:1px solid #f0f1f3}}
  tr:nth-child(even){{background:#fafbfc}}
  .finding{{background:#eef3fb;border-left:4px solid #3b82d4;border-radius:0 8px 8px 0;
            padding:12px 16px;margin-bottom:12px}}
  .finding strong{{color:#3b82d4}}
  .kpis{{display:flex;flex-wrap:wrap;gap:16px;margin:16px 0 24px}}
  .kpi{{background:#f7f8fa;border:1px solid #e5e7eb;border-radius:8px;
        padding:14px 20px;min-width:150px}}
  .kpi .lbl{{font-size:.75rem;color:#57606a;text-transform:uppercase;letter-spacing:.05em}}
  .kpi .val{{font-size:1.4rem;font-weight:700;color:#1f2328}}
  footer{{text-align:center;font-size:.75rem;color:#57606a;
          border-top:1px solid #e5e7eb;margin-top:32px;padding-top:16px}}
</style>
</head>
<body>
<div class="page">
  <h1>RetailPulse – Analytics Report</h1>
  <div class="meta">Generated on {now} &nbsp;|&nbsp; Data: RetailPulse E-Commerce Dataset</div>

  <h2>1. Executive Summary</h2>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Total Revenue</div><div class="val">£{sales["total_sales"]:,.0f}</div></div>
    <div class="kpi"><div class="lbl">Total Orders</div><div class="val">{sales["total_orders"]:,}</div></div>
    <div class="kpi"><div class="lbl">Customers</div><div class="val">{customers["total_customers"]:,}</div></div>
    <div class="kpi"><div class="lbl">Avg Order Value</div><div class="val">£{customers["avg_order_value"]:,.2f}</div></div>
    <div class="kpi"><div class="lbl">Cancel Rate</div><div class="val">{orders["cancellation_rate_pct"]}%</div></div>
  </div>

  <h2>2. Dataset Overview</h2>
  <table>
    <tr><th>Metric</th><th>Value</th></tr>
    <tr><td>Original Rows</td><td>{clean_stats["original_rows"]}</td></tr>
    <tr><td>Duplicates Removed</td><td>{clean_stats["duplicates_removed"]}</td></tr>
    <tr><td>Missing Descriptions Filled</td><td>{clean_stats["missing_desc_filled"]}</td></tr>
    <tr><td>Rows Dropped (no CustomerID)</td><td>{clean_stats["missing_customerid_dropped"]}</td></tr>
    <tr><td>Clean Rows Used for Analysis</td><td>{clean_stats["final_rows"]}</td></tr>
  </table>

  <h2>3. Sales Analysis</h2>
  <h3>Top 10 Products by Revenue</h3>
  <table>
    <tr><th>#</th><th>Product</th><th>Revenue</th></tr>
    {product_rows}
  </table>
  <h3>Category-wise Sales</h3>
  <table><tr><th>Category</th><th>Revenue</th></tr>{cat_rows}</table>
  <h3>Country-wise Sales</h3>
  <table><tr><th>Country</th><th>Revenue</th></tr>{country_rows}</table>
  <h3>Monthly Sales</h3>
  <table><tr><th>Month</th><th>Revenue</th></tr>{monthly_rows}</table>

  <h2>4. Customer Analysis</h2>
  <table>
    <tr><th>Metric</th><th>Value</th></tr>
    <tr><td>Total Unique Customers</td><td>{customers["total_customers"]}</td></tr>
    <tr><td>Average Order Value</td><td>£{customers["avg_order_value"]:,.2f}</td></tr>
    <tr><td>Overall Avg Rating (inferred)</td><td>{customers["overall_avg_rating"]}/5</td></tr>
  </table>
  <h3>Payment Methods</h3>
  <table>
    <tr><th>Method</th><th>Customers</th></tr>
    {"".join(f"<tr><td>{m}</td><td>{cnt}</td></tr>" for m, cnt in customers["payment_distribution"])}
  </table>

  <h2>5. Order Analysis</h2>
  <table>
    <tr><th>Metric</th><th>Value</th></tr>
    <tr><td>Total Invoices</td><td>{orders["total_invoices"]}</td></tr>
    <tr><td>Delivered Lines</td><td>{orders["delivered_lines"]}</td></tr>
    <tr><td>Delivered Revenue</td><td>£{orders["delivered_revenue"]:,.2f}</td></tr>
    <tr><td>Cancelled Lines</td><td>{orders["cancelled_lines"]}</td></tr>
    <tr><td>Cancellation Rate</td><td>{orders["cancellation_rate_pct"]}%</td></tr>
    <tr><td>Returned Lines</td><td>{orders["returned_lines"]}</td></tr>
  </table>

  <h2>6. Key Findings &amp; Recommendations</h2>
  <div class="finding"><strong>Top Product:</strong> {top_prod[0]} (£{top_prod[1]:,.2f}) — Increase stock and run targeted promotions.</div>
  <div class="finding"><strong>Top Category:</strong> {top_cat[0]} (£{top_cat[1]:,.2f}) — Expand product range to capitalise on demand.</div>
  <div class="finding"><strong>Top Market:</strong> {top_country[0]} (£{top_country[1]:,.2f}) — Invest in localised campaigns and faster delivery.</div>
  <div class="finding"><strong>Peak Month:</strong> {peak_month_str} — Plan inventory and promotions ahead of this period.</div>
  <div class="finding"><strong>Payment:</strong> {top_payment[0]} is the top payment choice — ensure a seamless checkout experience.</div>
  <div class="finding"><strong>Low Cancellations:</strong> {orders["cancellation_rate_pct"]}% cancellation rate indicates strong fulfilment performance.</div>
  <div class="finding"><strong>Loyalty:</strong> {customers["rating_buckets"]["5+ orders"]["count"]} customers have placed 5+ orders — introduce a loyalty programme.</div>

  <footer>RetailPulse Analytics Report &mdash; Generated by RetailPulse Analytics System</footer>
</div>
</body>
</html>"""
    return html


def save_reports(raw, cleaned, clean_stats, sales, customers, orders):
    text_report = generate_text_report(raw, cleaned, clean_stats, sales, customers, orders)
    txt_path = os.path.join(OUTPUT_DIR, "report.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text_report)
    print(f"Text report saved  : {txt_path}")

    html_report = generate_html_report(raw, cleaned, clean_stats, sales, customers, orders)
    html_path = os.path.join(OUTPUT_DIR, "report.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_report)
    print(f"HTML report saved  : {html_path}")

    return txt_path, html_path


if __name__ == "__main__":
    _, raw = load_data()
    missing = check_missing_values(raw)
    cleaned, stats = clean_data(raw)
    s = run_sales_analysis(cleaned)
    c = run_customer_analysis(cleaned)
    o = run_order_analysis(cleaned)
    save_reports(raw, cleaned, stats, s, c, o)
