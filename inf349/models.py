import os
import click
from flask.cli import with_appcontext
from peewee import *
from playhouse.postgres_ext import PostgresqlExtDatabase

# Connexion PostgreSQL via variables d’environnement
database = PostgresqlExtDatabase(
    os.environ.get("DB_NAME"),
    user=os.environ.get("DB_USER"),
    password=os.environ.get("DB_PASSWORD"),
    host=os.environ.get("DB_HOST"),
    port=int(os.environ.get("DB_PORT", 5432))
)

class BaseModel(Model):
    class Meta:
        database = database

class Product(BaseModel):
    id = IntegerField(primary_key=True)
    name = CharField(null=False)
    description = CharField()
    price = FloatField()
    weight = IntegerField()
    image = CharField()
    in_stock = BooleanField()

class Order(BaseModel):
    id = AutoField()
    email = CharField(null=True)
    shipping_information = TextField(null=True)
    paid = BooleanField(default=False)
    transaction = TextField(null=True)
    credit_card_info = TextField(null=True)
    is_paying = BooleanField(default=False) 
    # CHAMPS :
    total_price_tax = FloatField(null=True)
    shipping_price = FloatField(null=True) 


class OrderProduct(BaseModel):
    order = ForeignKeyField(Order, backref='order_products')
    product = ForeignKeyField(Product)
    quantity = IntegerField()

# Commande Flask pour initier les tables
@click.command("init-db")
@with_appcontext
def init_db_command():
    database.connect()
    database.create_tables([Product, Order, OrderProduct])  # Ajout de OrderProduct
    print('Tables créées avec succès :', database.get_tables())
    click.echo("Initialized the database.")
    database.close()

def init_app(app):
    app.cli.add_command(init_db_command)