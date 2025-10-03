import pytest
from django.core.exceptions import ValidationError
from store.models import Product, Order, OrderItem, Cart
from django.contrib.auth.models import User
from decimal import Decimal


#fikcyjny user do testow
@pytest.fixture
def user1(db):
    return User.objects.create_user(
        username = "testuser1",
        password = "test1"
    )
#fikcyjny produkt do testow
@pytest.fixture
def product1(db):
    return Product.objects.create(
        name ="test_product1",
        price = Decimal('100.00'),
        quantity = 100,
    )
@pytest.fixture
def cart1(db, user1):
    return Cart.objects.create(
        user = user1,
    )
@pytest.fixture
def paid_cart(db, user1):
    return Cart.objects.create(
        user = user1,
        paid = True,
    )
#fikcyjne zamowienie do testow
@pytest.fixture
def order1(db, paid_cart, user1):
    return Order.objects.create(
        cart = paid_cart,
        user = user1,
    )







