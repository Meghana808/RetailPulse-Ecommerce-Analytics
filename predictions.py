"""
predictions.py
--------------
RetailPulse – 2027 Predictive Analytics Engine

Implements:
  1. Linear Regression (least-squares, no external libraries)
  2. Moving Average (3-period)
  3. 2027 monthly revenue forecast (12 months)
  4. Product demand forecast
  5. Category performance forecast
  6. Customer behaviour prediction
  7. Revenue summary with confidence note

All maths use Python built-ins only (no numpy/sklearn/pandas).
"""

from collections import defaultdict
import math

MONTH_NAMES = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December"
]

# ─────────────────────────────────────────────────────────────────────────────
# INTERNAL HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _mean(vals):
    return sum(vals) / len(vals) if vals else 0.0

def _linear_regression(x_vals, y_vals):
    """Return (slope, intercept) using ordinary least squares."""
    n = len(x_vals)
    if n < 2:
        return 0.0, (y_vals[0] if y_vals else 0.0)
    mx = _mean(x_vals)
    my = _mean(y_vals)
    num   = sum((x - mx) * (y - my) for x, y in zip(x_vals, y_vals))
    denom = sum((x - mx) ** 2 for x in x_vals)
    if denom == 0:
        return 0.0, my
    slope     = num / denom
    intercept = my - slope * mx
    return slope, intercept

def _moving_average(values, window=3):
    """Return list of moving averages; positions < window filled from mean."""
    if len(values) < window:
        m = _mean(values)
        return [round(m, 2)] * len(values)
    result = []
    for i in range(len(values)):
        if i < window - 1:
            result.append(round(_mean(values[:i+1]), 2))
        else:
            result.append(round(_mean(values[i-window+1:i+1]), 2))
    return result

def _r_squared(y_actual, y_pred):
    """Coefficient of determination (0–1). Returns None if data is flat."""
    mean_y = _mean(y_actual)
    ss_tot = sum((y - mean_y) ** 2 for y in y_actual)
    ss_res = sum((a - p) ** 2 for a, p in zip(y_actual, y_pred))
    if ss_tot == 0:
        return None
    return round(max(0.0, 1 - ss_res / ss_tot), 3)

def _trend_label(slope, baseline):
    """Human-readable trend description."""
    if baseline == 0:
        return "stable"
    pct = slope / baseline * 100
    if pct > 5:
        return "strongly increasing"
    elif pct > 1:
        return "increasing"
    elif pct < -5:
        return "strongly declining"
    elif pct < -1:
        return "declining"
    else:
        return "stable"


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 2: 2027 MONTHLY SALES FORECAST
# ─────────────────────────────────────────────────────────────────────────────

