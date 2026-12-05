"""
generate_report_html.py
-----------------------
Generates output/report_summary.html from live API data.
Run AFTER starting src/api.py.

Usage:
    python src/generate_report_html.py
"""

import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import urllib.request

    def get(endpoint, base="http://localhost:5001/api"):
        r = urllib.request.urlopen(base + endpoint, timeout=10)
        return json.loads(r.read().decode())

    dash = get("/dashboard")
    prod = get("/products?top=10")
    cats = get("/categories")
    cits = get("/cities")
    mons = get("/monthly")
    cust = get("/customers?top=10")
    pays = get("/payments")
    ords = get("/orders")
    find = get("/findings")
    rats = get("/ratings")

except Exception as e:
    print(f"ERROR: Could not reach API server – {e}")
    print("Make sure src/api.py is running first (python src/api.py)")
    sys.exit(1)


# ── Helpers ───────────────────────────────────────────────────────────────────
def fmt(n, dec=0):
    if n is None: return "—"
    return f"{n:,.{dec}f}"

def pct(part, total):
    return f"{part/total*100:.1f}%" if total else "0%"


# ── Build HTML ────────────────────────────────────────────────────────────────
cs = dash["cleaning_stats"]
top_prod = prod["by_revenue"][0] if prod["by_revenue"] else {"product":"N/A","revenue":0}
top_cat  = cats[0] if cats else {"category":"N/A","revenue":0}
top_cit  = cits[0] if cits else {"city":"N/A","revenue":0}
peak_mon = max(mons, key=lambda m: m["revenue"]) if mons else {"label":"N/A","revenue":0}
top_pay  = pays[0] if pays else {"method":"N/A","count":0}

prod_rows = "".join(
    f"<tr><td class='rank'>{i+1}</td><td>{p['product']}</td>"
    f"<td class='num'>£{fmt(p['revenue'],2)}</td></tr>"
    for i, p in enumerate(prod["by_revenue"])
)
cat_total = sum(c["revenue"] for c in cats)
cat_rows  = "".join(
    f"<tr><td>{c['category']}</td><td class='num'>£{fmt(c['revenue'],2)}</td>"
    f"<td class='num'>{pct(c['revenue'],cat_total)}</td></tr>"
    for c in cats
)
cit_total = sum(c["revenue"] for c in cits)
cit_rows  = "".join(
    f"<tr><td>{c['city']}</td><td class='num'>£{fmt(c['revenue'],2)}</td>"
    f"<td class='num'>{pct(c['revenue'],cit_total)}</td></tr>"
    for c in cits
)
mon_rows  = "".join(
    f"<tr><td>{m['label']}</td><td class='num'>£{fmt(m['revenue'],2)}</td></tr>"
    for m in mons
)
pay_total = sum(p["count"] for p in pays)
pay_rows  = "".join(
    f"<tr><td>{p['method']}</td><td class='num'>{fmt(p['count'])}</td>"
    f"<td class='num'>{pct(p['count'],pay_total)}</td></tr>"
    for p in pays
)
finding_items = "".join(f"<li>{f}</li>" for f in find["key_findings"])
rec_items     = "".join(f"<li>{r}</li>" for r in find["recommendations"])

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RetailPulse – Analytics Report</title>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,"Segoe UI",system-ui,sans-serif;
     background:#f7f8fa;color:#1f2328;font-size:14px;line-height:1.65}}
.wrap{{max-width:900px;margin:0 auto;padding:40px 24px}}

