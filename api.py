"""
api.py
------
RetailPulse – Flask REST API backend.
Serves all analytics and BI/AI data as JSON.

Usage:
    python src/api.py   (runs on port 5001)

Analytics endpoints:
    GET /api/health           – server health check
    GET /api/dashboard        – KPI summary
    GET /api/sales            – full sales analysis
    GET /api/products         – product analysis
    GET /api/categories       – category-wise sales
    GET /api/cities           – country/city-wise sales
    GET /api/monthly          – monthly sales trend
    GET /api/customers        – customer analysis
    GET /api/payments         – payment method distribution
    GET /api/orders           – order status analysis
    GET /api/ratings          – customer ratings distribution
    GET /api/findings         – key findings and recommendations

BI / Predictive Analytics endpoints (Modules 2–9):
    GET /api/bi/overview          – combined BI dashboard overview
    GET /api/bi/forecast/monthly  – 2027 monthly sales forecast
    GET /api/bi/forecast/products – product demand forecast
    GET /api/bi/forecast/categories – category performance forecast
    GET /api/bi/forecast/revenue  – revenue forecast summary
    GET /api/bi/customers/behaviour – customer behaviour prediction
    GET /api/bi/risk              – business risk analysis
    GET /api/bi/recommendations   – AI business recommendations

Product Store endpoints:
    GET  /api/store/products          – full product catalogue
    GET  /api/store/products/<id>     – single product detail
    POST /api/store/orders            – place a demo order
    GET  /api/store/orders            – list all demo orders
    GET  /api/store/orders/<order_id> – single demo order detail

Flask is installed in src/lib (no system-wide install required).
"""

import os
import sys
import json
import uuid
import datetime

# ── Bootstrap: add src/lib to path so locally-installed Flask is found ──────
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.join(SRC_DIR, "lib")
sys.path.insert(0, LIB_DIR)
sys.path.insert(0, SRC_DIR)

from flask import Flask, jsonify, send_from_directory
from flask import request as flask_request

# ── Import existing analytics modules ───────────────────────────────────────
from data_loading import load_data
from data_cleaning import clean_data
from sales_analysis import run_sales_analysis
from customer_analysis import run_customer_analysis
from order_analysis import run_order_analysis

# ── Import BI / AI modules ───────────────────────────────────────────────────
from predictions import run_all_predictions
from risk_analysis import run_risk_analysis
from ai_recommendations import generate_recommendations

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.dirname(SRC_DIR)
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

app = Flask(__name__)

# ── Preload and cache all data at startup ────────────────────────────────────
print("[RetailPulse] Loading dataset…")
_, _raw   = load_data()
_cleaned, _cleaning_stats = clean_data(_raw)
_sales    = run_sales_analysis(_cleaned)
_cust     = run_customer_analysis(_cleaned)
_orders   = run_order_analysis(_cleaned)

print("[RetailPulse] Running predictive analytics…")
_predictions  = run_all_predictions(_cleaned, _sales["monthly_sales"])
_risks        = run_risk_analysis(_cleaned, _sales, _orders, _predictions)
_ai_recs      = generate_recommendations(_sales, _cust, _orders, _predictions, _risks)
print(f"[RetailPulse] Ready – {len(_cleaned)} rows | "
      f"£{_sales['total_sales']:,.2f} revenue | "
      f"{len(_ai_recs)} AI recommendations | "
      f"Risk: {_risks['overall']}")


# ─────────────────────────────────────────────────────────────────────────────
# CORS helper (no extra package needed)
# ─────────────────────────────────────────────────────────────────────────────
@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


# ─────────────────────────────────────────────────────────────────────────────
# /api/health
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "rows": len(_cleaned)})


