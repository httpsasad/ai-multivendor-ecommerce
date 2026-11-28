from backend.tests.conftest import auth_headers, login


def test_health(client):
    assert client.get("/health").status_code == 200


def test_register_and_login(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "newuser@example.com", "password": "Password123!", "full_name": "New User"},
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["email"] == "newuser@example.com"
    assert resp.json()["role"] == "customer"
    token = login(client, "newuser@example.com", "Password123!")
    assert token
    me = client.get("/api/auth/me", headers=auth_headers(token))
    assert me.status_code == 200
    assert me.json()["email"] == "newuser@example.com"


def test_login_wrong_password_fails(client):
    resp = client.post(
        "/api/auth/login", json={"email": "customer@demo.com", "password": "WrongPass123!"}
    )
    assert resp.status_code == 401


def test_login_form_data(client):
    resp = client.post(
        "/api/auth/login",
        data={"username": "customer@demo.com", "password": "Customer123!"},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["access_token"]


def test_list_products(client):
    resp = client.get("/api/products")
    assert resp.status_code == 200
    assert len(resp.json()) == 24


def test_search_and_filter_products(client):
    resp = client.get("/api/products", params={"search": "Headphones"})
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["name"] == "Wireless Headphones"

    resp = client.get("/api/products", params={"min_price": 100, "max_price": 130})
    assert resp.status_code == 200
    assert all(100 <= p["price"] <= 130 for p in resp.json())
    assert len(resp.json()) >= 1

    resp = client.get("/api/products", params={"sort": "price_asc"})
    prices = [p["price"] for p in resp.json()]
    assert prices == sorted(prices)

    resp = client.get("/api/products", params={"category_id": 1})
    assert resp.status_code == 200
    assert all(p["category_id"] == 1 for p in resp.json())


def test_create_product_as_seller(client):
    token = login(client, "seller@demo.com", "Seller123!")
    resp = client.post(
        "/api/products",
        json={
            "name": "Test Gadget",
            "description": "A test gadget",
            "price": 49.99,
            "stock": 10,
            "category_id": 1,
        },
        headers=auth_headers(token),
    )
    assert resp.status_code == 201, resp.text
    assert resp.json()["name"] == "Test Gadget"
    assert resp.json()["shop_id"] is not None


def test_create_product_forbidden_as_customer(client):
    token = login(client, "customer@demo.com", "Customer123!")
    resp = client.post(
        "/api/products",
        json={"name": "Nope", "description": "x", "price": 9.99, "stock": 1, "category_id": 1},
        headers=auth_headers(token),
    )
    assert resp.status_code == 403


def test_cart_add_and_update(client):
    token = login(client, "customer@demo.com", "Customer123!")
    headers = auth_headers(token)
    resp = client.post("/api/cart", json={"product_id": 1, "quantity": 2}, headers=headers)
    assert resp.status_code == 201, resp.text
    item_id = resp.json()["id"]
    assert resp.json()["quantity"] == 2

    resp = client.put(f"/api/cart/{item_id}", json={"quantity": 3}, headers=headers)
    assert resp.status_code == 200
    assert resp.json()["quantity"] == 3

    resp = client.get("/api/cart", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["quantity"] == 3


def test_order_creation_decrements_stock(client):
    token = login(client, "customer@demo.com", "Customer123!")
    headers = auth_headers(token)
    before = client.get("/api/products/1").json()["stock"]
    client.post("/api/cart", json={"product_id": 1, "quantity": 2}, headers=headers)
    resp = client.post(
        "/api/orders",
        json={"shipping_address": "123 Test Street", "payment_method": "card"},
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["order_number"]
    assert data["payment_status"] == "paid"
    assert data["total_amount"] == round(79.99 * 2, 2)
    after = client.get("/api/products/1").json()["stock"]
    assert after == before - 2
    # Cart is cleared after ordering
    assert client.get("/api/cart", headers=headers).json() == []


def test_order_tracking(client):
    token = login(client, "customer@demo.com", "Customer123!")
    headers = auth_headers(token)
    client.post("/api/cart", json={"product_id": 2, "quantity": 1}, headers=headers)
    order = client.post(
        "/api/orders",
        json={"shipping_address": "123 Test Street", "payment_method": "card"},
        headers=headers,
    ).json()
    resp = client.get(f"/api/orders/{order['id']}/tracking", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["status"] in ("pending", "paid", "processing", "shipped", "delivered", "cancelled")
    assert isinstance(resp.json()["timeline"], list)
    assert len(resp.json()["timeline"]) >= 1


def test_recommendations_endpoint(client):
    resp = client.get("/api/ml/recommendations", params={"product_id": 1, "limit": 5})
    assert resp.status_code == 200
    items = resp.json()
    assert len(items) == 5
    assert all(p["id"] != 1 for p in items)


def test_trending_endpoint(client):
    resp = client.get("/api/ml/trending")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_price_trend_endpoint(client):
    resp = client.get("/api/ml/price-trend/1")
    assert resp.status_code == 200
    data = resp.json()
    assert "category_avg_price" in data
    assert "price_vs_avg_pct" in data
    assert "trend" in data


def test_admin_stats_forbidden_for_customer(client):
    token = login(client, "customer@demo.com", "Customer123!")
    resp = client.get("/api/admin/stats", headers=auth_headers(token))
    assert resp.status_code == 403


def test_admin_stats_ok_for_admin(client):
    token = login(client, "admin@demo.com", "Admin123!")
    resp = client.get("/api/admin/stats", headers=auth_headers(token))
    assert resp.status_code == 200
    assert resp.json()["total_products"] == 24
    assert resp.json()["total_users"] == 5


def test_categories_and_seller_dashboard(client):
    resp = client.get("/api/categories")
    assert resp.status_code == 200
    assert len(resp.json()) == 5

    token = login(client, "seller@demo.com", "Seller123!")
    resp = client.get("/api/seller/dashboard", headers=auth_headers(token))
    assert resp.status_code == 200
    assert resp.json()["total_products"] == 8
    assert "total_sales" in resp.json()
    assert "low_stock" in resp.json()
    assert "recent_orders" in resp.json()
