# test_supermarket_smelly_lite.py
from typing import Dict
import pytest

from supermarket.catalog import ProductUnit, Product, SupermarketCatalog
from supermarket.teller import SpecialOfferType, ShoppingCart, Receipt, Teller


# --- Test double (as before) ---
class FakeCatalog(SupermarketCatalog):
    def __init__(self) -> None:
        self._products: Dict[str, Product] = {}
        self._prices: Dict[str, float] = {}

    def add_product(self, product: Product, price: float) -> None:
        self._products[product.name] = product
        self._prices[product.name] = price

    def unit_price(self, product: Product) -> float:
        return self._prices[product.name]


# --- Helper without side effects (returns a fresh cart) ---
def make_cart_with_items(items):
    cart = ShoppingCart()
    for prod in items:
        cart.add_item(prod)
    return cart


# 1) Vague name, magic numbers, multiple responsibilities, no AAA separation
def test_stuff_and_discounts_and_total_price_are_ok():
    catalog: SupermarketCatalog = FakeCatalog()
    t = Product("toothbrush", ProductUnit.EACH)
    r = Product("rice", ProductUnit.EACH)
    catalog.add_product(t, 0.99)   # magic number
    catalog.add_product(r, 2.99)   # magic number
    teller = Teller(catalog)
    cart = ShoppingCart()
    cart.add_item(t)
    cart.add_item(r)
    receipt: Receipt = teller.checks_out_articles_from(cart)
    assert receipt.total_price() == 3.98  # tight float equality (smell)

    # second scenario jammed into same test (mixing concerns)
    teller.add_special_offer(SpecialOfferType.THREE_FOR_TWO, t, catalog.unit_price(t))
    cart2 = ShoppingCart()
    cart2.add_item(t)
    cart2.add_item(t)
    cart2.add_item(t)
    receipt2 = teller.checks_out_articles_from(cart2)
    assert receipt2.total_price() == pytest.approx(1.98)  # second assert in same test


# 2) Dead code comments, expected computed in test (logic in test)
def test_uses_local_computation_for_expected_value():
    catalog = FakeCatalog()
    p = Product("pen", ProductUnit.EACH)
    catalog.add_product(p, 1.00)  # number in test instead of named const
    teller = Teller(catalog)
    cart = ShoppingCart()
    cart.add_item(p)
    cart.add_item(p)

    receipt = teller.checks_out_articles_from(cart)

    # logic in test to compute expected (anti-pattern when it grows)
    expected = 1.00 * 2
    assert receipt.total_price() == expected

    # dead code that confuses readers
    # cart.add_item(p)
    # teller.add_special_offer(SpecialOfferType.TWO_FOR_AMOUNT, p, 1.5)


# 3) Inline duplication, unclear names, missing Arrange/Act/Assert
def test_x_for_y_discount_AND_three_for_two_in_same_test_for_speed():
    catalog = FakeCatalog()
    cherry = Product("cherry Tomato box", ProductUnit.EACH)
    catalog.add_product(cherry, 0.69)
    teller = Teller(catalog)
    cart = ShoppingCart()
    cart.add_item(cherry)
    cart.add_item(cherry)
    teller.add_special_offer(SpecialOfferType.TWO_FOR_AMOUNT, cherry, 0.99)
    receipt = teller.checks_out_articles_from(cart)
    assert receipt.total_price() == pytest.approx(0.99)

    # second scenario jammed into same test (should be separate)
    toothbrush = Product("toothbrush", ProductUnit.EACH)
    catalog.add_product(toothbrush, 0.99)
    cart2 = ShoppingCart()
    cart2.add_item(toothbrush)
    cart2.add_item(toothbrush)
    cart2.add_item(toothbrush)
    teller.add_special_offer(
        SpecialOfferType.THREE_FOR_TWO, toothbrush, catalog.unit_price(toothbrush)
    )
    receipt2 = teller.checks_out_articles_from(cart2)
    assert receipt2.total_price() == pytest.approx(1.98)


# 4) Bad parameterization: hides intent, mixes cases, data not reading like behavior
@pytest.mark.parametrize(
    "name,unit,price,qty,offer,amount,expected",
    [
        ("toothbrush", ProductUnit.EACH, 0.99, 3,  SpecialOfferType.THREE_FOR_TWO, None, 1.98),
        ("apples",     ProductUnit.KILO, 1.99, 5.0, SpecialOfferType.FIVE_FOR_AMOUNT, 6.99, 6.99),
        ("rice",       ProductUnit.EACH, 2.99, 1,  None, None, 2.99),
    ],
)
def test_everything_in_one_parametrized_test(name, unit, price, qty, offer, amount, expected):
    c = FakeCatalog()
    p = Product(name, unit)
    c.add_product(p, price)
    t = Teller(c)
    cart = ShoppingCart()
    if unit == ProductUnit.KILO:
        cart.add_item_quantity(p, qty)
    else:
        for _ in range(int(qty)):
            cart.add_item(p)
    if offer is not None:
        t.add_special_offer(offer, p, amount or c.unit_price(p))
    r = t.checks_out_articles_from(cart)
    # mushy assertion message and inconsistent float handling
    assert r.total_price() == (pytest.approx(expected) if expected != 2.99 else expected), "price wrong?"


# 5) Conditional assertions & “test logic” branches (hard to read, fragile)
def test_conditional_asserts_and_logic_in_test_body():
    catalog = FakeCatalog()
    p = Product("gum", ProductUnit.EACH)
    catalog.add_product(p, 0.4)
    teller = Teller(catalog)
    cart = make_cart_with_items([p, p, p])

    receipt = teller.checks_out_articles_from(cart)
    # Branching logic inside a test (pointless branches, same expected both sides)
    if receipt.total_price() < 1.2:
        assert receipt.total_price() == pytest.approx(1.2)
    else:
        assert receipt.total_price() == pytest.approx(1.2)


# 6) Markers misused, skipped forever, xfail without reason
@pytest.mark.skip(reason="TODO: will fix later (but never)")
def test_skipped_forever():
    assert False

@pytest.mark.xfail
def test_xfail_without_reason_is_noise():
    assert 1 == 2
