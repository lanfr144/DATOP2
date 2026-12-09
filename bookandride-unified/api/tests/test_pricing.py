import pytest
from bookandride_api.pricing import calculate_price


def test_price_under_cap():
    assert calculate_price(40) == 10.0      # 40 × 0.25 = 10.00


def test_price_at_cap():
    assert calculate_price(48) == 12.0      # 48 × 0.25 = 12.00 exactly


def test_price_over_cap():
    assert calculate_price(100) == 12.0     # 25.00 → capped to 12.00


def test_negative_minutes_rejected():
    with pytest.raises(ValueError):
        calculate_price(-5)


# ---------- Unit 03 (stretch goal) : le plafond de 12 € s'applique PAR JOUR de 24 h ----------
def test_cap_is_per_day():
    assert calculate_price(24 * 60) == 12.0                 # 1 jour exactement
    assert calculate_price(24 * 60 + 1) == 12.25            # 1 jour + 1 minute
    assert calculate_price(2 * 24 * 60 + 120) == 36.0       # 2 jours + 2 h = 2 x 12 + min(30, 12)
    assert calculate_price(0) == 0.0
