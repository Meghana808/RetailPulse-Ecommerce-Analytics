"""
risk_analysis.py
----------------
RetailPulse – Module 7: Business Risk Analysis

Analyses:
  - Cancellation rate trends (monthly)
  - Return rate trends
  - Declining product sales
  - Declining customer activity
  - Poor-performing categories
  - Overall risk score

Returns structured risk findings with severity levels.
"""

from collections import defaultdict


SEVERITY_HIGH   = "High"
SEVERITY_MEDIUM = "Medium"
SEVERITY_LOW    = "Low"


def _mean(vals):
    return sum(vals) / len(vals) if vals else 0.0


def _trend_slope(values):
    """Simple least-squares slope."""
    n = len(values)
    if n < 2:
        return 0.0
    t = list(range(1, n + 1))
    mx, my = _mean(t), _mean(values)
    num   = sum((x - mx) * (y - my) for x, y in zip(t, values))
    denom = sum((x - mx) ** 2 for x in t)
    return num / denom if denom else 0.0


def run_risk_analysis(cleaned_rows, sales_data, order_data, predictions_data):
    """
    Accepts cleaned rows + existing analysis dicts.
    Returns list of risk findings and overall risk level.
    """
    risks = []

    # ── R1: Cancellation Rate ─────────────────────────────────────────────────
    cancel_pct = order_data.get("cancellation_rate_pct", 0)
    if cancel_pct > 10:
        severity = SEVERITY_HIGH
        impact   = f"Cancellation rate is {cancel_pct}% — above the healthy threshold of 10%."
        action   = "Investigate the top cancelled products and address fulfilment issues."
    elif cancel_pct > 5:
        severity = SEVERITY_MEDIUM
        impact   = f"Cancellation rate is {cancel_pct}% — moderate but worth monitoring."
        action   = "Review the top 3 cancelled products and check for delivery problems."
    else:
        severity = SEVERITY_LOW
        impact   = f"Cancellation rate is {cancel_pct}% — healthy (below 5%)."
        action   = "Maintain current fulfilment performance."

    risks.append({
        "id"      : "R1",
        "title"   : "Cancellation Rate",
        "value"   : f"{cancel_pct}%",
        "severity": severity,
        "impact"  : impact,
        "action"  : action,
    })

    # ── R2: Return Rate ───────────────────────────────────────────────────────
    total_inv   = order_data.get("total_invoices", 1)
    returned_inv= order_data.get("returned_invoices", 0)
    return_pct  = round(returned_inv / total_inv * 100, 1) if total_inv else 0

    if return_pct > 8:
        severity = SEVERITY_HIGH
        impact   = f"Return rate is {return_pct}% — high. Potential product quality issues."
        action   = "Audit product descriptions, packaging and dispatch quality controls."
    elif return_pct > 3:
        severity = SEVERITY_MEDIUM
        impact   = f"Return rate is {return_pct}% — moderate."
        action   = "Review most-returned products and improve product descriptions."
    else:
        severity = SEVERITY_LOW
        impact   = f"Return rate is {return_pct}% — acceptable."
        action   = "Continue monitoring monthly return patterns."

    risks.append({
        "id"      : "R2",
        "title"   : "Return Rate",
        "value"   : f"{return_pct}%",
        "severity": severity,
        "impact"  : impact,
        "action"  : action,
    })

    # ── R3: Declining Product Sales ───────────────────────────────────────────
    pred_products = predictions_data.get("products", {}).get("all_products", [])
    declining = [p for p in pred_products if p["trend"] in ("declining", "strongly declining")]

    if len(declining) >= 4:
        severity = SEVERITY_HIGH
        impact   = f"{len(declining)} products show declining sales trends."
        action   = "Review pricing, descriptions and marketing for declining products."
    elif len(declining) >= 2:
        severity = SEVERITY_MEDIUM
        impact   = f"{len(declining)} products are on a declining trend."
        action   = "Monitor declining products monthly and consider promotions."
    else:
        severity = SEVERITY_LOW
        impact   = f"{len(declining) if declining else 'No'} products show declining trends."
        action   = "Continue monitoring product performance."

    risks.append({
        "id"       : "R3",
        "title"    : "Declining Product Sales",
        "value"    : f"{len(declining)} products",
        "severity" : severity,
        "impact"   : impact,
        "action"   : action,
        "products" : [p["product"] for p in declining[:5]],
    })

    # ── R4: Declining Categories ───────────────────────────────────────────────
    pred_cats = predictions_data.get("categories", [])
    declining_cats = [c for c in pred_cats if c["trend"] in ("declining", "strongly declining")]

    if len(declining_cats) >= 3:
        severity = SEVERITY_HIGH
        impact   = f"{len(declining_cats)} product categories are declining."
        action   = "Diversify the product mix and invest in growing categories."
    elif len(declining_cats) >= 1:
        severity = SEVERITY_MEDIUM
        impact   = f"{len(declining_cats)} categor{'y' if len(declining_cats)==1 else 'ies'} showing decline."
        action   = "Review marketing investment in declining categories."
    else:
        severity = SEVERITY_LOW
        impact   = "All categories are stable or growing."
        action   = "Maintain current category investment strategy."

    risks.append({
        "id"        : "R4",
        "title"     : "Category Decline Risk",
        "value"     : f"{len(declining_cats)} categories",
        "severity"  : severity,
        "impact"    : impact,
        "action"    : action,
        "categories": [c["category"] for c in declining_cats],
    })

    # ── R5: Customer Retention ─────────────────────────────────────────────────
    pred_cust     = predictions_data.get("customers", {})
    retention_pct = pred_cust.get("retention_rate_pct", 0)
    one_time_pct  = pred_cust.get("single_month_pct", 0)

    if retention_pct < 30:
        severity = SEVERITY_HIGH
        impact   = f"Only {retention_pct}% of customers are multi-month buyers — high churn risk."
        action   = "Launch loyalty programme, email retention campaigns, and personalised offers."
    elif retention_pct < 50:
        severity = SEVERITY_MEDIUM
        impact   = f"{retention_pct}% multi-month retention — room for improvement."
        action   = "Introduce post-purchase follow-up emails and discount incentives for repeat orders."
    else:
        severity = SEVERITY_LOW
        impact   = f"{retention_pct}% retention — healthy customer loyalty."
        action   = "Reward loyal customers with exclusive offers to maintain high retention."

    risks.append({
        "id"       : "R5",
        "title"    : "Customer Retention Risk",
        "value"    : f"{retention_pct}% multi-month",
        "severity" : severity,
        "impact"   : impact,
        "action"   : action,
    })

    # ── R6: Revenue Forecast Risk ──────────────────────────────────────────────
    monthly_pred = predictions_data.get("monthly", {})
    slope        = monthly_pred.get("slope", 0)
    total_hist   = monthly_pred.get("total_historical", 0)
    total_lr     = monthly_pred.get("total_lr_2027", 0)

    if total_hist > 0:
        forecast_change_pct = round((total_lr - total_hist) / total_hist * 100, 1)
    else:
        forecast_change_pct = 0

    if forecast_change_pct < -10:
        severity = SEVERITY_HIGH
        impact   = f"Revenue forecast suggests {abs(forecast_change_pct)}% decline from historical baseline."
        action   = "Review pricing strategy, expand marketing reach, and develop new product lines."
    elif forecast_change_pct < 0:
        severity = SEVERITY_MEDIUM
        impact   = f"Revenue forecast is slightly below historical trend (−{abs(forecast_change_pct)}%)."
        action   = "Increase marketing spend in Q1 2027 to stimulate early-year demand."
    else:
        severity = SEVERITY_LOW
        impact   = f"Revenue forecast projects +{forecast_change_pct}% growth."
        action   = "Ensure stock and operations can support projected growth."

    risks.append({
        "id"                  : "R6",
        "title"               : "Revenue Forecast Risk",
        "value"               : f"{'+' if forecast_change_pct >= 0 else ''}{forecast_change_pct}%",
        "severity"            : severity,
        "impact"              : impact,
        "action"              : action,
        "forecast_change_pct" : forecast_change_pct,
    })

    # ── Overall risk score ────────────────────────────────────────────────────
    score_map = {SEVERITY_HIGH: 3, SEVERITY_MEDIUM: 2, SEVERITY_LOW: 1}
    total_score = sum(score_map[r["severity"]] for r in risks)
    max_score   = len(risks) * 3
    risk_pct    = round(total_score / max_score * 100)

    if risk_pct >= 70:
        overall = "High"
    elif risk_pct >= 40:
        overall = "Medium"
    else:
        overall = "Low"

    high_count   = sum(1 for r in risks if r["severity"] == SEVERITY_HIGH)
    medium_count = sum(1 for r in risks if r["severity"] == SEVERITY_MEDIUM)
    low_count    = sum(1 for r in risks if r["severity"] == SEVERITY_LOW)

    return {
        "risks"       : risks,
        "overall"     : overall,
        "risk_pct"    : risk_pct,
        "high_count"  : high_count,
        "medium_count": medium_count,
        "low_count"   : low_count,
        "summary"     : (
            f"Business risk level: {overall}. "
            f"{high_count} high, {medium_count} medium, {low_count} low-severity risks identified."
        ),
    }