# ─────────────────────────────────────────────────────────────────────────────
# /api/dashboard  – headline KPIs for the top of the page
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/dashboard")
def dashboard():
    return jsonify({
        "total_sales"       : _sales["total_sales"],
        "total_orders"      : _sales["total_orders"],
        "total_customers"   : _cust["total_customers"],
        "avg_order_value"   : _cust["avg_order_value"],
        "cancel_rate_pct"   : _orders["cancellation_rate_pct"],
        "avg_rating"        : _cust["overall_avg_rating"],
        "total_rows"        : len(_cleaned),
        "cleaning_stats"    : _cleaning_stats,
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/sales  – full sales metrics
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/sales")
def sales():
    return jsonify({
        "total_sales"  : _sales["total_sales"],
        "total_orders" : _sales["total_orders"],
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/products  – top products by revenue and quantity, plus profit analysis
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/products")
def products():
    top_n = int(flask_request.args.get("top", 10))
    by_revenue = [
        {"product": p, "revenue": r}
        for p, r in _sales["top_products_revenue"][:top_n]
    ]
    by_qty = [
        {"product": p, "quantity": q}
        for p, q in _sales["top_products_qty"][:top_n]
    ]

    # ── Profit analysis ───────────────────────────────────────────────────────
    # The CSV contains: InvoiceNo, StockCode, Description, Quantity,
    # InvoiceDate, UnitPrice, CustomerID, Country.
    # There is NO cost / cost_price column in the dataset.
    # We surface this fact clearly rather than fabricating profit figures.
    total_revenue = _sales["total_sales"]
    total_units   = round(sum(q for _, q in _sales["top_products_qty"]), 0)

    return jsonify({
        "by_revenue"         : by_revenue,
        "by_quantity"        : by_qty,
        # Profit analysis meta
        "total_revenue"      : total_revenue,
        "total_units"        : total_units,
        "cost_data_available": False,
        "cost_note"          : (
            "Product cost data is not available in this dataset. "
            "The CSV contains only: InvoiceNo, StockCode, Description, "
            "Quantity, InvoiceDate, UnitPrice, CustomerID, Country. "
            "Profit and margin calculations require a CostPrice column "
            "which is absent. Revenue and units-sold figures are real."
        ),
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/categories
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/categories")
def categories():
    data = [{"category": c, "revenue": r} for c, r in _sales["category_sales"]]
    return jsonify(data)


# ─────────────────────────────────────────────────────────────────────────────
# /api/cities  – country/region-wise sales (dataset uses Country column)
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/cities")
def cities():
    data = [{"city": c, "revenue": r} for c, r in _sales["country_sales"]]
    return jsonify(data)


# ─────────────────────────────────────────────────────────────────────────────
# /api/monthly
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/monthly")
def monthly():
    data = [
        {"label": f"{name} {year}", "year": year, "month": month, "revenue": rev}
        for (year, month, name), rev in _sales["monthly_sales"]
    ]
    return jsonify(data)


# ─────────────────────────────────────────────────────────────────────────────
# /api/customers
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/customers")
def customers():
    top_n = int(flask_request.args.get("top", 10))
    top_list = [
        {"customer_id": cid, "total_spend": spend}
        for cid, spend in _cust["top_customers"][:top_n]
    ]
    country_list = [
        {"country": c, "count": n}
        for c, n in _cust["country_customers"]
    ]
    return jsonify({
        "total_customers"    : _cust["total_customers"],
        "avg_order_value"    : _cust["avg_order_value"],
        "overall_avg_rating" : _cust["overall_avg_rating"],
        "top_customers"      : top_list,
        "freq_distribution"  : _cust["freq_distribution"],
        "country_customers"  : country_list,
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/payments
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/payments")
def payments():
    data = [{"method": m, "count": n} for m, n in _cust["payment_distribution"]]
    return jsonify(data)


# ─────────────────────────────────────────────────────────────────────────────
# /api/orders
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/orders")
def orders():
    monthly_bd = [
        {
            "label"    : f"{name} {year}",
            "delivered": data["delivered"],
            "cancelled": data["cancelled"],
        }
        for (year, month, name), data in _orders["monthly_breakdown"].items()
    ]
    return jsonify({
        "total_order_lines"      : _orders["total_order_lines"],
        "total_invoices"         : _orders["total_invoices"],
        "delivered_lines"        : _orders["delivered_lines"],
        "delivered_invoices"     : _orders["delivered_invoices"],
        "delivered_revenue"      : _orders["delivered_revenue"],
        "cancelled_lines"        : _orders["cancelled_lines"],
        "cancelled_invoices"     : _orders["cancelled_invoices"],
        "cancelled_revenue_lost" : _orders["cancelled_revenue_lost"],
        "returned_lines"         : _orders["returned_lines"],
        "returned_invoices"      : _orders["returned_invoices"],
        "returned_revenue"       : _orders["returned_revenue"],
        "cancellation_rate_pct"  : _orders["cancellation_rate_pct"],
        "monthly_breakdown"      : monthly_bd,
        "country_cancellations"  : [
            {"country": c, "count": n}
            for c, n in _orders["country_cancellations"]
        ],
        "product_cancellations"  : [
            {"product": p, "count": n}
            for p, n in _orders["product_cancellations"][:10]
        ],
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/ratings
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/ratings")
def ratings():
    buckets = [
        {
            "label"      : label,
            "count"      : info["count"],
            "avg_rating" : info["avg_rating"],
        }
        for label, info in _cust["rating_buckets"].items()
    ]
    return jsonify({
        "overall_avg_rating": _cust["overall_avg_rating"],
        "buckets"           : buckets,
    })


# ─────────────────────────────────────────────────────────────────────────────
# /api/findings  – key findings and recommendations derived from data
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/findings")
def findings():
    s, c, o = _sales, _cust, _orders

    top_product  = s["top_products_revenue"][0] if s["top_products_revenue"] else ("N/A", 0)
    top_category = s["category_sales"][0]        if s["category_sales"]       else ("N/A", 0)
    top_country  = s["country_sales"][0]         if s["country_sales"]        else ("N/A", 0)
    top_payment  = c["payment_distribution"][0]  if c["payment_distribution"] else ("N/A", 0)

    # Peak month
    peak = max(s["monthly_sales"], key=lambda x: x[1]) if s["monthly_sales"] else None
    peak_label = f"{peak[0][2]} {peak[0][0]}" if peak else "N/A"
    peak_rev   = peak[1] if peak else 0

    loyal_count = c["rating_buckets"]["5+ orders"]["count"]

    key_findings = [
        f"Top product '{top_product[0]}' generated £{top_product[1]:,.2f} in revenue.",
        f"'{top_category[0]}' is the leading category with £{top_category[1]:,.2f} in sales.",
        f"'{top_country[0]}' is the highest-revenue market at £{top_country[1]:,.2f}.",
        f"Peak sales month was {peak_label} at £{peak_rev:,.2f}.",
        f"{loyal_count} customers placed 5+ orders — strong repeat-buyer base.",
        f"'{top_payment[0]}' is the most popular payment method ({top_payment[1]} customers).",
        f"Cancellation rate is only {o['cancellation_rate_pct']}% — excellent fulfilment.",
        f"Average order value is £{c['avg_order_value']:.2f} per invoice.",
    ]

    recommendations = [
        f"Increase stock and marketing for '{top_product[0]}' — highest revenue driver.",
        f"Expand '{top_category[0]}' category with complementary products to capitalise on demand.",
        f"Focus retention campaigns on the {loyal_count} high-value repeat customers.",
        f"Offer bundling and cross-sell promotions to push AOV above £{c['avg_order_value']+10:.2f}.",
        f"Prioritise '{top_country[0]}' market with localised promotions and dedicated support.",
        f"Invest in '{top_payment[0]}' payment infrastructure to streamline conversions.",
        f"Investigate {o['returned_lines']} returned order lines to reduce refund costs.",
        f"Schedule marketing campaigns ahead of {peak_label} to maximise peak-season revenue.",
    ]

    return jsonify({
        "key_findings"    : key_findings,
        "recommendations" : recommendations,
    })


# ═════════════════════════════════════════════════════════════════════════════
# BI / PREDICTIVE ANALYTICS ENDPOINTS  (Modules 2–9)
# ═════════════════════════════════════════════════════════════════════════════

@app.route("/api/bi/overview")
def bi_overview():
    """Combined BI dashboard: headline KPIs + trend + risk summary."""
    pred_m = _predictions["monthly"]
    pred_c = _predictions["customers"]
    return jsonify({
        "total_sales"         : _sales["total_sales"],
        "total_orders"        : _sales["total_orders"],
        "total_customers"     : _cust["total_customers"],
        "avg_order_value"     : _cust["avg_order_value"],
        "cancel_rate_pct"     : _orders["cancellation_rate_pct"],
        "avg_rating"          : _cust["overall_avg_rating"],
        "total_rows"          : len(_cleaned),
        "revenue_trend"       : pred_m.get("trend", "stable"),
        "lr_2027_total"       : pred_m.get("total_lr_2027", 0),
        "ma_2027_total"       : pred_m.get("total_ma_2027", 0),
        "hist_annual_equiv"   : pred_m.get("hist_annual_equiv", 0),
        "risk_overall"        : _risks["overall"],
        "risk_pct"            : _risks["risk_pct"],
        "risk_high_count"     : _risks["high_count"],
        "ai_recs_count"       : len(_ai_recs),
        "retention_rate_pct"  : pred_c.get("retention_rate_pct", 0),
        "repeat_likely_pct"   : pred_c.get("repeat_likely_pct", 0),
        "forecast_note"       : pred_m.get("note", ""),
    })


@app.route("/api/bi/forecast/monthly")
def bi_forecast_monthly():
    """2027 monthly forecast: LR + MA projections with historical comparison."""
    pred = _predictions["monthly"]
    # Build a unified timeline: historical + 2027
    hist_months = pred.get("historical_months", [])
    hist_revs   = pred.get("historical_revenues", [])
    lr_2027     = pred.get("lr_2027", [])
    ma_2027     = pred.get("ma_2027", [])

    forecast_labels = [f"{m} 2027" for m in [
        "Jan","Feb","Mar","Apr","May","Jun",
        "Jul","Aug","Sep","Oct","Nov","Dec"
    ]]

    return jsonify({
        "historical": {
            "labels"  : hist_months,
            "revenues": hist_revs,
            "lr_fit"  : pred.get("lr_fitted", []),
            "ma_fit"  : pred.get("ma_fitted", []),
        },
        "forecast_2027": {
            "labels": forecast_labels,
            "lr"    : lr_2027,
            "ma"    : ma_2027,
        },
        "summary": {
            "total_lr_2027"    : pred.get("total_lr_2027", 0),
            "total_ma_2027"    : pred.get("total_ma_2027", 0),
            "total_historical" : pred.get("total_historical", 0),
            "hist_annual_equiv": pred.get("hist_annual_equiv", 0),
            "trend"            : pred.get("trend", "stable"),
            "slope"            : pred.get("slope", 0),
            "r_squared"        : pred.get("r_squared"),
            "n_months"         : pred.get("n_months", 0),
        },
        "note": pred.get("note", ""),
    })


@app.route("/api/bi/forecast/products")
def bi_forecast_products():
    """Product demand forecast with trend labels."""
    pred = _predictions["products"]
    return jsonify({
        "top_products"    : pred.get("top_products", []),
        "bottom_products" : pred.get("bottom_products", []),
        "all_products"    : pred.get("all_products", []),
        "inventory_note"  : pred.get("inventory_note", ""),
    })


@app.route("/api/bi/forecast/categories")
def bi_forecast_categories():
    """Category performance forecast for 2027."""
    cats = _predictions["categories"]
    return jsonify(cats)


@app.route("/api/bi/forecast/revenue")
def bi_forecast_revenue():
    """Revenue forecast summary (Module 6)."""
    pred = _predictions["monthly"]
    hist = pred.get("historical_revenues", [])
    lr   = pred.get("lr_2027", [])
    ma   = pred.get("ma_2027", [])
    total_hist  = pred.get("total_historical", 0)
    total_lr    = pred.get("total_lr_2027", 0)
    total_ma    = pred.get("total_ma_2027", 0)
    ann          = pred.get("hist_annual_equiv", 0)
    change_lr    = round((total_lr - ann) / ann * 100, 1) if ann else 0
    change_ma    = round((total_ma - ann) / ann * 100, 1) if ann else 0

    forecast_months = [
        "Jan 2027","Feb 2027","Mar 2027","Apr 2027","May 2027","Jun 2027",
        "Jul 2027","Aug 2027","Sep 2027","Oct 2027","Nov 2027","Dec 2027"
    ]
    return jsonify({
        "forecast_months"    : forecast_months,
        "lr_2027"            : lr,
        "ma_2027"            : ma,
        "total_lr_2027"      : total_lr,
        "total_ma_2027"      : total_ma,
        "hist_annual_equiv"  : ann,
        "change_lr_pct"      : change_lr,
        "change_ma_pct"      : change_ma,
        "trend"              : pred.get("trend", "stable"),
        "r_squared"          : pred.get("r_squared"),
        "note"               : (
            "These are statistical estimates. Actual results will depend on market "
            "conditions, competition, and business decisions. Do not treat as guaranteed."
        ),
    })


@app.route("/api/bi/customers/behaviour")
def bi_customer_behaviour():
    """Customer behaviour prediction (Module 4)."""
    pred = _predictions["customers"]
    return jsonify(pred)


@app.route("/api/bi/risk")
def bi_risk():
    """Business risk analysis (Module 7)."""
    return jsonify(_risks)


@app.route("/api/bi/recommendations")
def bi_recommendations():
    """AI business recommendations (Module 9)."""
    priority = flask_request.args.get("priority", "")
    recs = _ai_recs
    if priority in ("High", "Medium", "Low"):
        recs = [r for r in recs if r["priority"] == priority]
    return jsonify(recs)


# ═════════════════════════════════════════════════════════════════════════════
# PRODUCT STORE – catalogue & demo orders
# ═════════════════════════════════════════════════════════════════════════════

# ── Static product catalogue (12 products derived from the dataset) ──────────
_STORE_PRODUCTS = [
    {"id":"P001","name":"Wireless Mouse",    "category":"Electronics",    "price":24.99, "stock":50, "rating":4.5, "reviews":128,
     "description":"Ergonomic wireless mouse with 2.4 GHz connectivity, adjustable DPI (800–2400), silent click buttons, and 12-month battery life.",
     "emoji":"🖱️",  "color":"#3b6fd4"},
    {"id":"P002","name":"USB-C Cable",       "category":"Electronics",    "price": 9.99, "stock":200,"rating":4.2, "reviews":243,
     "description":"Premium braided USB-C to USB-C cable, 2 m length. Supports 60 W fast charging and 10 Gbps data transfer. Compatible with all USB-C devices.",
     "emoji":"🔌",  "color":"#7c5cd8"},
    {"id":"P003","name":"Bluetooth Speaker", "category":"Electronics",    "price":49.99, "stock":35, "rating":4.7, "reviews":89,
     "description":"Portable Bluetooth 5.0 speaker with 360° sound, 20 h battery, IPX7 waterproof rating, and built-in mic for hands-free calls.",
     "emoji":"🔊",  "color":"#0891b2"},
    {"id":"P004","name":"Headphones",        "category":"Electronics",    "price":79.99, "stock":28, "rating":4.6, "reviews":175,
     "description":"Over-ear noise-cancelling headphones with 30 h playtime, foldable design, and premium 40 mm drivers for studio-quality audio.",
     "emoji":"🎧",  "color":"#dc2626"},
    {"id":"P005","name":"Keyboard",          "category":"Electronics",    "price":59.99, "stock":40, "rating":4.4, "reviews":62,
     "description":"Compact mechanical keyboard with blue switches, RGB backlight, USB-C connection, and anti-ghosting for gaming and typing.",
     "emoji":"⌨️",  "color":"#059669"},
    {"id":"P006","name":"Laptop Stand",      "category":"Accessories",   "price":34.99, "stock":60, "rating":4.3, "reviews":97,
     "description":"Adjustable aluminium laptop stand, holds up to 17\" screens, 6 height settings, foldable for travel. Improves posture and airflow.",
     "emoji":"💻",  "color":"#d97706"},
    {"id":"P007","name":"Phone Holder",      "category":"Accessories",   "price":14.99, "stock":120,"rating":4.1, "reviews":204,
     "description":"360° rotating desk phone holder with flexible arm, universal fit for 4–7\" phones, non-slip weighted base.",
     "emoji":"📱",  "color":"#7c5cd8"},
    {"id":"P008","name":"Backpack",          "category":"Bags & Travel",  "price":49.99, "stock":45, "rating":4.8, "reviews":156,
     "description":"30 L waterproof backpack with padded 15.6\" laptop compartment, USB charging port, anti-theft hidden pocket, and breathable back panel.",
     "emoji":"🎒",  "color":"#16a34a"},
    {"id":"P009","name":"Travel Mug",        "category":"Kitchen & Travel","price":19.99, "stock":80, "rating":4.5, "reviews":310,
     "description":"500 ml double-wall vacuum insulated travel mug. Keeps drinks hot 12 h / cold 24 h. Spill-proof lid, BPA-free stainless steel.",
     "emoji":"☕",  "color":"#ea580c"},
    {"id":"P010","name":"Water Bottle",      "category":"Kitchen & Travel","price":17.99, "stock":95, "rating":4.4, "reviews":188,
     "description":"750 ml Tritan sport water bottle with leak-proof flip lid, measurement markings, dishwasher-safe, and carrying loop.",
     "emoji":"💧",  "color":"#0891b2"},
    {"id":"P011","name":"Notebook Set",      "category":"Stationery",    "price":12.99, "stock":150,"rating":4.6, "reviews":72,
     "description":"Set of 3 A5 ruled notebooks with 120 gsm ivory paper, lay-flat binding, elastic closure, and pen loop. Great for journaling.",
     "emoji":"📓",  "color":"#6366f1"},
    {"id":"P012","name":"Desk Lamp",         "category":"Home & Office",  "price":39.99, "stock":55, "rating":4.5, "reviews":141,
     "description":"LED desk lamp with 5 colour temperatures, 10 brightness levels, USB charging port, touch control, and adjustable arm & head.",
     "emoji":"💡",  "color":"#f59e0b"},
]

# Index for O(1) lookup
_PRODUCT_INDEX = {p["id"]: p for p in _STORE_PRODUCTS}

# ── In-memory demo order store ───────────────────────────────────────────────
_DEMO_ORDERS = []          # list of order dicts, appended on POST

# ── Helpers ──────────────────────────────────────────────────────────────────
def _order_id():
    return "ORD-" + uuid.uuid4().hex[:8].upper()


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/store/products
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/store/products", methods=["GET"])
def store_products():
    category = flask_request.args.get("category", "").strip()
    if category:
        filtered = [p for p in _STORE_PRODUCTS if p["category"] == category]
    else:
        filtered = _STORE_PRODUCTS
    return jsonify(filtered)


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/store/products/<id>
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/store/products/<pid>", methods=["GET"])
def store_product_detail(pid):
    p = _PRODUCT_INDEX.get(pid.upper())
    if not p:
        return jsonify({"error": "Product not found"}), 404
    return jsonify(p)


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/store/orders  – place a demo order
# Body JSON: { customer:{name,email,address,city,postcode,country},
#              payment:{method,card_last4},
#              items:[{id,name,qty,price}] }
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/store/orders", methods=["POST", "OPTIONS"])
def place_order():
    if flask_request.method == "OPTIONS":
        return "", 204

    body = flask_request.get_json(silent=True) or {}

    # ── Validation ───────────────────────────────────────────────────────────
    errors = []
    customer = body.get("customer", {})
    items    = body.get("items", [])

    if not customer.get("name", "").strip():
        errors.append("Customer name is required.")
    if not customer.get("email", "").strip() or "@" not in customer.get("email",""):
        errors.append("Valid email address is required.")
    if not customer.get("address", "").strip():
        errors.append("Delivery address is required.")
    if not customer.get("city", "").strip():
        errors.append("City is required.")
    if not customer.get("postcode", "").strip():
        errors.append("Postcode is required.")
    if not items:
        errors.append("Cart is empty – add at least one product.")

    for item in items:
        if item.get("qty", 0) < 1:
            errors.append(f"Invalid quantity for {item.get('name','?')}.")
        pid = item.get("id","")
        if pid not in _PRODUCT_INDEX:
            errors.append(f"Unknown product ID: {pid}.")

    if errors:
        return jsonify({"ok": False, "errors": errors}), 422

    # ── Build order ──────────────────────────────────────────────────────────
    subtotal = round(sum(i["qty"] * i["price"] for i in items), 2)
    shipping = 0.00 if subtotal >= 50 else 4.99
    total    = round(subtotal + shipping, 2)

    order = {
        "order_id"  : _order_id(),
        "placed_at" : datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status"    : "Confirmed",
        "customer"  : customer,
        "payment"   : body.get("payment", {"method": "Demo", "card_last4": "****"}),
        "items"     : items,
        "subtotal"  : subtotal,
        "shipping"  : shipping,
        "total"     : total,
    }
    _DEMO_ORDERS.append(order)

    return jsonify({"ok": True, "order": order}), 201


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/store/orders  – list all demo orders (most recent first)
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/store/orders", methods=["GET"])
def list_orders():
    return jsonify(list(reversed(_DEMO_ORDERS)))


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/store/orders/<order_id>
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/api/store/orders/<order_id>", methods=["GET"])
def get_order(order_id):
    for o in _DEMO_ORDERS:
        if o["order_id"] == order_id:
            return jsonify(o)
    return jsonify({"error": "Order not found"}), 404


# ─────────────────────────────────────────────────────────────────────────────
# Serve the frontend (output/index.html) at /
# ─────────────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(OUTPUT_DIR, "index.html")

@app.route("/<path:filename>")
def static_files(filename):
    return send_from_directory(OUTPUT_DIR, filename)


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  RetailPulse API Server")
    print("=" * 60)
    print("  Frontend : http://localhost:5000/")
    print("  API base : http://localhost:5000/api/")
    print("  Analytics endpoints:")
    for rule in ["/api/health", "/api/dashboard", "/api/sales",
                 "/api/products", "/api/categories", "/api/cities",
                 "/api/monthly", "/api/customers", "/api/payments",
                 "/api/orders", "/api/ratings", "/api/findings"]:
        print(f"    GET  {rule}")
    print("  Store endpoints:")
    for rule in ["/api/store/products", "/api/store/products/<id>",
                 "/api/store/orders"]:
        print(f"    GET  {rule}")
    print("    POST /api/store/orders")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5001, debug=False)
