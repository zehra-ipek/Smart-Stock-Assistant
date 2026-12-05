import pytest
from app import create_app
from config import TestConfig


@pytest.fixture
def client():
    app = create_app(TestConfig, use_memory=True)
    with app.test_client() as c:
        yield c


def login(client, email, password="1234"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_role_based_access_control(client):
    # Giriş yapmadan erişim engellenmeli
    res = client.get("/api/products")
    assert res.status_code == 401

    # Kasiyer ürün ekleyememeli ama satış yapabilmeli
    login(client, "cashier@stokito.local")
    res_add = client.post("/api/products", json={"sku": "X1", "name": "Test", "stock": 5, "selling_price": 10, "purchase_price": 5})
    assert res_add.status_code == 403

    res_sale = client.post("/api/sales", json={"items": [{"product_id": 1, "quantity": 2}]})
    assert res_sale.status_code == 201


def test_sale_triggers_low_stock_observer_and_forecast(client):
    login(client, "owner@stokito.local")
    # PRD-001 başlangıç stoku 12, limit 5. 8 adet satılınca stok 4'e düşer -> düşük stok uyarısı tetiklenir.
    res = client.post("/api/sales", json={"items": [{"product_id": 1, "quantity": 8}]})
    assert res.status_code == 201

    dash = client.get("/api/dashboard").get_json()
    alert_product_ids = [a["product_id"] for a in dash["alerts"]]
    assert 1 in alert_product_ids

    forecast = client.get("/api/products/1/forecast").get_json()
    assert forecast["current_stock"] == 4
    assert forecast["suggested_qty"] == 21  # TARGET_GAP: 25 - 4


def test_supplier_order_lifecycle_partial_and_received(client):
    login(client, "owner@stokito.local")
    # 1. Taslak oluştur (DRAFT)
    create_res = client.post(
        "/api/orders",
        json={"supplier_id": 3, "notes": "Acil sevkiyat", "items": [{"product_id": 2, "ordered_qty": 10}]},
    )
    assert create_res.status_code == 201
    order_id = create_res.get_json()["order"]["id"]
    assert create_res.get_json()["order"]["status"] == "DRAFT"

    # Taslak doğrudan teslim alınamaz
    bad_rec = client.post(f"/api/orders/{order_id}/receive", json={"deliveries": [{"product_id": 2, "received_now": 5}]})
    assert bad_rec.status_code == 400

    # 2. Gönderildi (SENT)
    sent_res = client.post(f"/api/orders/{order_id}/send")
    assert sent_res.get_json()["order"]["status"] == "SENT"

    # 3. Kısmi teslimat (PARTIAL) -> PRD-002 stoku 4 + 4 = 8
    part_res = client.post(f"/api/orders/{order_id}/receive", json={"deliveries": [{"product_id": 2, "received_now": 4}]})
    assert part_res.get_json()["order"]["status"] == "PARTIAL"

    # 4. Kalan 6 adet teslimat (RECEIVED) -> PRD-002 stoku 8 + 6 = 14
    full_res = client.post(f"/api/orders/{order_id}/receive", json={"deliveries": [{"product_id": 2, "received_now": 6}]})
    assert full_res.get_json()["order"]["status"] == "RECEIVED"

    products = client.get("/api/products").get_json()["products"]
    prd2 = next(p for p in products if p["id"] == 2)
    assert prd2["stock"] == 14