h1{{font-size:1.8rem;font-weight:700;color:#1a1d23;margin-bottom:4px}}
.subtitle{{color:#6b7280;font-size:.92rem;margin-bottom:32px}}
h2{{font-size:1.1rem;font-weight:700;color:#1a1d23;margin:32px 0 12px;
    padding-bottom:8px;border-bottom:2px solid #3b6fd4}}
h3{{font-size:.95rem;font-weight:600;color:#374151;margin:16px 0 8px}}

.kpi-row{{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:24px}}
.kpi{{background:#fff;border:1px solid #e1e4e8;border-radius:10px;
      padding:16px 20px;flex:1;min-width:140px;
      border-top:3px solid var(--c,#3b6fd4)}}
.kpi .lbl{{font-size:.74rem;color:#6b7280;text-transform:uppercase;
           letter-spacing:.05em;margin-bottom:5px}}
.kpi .val{{font-size:1.4rem;font-weight:700;color:#1a1d23}}

table{{width:100%;border-collapse:collapse;font-size:.85rem;margin-bottom:16px}}
thead th{{background:#f0f4f8;padding:9px 12px;text-align:left;font-weight:600;
          color:#6b7280;font-size:.77rem;text-transform:uppercase;
          border-bottom:2px solid #e1e4e8;letter-spacing:.03em}}
tbody td{{padding:9px 12px;border-bottom:1px solid #f0f1f3;color:#1f2328}}
tbody tr:nth-child(even){{background:#fafbfc}}
tbody tr:hover{{background:#ebf0fb}}
.num{{text-align:right;font-variant-numeric:tabular-nums}}
.rank{{text-align:center;font-weight:700;color:#3b6fd4;width:40px}}

.insight-list,.rec-list{{padding-left:0;list-style:none;display:grid;gap:10px}}
.insight-list li{{background:#ebf5ff;border-left:4px solid #3b6fd4;
                  border-radius:0 8px 8px 0;padding:11px 16px;font-size:.88rem}}
.rec-list li{{background:#f0fdf4;border-left:4px solid #16a34a;
              border-radius:0 8px 8px 0;padding:11px 16px;font-size:.88rem}}

.section{{background:#fff;border:1px solid #e1e4e8;border-radius:12px;
          padding:24px;margin-bottom:20px}}
footer{{text-align:center;padding:28px 0 8px;font-size:.77rem;color:#6b7280;
        border-top:1px solid #e1e4e8;margin-top:16px}}
</style>
</head>
<body>
<div class="wrap">

<h1>RetailPulse – E-Commerce Analytics Report</h1>
<div class="subtitle">Generated from live dataset analysis &nbsp;|&nbsp; {len(mons)} months of data &nbsp;|&nbsp; {fmt(cs['final_rows'])} clean rows analysed</div>

<!-- KPIs -->
<div class="section">
  <h2>Executive Summary</h2>
  <div class="kpi-row">
    <div class="kpi" style="--c:#3b6fd4"><div class="lbl">Total Revenue</div><div class="val">£{fmt(dash['total_sales'],0)}</div></div>
    <div class="kpi" style="--c:#7c5cd8"><div class="lbl">Total Orders</div><div class="val">{fmt(dash['total_orders'])}</div></div>
    <div class="kpi" style="--c:#16a34a"><div class="lbl">Customers</div><div class="val">{fmt(dash['total_customers'])}</div></div>
    <div class="kpi" style="--c:#d97706"><div class="lbl">Avg Order Value</div><div class="val">£{fmt(dash['avg_order_value'],2)}</div></div>
    <div class="kpi" style="--c:#dc2626"><div class="lbl">Cancel Rate</div><div class="val">{dash['cancel_rate_pct']}%</div></div>
    <div class="kpi" style="--c:#0891b2"><div class="lbl">Avg Rating</div><div class="val">{dash['avg_rating']}/5</div></div>
  </div>
</div>

<!-- Dataset -->
<div class="section">
  <h2>Dataset Overview</h2>
  <table>
    <thead><tr><th>Metric</th><th class="num">Value</th></tr></thead>
    <tbody>
      <tr><td>Original Rows</td><td class="num">{fmt(cs['original_rows'])}</td></tr>
      <tr><td>Duplicates Removed</td><td class="num">{fmt(cs['duplicates_removed'])}</td></tr>
      <tr><td>Missing Descriptions Filled</td><td class="num">{fmt(cs['missing_desc_filled'])}</td></tr>
      <tr><td>Missing CustomerID Dropped</td><td class="num">{fmt(cs['missing_customerid_dropped'])}</td></tr>
      <tr><td>Bad Numeric Rows Dropped</td><td class="num">{fmt(cs['bad_numeric_dropped'])}</td></tr>
      <tr><td><strong>Clean Rows (used for analysis)</strong></td><td class="num"><strong>{fmt(cs['final_rows'])}</strong></td></tr>
    </tbody>
  </table>
  <p style="font-size:.85rem;color:#6b7280">Source: RetailPulse_Ecommerce_Sales CSV &nbsp;|&nbsp; Columns: InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country</p>
</div>

<!-- Products -->
<div class="section">
  <h2>Top 10 Products by Revenue</h2>
  <table>
    <thead><tr><th>#</th><th>Product</th><th class="num">Revenue (£)</th></tr></thead>
    <tbody>{prod_rows}</tbody>
  </table>
  <p style="font-size:.84rem;color:#6b7280">Top product: <strong>{top_prod['product']}</strong> at £{fmt(top_prod['revenue'],2)}</p>
</div>

<!-- Categories -->
<div class="section">
  <h2>Category-wise Sales</h2>
  <table>
    <thead><tr><th>Category</th><th class="num">Revenue (£)</th><th class="num">Share</th></tr></thead>
    <tbody>{cat_rows}</tbody>
  </table>
  <p style="font-size:.84rem;color:#6b7280">Leading category: <strong>{top_cat['category']}</strong> with £{fmt(top_cat['revenue'],2)}</p>
</div>

<!-- Countries -->
<div class="section">
  <h2>Country-wise Sales</h2>
  <table>
    <thead><tr><th>Country</th><th class="num">Revenue (£)</th><th class="num">Share</th></tr></thead>
    <tbody>{cit_rows}</tbody>
  </table>
  <p style="font-size:.84rem;color:#6b7280">Top market: <strong>{top_cit['city']}</strong> at £{fmt(top_cit['revenue'],2)}</p>
</div>

<!-- Monthly -->
<div class="section">
  <h2>Monthly Sales</h2>
  <table>
    <thead><tr><th>Month</th><th class="num">Revenue (£)</th></tr></thead>
    <tbody>{mon_rows}</tbody>
  </table>
  <p style="font-size:.84rem;color:#6b7280">Peak month: <strong>{peak_mon['label']}</strong> at £{fmt(peak_mon['revenue'],2)}</p>
</div>

<!-- Orders -->
<div class="section">
  <h2>Order Analysis</h2>
  <table>
    <thead><tr><th>Metric</th><th class="num">Value</th></tr></thead>
    <tbody>
      <tr><td>Total Order Lines</td><td class="num">{fmt(ords['total_order_lines'])}</td></tr>
      <tr><td>Total Unique Invoices</td><td class="num">{fmt(ords['total_invoices'])}</td></tr>
      <tr><td>Delivered Lines</td><td class="num">{fmt(ords['delivered_lines'])}</td></tr>
      <tr><td>Delivered Revenue</td><td class="num">£{fmt(ords['delivered_revenue'],2)}</td></tr>
      <tr><td>Cancelled Lines</td><td class="num">{fmt(ords['cancelled_lines'])}</td></tr>
      <tr><td>Cancelled Value Lost</td><td class="num">£{fmt(ords['cancelled_revenue_lost'],2)}</td></tr>
      <tr><td>Returned Lines</td><td class="num">{fmt(ords['returned_lines'])}</td></tr>
      <tr><td>Cancellation Rate</td><td class="num">{ords['cancellation_rate_pct']}%</td></tr>
    </tbody>
  </table>
</div>

<!-- Payment Methods -->
<div class="section">
  <h2>Payment Methods</h2>
  <table>
    <thead><tr><th>Method</th><th class="num">Customers</th><th class="num">Share</th></tr></thead>
    <tbody>{pay_rows}</tbody>
  </table>
</div>

<!-- Customer Ratings -->
<div class="section">
  <h2>Customer Ratings (Inferred)</h2>
  <table>
    <thead><tr><th>Purchase Frequency</th><th class="num">Customers</th><th class="num">Avg Rating</th></tr></thead>
    <tbody>
      {"".join(f"<tr><td>{b['label']}</td><td class='num'>{fmt(b['count'])}</td><td class='num'>{b['avg_rating']}/5</td></tr>" for b in rats['buckets'])}
    </tbody>
  </table>
  <p style="font-size:.84rem;color:#6b7280">Overall inferred average rating: <strong>{rats['overall_avg_rating']}/5</strong></p>
</div>

<!-- Key Findings -->
<div class="section">
  <h2>Key Findings</h2>
  <ul class="insight-list">
    {finding_items}
  </ul>
</div>

<!-- Recommendations -->
<div class="section">
  <h2>Recommendations</h2>
  <ul class="rec-list">
    {rec_items}
  </ul>
</div>

<footer>
  RetailPulse &mdash; E-Commerce Analytics Report &nbsp;|&nbsp;
  All figures derived from actual CSV dataset via Python analytics pipeline &nbsp;|&nbsp;
  <a href="http://localhost:5001/" style="color:#3b6fd4">Open Live Dashboard</a>
  <br><br>Made with IBM Bob
</footer>
</div>
</body>
</html>"""

# Save
BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_path   = os.path.join(BASE_DIR, "output", "report_summary.html")
with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"Report saved: {out_path}")
