from uuid import uuid4, UUID
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload
from app.models.order import Order
from fastapi.testclient import TestClient


def test_create_order(authenticated_client: TestClient,
                      admin_client: TestClient) -> None:
    product_response = admin_client.post("/products", json={
        "name": "Keyboard",
        "description": "Mechanical keyboard",
        "category": "Accessories",
        "price": 89.99,
        "stock_quantity": 10,
    })

    assert product_response.status_code == 201

    product = product_response.json()   

    response = authenticated_client.post("/orders", json={
        "customer_name": "Firdevs",
        "items" : [{
            "product_id": product["product_id"],
            "product_name": product["name"],
            "quantity": 2,
            "price": product["price"],
        }],
    })

    assert response.status_code == 201

    data = response.json()

    assert data["customer_name"] == "Firdevs"
    assert data["total_amount"] == "179.98"
    assert data["status"] == "PENDING"

    inventory_response = admin_client.get(f"/inventory/{product['product_id']}")

    assert inventory_response.status_code == 200
    assert inventory_response.json()["stock_quantity"] == 8



def test_create_order_with_missing_product_returns_404(authenticated_client: TestClient,
                                                       admin_client: TestClient) -> None:
    response = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "Firdevs",
            "items": [
                {
                    "product_id": str(uuid4()),
                    "product_name": "Keyboard",
                    "quantity": 1,
                    "price": 89.99,
                }
            ],
        },
    )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]



def test_create_order_with_insufficient_stock_returns_409(authenticated_client: TestClient,
                                                          admin_client: TestClient) -> None:
    product_response = admin_client.post(
        "/products",
        json={
            "name": "Keyboard",
            "description": "Mechanical keyboard",
            "category": "Accessories",
            "price": 89.99,
            "stock_quantity": 1,
        },
    )

    assert product_response.status_code == 201
    product = product_response.json()

    response = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "Firdevs",
            "items": [
                {
                    "product_id": product["product_id"],
                    "product_name": product["name"],
                    "quantity": 2,
                    "price": product["price"],
                }
            ],
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Insufficient stock for Keyboard"


def test_create_order_with_inactive_product_returns_400(authenticated_client: TestClient,
                                                        admin_client: TestClient) -> None:
    product_response = admin_client.post(
        "/products",
        json={
            "name": "Keyboard",
            "description": "Mechanical keyboard",
            "category": "Accessories",
            "price": 89.99,
            "stock_quantity": 10,
        },
    )

    assert product_response.status_code == 201
    product = product_response.json()

    update_response = admin_client.put(f"/products/{product['product_id']}", json={"is_active": False})

    assert update_response.status_code == 200
    assert update_response.json()["is_active"] is False

    
    response = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "Firdevs",
            "items": [
                {
                    "product_id": product["product_id"],
                    "product_name": product["name"],
                    "quantity": 1,
                    "price": product["price"],
                }
            ],
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Product Keyboard is not active"



def test_list_orders_returns_persisted_orders(authenticated_client: TestClient,
                                              admin_client: TestClient) -> None:
    product_response = admin_client.post("/products", json={
            "name": "Mouse",
            "description": "Wireless Mouse",
            "category": "Accessories",
            "price": 49.99,
            "stock_quantity": 5,
    })

    assert product_response.status_code == 201
    product = product_response.json()

    create_response = authenticated_client.post("/orders",json={
        "customer_name": "Firdevs",
        "items": [
            {
                "product_id": product["product_id"],
                "product_name": product["name"],
                "quantity": 1,
                "price": product["price"],
            }
        ],
    })

    assert create_response.status_code == 201
    created_order = create_response.json()

    response = authenticated_client.get("/orders")

    assert response.status_code == 200

    orders = response.json()

    assert len(orders) == 1
    assert orders[0]["order_id"] == created_order["order_id"]
    assert orders[0]["customer_name"] == "Firdevs"
    assert orders[0]["items"][0]["product_id"] == product["product_id"]


