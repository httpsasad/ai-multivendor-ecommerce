"""DukaanAgent demo endpoints — honest-label tests.

These tests assert the demo's honesty as well as its behaviour:
listing generation must say "heuristic-demo", the courier slip must say
DEMO, and the risk score must be the documented rule-based one.
"""

import io

from backend.tests.conftest import auth_headers, login


def _seller_headers(client):
    return auth_headers(login(client, "seller@demo.com", "Seller123!"))


# --- (a) listing generation -------------------------------------------------

def test_listing_generate_from_hint_only(client):
    resp = client.post("/api/dukaanagent/listing/generate",
                       data={"hint": "ladies lawn kurti medium"})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["generation_mode"] == "heuristic-demo"
    assert data["ai_provider"] is None
    assert data["category_guess"] == "Fashion"
    assert "kurti" in data["title_en"].lower()
    assert data["description_roman_urdu"]
    assert data["suggested_price"] > 0
    assert data["currency"] == "PKR"
    assert data["price_basis"]


def test_listing_generate_with_photo(client):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (20, 10), color="red").save(buf, format="PNG")
    resp = client.post(
        "/api/dukaanagent/listing/generate",
        data={"hint": "running sneakers"},
        files={"image": ("sneakers.png", buf.getvalue(), "image/png")},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["generation_mode"] == "heuristic-demo"
    assert data["image"]["provided"] is True
    assert data["image"]["width"] == 20
    assert data["image"]["height"] == 10
    assert data["category_guess"] == "Sports"


def test_listing_generate_rejects_big_photo(client):
    big = b"x" * (5 * 1024 * 1024 + 1)
    resp = client.post("/api/dukaanagent/listing/generate",
                       data={"hint": "kurti"},
                       files={"image": ("big.jpg", big, "image/jpeg")})
    assert resp.status_code == 400


# --- (b) Roman Urdu sales-agent chat ----------------------------------------

def test_chat_greeting_is_roman_urdu(client):
    resp = client.post("/api/dukaanagent/chat",
                       json={"message": "salam", "session_id": "t1"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["intent"] == "greeting"
    assert "Assalam" in resp.json()["reply"] or "Walaikum" in resp.json()["reply"]


def test_chat_price_answers_from_real_inventory(client):
    resp = client.post("/api/dukaanagent/chat",
                       json={"message": "Wireless Headphones ki price kya hai?",
                             "session_id": "t2"})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["intent"] == "price"
    assert data["product_id"] == 1
    assert data["product"]["price"] == 79.99  # real seeded price, never invented
    assert "80" in data["reply"]  # price quoted as Rs 80 (rounded for chat)


def test_chat_cod_question(client):
    resp = client.post("/api/dukaanagent/chat",
                       json={"message": "Smart Watch par COD available hai?",
                             "session_id": "t3"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["intent"] == "cod"
    assert "COD" in resp.json()["reply"]


def test_chat_unknown_product_falls_back_politely(client):
    resp = client.post("/api/dukaanagent/chat",
                       json={"message": "mars rover ki price?", "session_id": "t4"})
    assert resp.status_code == 200, resp.text
    assert resp.json()["intent"] == "unknown_product"
    assert resp.json()["product_id"] is None


# --- (c) COD risk ------------------------------------------------------------

def test_cod_risk_green_for_returning_lahore_customer(client):
    resp = client.post("/api/dukaanagent/cod-risk", json={
        "phone": "03001234567", "city": "Lahore",
        "address": "House 12, Street 5, Gulberg III, Lahore",
        "order_value": 1500, "quantity": 1,
        "is_new_number": False, "prior_orders": 3})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["level"] == "green"
    assert data["score"] < 35
    assert data["model"] == "rule-based-demo"


def test_cod_risk_red_for_new_number_high_value_unknown_city(client):
    resp = client.post("/api/dukaanagent/cod-risk", json={
        "phone": "03009998888", "city": "Khuzdar",
        "address": "main bazaar",
        "order_value": 9000, "quantity": 3,
        "is_new_number": True, "prior_orders": 0})
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["level"] == "red"
    assert data["score"] >= 65
    assert data["reasons"]


# --- (d) COD confirm: real order + assessment + DEMO slip --------------------

def test_cod_confirm_creates_order_and_demo_slip(client):
    before = client.get("/api/products/9").json()["stock"]  # Cotton T-Shirt
    resp = client.post("/api/dukaanagent/cod/confirm", json={
        "product_id": 9, "quantity": 1,
        "customer_name": "Test Buyer", "phone": "03001112233",
        "city": "Lahore", "address": "House 1, Street 2, Model Town, Lahore"})
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["order"]["payment_method"] == "cod"
    assert data["order"]["payment_status"] == "unpaid"
    assert data["order"]["status"] == "pending"
    assert data["order"]["order_number"].startswith("DA-")
    assert data["risk"]["level"] in ("green", "amber", "red")
    slip = data["courier_slip"]
    assert slip["tracking_number"].startswith("TRX-DEMO-")
    assert "DEMO" in slip["status"]
    assert "agent_message" in data
    after = client.get("/api/products/9").json()["stock"]
    assert after == before - 1


def test_cod_confirm_red_order_is_flagged_for_review(client):
    resp = client.post("/api/dukaanagent/cod/confirm", json={
        "product_id": 23, "quantity": 3,  # Vitamin C Face Serum
        "customer_name": "Risky Buyer", "phone": "03009998888",
        "city": "Khuzdar", "address": "bazaar",
        "is_new_number": True, "prior_orders": 0})
    assert resp.status_code == 201, resp.text
    assert resp.json()["hold_for_review"] is True
    assert resp.json()["risk"]["level"] == "red"


def test_cod_confirm_rejects_unknown_product(client):
    resp = client.post("/api/dukaanagent/cod/confirm", json={
        "product_id": 9999, "quantity": 1,
        "customer_name": "X", "phone": "03001112233",
        "city": "Lahore", "address": "House 1, Street 2, Lahore"})
    assert resp.status_code == 404


# --- seed + dashboard ---------------------------------------------------------

def test_seed_pakistani_is_idempotent(client):
    headers = _seller_headers(client)
    r1 = client.post("/api/dukaanagent/seed-pakistani", headers=headers)
    assert r1.status_code == 200, r1.text
    assert len(r1.json()) == 12
    assert all(p["price"] >= 699 for p in r1.json())  # PKR prices
    r2 = client.post("/api/dukaanagent/seed-pakistani", headers=headers)
    assert r2.status_code == 200
    assert r2.json() == []  # second call creates nothing
    demo = client.get("/api/dukaanagent/demo-products")
    assert len(demo.json()) == 12


def test_seed_pakistani_requires_seller(client):
    token = login(client, "customer@demo.com", "Customer123!")
    resp = client.post("/api/dukaanagent/seed-pakistani",
                       headers=auth_headers(token))
    assert resp.status_code == 403


def _admin_headers(client):
    return auth_headers(login(client, "admin@demo.com", "Admin123!"))


def test_dashboard_requires_auth_and_reports_estimates(client):
    assert client.get("/api/dukaanagent/dashboard").status_code == 401
    # Create one COD order first (green risk, Lahore).
    client.post("/api/dukaanagent/cod/confirm", json={
        "product_id": 9, "quantity": 2,
        "customer_name": "Dash Buyer", "phone": "03001112233",
        "city": "Lahore", "address": "House 1, Street 2, Model Town, Lahore",
        "is_new_number": False, "prior_orders": 2})
    # Admin sees all DukaanAgent orders (seller view is scoped to own shops).
    resp = client.get("/api/dukaanagent/dashboard", headers=_admin_headers(client))
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["total_orders"] >= 1
    assert data["cod_orders"] >= 1
    assert data["revenue"] > 0
    assert data["estimated_margin"] == round(data["revenue"] * 0.20, 2)
    assert "ESTIMATE" in data["margin_note"]
    assert "returns_prevented_estimate" in data
    assert set(data["risk_breakdown"]) == {"green", "amber", "red"}
    assert data["recent_orders"]


def test_dukaanagent_info_labels(client):
    resp = client.get("/api/dukaanagent")
    assert resp.status_code == 200
    assert resp.json()["generation_mode"] == "heuristic-demo"
