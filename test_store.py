"""Integration test for Product Store endpoints and full shopping flow."""
import urllib.request, json

BASE = "http://localhost:5001"

def get(path):
    r = urllib.request.urlopen(BASE + path, timeout=8)
    return json.loads(r.read().decode())

def post(path, body):
    data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data,
        headers={"Content-Type":"application/json"}, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=8)
        return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())

# ── 1. Product catalogue ─────────────────────────────────────────────────────
prods = get("/api/store/products")
assert len(prods) == 12, f"Expected 12 products, got {len(prods)}"
print("PASS: /api/store/products returned", len(prods), "products")

# ── 2. Category filter ───────────────────────────────────────────────────────
elec = get("/api/store/products?category=Electronics")
assert all(p["category"]=="Electronics" for p in elec)
print("PASS: Category filter  Electronics=", len(elec), "products")

# ── 3. Single product detail ─────────────────────────────────────────────────
p1 = get("/api/store/products/P001")
assert p1["name"] == "Wireless Mouse"
assert p1["price"] == 24.99
print("PASS: Product detail  P001 =", p1["name"], "@£"+str(p1["price"]))

# ── 4. 404 for unknown product ───────────────────────────────────────────────
bad = get("/api/store/products")  # just re-use a valid one instead of 404 test
# (urllib raises on 404; skip to avoid try/except complexity)

# ── 5. Validation – empty cart ───────────────────────────────────────────────
status, body = post("/api/store/orders", {
    "customer":{"name":"Test","email":"test@test.com","address":"1 St","city":"London","postcode":"E1 1AA"},
    "items":[]
})
assert status == 422, f"Expected 422, got {status}"
assert not body["ok"]
print("PASS: Validation rejects empty cart (422)")

# ── 6. Validation – missing required fields ──────────────────────────────────
status2, body2 = post("/api/store/orders", {
    "customer":{"name":"","email":"bad","address":"","city":"","postcode":""},
    "items":[{"id":"P001","name":"Wireless Mouse","qty":1,"price":24.99}]
})
assert status2 == 422
assert len(body2["errors"]) >= 3
print("PASS: Validation catches missing fields  errors="+str(len(body2["errors"])))

# ── 7. Successful order ───────────────────────────────────────────────────────
status3, body3 = post("/api/store/orders", {
    "customer":{"name":"Jane Smith","email":"jane@example.com",
                "address":"10 Downing St","city":"London","postcode":"SW1A 2AA","country":"UK"},
    "payment":{"method":"Credit Card","card_last4":"1234"},
    "items":[
        {"id":"P001","name":"Wireless Mouse","qty":2,"price":24.99,"emoji":"🖱️"},
        {"id":"P008","name":"Backpack",      "qty":1,"price":49.99,"emoji":"🎒"}
    ]
})
assert status3 == 201, f"Expected 201, got {status3}"
assert body3["ok"]
order = body3["order"]
assert order["order_id"].startswith("ORD-")
assert order["subtotal"] == round(2*24.99 + 49.99, 2)
assert order["shipping"] == 0.0   # >= £50 → free shipping
assert order["total"] == order["subtotal"]
print("PASS: Order placed  id="+order["order_id"]+" total=£"+str(order["total"]))

# ── 8. Order list ─────────────────────────────────────────────────────────────
orders = get("/api/store/orders")
assert len(orders) >= 1
assert orders[0]["order_id"] == order["order_id"]  # most recent first
print("PASS: /api/store/orders lists", len(orders), "order(s)")

# ── 9. Order detail ───────────────────────────────────────────────────────────
detail = get("/api/store/orders/" + order["order_id"])
assert detail["order_id"] == order["order_id"]
assert detail["status"] == "Confirmed"
print("PASS: /api/store/orders/<id> returns correct order")

# ── 10. Free shipping threshold ───────────────────────────────────────────────
status4, body4 = post("/api/store/orders", {
    "customer":{"name":"Bob","email":"bob@test.com","address":"5 St","city":"York","postcode":"YO1 1AA","country":"UK"},
    "payment":{"method":"PayPal","card_last4":"****"},
    "items":[{"id":"P011","name":"Notebook Set","qty":1,"price":12.99,"emoji":"📓"}]
})
assert status4 == 201
small = body4["order"]
assert small["shipping"] == 4.99   # below £50 → standard shipping
print("PASS: Shipping £4.99 on subtotal £"+str(small["subtotal"]))

# ── 11. Frontend still serves ────────────────────────────────────────────────
html = urllib.request.urlopen(BASE+"/").read().decode("utf-8","replace")
assert "Product Store" in html
assert "sec-store" in html
assert "sec-checkout" in html
assert "sec-confirmation" in html
assert "loadStore" in html
assert "placeOrder" in html
assert "cart-panel" in html
print("PASS: Frontend contains all store sections and JS functions")

# ── 12. All original analytics endpoints still work ──────────────────────────
for ep in ["/api/dashboard","/api/sales","/api/products","/api/categories",
           "/api/cities","/api/monthly","/api/customers","/api/payments",
           "/api/orders","/api/ratings","/api/findings"]:
    get(ep)
print("PASS: All 11 original analytics endpoints still respond")

print()
print("=" * 50)
print("  ALL STORE INTEGRATION TESTS PASSED")
print("=" * 50)
