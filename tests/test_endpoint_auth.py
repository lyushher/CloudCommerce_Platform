import pytest
from fastapi.testclient import TestClient

RESOURCE_ID = "11111111-1111-1111-1111-111111111111"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/products"),
        ("PUT", f"/products/{RESOURCE_ID}"),
        ("DELETE", f"/products/{RESOURCE_ID}"),
        ("GET", "/inventory"),
        ("GET", f"/inventory/{RESOURCE_ID}"),
        ("PUT", f"/inventory/{RESOURCE_ID}"),
        ("POST", "/orders"),
        ("GET", "/orders"),
        ("GET", f"/orders/{RESOURCE_ID}"),
    ],
)
def test_protected_endpoint_requires_token(
    client: TestClient, method: str, path: str
) -> None:
    response = client.request(method, path)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"

def test_product_reads_are_public(
    client: TestClient, authenticated_client: TestClient
) -> None:
    created = authenticated_client.post(
        "/products",
        json={
            "name": "Public Test Product",
            "description": "Product for the public read test",
            "price": "19.99",
            "stock_quantity": 5,
            "category": "Electronics",
        },
    )
    assert created.status_code == 201
    product_id = created.json()["product_id"]

    # Both fixtures share the same client, so remove its token before reading.
    client.headers.pop("Authorization")

    listing = client.get("/products")
    assert listing.status_code == 200
    assert any(product["product_id"] == product_id for product in listing.json())

    detail = client.get(f"/products/{product_id}")
    assert detail.status_code == 200
    assert detail.json()["product_id"] == product_id