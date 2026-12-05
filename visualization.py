"""
visualization.py
----------------
Step 6: Generate SVG bar/pie charts and save them as standalone HTML files.
        No matplotlib or external libraries required – pure Python + SVG.
"""

import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data_loading import load_data
from data_cleaning import clean_data
from sales_analysis import run_sales_analysis, get_category
from customer_analysis import run_customer_analysis
from order_analysis import run_order_analysis

BASE_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ══════════════════════════════════════════════════════════════════════════════
#  LOW-LEVEL SVG HELPERS
# ══════════════════════════════════════════════════════════════════════════════

CHART_COLORS = [
    "#3b82d4", "#7c5cd8", "#22c55e", "#f59e0b",
    "#ef4444", "#06b6d4", "#ec4899", "#84cc16",
]


def _html_page(title, svg_body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  body {{ font-family: -apple-system, "Segoe UI", sans-serif;
         background:#f7f8fa; display:flex; justify-content:center;
         align-items:center; min-height:100vh; margin:0; }}
  .card {{ background:#fff; border:1px solid #e5e7eb; border-radius:12px;
           padding:32px; max-width:860px; width:95%; }}
  h2 {{ font-size:1.2rem; color:#1f2328; margin:0 0 24px; }}
</style>
</head>
<body>
<div class="card">
<h2>{title}</h2>
{svg_body}
</div>
</body>
</html>"""


def _bar_chart_svg(labels, values, title="", width=780, height=350,
                   x_label="", y_label="", color=None):
    """Return an SVG string for a horizontal or vertical bar chart."""
    if not labels:
        return "<p>No data</p>"

    pad_left, pad_top, pad_right, pad_bottom = 60, 20, 20, 90
    chart_w = width  - pad_left - pad_right
    chart_h = height - pad_top  - pad_bottom

    max_val = max(values) if values else 1
    bar_w   = chart_w / len(labels)
    bar_gap = bar_w * 0.2

    lines = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
             f'width="{width}" height="{height}">']

    # Y-axis gridlines & labels
    for i in range(5):
        y_val  = max_val * i / 4
        y_pos  = pad_top + chart_h - (chart_h * i / 4)
        lines.append(f'<line x1="{pad_left}" y1="{y_pos:.1f}" '
                     f'x2="{pad_left+chart_w}" y2="{y_pos:.1f}" '
                     f'stroke="#e5e7eb" stroke-width="1"/>')
        label = f"{y_val:,.0f}"
        lines.append(f'<text x="{pad_left-6}" y="{y_pos+4:.1f}" '
                     f'text-anchor="end" font-size="11" fill="#57606a">{label}</text>')

    # Bars
    for idx, (label, val) in enumerate(zip(labels, values)):
        bar_h  = (val / max_val) * chart_h if max_val else 0
        x      = pad_left + idx * bar_w + bar_gap / 2
        y      = pad_top + chart_h - bar_h
        bw     = bar_w - bar_gap
        col    = CHART_COLORS[idx % len(CHART_COLORS)] if color is None else color

        lines.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" '
                     f'height="{bar_h:.1f}" fill="{col}" rx="3"/>')

        # Value label on top of bar
        lines.append(f'<text x="{x+bw/2:.1f}" y="{y-4:.1f}" '
                     f'text-anchor="middle" font-size="10" fill="#1f2328">'
                     f'{val:,.0f}</text>')

        # X-axis label (rotated if needed)
        lx = x + bw / 2
        ly = pad_top + chart_h + 14
        # Rotate labels when long
        if len(label) > 8:
            lines.append(f'<text transform="rotate(-35, {lx:.1f}, {ly})" '
                         f'x="{lx:.1f}" y="{ly}" '
                         f'text-anchor="end" font-size="11" fill="#57606a">{label}</text>')
        else:
            lines.append(f'<text x="{lx:.1f}" y="{ly}" '
                         f'text-anchor="middle" font-size="11" fill="#57606a">{label}</text>')

    # Axes
    lines.append(f'<line x1="{pad_left}" y1="{pad_top}" '
                 f'x2="{pad_left}" y2="{pad_top+chart_h}" '
                 f'stroke="#1f2328" stroke-width="1.5"/>')
    lines.append(f'<line x1="{pad_left}" y1="{pad_top+chart_h}" '
                 f'x2="{pad_left+chart_w}" y2="{pad_top+chart_h}" '
                 f'stroke="#1f2328" stroke-width="1.5"/>')

    lines.append('</svg>')
    return "\n".join(lines)


def _pie_chart_svg(labels, values, width=500, height=320):
    """Return an SVG string for a pie/donut chart with legend."""
    if not values or sum(values) == 0:
        return "<p>No data</p>"

    cx, cy, r = 160, 160, 130
    total  = sum(values)
    angle  = -90.0           # start from top

    lines = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
             f'width="{width}" height="{height}">']

    for idx, (label, val) in enumerate(zip(labels, values)):
        sweep    = (val / total) * 360
        rad_s    = angle * 3.14159265 / 180
        rad_e    = (angle + sweep) * 3.14159265 / 180
        x1 = cx + r * _cos(rad_s)
        y1 = cy + r * _sin(rad_s)
        x2 = cx + r * _cos(rad_e)
        y2 = cy + r * _sin(rad_e)
        large = 1 if sweep > 180 else 0
        col   = CHART_COLORS[idx % len(CHART_COLORS)]

        lines.append(f'<path d="M {cx} {cy} L {x1:.2f} {y1:.2f} '
                     f'A {r} {r} 0 {large} 1 {x2:.2f} {y2:.2f} Z" '
                     f'fill="{col}" stroke="#fff" stroke-width="2"/>')

        # Percentage label inside slice (only if big enough)
        if sweep > 20:
            mid_rad = (angle + sweep / 2) * 3.14159265 / 180
            lx = cx + (r * 0.65) * _cos(mid_rad)
            ly = cy + (r * 0.65) * _sin(mid_rad)
            pct = round(val / total * 100, 1)
            lines.append(f'<text x="{lx:.1f}" y="{ly+4:.1f}" text-anchor="middle" '
                         f'font-size="11" fill="#fff" font-weight="bold">{pct}%</text>')

        angle += sweep

    # Legend on right side
    legend_x = cx * 2 + 20
    for idx, (label, val) in enumerate(zip(labels, values)):
        col = CHART_COLORS[idx % len(CHART_COLORS)]
        ly  = 30 + idx * 26
        lines.append(f'<rect x="{legend_x}" y="{ly}" width="14" height="14" '
                     f'fill="{col}" rx="3"/>')
        pct = round(val / total * 100, 1)
        lines.append(f'<text x="{legend_x+20}" y="{ly+11}" font-size="12" '
                     f'fill="#1f2328">{label} ({pct}%)</text>')

    lines.append('</svg>')
    return "\n".join(lines)


def _line_chart_svg(x_labels, y_values, width=780, height=320, color="#3b82d4"):
    """Return an SVG line chart."""
    if not y_values:
        return "<p>No data</p>"

    pad_left, pad_top, pad_right, pad_bottom = 65, 20, 20, 70
    chart_w = width  - pad_left - pad_right
    chart_h = height - pad_top  - pad_bottom
    max_val = max(y_values) if y_values else 1
    n       = len(y_values)
    step    = chart_w / (n - 1) if n > 1 else chart_w

    lines = [f'<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" '
             f'width="{width}" height="{height}">']

    # Gridlines
    for i in range(5):
        y_val = max_val * i / 4
        y_pos = pad_top + chart_h - (chart_h * i / 4)
        lines.append(f'<line x1="{pad_left}" y1="{y_pos:.1f}" '
                     f'x2="{pad_left+chart_w}" y2="{y_pos:.1f}" '
                     f'stroke="#e5e7eb" stroke-width="1"/>')
        lines.append(f'<text x="{pad_left-6}" y="{y_pos+4:.1f}" '
                     f'text-anchor="end" font-size="11" fill="#57606a">{y_val:,.0f}</text>')

    # Points and line
    pts = []
    for idx, val in enumerate(y_values):
        x = pad_left + idx * step
        y = pad_top + chart_h - (val / max_val * chart_h if max_val else 0)
        pts.append((x, y))

    # Filled area
    area_pts = f"{pad_left},{pad_top+chart_h} "
    area_pts += " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area_pts += f" {pts[-1][0]:.1f},{pad_top+chart_h}"
    lines.append(f'<polygon points="{area_pts}" '
                 f'fill="{color}" fill-opacity="0.1" stroke="none"/>')

    # Line
    path_d = "M " + " L ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    lines.append(f'<path d="{path_d}" fill="none" stroke="{color}" '
                 f'stroke-width="2.5" stroke-linejoin="round"/>')

    # Dots + value labels
    for (x, y), val in zip(pts, y_values):
        lines.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" '
                     f'fill="{color}" stroke="#fff" stroke-width="1.5"/>')
        lines.append(f'<text x="{x:.1f}" y="{y-8:.1f}" text-anchor="middle" '
                     f'font-size="10" fill="#1f2328">{val:,.0f}</text>')

    # X-axis labels
    for idx, label in enumerate(x_labels):
        x  = pad_left + idx * step
        ly = pad_top + chart_h + 14
        if len(str(label)) > 8:
            lines.append(f'<text transform="rotate(-35,{x:.1f},{ly})" '
                         f'x="{x:.1f}" y="{ly}" text-anchor="end" '
                         f'font-size="11" fill="#57606a">{label}</text>')
        else:
            lines.append(f'<text x="{x:.1f}" y="{ly}" text-anchor="middle" '
                         f'font-size="11" fill="#57606a">{label}</text>')

    # Axes
    lines.append(f'<line x1="{pad_left}" y1="{pad_top}" '
                 f'x2="{pad_left}" y2="{pad_top+chart_h}" '
                 f'stroke="#1f2328" stroke-width="1.5"/>')
    lines.append(f'<line x1="{pad_left}" y1="{pad_top+chart_h}" '
                 f'x2="{pad_left+chart_w}" y2="{pad_top+chart_h}" '
                 f'stroke="#1f2328" stroke-width="1.5"/>')
    lines.append('</svg>')
    return "\n".join(lines)


def _cos(r):
    import math
    return math.cos(r)

def _sin(r):
    import math
    return math.sin(r)


# ══════════════════════════════════════════════════════════════════════════════
#  CHART GENERATORS
# ══════════════════════════════════════════════════════════════════════════════

def chart_monthly_sales(sales_metrics):
    """Line chart – monthly sales revenue."""
    data  = sales_metrics["monthly_sales"]
    if not data:
        return ""
    labels = [f"{name[:3]} {year}" for (year, month, name), _ in data]
    values = [round(rev) for _, rev in data]
    svg    = _line_chart_svg(labels, values)
    html   = _html_page("Monthly Sales Revenue", svg)
    path   = os.path.join(OUTPUT_DIR, "chart_monthly_sales.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def chart_top5_products(sales_metrics):
    """Bar chart – top 5 products by revenue."""
    data   = sales_metrics["top_products_revenue"][:5]
    labels = [p for p, _ in data]
    values = [round(v) for _, v in data]
    svg    = _bar_chart_svg(labels, values)
    html   = _html_page("Top 5 Products by Revenue", svg)
    path   = os.path.join(OUTPUT_DIR, "chart_top5_products.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def chart_category_sales(sales_metrics):
    """Bar chart – category-wise sales."""
    data   = sales_metrics["category_sales"]
    labels = [c for c, _ in data]
    values = [round(v) for _, v in data]
    svg    = _bar_chart_svg(labels, values, color="#7c5cd8")
    html   = _html_page("Category-wise Sales Revenue", svg)
    path   = os.path.join(OUTPUT_DIR, "chart_category_sales.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def chart_country_sales(sales_metrics):
    """Bar chart – country-wise sales."""
    data   = sales_metrics["country_sales"]
    labels = [c for c, _ in data]
    values = [round(v) for _, v in data]
    svg    = _bar_chart_svg(labels, values, color="#22c55e")
    html   = _html_page("Country-wise Sales Revenue", svg)
    path   = os.path.join(OUTPUT_DIR, "chart_country_sales.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def chart_payment_methods(customer_metrics):
    """Pie chart – payment method distribution."""
    data   = customer_metrics["payment_distribution"]
    labels = [p for p, _ in data]
    values = [v for _, v in data]
    svg    = _pie_chart_svg(labels, values)
    html   = _html_page("Payment Method Distribution", svg)
    path   = os.path.join(OUTPUT_DIR, "chart_payment_methods.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def chart_order_status(order_metrics):
    """Pie chart – order status breakdown."""
    delivered = order_metrics["delivered_lines"]
    cancelled = order_metrics["cancelled_lines"]
    labels    = ["Delivered", "Cancelled"]
    values    = [delivered, cancelled]
    svg       = _pie_chart_svg(labels, values)
    html      = _html_page("Order Status Distribution", svg)
    path      = os.path.join(OUTPUT_DIR, "chart_order_status.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  Saved: {path}")
    return path


def generate_all_charts(rows):
    """Generate all 6 charts and return a dict of paths."""
    sales_m    = run_sales_analysis(rows)
    customer_m = run_customer_analysis(rows)
    order_m    = run_order_analysis(rows)

    print("\nGenerating charts...")
    paths = {
        "monthly_sales"   : chart_monthly_sales(sales_m),
        "top5_products"   : chart_top5_products(sales_m),
        "category_sales"  : chart_category_sales(sales_m),
        "country_sales"   : chart_country_sales(sales_m),
        "payment_methods" : chart_payment_methods(customer_m),
        "order_status"    : chart_order_status(order_m),
    }
    print("All charts generated.\n")
    return paths


if __name__ == "__main__":
    _, raw = load_data()
    cleaned, _ = clean_data(raw)
    generate_all_charts(cleaned)
