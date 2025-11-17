import requests
import json
from inf349.models import Product, Order, OrderProduct, database as db
from datetime import datetime
#Calculons les taxes
def calculate_tax(province, total_price):
    tax_rates = {
        "QC": 0.15,  
        "ON": 0.13,  
        "AB": 0.05,  
        "BC": 0.12, 
        "NS": 0.14   
    }
    tax_rate = tax_rates.get(province, 0) 
    return round(total_price * (1 + tax_rate), 2)  # Prix total après taxes
#Calculons le prix de la livraison
def calculate_shipping(weight):
    if weight <= 500:
        return 5 
    elif weight <= 2000:
        return 10 
    else:
        return 25  
    

#PAYMENT_URL = "http://web:5000/pay"
VALID_CARDS = ["4242 4242 4242 4242"] #Carte valide
DECLINED_CARDS = ["4000 0000 0000 0002"]
def is_valid_card(credit_card):
    """ Vérifie si le numéro de carte est valide """
    if isinstance(credit_card, dict):  
        number = credit_card.get("number")
        return "valid" if number in VALID_CARDS else "declined"
    return "declined"

def is_expired_card(expiration_year, expiration_month):
        """ Vérifie si la carte est expirée """
        current_year = datetime.now().year
        current_month = datetime.now().month

        if expiration_year < current_year or (expiration_year == current_year and expiration_month < current_month):
            return True
        return False



PAYMENT_URL = "https://dimensweb.uqac.ca/~jgnault/shops/pay/"

def process_payment(order_id, credit_card):
    print(f"[worker] Début du paiement pour commande {order_id}...")
    db.connect(reuse_if_open=True)

    order = Order.get_or_none(Order.id == order_id)
    if not order:
        print(f"[worker] Commande {order_id} introuvable.")
        return

    # recalcul des montants
    order_products = OrderProduct.select().where(OrderProduct.order == order)
    total_price = sum(op.product.price * op.quantity for op in order_products)
    total_weight = sum(op.product.weight * op.quantity for op in order_products)

    shipping_info = json.loads(order.shipping_information)
    province = shipping_info.get("province", "")
    total_price_tax = calculate_tax(province, total_price)
    shipping_price = calculate_shipping(total_weight)

    amount = float(total_price_tax) + float(shipping_price)
    payment_data = {
        "credit_card": credit_card,
        "amount_charged": amount
    }

    try:
        print(f"[worker] Envoi de la requête au service de paiement...")
        response = requests.post(PAYMENT_URL, json=payment_data)

        if response.status_code == 422:
            print(f"[worker] Paiement refusé pour commande {order_id}.")
            error_info = response.json().get("errors", {}).get("credit_card", {})
            order.transaction = json.dumps({
                "success": False,
                "error": error_info,
                "amount_charged": amount
            })
            order.credit_card_info = None
            order.paid = False
            order.is_paying = False
            order.save()
            return

        response.raise_for_status()
        payment_info = response.json()

        order.paid = True
        order.transaction = json.dumps(payment_info.get("transaction"))
        order.credit_card_info = json.dumps(payment_info.get("credit_card"))
        order.is_paying = False
        order.save()
        print(f"[worker] Paiement réussi pour la commande {order_id}.")

    except Exception as e:
        print(f"[worker] Erreur lors du paiement : {e}")
        order.transaction = json.dumps({
            "success": False,
            "error": {
                "code": "server-error",
                "name": str(e)
            },
            "amount_charged": amount
        })
        order.credit_card_info = None
        order.paid = False
        order.is_paying = False
        order.save()
    finally:
        db.close()
        print(f"[worker] Fin du traitement pour commande {order_id}.")
