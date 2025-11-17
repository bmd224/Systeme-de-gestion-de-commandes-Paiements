import os
from datetime import datetime
from flask import Flask, request, redirect, url_for, abort , jsonify, json, send_from_directory
import requests 
from inf349.models import *
from .services import *
import redis
from rq import Queue
import os
from inf349.models import Product


def create_app(initial_config=None):
    app = Flask(__name__)
    
    # Configuration Redis
    redis_url = os.environ.get("REDIS_URL", "redis://localhost")
    r = redis.Redis.from_url(redis_url)
    init_app(app)
    r = redis.Redis(host='redis', port=6379, decode_responses=True)
    redis_conn = redis.Redis.from_url(redis_url)
    app.queue = Queue(connection=redis_conn)

    def clean_string(value):
        if isinstance(value, str):
            return value.replace("\x00", "") # pour enlever les caractères null dans le string
        return value

    @app.before_request
    def initialisation_db():
        print(" Vérification de la base de données...")
        if Product.select().count() > 0:
            print(" Produits déjà présents. Aucune action requise.")
            return
        URI_PRODUIT = "http://dimensweb.uqac.ca/~jgnault/shops/products/"
        print("Initialisation de la base de données...")
        response = requests.get(URI_PRODUIT)
        if response.status_code == 200:
            products = response.json().get('products', [])
            with database.atomic():
                for product in products:
                    try:
                        Product.get(Product.id == product["id"])
                    except Product.DoesNotExist:
                        Product.create(
                            id=product["id"],
                            name=clean_string(product["name"]),
                            in_stock=product["in_stock"],
                            description=clean_string(product["description"]),
                            price=product["price"],
                            weight=product["weight"],
                            image=clean_string(product["image"])
                        )
            print(f"{len(products)} produits enregistrés avec succès !")

    @app.route('/')
    def get_products():
        try:
            products = Product.select()
            if not products:
                return jsonify({"message": "Aucun produit disponible"}), 404

            products_data = [
                {
                    "name": product.name,
                    "id": product.id,
                    "in_stock": product.in_stock,
                    "description": product.description,
                    "price": product.price,
                    "weight": product.weight,
                    "image": product.image
                } for product in products
            ]
            return jsonify({"products": products_data})
        except Exception as e:
            print("ERREUR SERVEUR:")
            return jsonify({"error": f"Erreur lors de la récupération des produits : {str(e)}"}), 500

    @app.route('/order', methods=['POST'])
    def create_order():
        data = request.get_json()
        products_data = data.get("products")
        email = None
        if 'order' in data:
            email = data['order'].get("email")

        if not products_data and "product" in data:
            products_data = [data["product"]]

        if not products_data:
            return jsonify({"errors": {
                "product": {
                    "code": "missing-fields",
                    "name": "La création d'une commande nécessite au moins un produit"
                }
            }}), 422

        order = Order.create(email=email)
        errors = []

        for product_data in products_data:
            product_id = product_data.get("id")
            quantity = product_data.get("quantity")

            if not product_id or not quantity or quantity < 1:
                errors.append({
                    "code": "invalid-fields",
                    "name": "Chaque produit doit avoir un id et une quantité valide"
                })
                continue

            try:
                product = Product.get(Product.id == product_id)
            except Product.DoesNotExist:
                errors.append({
                    "code": "not-found",
                    "name": f"Le produit avec ID {product_id} n'existe pas"
                })
                continue

            if not product.in_stock:
                errors.append({
                    "code": "out-of-inventory",
                    "name": f"Le produit {product.name} n'est pas en stock"
                })
                continue

            OrderProduct.create(order=order, product=product, quantity=quantity)

        if errors:
            return jsonify({"errors": errors}), 422

        #return redirect(url_for("web"))
        return redirect(url_for("get_order", order_id=order.id), code=302)
    
    @app.route('/order/<int:order_id>', methods=['GET'])
    def get_order(order_id):
        try:
            order = Order.get_by_id(order_id)

            if order.is_paying:
                return jsonify({"message": "Paiement en cours"}), 202

            order_products = OrderProduct.select().where(OrderProduct.order == order)

            products_list = []
            total_price = 0
            total_weight = 0

            for op in order_products:
                product = op.product
                quantity = op.quantity
                total_price += product.price * quantity
                total_weight += product.weight * quantity

                products_list.append({
                    "id": product.id,
                    "quantity": quantity
                })

            shipping_info = json.loads(order.shipping_information) if order.shipping_information else {}
            province = shipping_info.get("province")
            total_price_tax = calculate_tax(province, total_price) if province else total_price
            shipping_price = calculate_shipping(total_weight)
            credit_card_info = json.loads(order.credit_card_info) if order.credit_card_info else {}

            transaction_info = json.loads(order.transaction) if order.transaction else {
                "success": False,
                "error": {},
                "amount_charged": total_price + shipping_price
            }

            return jsonify({
                "order": {
                    "id": order.id,
                    "shipping_information": shipping_info,
                    "email": order.email,
                    "total_price": total_price,
                    "total_price_tax": total_price_tax,
                    "paid": order.paid,
                    "products": products_list,
                    "credit_card": credit_card_info if order.paid else {},
                    "transaction": transaction_info,
                    "shipping_price": shipping_price
                }
            }), 200

        except Order.DoesNotExist:
            return jsonify({"error": "not-found", "message": "Commande introuvable"}), 404

    @app.route('/order/<int:order_id>', methods=['PUT'])
    def update_order(order_id):
        data = request.get_json()
        order = Order.get_or_none(Order.id == order_id)

        if not order:
            return jsonify({"error": "not-found", "message": "Commande n'existe pas"}), 404

        order_products = OrderProduct.select().where(OrderProduct.order == order)
        total_price = sum(op.product.price * op.quantity for op in order_products)
        total_weight = sum(op.product.weight * op.quantity for op in order_products)
        products_response = [{"id": op.product.id, "quantity": op.quantity} for op in order_products]

        if 'order' in data and 'credit_card' not in data:
            try:
                order_data = data['order']
                email = order_data.get('email')
                shipping_info = order_data.get('shipping_information', {})
                required_fields = ["country", "address", "postal_code", "city", "province"]

                if order.is_paying:
                    return '', 409

                if not email or not all(shipping_info.get(field) for field in required_fields):
                    return jsonify({"error": "missing-fields", "message": "Champs obligatoires manquants"}), 422

                if order.paid:
                    return jsonify({"error": "forbidden", "message": "Commande déjà payee, modification interdite"}), 403

                order.email = email
                order.shipping_information = json.dumps(shipping_info)
                order.save()

                total_price_tax = calculate_tax(shipping_info["province"], total_price)
                shipping_price = calculate_shipping(total_weight)

                return jsonify({
                    "order": {
                        "id": order.id,
                        "email": order.email,
                        "shipping_information": shipping_info,
                        "credit_card": {},
                        "total_price": total_price,
                        "total_price_tax": total_price_tax,
                        "transaction": json.loads(order.transaction) if order.transaction else {},
                        "paid": order.paid,
                        "products": products_response,
                        "shipping_price": shipping_price
                    }
                }), 200
            except Exception as e:
                return jsonify({"error": "server-error", "message": str(e)}), 500

        elif 'credit_card' in data and 'order' in data:
            try:
                order_data = data['order']
                credit_card_data = data['credit_card']

                email = order_data.get('email')
                shipping_info = order_data.get('shipping_information', {})
                required_shipping_fields = ["country", "address", "postal_code", "city", "province"]
                required_card_fields = ["name", "number", "expiration_year", "expiration_month", "cvv"]

                if not email or not all(shipping_info.get(field) for field in required_shipping_fields):
                    return jsonify({"error": "missing-fields", "message": "Champs de livraison ou email manquants"}), 422

                if not all(field in credit_card_data for field in required_card_fields):
                    return jsonify({"error": "missing-fields", "message": "Champs carte manquants"}), 400

                if order.paid:
                    return jsonify({"error": "already-paid", "message": "La commande a déjà été payée."}), 422

                if order.is_paying:
                    return '', 409

                order.email = email
                order.shipping_information = json.dumps(shipping_info)
                order.is_paying = True
                order.save()

                from inf349.services import process_payment
                app.queue.enqueue(process_payment, order.id, credit_card_data)

                return '', 202

            except Exception as e:
                return jsonify({"error": "server-error", "message": str(e)}), 500

        else:
            return jsonify({"error": "invalid-request", "message": "Requete invalide : donnees manquantes ou mal formees"}), 400

    @app.route('/order/<int:order_id>/shops/pay', methods=['POST'])
    def pay_order_direct(order_id):
        data = request.get_json()
        order = Order.get_or_none(Order.id == order_id)

        if not order:
            return jsonify({"error": "Commande introuvable"}), 404

        if order.paid:
            return jsonify({"error": "Commande déjà payée"}), 422

        if not order.email or not order.shipping_information:
            return jsonify({"error": "Informations client manquantes"}), 422

        if "credit_card" not in data:
            return jsonify({"error": "Carte manquante"}), 400

        credit_card = data["credit_card"]
        total_price = 0
        total_weight = 0
        order_products = OrderProduct.select().where(OrderProduct.order == order)
        for op in order_products:
            total_price += op.product.price * op.quantity
            total_weight += op.product.weight * op.quantity

        shipping_info = json.loads(order.shipping_information)
        total_price_tax = calculate_tax(shipping_info["province"], total_price)
        shipping_price = calculate_shipping(total_weight)
        amount = total_price_tax + shipping_price

        payment_data = {
            "credit_card": credit_card,
            "amount_charged": amount
        }

        try:
            response = requests.post(PAYMENT_URL, json=payment_data)
            if response.status_code == 422:
                order.transaction = json.dumps({
                    "success": False,
                    "error": response.json().get("error", {}),
                    "amount_charged": amount
                })
                order.paid = False
                order.save()
                return jsonify({"order": {"paid": False}, "error": "Paiement refusé"}), 422

            response.raise_for_status()
            payment_info = response.json()
            order.paid = True
            order.transaction = json.dumps(payment_info["transaction"])
            order.credit_card_info = json.dumps(payment_info["credit_card"])
            order.save()

            return jsonify({
                "order": {
                    "id": order.id,
                    "paid": True,
                    "transaction": payment_info["transaction"],
                    "credit_card": payment_info["credit_card"]
                }
            }), 200

        except Exception as e:
            order.transaction = json.dumps({
                "success": False,
                "error": {"code": "server-error", "name": str(e)},
                "amount_charged": amount
            })
            order.paid = False
            order.save()
            return jsonify({"error": "Erreur serveur pendant le paiement"}), 500   

# routes pour le front-end
    @app.route('/web')
    def accueil_page():
        return send_from_directory('templates', 'web.html')
    
    @app.route('/products')
    def product_page():
        return send_from_directory('templates', 'index.html')
    
    @app.route('/suivi')
    def suivi():
        return send_from_directory('templates', 'track.html')

    @app.route('/update')
    def modification():
        return send_from_directory('templates', 'update_order.html')

    @app.route('/order/new', methods=['GET'])
    def new_order_form():
        return send_from_directory('templates','order.html')

    return app