def forecast_monthly_sales(monthly_sales_list):
    """
    monthly_sales_list: list of ((year, month, name), revenue) sorted chronologically.
    Returns dict with LR forecast, MA forecast, and trend info for 2027.
    """
    if not monthly_sales_list:
        return {}

    revenues  = [v for _, v in monthly_sales_list]
    months    = list(range(1, len(revenues) + 1))   # 1, 2, … N (time index)
    n         = len(revenues)

    # Historical stats
    slope, intercept = _linear_regression(months, revenues)
    ma               = _moving_average(revenues, window=3)
    baseline         = _mean(revenues)

    # LR fitted values over historical period
    lr_fitted = [round(slope * t + intercept, 2) for t in months]

    # 2027 = months N+1 … N+12
    forecast_months = list(range(n + 1, n + 13))
    lr_2027 = [
        round(max(0.0, slope * t + intercept), 2)
        for t in forecast_months
    ]

    # Moving average 2027: last-window average projected flat (conservative)
    window = min(3, n)
    ma_last = _mean(revenues[-window:])
    # Apply trend nudge (half-slope per month) to MA projection
    ma_2027 = [
        round(max(0.0, ma_last + slope * i * 0.5), 2)
        for i in range(1, 13)
    ]

    r2         = _r_squared(revenues, lr_fitted)
    trend      = _trend_label(slope, baseline)
    total_lr   = round(sum(lr_2027), 2)
    total_ma   = round(sum(ma_2027), 2)
    total_hist = round(sum(revenues), 2)

    # Annualised historical (scale to 12 months if < 12)
    hist_annual = round(total_hist * 12 / n, 2) if n < 12 else total_hist

    return {
        "historical_months"  : [f"{m} {y}" for (y, m_num, m), _ in monthly_sales_list],
        "historical_revenues": revenues,
        "lr_fitted"          : lr_fitted,
        "ma_fitted"          : ma,
        "lr_2027"            : lr_2027,
        "ma_2027"            : ma_2027,
        "total_lr_2027"      : total_lr,
        "total_ma_2027"      : total_ma,
        "total_historical"   : total_hist,
        "hist_annual_equiv"  : hist_annual,
        "slope"              : round(slope, 4),
        "r_squared"          : r2,
        "trend"              : trend,
        "n_months"           : n,
        "note"               : (
            "Forecasts are estimates based on historical patterns. "
            "Actual 2027 results will depend on market conditions."
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 3: PRODUCT DEMAND FORECAST
# ─────────────────────────────────────────────────────────────────────────────

def forecast_product_demand(cleaned_rows, top_n=5):
    """
    Analyse monthly unit sales per product and project 2027 demand.
    Returns top_n and bottom_n products with trend labels.
    """
    # Build month-by-product unit sales
    delivered = [r for r in cleaned_rows if r["OrderStatus"] == "Delivered"]
    prod_month_qty = defaultdict(lambda: defaultdict(float))
    for r in delivered:
        if r["Month"]:
            key = (r["Year"], r["Month"])
            desc = r["Description"] or r["StockCode"]
            prod_month_qty[desc][key] += float(r["Quantity"])

    # Sorted months (time index)
    all_months = sorted(set(
        k for pd in prod_month_qty.values() for k in pd.keys()
    ))
    n = len(all_months)
    month_idx = {m: i+1 for i, m in enumerate(all_months)}

    products_analysis = []
    for desc, month_data in prod_month_qty.items():
        qtys = [month_data.get(m, 0.0) for m in all_months]
        t    = [month_idx[m] for m in all_months]
        total_qty     = sum(qtys)
        total_revenue = sum(
            r["SaleAmount"] for r in delivered
            if (r["Description"] or r["StockCode"]) == desc
        )
        slope, intercept = _linear_regression(t, qtys)
        base = _mean([q for q in qtys if q > 0]) if any(q > 0 for q in qtys) else 1
        trend = _trend_label(slope, base)

        # 2027 demand: sum of 12-month LR projection
        forecast_total = sum(
            max(0.0, slope * (n + i) + intercept) for i in range(1, 13)
        )

        products_analysis.append({
            "product"         : desc,
            "total_qty"       : round(total_qty, 0),
            "total_revenue"   : round(total_revenue, 2),
            "slope"           : round(slope, 4),
            "trend"           : trend,
            "forecast_2027_qty": round(forecast_total, 0),
        })

    # Sort by total_revenue
    products_analysis.sort(key=lambda x: x["total_revenue"], reverse=True)

    return {
        "top_products"      : products_analysis[:top_n],
        "bottom_products"   : products_analysis[-top_n:],
        "all_products"      : products_analysis,
        "inventory_note"    : (
            "Increase stock for products with 'increasing' or 'strongly increasing' trend. "
            "Review and reduce stock for 'declining' products."
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 5: CATEGORY PERFORMANCE FORECAST
# ─────────────────────────────────────────────────────────────────────────────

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

def _get_cat(desc):
    return CATEGORY_MAP.get(desc.strip(), "Other")


def forecast_category_performance(cleaned_rows):
    """Monthly revenue per category → LR trend + 2027 estimate."""
    delivered = [r for r in cleaned_rows if r["OrderStatus"] == "Delivered"]
    cat_month  = defaultdict(lambda: defaultdict(float))
    for r in delivered:
        if r["Month"]:
            key = (r["Year"], r["Month"])
            cat = _get_cat(r["Description"])
            cat_month[cat][key] += r["SaleAmount"]

    all_months = sorted(set(
        k for cd in cat_month.values() for k in cd.keys()
    ))
    n = len(all_months)

    result = []
    for cat, month_data in cat_month.items():
        revs  = [month_data.get(m, 0.0) for m in all_months]
        t     = list(range(1, n + 1))
        slope, intercept = _linear_regression(t, revs)
        base  = _mean([v for v in revs if v > 0]) or 1
        trend = _trend_label(slope, base)
        total_hist  = round(sum(revs), 2)
        forecast_yr = round(sum(
            max(0.0, slope * (n + i) + intercept) for i in range(1, 13)
        ), 2)

        result.append({
            "category"      : cat,
            "total_revenue" : total_hist,
            "trend"         : trend,
            "slope"         : round(slope, 4),
            "forecast_2027" : forecast_yr,
        })

    result.sort(key=lambda x: x["total_revenue"], reverse=True)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# MODULE 4: CUSTOMER BEHAVIOUR PREDICTION
# ─────────────────────────────────────────────────────────────────────────────

def predict_customer_behaviour(cleaned_rows):
    """
    Analyse purchase frequency and spending trends.
    Estimate repeat-purchase likelihood segments.
    """
    delivered = [r for r in cleaned_rows if r["OrderStatus"] == "Delivered"]

    cust_orders  = defaultdict(set)
    cust_spend   = defaultdict(float)
    cust_months  = defaultdict(set)
    for r in delivered:
        cid = r["CustomerID"]
        cust_orders[cid].add(r["InvoiceNo"])
        cust_spend[cid]  = round(cust_spend[cid] + r["SaleAmount"], 2)
        if r["Month"]:
            cust_months[cid].add((r["Year"], r["Month"]))

    segments = {"one_time": 0, "occasional": 0, "regular": 0, "loyal": 0}
    for cid, invs in cust_orders.items():
        n = len(invs)
        if n == 1:    segments["one_time"]   += 1
        elif n <= 2:  segments["occasional"] += 1
        elif n <= 4:  segments["regular"]    += 1
        else:         segments["loyal"]      += 1

    total_c = sum(segments.values())

    # Repeat purchase likelihood (simple heuristic)
    # Customers with 2+ orders → higher chance of repeat
    repeat_likely = segments["regular"] + segments["loyal"]
    repeat_pct    = round(repeat_likely / total_c * 100, 1) if total_c else 0

    # Active months per customer
    avg_active_months = round(
        _mean([len(m) for m in cust_months.values()]), 1
    ) if cust_months else 0

    # Monthly new-to-returning ratio (simple proxy)
    # Customers who ordered in only one month vs multiple months
    single_month_cust = sum(1 for m in cust_months.values() if len(m) == 1)
    multi_month_cust  = total_c - single_month_cust
    retention_rate    = round(multi_month_cust / total_c * 100, 1) if total_c else 0

    return {
        "total_customers"    : total_c,
        "segments"           : segments,
        "repeat_likely_pct"  : repeat_pct,
        "avg_active_months"  : avg_active_months,
        "retention_rate_pct" : retention_rate,
        "single_month_pct"   : round(single_month_cust / total_c * 100, 1) if total_c else 0,
        "note": (
            "These are statistical estimates based on historical patterns. "
            "Individual customer behaviour may differ significantly."
        ),
    }


# ─────────────────────────────────────────────────────────────────────────────
# MASTER FUNCTION: run all predictive modules
# ─────────────────────────────────────────────────────────────────────────────

def run_all_predictions(cleaned_rows, monthly_sales_list):
    """Run all prediction modules and return combined dict."""
    monthly      = forecast_monthly_sales(monthly_sales_list)
    products     = forecast_product_demand(cleaned_rows)
    categories   = forecast_category_performance(cleaned_rows)
    customers    = predict_customer_behaviour(cleaned_rows)
    return {
        "monthly"    : monthly,
        "products"   : products,
        "categories" : categories,
        "customers"  : customers,
    }
