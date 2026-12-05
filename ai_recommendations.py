"""
ai_recommendations.py
---------------------
RetailPulse – Module 9: AI Business Recommendations Engine

Generates data-driven recommendations with explanations.
Each recommendation includes:
  - category (what aspect of business)
  - priority  (High / Medium / Low)
  - title     (short headline)
  - reason    (why this is recommended — the data evidence)
  - action    (what the business owner should do)
"""

from collections import defaultdict


def _mean(vals):
    return sum(vals) / len(vals) if vals else 0.0


def generate_recommendations(sales, customer, orders, predictions, risks):
    """
    Accepts all analytics and prediction dicts.
    Returns list of prioritised, explained recommendations.
    """
    recs = []

    # ── Helpers ───────────────────────────────────────────────────────────────
    top_products_rev  = sales.get("top_products_revenue", [])
    top_cat           = sales.get("category_sales", [])
    top_country       = sales.get("country_sales", [])
    monthly           = sales.get("monthly_sales", [])
    total_sales       = sales.get("total_sales", 0)
    total_orders      = sales.get("total_orders", 1)

    cancel_pct    = orders.get("cancellation_rate_pct", 0)
    return_inv    = orders.get("returned_invoices", 0)
    total_inv     = orders.get("total_invoices", 1)
    return_pct    = round(return_inv / total_inv * 100, 1) if total_inv else 0

    pred_products = predictions.get("products", {}).get("all_products", [])
    pred_monthly  = predictions.get("monthly", {})
    pred_cust     = predictions.get("customers", {})
    pred_cats     = predictions.get("categories", [])

    cust_total    = customer.get("total_customers", 1)
    aov           = customer.get("avg_order_value", 0)
    retention     = pred_cust.get("retention_rate_pct", 0)
    segs          = pred_cust.get("segments", {})

    # ── REC 1: Invest in top-selling products ─────────────────────────────────
    if top_products_rev:
        p1_name, p1_rev = top_products_rev[0]
        p1_share = round(p1_rev / total_sales * 100, 1) if total_sales else 0
        recs.append({
            "id"      : "AI-01",
            "category": "Inventory",
            "priority": "High",
            "title"   : f"Increase stock for '{p1_name}'",
            "reason"  : f"'{p1_name}' is your top-selling product at £{p1_rev:,.2f} ({p1_share}% of total revenue). Stockouts would directly reduce revenue.",
            "action"  : f"Increase safety-stock level for '{p1_name}' by at least 30% ahead of Q1 2027. Negotiate better terms with suppliers.",
        })

    # ── REC 2: Expand top category ────────────────────────────────────────────
    if top_cat:
        c1_name, c1_rev = top_cat[0]
        c1_share = round(c1_rev / total_sales * 100, 1) if total_sales else 0
        recs.append({
            "id"      : "AI-02",
            "category": "Product Mix",
            "priority": "High",
            "title"   : f"Expand the '{c1_name}' category",
            "reason"  : f"'{c1_name}' generates £{c1_rev:,.2f} ({c1_share}% of revenue) — the largest single category. Adding complementary products can capture more of this demand.",
            "action"  : f"Source 2–3 new '{c1_name}' products that complement the existing range. Run a launch promotion in January 2027.",
        })

    # ── REC 3: Focus on top market ────────────────────────────────────────────
    if top_country:
        mk_name, mk_rev = top_country[0]
        mk_share = round(mk_rev / total_sales * 100, 1) if total_sales else 0
        recs.append({
            "id"      : "AI-03",
            "category": "Market Expansion",
            "priority": "High",
            "title"   : f"Prioritise the '{mk_name}' market",
            "reason"  : f"'{mk_name}' accounts for £{mk_rev:,.2f} ({mk_share}% of revenue). It is your largest geographic market.",
            "action"  : f"Localise marketing for '{mk_name}': translate key materials, offer local currency pricing, and assign a dedicated account manager.",
        })

    # ── REC 4: Push AOV above benchmark ──────────────────────────────────────
    target_aov = round(aov * 1.15, 2)
    recs.append({
        "id"      : "AI-04",
        "category": "Revenue Growth",
        "priority": "Medium",
        "title"   : f"Increase Average Order Value from £{aov:.2f} to £{target_aov:.2f}",
        "reason"  : f"Your current AOV is £{aov:.2f}. A 15% uplift would add an estimated £{round((target_aov - aov) * total_orders):,} in annual revenue.",
        "action"  : "Introduce product bundles, 'frequently bought together' upsells, and free-shipping thresholds at £50 to encourage larger basket sizes.",
    })

    # ── REC 5: Improve customer retention ────────────────────────────────────
    one_time = segs.get("one_time", 0)
    recs.append({
        "id"      : "AI-05",
        "category": "Customer Retention",
        "priority": "High" if retention < 40 else "Medium",
        "title"   : "Launch a customer retention programme",
        "reason"  : f"Only {retention}% of customers have purchased in multiple months. {one_time} customers placed only one order — these are at high churn risk.",
        "action"  : "Set up an automated email sequence: (1) post-purchase thank you, (2) 7-day reorder nudge, (3) 30-day personalised offer. Target lapsed customers with a 10% re-engagement discount.",
    })

    # ── REC 6: Address cancellations ──────────────────────────────────────────
    cancel_text = "healthy" if cancel_pct < 5 else "elevated"
    recs.append({
        "id"      : "AI-06",
        "category": "Operations",
        "priority": "High" if cancel_pct > 10 else ("Medium" if cancel_pct > 5 else "Low"),
        "title"   : "Reduce order cancellations",
        "reason"  : f"Cancellation rate is {cancel_pct}% ({cancel_text}). Each cancelled order represents lost revenue and increased operational cost.",
        "action"  : "Review top 3 cancelled products for stock accuracy issues. Improve real-time inventory sync to prevent customers ordering out-of-stock items.",
    })

    # ── REC 7: Address returns ────────────────────────────────────────────────
    recs.append({
        "id"      : "AI-07",
        "category": "Operations",
        "priority": "Medium" if return_pct > 3 else "Low",
        "title"   : "Reduce product return rate",
        "reason"  : f"Return rate is {return_pct}% of invoices. Returns erode margin and increase logistics cost.",
        "action"  : "Audit product descriptions and images for accuracy. Add size guides and comparison tables where relevant. Consider a brief post-return survey to identify root causes.",
    })

    # ── REC 8: Invest ahead of peak season ───────────────────────────────────
    if monthly:
        peak_entry = max(monthly, key=lambda x: x[1])
        peak_month_name = peak_entry[0][2]
        peak_rev        = peak_entry[1]
        recs.append({
            "id"      : "AI-08",
            "category": "Seasonal Planning",
            "priority": "High",
            "title"   : f"Prepare for '{peak_month_name}' peak season",
            "reason"  : f"'{peak_month_name}' was your highest-revenue month at £{peak_rev:,.2f}. This pattern is likely to repeat in 2027.",
            "action"  : f"Build up inventory, launch targeted promotional campaigns, and ensure fulfilment capacity 6 weeks before {peak_month_name}.",
        })

    # ── REC 9: Accelerate growing products ───────────────────────────────────
    growing = [p for p in pred_products if p["trend"] in ("increasing", "strongly increasing")]
    if growing:
        g1 = growing[0]
        recs.append({
            "id"      : "AI-09",
            "category": "Inventory",
            "priority": "Medium",
            "title"   : f"Accelerate stock for '{g1['product']}'",
            "reason"  : f"'{g1['product']}' shows an '{g1['trend']}' demand trend. Forecast 2027 demand is ~{int(g1['forecast_2027_qty'])} units.",
            "action"  : f"Increase order quantities for '{g1['product']}' now to avoid stockouts during 2027 growth. Explore volume discounts with the supplier.",
        })

    # ── REC 10: Address declining products ───────────────────────────────────
    declining = [p for p in pred_products if p["trend"] in ("declining", "strongly declining")]
    if declining:
        d1 = declining[0]
        recs.append({
            "id"      : "AI-10",
            "category": "Product Mix",
            "priority": "Medium",
            "title"   : f"Review strategy for '{d1['product']}'",
            "reason"  : f"'{d1['product']}' shows a '{d1['trend']}' demand trend. Continuing to hold excess stock will increase costs.",
            "action"  : f"Run a clearance promotion for '{d1['product']}'. Evaluate whether to discontinue or refresh the product listing with improved photos and description.",
        })

    # ── REC 11: Capitalise on 2027 forecast trend ─────────────────────────────
    trend      = pred_monthly.get("trend", "stable")
    total_lr   = pred_monthly.get("total_lr_2027", 0)
    total_hist = pred_monthly.get("total_historical", 0)
    if trend in ("increasing", "strongly increasing") and total_lr > 0:
        recs.append({
            "id"      : "AI-11",
            "category": "Strategic Planning",
            "priority": "High",
            "title"   : "Scale operations to capture 2027 growth",
            "reason"  : f"Revenue trend is '{trend}'. LR model projects £{total_lr:,.2f} in 2027 vs £{total_hist:,.2f} historical.",
            "action"  : "Invest in website performance, customer service headcount, and marketing budget proportional to the forecast growth.",
        })
    elif trend in ("declining", "strongly declining"):
        recs.append({
            "id"      : "AI-11",
            "category": "Strategic Planning",
            "priority": "High",
            "title"   : "Develop turnaround plan to counter declining trend",
            "reason"  : f"Revenue trend is '{trend}'. Without intervention, 2027 revenue may fall to ~£{total_lr:,.2f}.",
            "action"  : "Conduct a customer survey to understand reasons for reduced purchasing. Test new product categories, pricing models, or geographic markets to diversify revenue.",
        })

    # ── REC 12: Diversify payment methods ────────────────────────────────────
    pay_dist = customer.get("payment_distribution", [])
    if pay_dist and pay_dist[0][1] / cust_total > 0.5:
        top_pay = pay_dist[0][0]
        recs.append({
            "id"      : "AI-12",
            "category": "Payment Experience",
            "priority": "Low",
            "title"   : f"Ensure robust '{top_pay}' checkout experience",
            "reason"  : f"Over 50% of customers use '{top_pay}'. Any checkout friction for this method directly reduces conversion.",
            "action"  : f"Test '{top_pay}' checkout monthly. Ensure fast approval, low error rates, and mobile-optimised flow.",
        })

    # Sort: High → Medium → Low
    priority_order = {"High": 0, "Medium": 1, "Low": 2}
    recs.sort(key=lambda r: priority_order.get(r["priority"], 2))
    return recs