def test_get_order_returns_persisted_order(authenticated_client: TestClient,
                                           admin_client: TestClient) -> None:
    product_response = admin_client.post(
        "/products",
        json={
            "name": "Monitor",
            "description": "27-inch monitor",
            "category": "Electronics",
            "price": 299.99,
            "stock_quantity": 3,
        },
    )

    assert product_response.status_code == 201
    product = product_response.json()

    create_response = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "Firdevs",
            "items": [
                {
                    "product_id": product["product_id"],
                    "product_name": product["name"],
                    "quantity": 1,
                    "price": product["price"],
                }
            ],
        },
    )

    assert create_response.status_code == 201
    created_order = create_response.json()

    response = authenticated_client.get(f"/orders/{created_order['order_id']}")

    assert response.status_code == 200

    order = response.json()

    assert order["order_id"] == created_order["order_id"]
    assert order["customer_name"] == "Firdevs"
    assert order["total_amount"] == "299.99"
    assert order["items"][0]["product_name"] == "Monitor"


def test_get_missing_order_returns_404(authenticated_client: TestClient,
                                       admin_client: TestClient) -> None:
    response = authenticated_client.get(f"/orders/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"


def test_created_order_and_items_are_persisted(
    admin_client: TestClient,
    authenticated_client: TestClient,
    db_session: Session) -> None:

    product_response = admin_client.post(
        "/products",
        json={
            "name": "Persistence Mouse",
            "description": "Order persistence test product",
            "category": "Accessories",
            "price": "59.99",
            "stock_quantity": 4,
        },
    )

    assert product_response.status_code == 201
    product = product_response.json()

    order_response = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "Firdevs",
            "items": [
                {
                    "product_id": product["product_id"],
                    "product_name": product["name"],
                    "quantity": 2,
                    "price": product["price"],
                }
            ],
        },
    )

    assert order_response.status_code == 201

    order_id = UUID(order_response.json()["order_id"])

    persisted_order = (
        db_session.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.order_id == order_id)
        )
        .scalar_one_or_none()
    )

    assert persisted_order is not None
    assert persisted_order.customer_name == "Firdevs"
    assert persisted_order.total_amount == Decimal("119.98")
    assert len(persisted_order.items) == 1

    persisted_item = persisted_order.items[0]

    assert persisted_item.product_id == UUID(product["product_id"])
    assert persisted_item.product_name == "Persistence Mouse"
    assert persisted_item.quantity == 2
    assert persisted_item.price == Decimal("59.99")


def test_order_is_visible_to_owner_and_admin_only(
    admin_client: TestClient,
    authenticated_client: TestClient,
) -> None:
    product = admin_client.post(
        "/products",
        json={
            "name": "Keyboard",
            "description": "Product for the order ownership test",
            "category": "Accessories",
            "price": "89.99",
            "stock_quantity": 5,
        },
    )
    assert product.status_code == 201

    created = authenticated_client.post(
        "/orders",
        json={
            "customer_name": "First Customer",
            "items": [
                {
                    "product_id": product.json()["product_id"],
                    "product_name": product.json()["name"],
                    "quantity": 1,
                    "price": product.json()["price"],
                }
            ],
        },
    )
    assert created.status_code == 201
    order_id = created.json()["order_id"]
    order_path = f"/orders/{order_id}"

    credentials = {
        "email": "second-customer@example.com",
        "password": "password123",
    }
    registration = authenticated_client.post(
        "/users",
        json={**credentials, "username": "second_customer"},
    )
    assert registration.status_code == 201

    login = authenticated_client.post("/auth/login", json=credentials)
    assert login.status_code == 200
    second_token = login.json()["access_token"]
    second_headers = {"Authorization": f"Bearer {second_token}"}

    assert authenticated_client.get(order_path).status_code == 200

    second_list = authenticated_client.get("/orders", headers=second_headers)
    assert second_list.status_code == 200
    assert second_list.json() == []
    assert (
        authenticated_client.get(order_path, headers=second_headers).status_code
        == 404
    )

    assert admin_client.get(order_path).status_code == 200
    admin_list = admin_client.get("/orders")
    assert admin_list.status_code == 200
    assert order_id in {order["order_id"] for order in admin_list.json()}