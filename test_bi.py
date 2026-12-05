"""
test_bi.py – Full integration test for BI/AI endpoints and dashboard.
Run with: python src/test_bi.py  (server must be running on port 5001)
"""
import urllib.request, json, sys

BASE = "http://localhost:5001"

def get(ep):
    r = urllib.request.urlopen(BASE+ep, timeout=10)
    return r.status, json.loads(r.read().decode())

def expect(cond, msg):
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)

# ── 1. BI Overview ───────────────────────────────────────────────────────────
st, d = get("/api/bi/overview")
expect(st==200, "/api/bi/overview status")
expect("total_sales" in d, "overview has total_sales")
expect("lr_2027_total" in d, "overview has lr_2027_total")
expect("risk_overall" in d, "overview has risk_overall")
expect("ai_recs_count" in d, "overview has ai_recs_count")
expect(d["ai_recs_count"] >= 8, f"expected >=8 recs, got {d['ai_recs_count']}")
print(f"PASS /api/bi/overview  trend={d['revenue_trend']} risk={d['risk_overall']} recs={d['ai_recs_count']}")

# ── 2. Monthly Forecast ───────────────────────────────────────────────────────
st, d = get("/api/bi/forecast/monthly")
expect(st==200, "/api/bi/forecast/monthly status")
expect("historical" in d and "forecast_2027" in d, "forecast has historical + forecast_2027")
expect(len(d["forecast_2027"]["lr"])==12, "LR forecast has 12 months")
expect(len(d["forecast_2027"]["ma"])==12, "MA forecast has 12 months")
expect(d["summary"]["n_months"]>0, "n_months > 0")
print(f"PASS /api/bi/forecast/monthly  n_months={d['summary']['n_months']} trend={d['summary']['trend']}")

# ── 3. Product Demand Forecast ───────────────────────────────────────────────
st, d = get("/api/bi/forecast/products")
expect(st==200, "products status")
expect(len(d["top_products"])>0, "has top products")
expect(len(d["all_products"])>0, "has all products")
for p in d["all_products"]:
    expect("trend" in p, f"product {p.get('product')} has trend")
    expect("forecast_2027_qty" in p, f"product {p.get('product')} has forecast")
print(f"PASS /api/bi/forecast/products  products={len(d['all_products'])} top={d['top_products'][0]['product']}")

# ── 4. Category Forecast ──────────────────────────────────────────────────────
st, d = get("/api/bi/forecast/categories")
expect(st==200, "categories status")
expect(len(d)>0, "has categories")
for c in d:
    expect("trend" in c, f"category {c.get('category')} has trend")
    expect("forecast_2027" in c, "has forecast_2027")
print(f"PASS /api/bi/forecast/categories  count={len(d)}")

# ── 5. Revenue Forecast ───────────────────────────────────────────────────────
st, d = get("/api/bi/forecast/revenue")
expect(st==200, "revenue forecast status")
expect(d["total_lr_2027"]>0, "LR total > 0")
expect(d["total_ma_2027"]>0, "MA total > 0")
expect(d["hist_annual_equiv"]>0, "hist annual > 0")
expect(len(d["lr_2027"])==12, "12 LR months")
expect(len(d["ma_2027"])==12, "12 MA months")
print(f"PASS /api/bi/forecast/revenue  LR={d['total_lr_2027']} MA={d['total_ma_2027']} change={d['change_lr_pct']}%")

# ── 6. Customer Behaviour ─────────────────────────────────────────────────────
st, d = get("/api/bi/customers/behaviour")
expect(st==200, "customer behaviour status")
expect("retention_rate_pct" in d, "has retention_rate")
expect("segments" in d, "has segments")
expect("total_customers" in d, "has total_customers")
print(f"PASS /api/bi/customers/behaviour  retention={d['retention_rate_pct']}% repeat_likely={d['repeat_likely_pct']}%")

# ── 7. Risk Analysis ──────────────────────────────────────────────────────────
st, d = get("/api/bi/risk")
expect(st==200, "risk status")
expect("risks" in d, "has risks")
expect(len(d["risks"])>0, "has risk items")
expect("overall" in d, "has overall")
expect("risk_pct" in d, "has risk_pct")
for r in d["risks"]:
    expect(r["severity"] in ("High","Medium","Low"), f"severity valid: {r['severity']}")
print(f"PASS /api/bi/risk  overall={d['overall']} score={d['risk_pct']}% items={len(d['risks'])}")

# ── 8. AI Recommendations ────────────────────────────────────────────────────
st, d = get("/api/bi/recommendations")
expect(st==200, "recommendations status")
expect(len(d)>=8, f"expected >=8 recs, got {len(d)}")
priorities = set(r["priority"] for r in d)
expect(priorities.issubset({"High","Medium","Low"}), "priorities valid")
for r in d:
    expect("reason" in r, f"rec {r.get('id')} has reason")
    expect("action" in r, f"rec {r.get('id')} has action")
print(f"PASS /api/bi/recommendations  count={len(d)} priorities={sorted(priorities)}")

# ── 9. Priority filter ────────────────────────────────────────────────────────
st, d = get("/api/bi/recommendations?priority=High")
expect(all(r["priority"]=="High" for r in d), "priority filter works")
print(f"PASS /api/bi/recommendations?priority=High  count={len(d)}")

# ── 10. BI Dashboard HTML served ─────────────────────────────────────────────
r = urllib.request.urlopen(BASE+"/bi_dashboard.html", timeout=5)
html = r.read().decode("utf-8","replace")
expect("RetailPulse BI" in html, "BI dashboard title")
expect("loadForecast" in html, "has loadForecast JS")
expect("loadRisk" in html, "has loadRisk JS")
expect("loadRecs" in html, "has loadRecs JS")
expect("disclaimer" in html, "has disclaimer")
print(f"PASS /bi_dashboard.html  size={len(html)} bytes")

# ── 11. All original analytics endpoints still work ──────────────────────────
for ep in ["/api/dashboard","/api/sales","/api/products","/api/categories",
           "/api/cities","/api/monthly","/api/customers","/api/payments",
           "/api/orders","/api/ratings","/api/findings"]:
    get(ep)
print("PASS All 11 original analytics endpoints still respond")

print()
print("=" * 55)
print("  ALL BI INTEGRATION TESTS PASSED")
print("=" * 55)
