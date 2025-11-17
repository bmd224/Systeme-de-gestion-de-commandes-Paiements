import os
import tempfile

import pytest
from peewee import SqliteDatabase

from inf349 import create_app
from inf349.models import Product, Order, OrderProduct

# Utilisation d'une base SQLite en mémoire
test_db = SqliteDatabase(':memory:')

@pytest.fixture
def app():
    os.environ['FLASK_ENV'] = 'testing'
    
    app = create_app({"TESTING": True})

    # Remplacer la base par SQLite temporaire pour les tests
    for model in [Product, Order, OrderProduct]:
        model._meta.database = test_db

    test_db.connect()
    test_db.create_tables([Product, Order, OrderProduct])

    # Ajouter des données fictives pour les tests
    product1 = Product.create(
        id=1,
        name="Test Product 1",
        description="Description 1",
        price=10.0,
        weight=100,
        image="img1.jpg",
        in_stock=True
    )
    product2 = Product.create(
        id=2,
        name="Test Product 2",
        description="Description 2",
        price=20.0,
        weight=200,
        image="img2.jpg",
        in_stock=True
    )

    order = Order.create(email="jgnault@uqac.ca", paid=False)
    OrderProduct.create(order=order, product=product1, quantity=2)
    OrderProduct.create(order=order, product=product2, quantity=1)

    yield app

    test_db.drop_tables([Product, Order, OrderProduct])
    test_db.close()


@pytest.fixture
def client(app):
    return app.test_client()