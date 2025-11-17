import pytest
from inf349.services import calculate_tax, calculate_shipping, is_valid_card, is_expired_card
from datetime import datetime

### Test de calculate_tax()
def test_calculate_tax():
    assert calculate_tax("QC", 1000) == 1150  # 15% de taxe
    assert calculate_tax("ON", 1000) == 1130  # 13% de taxe
    assert calculate_tax("AB", 1000) == 1050  # 5% de taxe
    assert calculate_tax("BC", 1000) == 1120  # 12% de taxe
    assert calculate_tax("NS", 1000) == 1140  # 14% de taxe
    assert calculate_tax("XX", 1000) == 1000  # Province inconnue, pas de taxe

### Test de calculate_shipping()
def test_calculate_shipping():
    assert calculate_shipping(400) == 5  
    assert calculate_shipping(1500) == 10  
    assert calculate_shipping(2500) == 25  


def test_is_valid_card():
    assert is_valid_card({"number": "4242 4242 4242 4242"}) == "valid"  # Carte valide
    assert is_valid_card({"number": "4000 0000 0000 0002"}) == "declined"  # Carte refusée
    assert is_valid_card({"number": "1234 5678 9012 3456"}) == "declined"  # Carte inconnue
    assert is_valid_card({}) == "declined"  


def test_is_expired_card():
    current_year = datetime.now().year
    current_month = datetime.now().month

    # Cas où la carte est valide
    assert is_expired_card(current_year + 1, 12) is False  
    assert is_expired_card(current_year, current_month + 1) is False 

    # Cas où la carte est expirée
    assert is_expired_card(current_year - 1, 12) is True  
    assert is_expired_card(current_year, current_month - 1) is True  