import pytest
from inf349 import create_app
from inf349.models import Product, Order, OrderProduct
from inf349.models import database

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        with app.app_context():
            database.create_tables([Product, Order], safe=True)
        yield client

def test_get_products(client):
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert "products" in data
    assert isinstance(data["products"], list)

def test_create_order(client):
    order_data = {
        "products": [
            {"id": 1, "quantity": 2},
            {"id": 2, "quantity": 3}
        ]
    }
    response = client.post('/order', json=order_data)

    assert response.status_code == 302
    assert "/order/" in response.headers["Location"]

def test_create_order_invalid_product(client):
    order_data = {"product": {"id": 999, "quantity": 2}}  # Ceci est un ID inexistant
    response = client.post('/order', json=order_data)
    
    assert response.status_code == 422
    assert response.get_json()["errors"]["product"]["name"] == "Le produit avec ID 999 n'existe pas"
def test_update_order(client):
    # Création d'une commande avec un produit existant (par exemple ID 1)
    order = Order.create()
    OrderProduct.create(order=order, product=Product.get_by_id(1), quantity=1)

    update_data = {
        "order": {
            "email": "test@example.com",
            "shipping_information": {
                "country": "Canada",
                "address": "123 rue Test",
                "postal_code": "H3A 1B1",
                "city": "Montréal",
                "province": "QC"
            }
        }
    }
    response = client.put(f'/order/{order.id}', json=update_data)

    assert response.status_code == 200
    data = response.get_json()
    assert data["order"]["email"] == "test@example.com"
    assert data["order"]["shipping_information"]["city"] == "Montréal"

def test_update_order_missing_fields(client):
    order = Order.create()
    OrderProduct.create(order=order, product=Product.get_by_id(2), quantity=1)

    update_data = {"order": {"email": "test@example.com"}}  # shipping_information manquant
    response = client.put(f'/order/{order.id}', json=update_data)

    assert response.status_code == 422
    assert "Les informations de livraison sont obligatoires" in response.get_json()["message"]