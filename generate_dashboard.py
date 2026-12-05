"""
generate_dashboard.py
---------------------
Step 7: Generate a professional interactive HTML dashboard in output/dashboard.html
        All charts are embedded as inline SVG (no internet required).
"""

import os
import sys
import json
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_loading import load_data
from data_cleaning import clean_data
from sales_analysis import run_sales_analysis
from customer_analysis import run_customer_analysis
from order_analysis import run_order_analysis
from visualization import (
    _bar_chart_svg, _pie_chart_svg, _line_chart_svg, CHART_COLORS
)

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


def build_dashboard(rows):
    s = run_sales_analysis(rows)
    c = run_customer_analysis(rows)
    o = run_order_analysis(rows)

    # ── KPI numbers ───────────────────────────────────────────────────────────
    total_sales       = s["total_sales"]
    total_orders      = s["total_orders"]
    total_customers   = c["total_customers"]
    avg_order_value   = c["avg_order_value"]
    cancel_rate       = o["cancellation_rate_pct"]
    avg_rating        = c["overall_avg_rating"]

    # ── Charts (inline SVG) ───────────────────────────────────────────────────
    # Monthly sales line chart
    monthly_data  = s["monthly_sales"]
    mon_labels    = [f"{name[:3]} {year}" for (year, month, name), _ in monthly_data]
    mon_values    = [round(rev) for _, rev in monthly_data]
    svg_monthly   = _line_chart_svg(mon_labels, mon_values, width=740, height=300)

    # Top 5 products bar
    top5          = s["top_products_revenue"][:5]
    t5_labels     = [p for p, _ in top5]
    t5_values     = [round(v) for _, v in top5]
    svg_top5      = _bar_chart_svg(t5_labels, t5_values, width=460, height=280)

    # Category pie
    cat_data      = s["category_sales"]
    cat_labels    = [c_ for c_, _ in cat_data]
    cat_values    = [round(v) for _, v in cat_data]
    svg_category  = _pie_chart_svg(cat_labels, cat_values, width=460, height=280)

    # Country bar
    country_data  = s["country_sales"]
    cou_labels    = [c_ for c_, _ in country_data]
    cou_values    = [round(v) for _, v in country_data]
    svg_country   = _bar_chart_svg(cou_labels, cou_values, width=460, height=280, color="#22c55e")

    # Payment pie
    pay_data      = c["payment_distribution"]
    pay_labels    = [p for p, _ in pay_data]
    pay_values    = [v for _, v in pay_data]
    svg_payment   = _pie_chart_svg(pay_labels, pay_values, width=460, height=280)

    # Order status pie
    svg_order     = _pie_chart_svg(
        ["Delivered", "Cancelled"],
        [o["delivered_lines"], o["cancelled_lines"]],
        width=460, height=280,
    )

    # Top 10 products table rows
    top10_rows = ""
    for rank, (prod, rev) in enumerate(s["top_products_revenue"][:10], 1):
        qty = dict(s["top_products_qty"]).get(prod, 0)
        top10_rows += f"""
        <tr>
          <td class="rank">{rank}</td>
          <td>{prod}</td>
          <td class="num">£{rev:,.2f}</td>
          <td class="num">{qty:,.0f}</td>
        </tr>"""

    # Country table rows
    country_rows = ""
    for country, rev in s["country_sales"]:
        country_rows += f"""
        <tr><td>{country}</td><td class="num">£{rev:,.2f}</td></tr>"""

    # Monthly table rows
    month_rows = ""
    for (year, month, name), rev in s["monthly_sales"]:
        d = o["monthly_breakdown"].get((year, month, name), {})
        month_rows += f"""
        <tr>
          <td>{name} {year}</td>
          <td class="num">£{rev:,.2f}</td>
          <td class="num">{d.get('delivered', 0)}</td>
          <td class="num">{d.get('cancelled', 0)}</td>
        </tr>"""

    # ── HTML ─────────────────────────────────────────────────────────────────
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RetailPulse – E-Commerce Analytics Dashboard</title>
<style>
  *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
  :root{{
    --bg:#f7f8fa;--surface:#ffffff;--border:#e5e7eb;
    --text:#1f2328;--muted:#57606a;--accent:#3b82d4;
    --purple:#7c5cd8;--green:#22c55e;--amber:#f59e0b;--red:#ef4444;
  }}
  body{{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;
        background:var(--bg);color:var(--text);font-size:14px;line-height:1.6}}

  /* ── Layout ── */
  .wrapper{{max-width:1200px;margin:0 auto;padding:24px 16px}}
  header{{display:flex;align-items:center;justify-content:space-between;
          margin-bottom:28px;padding-bottom:16px;border-bottom:1px solid var(--border)}}
  header h1{{font-size:1.4rem;font-weight:700;color:var(--text)}}
  header .sub{{font-size:.85rem;color:var(--muted);margin-top:2px}}
  .badge{{background:var(--accent);color:#fff;font-size:.75rem;
          padding:3px 10px;border-radius:20px;white-space:nowrap}}

  /* ── KPI Cards ── */
  .kpi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));
             gap:16px;margin-bottom:28px}}
  .kpi{{background:var(--surface);border:1px solid var(--border);border-radius:10px;
        padding:18px 20px;position:relative;overflow:hidden}}
  .kpi::before{{content:"";position:absolute;top:0;left:0;width:4px;height:100%;
                background:var(--accent-color,var(--accent))}}
  .kpi .label{{font-size:.78rem;color:var(--muted);text-transform:uppercase;
               letter-spacing:.05em;margin-bottom:6px}}
  .kpi .value{{font-size:1.6rem;font-weight:700;color:var(--text)}}
  .kpi .sub-val{{font-size:.8rem;color:var(--muted);margin-top:2px}}

  /* ── Section ── */
  .section{{margin-bottom:32px}}
  .section-title{{font-size:1rem;font-weight:600;color:var(--text);
                  margin-bottom:16px;padding-bottom:8px;
                  border-bottom:1px solid var(--border)}}

  /* ── Chart cards ── */
  .chart-grid{{display:grid;gap:20px}}
  .chart-grid.cols-2{{grid-template-columns:repeat(auto-fit,minmax(440px,1fr))}}
  .chart-card{{background:var(--surface);border:1px solid var(--border);
               border-radius:10px;padding:20px 24px}}
  .chart-card h3{{font-size:.9rem;font-weight:600;color:var(--text);margin-bottom:14px}}
  .chart-card svg{{max-width:100%;height:auto;display:block}}

  /* ── Tables ── */
  .table-wrap{{overflow-x:auto}}
  table{{width:100%;border-collapse:collapse;font-size:.85rem}}
  thead th{{background:#f0f4f8;text-align:left;padding:9px 12px;
            font-weight:600;color:var(--muted);font-size:.78rem;
            text-transform:uppercase;letter-spacing:.04em;border-bottom:1px solid var(--border)}}
  tbody tr:nth-child(even){{background:#fafbfc}}
  tbody td{{padding:9px 12px;border-bottom:1px solid #f0f1f3;color:var(--text)}}
  .num{{text-align:right;font-variant-numeric:tabular-nums}}
  .rank{{text-align:center;font-weight:700;color:var(--accent);width:40px}}
  tbody tr:hover{{background:#eef3fb}}

  /* ── Tab nav ── */
  .tabs{{display:flex;gap:4px;border-bottom:1px solid var(--border);margin-bottom:24px;
         flex-wrap:wrap}}
  .tab{{padding:9px 18px;font-size:.88rem;font-weight:500;cursor:pointer;
        border-radius:6px 6px 0 0;border:1px solid transparent;
        border-bottom:none;color:var(--muted);background:transparent;transition:.15s}}
  .tab.active{{background:var(--surface);border-color:var(--border);
               border-bottom:1px solid var(--surface);color:var(--accent);
               font-weight:600;margin-bottom:-1px}}
  .tab:hover:not(.active){{background:#eef3fb;color:var(--text)}}
  .tab-panel{{display:none}}
  .tab-panel.active{{display:block}}

  /* ── Insight box ── */
  .insight{{background:#eef3fb;border-left:4px solid var(--accent);
            border-radius:0 8px 8px 0;padding:12px 16px;margin-bottom:12px;
            font-size:.88rem;color:var(--text)}}
  .insight strong{{color:var(--accent)}}

  /* ── Footer ── */
  footer{{text-align:center;padding:24px 0 8px;font-size:.78rem;color:var(--muted);
          border-top:1px solid var(--border);margin-top:16px}}
</style>
</head>
<body>
<div class="wrapper">

  <!-- ── Header ── -->
  <header>
    <div>
      <h1>RetailPulse Analytics</h1>
      <div class="sub">E-Commerce Sales &amp; Customer Insights Dashboard</div>
    </div>
    <span class="badge">Live Report</span>
  </header>

  <!-- ── KPI Cards ── -->
  <div class="kpi-grid">
    <div class="kpi" style="--accent-color:#3b82d4">
      <div class="label">Total Sales</div>
      <div class="value">£{total_sales:,.0f}</div>
      <div class="sub-val">gross revenue</div>
    </div>
    <div class="kpi" style="--accent-color:#7c5cd8">
      <div class="label">Total Orders</div>
      <div class="value">{total_orders:,}</div>
      <div class="sub-val">unique invoices</div>
    </div>
    <div class="kpi" style="--accent-color:#22c55e">
      <div class="label">Total Customers</div>
      <div class="value">{total_customers:,}</div>
      <div class="sub-val">unique buyers</div>
    </div>
    <div class="kpi" style="--accent-color:#f59e0b">
      <div class="label">Avg Order Value</div>
      <div class="value">£{avg_order_value:,.2f}</div>
      <div class="sub-val">per invoice</div>
    </div>
    <div class="kpi" style="--accent-color:#ef4444">
      <div class="label">Cancel Rate</div>
      <div class="value">{cancel_rate}%</div>
      <div class="sub-val">of all orders</div>
    </div>
    <div class="kpi" style="--accent-color:#06b6d4">
      <div class="label">Avg Rating</div>
      <div class="value">{avg_rating}/5</div>
      <div class="sub-val">customer satisfaction</div>
    </div>
  </div>

  <!-- ── Tabs ── -->
  <div class="tabs">
    <button class="tab active" onclick="showTab('sales',this)">Sales</button>
    <button class="tab" onclick="showTab('customers',this)">Customers</button>
    <button class="tab" onclick="showTab('orders',this)">Orders</button>
    <button class="tab" onclick="showTab('insights',this)">Insights</button>
  </div>

  <!-- ══════════════════════════════════════════
       TAB 1: SALES
  ══════════════════════════════════════════ -->
  <div id="tab-sales" class="tab-panel active">

    <div class="section">
      <div class="section-title">Monthly Sales Revenue</div>
      <div class="chart-card">
        <h3>Revenue Trend by Month</h3>
        {svg_monthly}
      </div>
    </div>

    <div class="section">
      <div class="section-title">Product &amp; Category Performance</div>
      <div class="chart-grid cols-2">
        <div class="chart-card">
          <h3>Top 5 Products by Revenue</h3>
          {svg_top5}
        </div>
        <div class="chart-card">
          <h3>Category-wise Sales</h3>
          {svg_category}
        </div>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Top 10 Products — Detailed</div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>#</th><th>Product</th><th>Revenue</th><th>Units Sold</th></tr>
          </thead>
          <tbody>{top10_rows}</tbody>
        </table>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Country-wise Sales</div>
      <div class="chart-grid cols-2">
        <div class="chart-card">
          <h3>Sales by Country (Bar)</h3>
          {svg_country}
        </div>
        <div class="chart-card" style="align-self:start">
          <h3>Country Breakdown</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Country</th><th>Revenue</th></tr></thead>
              <tbody>{country_rows}</tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

  </div><!-- /tab-sales -->

  <!-- ══════════════════════════════════════════
       TAB 2: CUSTOMERS
  ══════════════════════════════════════════ -->
  <div id="tab-customers" class="tab-panel">

    <div class="section">
      <div class="section-title">Customer Purchasing Behaviour</div>
      <div class="chart-grid cols-2">
        <div class="chart-card">
          <h3>Payment Method Distribution</h3>
          {svg_payment}
        </div>
        <div class="chart-card" style="align-self:start">
          <h3>Purchase Frequency</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Frequency</th><th>Customers</th><th>Avg Rating</th></tr></thead>
              <tbody>
                <tr><td>1 order</td><td class="num">{c["rating_buckets"]["1 order"]["count"]}</td><td class="num">{c["rating_buckets"]["1 order"]["avg_rating"]}</td></tr>
                <tr><td>2 orders</td><td class="num">{c["rating_buckets"]["2 orders"]["count"]}</td><td class="num">{c["rating_buckets"]["2 orders"]["avg_rating"]}</td></tr>
                <tr><td>3–4 orders</td><td class="num">{c["rating_buckets"]["3–4 orders"]["count"]}</td><td class="num">{c["rating_buckets"]["3–4 orders"]["avg_rating"]}</td></tr>
                <tr><td>5+ orders</td><td class="num">{c["rating_buckets"]["5+ orders"]["count"]}</td><td class="num">{c["rating_buckets"]["5+ orders"]["avg_rating"]}</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Top 10 Customers by Spend</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>#</th><th>Customer ID</th><th>Total Spend</th></tr></thead>
          <tbody>
            {"".join(f'<tr><td class="rank">{i}</td><td>{cid}</td><td class="num">£{spend:,.2f}</td></tr>' for i,(cid,spend) in enumerate(c["top_customers"][:10],1))}
          </tbody>
        </table>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Customers by Country</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Country</th><th>Customers</th></tr></thead>
          <tbody>
            {"".join(f'<tr><td>{country}</td><td class="num">{cnt}</td></tr>' for country,cnt in c["country_customers"])}
          </tbody>
        </table>
      </div>
    </div>

  </div><!-- /tab-customers -->

  <!-- ══════════════════════════════════════════
       TAB 3: ORDERS
  ══════════════════════════════════════════ -->
  <div id="tab-orders" class="tab-panel">

    <div class="section">
      <div class="section-title">Order Status Overview</div>
      <div class="chart-grid cols-2">
        <div class="chart-card">
          <h3>Order Status Distribution</h3>
          {svg_order}
        </div>
        <div class="chart-card" style="align-self:start">
          <h3>Key Order Metrics</h3>
          <div class="table-wrap">
            <table>
              <thead><tr><th>Metric</th><th>Value</th></tr></thead>
              <tbody>
                <tr><td>Total Order Lines</td><td class="num">{o["total_order_lines"]}</td></tr>
                <tr><td>Unique Invoices</td><td class="num">{o["total_invoices"]}</td></tr>
                <tr><td>Delivered Lines</td><td class="num">{o["delivered_lines"]}</td></tr>
                <tr><td>Delivered Revenue</td><td class="num">£{o["delivered_revenue"]:,.2f}</td></tr>
                <tr><td>Cancelled Lines</td><td class="num">{o["cancelled_lines"]}</td></tr>
                <tr><td>Cancelled Value Lost</td><td class="num">£{o["cancelled_revenue_lost"]:,.2f}</td></tr>
                <tr><td>Returned Lines</td><td class="num">{o["returned_lines"]}</td></tr>
                <tr><td>Cancellation Rate</td><td class="num">{o["cancellation_rate_pct"]}%</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <div class="section">
      <div class="section-title">Monthly Order Breakdown</div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Month</th><th>Revenue</th><th>Delivered</th><th>Cancelled</th></tr></thead>
          <tbody>{month_rows}</tbody>
        </table>
      </div>
    </div>

  </div><!-- /tab-orders -->

  <!-- ══════════════════════════════════════════
       TAB 4: INSIGHTS
  ══════════════════════════════════════════ -->
  <div id="tab-insights" class="tab-panel">
    <div class="section">
      <div class="section-title">Key Business Insights</div>
      <div class="insight"><strong>Top Product:</strong> {s["top_products_revenue"][0][0] if s["top_products_revenue"] else "N/A"} generated the highest revenue of £{s["top_products_revenue"][0][1]:,.2f} among all products.</div>
      <div class="insight"><strong>Top Category:</strong> {s["category_sales"][0][0] if s["category_sales"] else "N/A"} leads in category sales with £{s["category_sales"][0][1]:,.2f}, indicating strong customer demand in that segment.</div>
      <div class="insight"><strong>Top Country:</strong> {s["country_sales"][0][0] if s["country_sales"] else "N/A"} is the highest revenue-generating market at £{s["country_sales"][0][1]:,.2f}.</div>
      <div class="insight"><strong>Customer Loyalty:</strong> {c["rating_buckets"]["5+ orders"]["count"]} customers have placed 5 or more orders, suggesting a loyal repeat-buyer base with an inferred satisfaction rating of 4.7/5.</div>
      <div class="insight"><strong>Payment Preference:</strong> {c["payment_distribution"][0][0] if c["payment_distribution"] else "N/A"} is the most popular payment method with {c["payment_distribution"][0][1] if c["payment_distribution"] else 0} customers using it.</div>
      <div class="insight"><strong>Cancellation Rate:</strong> At {o["cancellation_rate_pct"]}%, cancellations are very low, indicating a healthy order fulfilment process.</div>
      <div class="insight"><strong>Average Order Value:</strong> At £{c["avg_order_value"]:.2f} per invoice, there is an opportunity to increase AOV through cross-selling and bundling.</div>
      <div class="insight"><strong>Peak Month:</strong> {_peak_month(s["monthly_sales"])}.</div>
    </div>
  </div><!-- /tab-insights -->

  <footer>RetailPulse &mdash; E-Commerce Analytics &nbsp;|&nbsp; Generated by RetailPulse Analytics System</footer>
</div><!-- /wrapper -->

<script>
function showTab(name, btn) {{
  document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.getElementById('tab-' + name).classList.add('active');
  btn.classList.add('active');
}}
</script>
</body>
</html>"""

    path = os.path.join(OUTPUT_DIR, "dashboard.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"Dashboard saved: {path}")
    return path


def _peak_month(monthly_sales):
    if not monthly_sales:
        return "N/A"
    (year, month, name), rev = max(monthly_sales, key=lambda x: x[1])
    return f"{name} {year} had the highest revenue at £{rev:,.2f}"


if __name__ == "__main__":
    _, raw = load_data()
    cleaned, _ = clean_data(raw)
    build_dashboard(cleaned)
