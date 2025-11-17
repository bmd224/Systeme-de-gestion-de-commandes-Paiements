from inf349.models import Order,Product
def test_product(client):
    response = client.get('/')
    assert response.status_code == 200
    data = response.get_json()
    assert len(data['products']) > 0  

def test_create_order(client):
    product_data = {
        "product": {
            "id": 1, 
            "quantity": 2
        }
    }
    response = client.post('/order', json=product_data)
    assert response.status_code == 302 
    location = response.headers.get('Location')
    assert location is not None

def test_get_order(client):
    assert Order.select().count() >= 1
    order_id = 1  
    response = client.get(f"/order/{order_id}")
    assert response.status_code == 200
    data = response.get_json()
    assert 'order' in data
    assert data['order']['id'] == order_id
def test_update_order_shipping_info(client):
    order_id = 1
    update_data = {
        "order": {
            "email": "jgnault@uqac.ca",
            "shipping_information": {
                "country": "Canada",
                "address": "201, rue Président-Kennedy",
                "postal_code": "G7X 3Y7",
                "city": "Chicoutimi",
                "province": "QC"
            }
        }
    }
    response = client.put(f'/order/{order_id}', json=update_data)
    assert response.status_code == 200
    data = response.get_json()
    assert data['order']['email'] == "jgnault@uqac.ca"
    assert data['order']['shipping_information']['country'] == "Canada"
    payment_data = {
    "order": {
        "email": "jgnault@uqac.ca",
        "shipping_information": {  
            "country": "Canada",
            "address": "201, rue Président-Kennedy",
            "postal_code": "G7X 3Y7",
            "city": "Chicoutimi",
            "province": "QC"
        },
        "credit_card": {
            "name": "John Doe",
            "number": "4242 4242 4242 4242",
            "expiration_year": 2024,
            "cvv": "123",
            "expiration_month": 9
        }
    }
}

    response = client.put(f'/order/{order_id}', json=payment_data)
    print(" Réponse après tentative de paiement :", response.get_json())

    assert response.status_code == 200
    payment_info = response.get_json()

    assert 'transaction' in payment_info['order']

    
