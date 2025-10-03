import pytest
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APIClient
from store.models import Product, Order, OrderItem, Coupon, Cart
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone


#<------------------------------------------- all fixture objects ---------------------------------------------->
#fictitious user to test
@pytest.fixture
def user(db):
    return User.objects.create_user(
        username = "testuser",
        password = "test"
    )

#fictitious logged user to test
@pytest.fixture
def existing_user(db):
    return User.objects.create_user(
        username = "user",
        password = "1234567"
    )

#fictitious product to test
@pytest.fixture
def product(db):
    return Product.objects.create(
        name = "test_product",
        price = Decimal('100.00'),
        quantity = 100,
    )

##fictitious product1 to test
@pytest.fixture
def product1(db):
    return Product.objects.create(
        name = "test_product1",
        price = Decimal('1000.00'),
        quantity = 50,
    )

#fictitious cart
@pytest.fixture
def cart(existing_user):
    return Cart.objects.create(
        user = existing_user,
    )

#fictitious order to test
@pytest.fixture
def order(db, user, product):
    cart = Cart.objects.create(user=user)
    OrderItem.objects.create(
        cart = cart,
        product = product,
        quantity = 10,
    )
    order = Order.objects.create(
        cart = cart,
        user = user,
    )

    return order

#fictitious coupon to test
@pytest.fixture
def coupon(db):
    return Coupon.objects.create(
        code = "testcode",
        discount = 10,
        data_end = timezone.now() + timedelta(days=1),
    )

#<------------------------------------------------ tests -------------------------------------------------->
@pytest.mark.parametrize(
    "auth, expected_status",[
        ('user', status.HTTP_200_OK),
        ('annonymo', status.HTTP_401_UNAUTHORIZED),
    ]
)

#test endpoint and tokenu JWT
def test_order_endpoint(user, auth, expected_status):
    if auth == 'user':
        client = APIClient()
        client.force_authenticate(user=user)
    elif auth == 'annonymo':
        client = APIClient()
    response = client.get('/api/orders/')
    assert response.status_code == expected_status



@pytest.mark.parametrize(
    'payload, expected_status',[
        #correct user
        ({'username':'testuser', 'password':'1234', 'password2':'1234'}, status.HTTP_201_CREATED),
        #user with the same username as an existing user
        ({'username':'user', 'password':'1234', 'password2':'1234'}, status.HTTP_400_BAD_REQUEST),
        #user with too short password
        ({'username':'testuser', 'password':'12', 'password2':'12'}, status.HTTP_400_BAD_REQUEST),
        #user with diffrent passwords
        ({'username':'testuser', 'password':'12345', 'password2':'54321'}, status.HTTP_400_BAD_REQUEST),
        #user with username the same as password
        ({'username':'testuser', 'password':'testuser', 'password2':'testuser'}, status.HTTP_400_BAD_REQUEST),
        #user with too short username
        ({'username':'te', 'password':'1234', 'password2':'1234'}, status.HTTP_400_BAD_REQUEST),
    ]
)

#-----------------------------------test endpoint to register---------------------------------------------------
@pytest.mark.django_db
def test_RegisterAPIView(payload, expected_status, existing_user):
    client = APIClient()
    response = client.post('/api/register/', payload)
    assert response.status_code == expected_status

#-----------------------------------test endpoint get CartView ---------------------------------------------------
def test_get_CartView(existing_user, cart, product):
    order_item = OrderItem.objects.create(
        cart = cart,
        product = product,
        quantity = 10,
    )
    client = APIClient()
    client.force_authenticate(user=existing_user)
    response = client.get('/api/carts/')
    assert response.status_code == status.HTTP_200_OK
    price = order_item.quantity * product.price
    data = response.json()
    if len(data)>=1:
        assert data[0]["total_order_price"] == price


#-------------------------------------- tests endpoint post CartView ---------------------------------------
def test_post_CartView_quantity(existing_user, product, product1):
    client = APIClient()

    #quantity of that products in store before request
    old_quantity_product = product.quantity
    old_quantity_product1 = product1.quantity

    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {"product_name":product.name,"quantity":10},
            {"product_name":product1.name,"quantity":5}
        ]
    }
    response = client.post('/api/carts/', body, format='json')
    product.refresh_from_db()
    product1.refresh_from_db()

    #taking created cart and its order items
    cart = Cart.objects.get(user=existing_user)
    order_item1 = OrderItem.objects.get(cart=cart, product=product)
    order_item2 = OrderItem.objects.get(cart=cart, product=product1)

    assert product.quantity ==  old_quantity_product - body["items"][0]["quantity"]
    assert product1.quantity == old_quantity_product1 - body["items"][1]["quantity"]
    assert order_item1.quantity == body["items"][0]["quantity"]
    assert order_item2.quantity == body["items"][1]["quantity"]



def test_post_CartView_with_too_many_items(existing_user, product):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {"product_name":product.name,"quantity":101},  #<-- to many quantity available quantity is 100
        ]
    }

    response = client.post('/api/carts/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["message"] == f"We dont have enough quantity of this product {product.name}"


def test_post_CartView_user_with_existing_no_paid_order(existing_user, product, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order = Order.objects.create(
        cart=cart,
        user= existing_user,
        )

    body = {
        "items":[
            {"product_name":product.name,"quantity":10},
        ]
    }
    response = client.post('/api/carts/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["message"] == 'You must pay for your pending order before creating a new cart'

def test_post_CartView_user_with_existing_cart(existing_user, product, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    body = {
        "items": [
            {"product_name": product.name, "quantity": 10},
        ]
    }
    response = client.post('/api/carts/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data["message"] == 'You already have active cart'





# -------------------------------------- tests endpoint put CartView -------------------------------------------
def test_put_CartView_quantity_in_store_and_cart(existing_user,product, product1):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    old_quantity_product = product.quantity
    old_quantity_product1 = product1.quantity
    body = {
        "items":[
            {"product_name":product.name,"quantity":10},
        ]
    }
    client.post('/api/carts/', body , format='json')
    product.refresh_from_db()
    product1.refresh_from_db()
    cart = Cart.objects.get(user=existing_user,)
    body1 = {
        "items":[
            {"product_name":product.name,"quantity":15},
            {"product_name":product1.name,"quantity":5}
        ]
    }
    response = client.put(f'/api/carts/{cart.id}/', body1, format='json')
    product.refresh_from_db()
    product1.refresh_from_db()
    assert response.status_code == status.HTTP_200_OK
    data = response.json()

    #checking quantity of already exist order item in this cart
    order_item = OrderItem.objects.get(cart=cart, product=product)
    assert order_item.quantity == body1["items"][0]["quantity"]
    #checking quantity of created order item in this cart
    order_item1 = OrderItem.objects.get(cart=cart, product=product1)
    assert order_item1.quantity == body1["items"][1]["quantity"]

    #checking if quantity of that products in store is correct
    assert product.quantity == old_quantity_product - body1["items"][0]["quantity"]
    assert product1.quantity == old_quantity_product1 - body1["items"][1]["quantity"]




def test_put_CartView_nonexistent_product(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {"product_name":'nonexistent_product',"quantity":10},
        ]

    }
    response = client.put(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data['message'] == 'product nonexistent_product not found'





#we use user not existing_user and cart that is creating by existing_user
def test_put_CartView_nonexistent_cart(user, product, cart):
    client = APIClient()
    client.force_authenticate(user=user)
    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    response = client.put(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data['message'] == 'cart not found'



#add order to cart and changing order status to PAID
def test_put_CartView_with_paid_order(existing_user, product, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
        status = Order.Status.PAID
    )
    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    response = client.put(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data['message'] == 'Your cart is already paid'


def test_put_CartView_with_uncorrect_quantity(existing_user, product, product1, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {'product_name':product.name, 'quantity':'ss'}
        ]
    }
    response = client.put(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data['message'] == f'quantity {body["items"][0]["quantity"]} must be number'


def test_put_CartView_delete_order_item(existing_user, product):
    client = APIClient()
    old_quantity_product = product.quantity
    client.force_authenticate(user=existing_user)

    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    client.post('/api/carts/', body, format='json')
    product.refresh_from_db()

    assert product.quantity == old_quantity_product - body["items"][0]["quantity"]
    cart = Cart.objects.get(user=existing_user)
    assert OrderItem.objects.filter(cart=cart, product=product).exists()


    body1 = {
        "items":[
            {'product_name':product.name, 'quantity':0}
        ]
    }
    response = client.put(f'/api/carts/{cart.id}/', body1, format='json')
    product.refresh_from_db()

    assert not OrderItem.objects.filter(cart=cart, product=product).exists()
    assert product.quantity == old_quantity_product





# ------------------------------------------ tests endpoint delete CartView --------------------------------------
def test_delete_CartView_correct(existing_user, product):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    old_quantity_product = product.quantity
    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    client.post('/api/carts/', body, format='json')
    product.refresh_from_db()
    cart = Cart.objects.get(user=existing_user, order__isnull=True)

    response = client.delete(f"/api/carts/{cart.id}/")
    product.refresh_from_db()
    data = response.json()

    assert response.status_code == status.HTTP_200_OK
    assert data['message'] == 'cart deleted successfully'

    #checking if cart was delete correct
    assert not Cart.objects.filter(pk=cart.id).exists()
    #checking if that order items with this cart was delete correct
    assert not OrderItem.objects.filter(cart=cart, product=product).exists()
    #checking if quantity with order items was return back to the store
    assert product.quantity == old_quantity_product

def test_delete_CartView_with_paid_order(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
        status = Order.Status.PAID
    )
    response = client.delete(f'/api/carts/{cart.id}/')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data['message'] == 'Your cart is already paid'

def test_delete_CartView_with_not_existing_cart(existing_user):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    response = client.delete(f'/api/carts/1/')
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data['message'] == 'cart not found'

#-------------------------------------------tests post OrderViewSet----------------------------------------------------

def test_post_OrderViewSet_correct(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_201_CREATED
    assert Order.objects.filter(cart=cart, user=existing_user).exists()
    assert data['message'] == 'Order created successfully'


def test_post_OrderViewSet_with_non_existing_cart(existing_user):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "cart_id":'1',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert data['message'] == 'Cart not found'

#test endpoint and tokenu JWT
def test_post_OrderViewSet_with_non_existing_user(existing_user, cart):
    client = APIClient()
    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_401_UNAUTHORIZED

def test_post_OrderViewSet_with_wrong_user(user,cart):
    client = APIClient()
    client.force_authenticate(user=user)
    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert data['message'] == 'You are not the owner this cart'


def test_post_OrderViewSet_with_existing_order(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    Order.objects.create(
        user = existing_user,
        cart = cart,
    )
    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert data["message"] == "This cart already has exist order"

#--------------------------------------- tests apply coupon ------------------------------------------

def test_post_apply_coupon_correct(existing_user, coupon,product, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    #add product to cart
    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    client.put(f'/api/carts/{cart.id}/', body, format='json')

    #creating order to this cart
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
    )
    old_total_order_price = order.cart.total_order_price

    #apply coupon
    body1 = {
        "code": coupon.code,
    }
    response = client.post(f'/api/orders/{order.id}/apply_coupon/', body1, format='json')
    order.refresh_from_db()
    data = response.json()
    assert response.status_code == status.HTTP_200_OK

    #checking price after discount
    discount_percent = coupon.discount
    discount = (Decimal(discount_percent) / Decimal('100.00')) * Decimal(old_total_order_price)
    price_after_discount = order.cart.total_order_price - discount
    assert data["data"]["price_after_discount"] == price_after_discount
    assert data["message"] == 'Coupon applied successfully'

def test_post_apply_coupon_wrong_code(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
    )
    body = {
        "code": "not existing code",
    }
    response = client.post(f'/api/orders/{order.id}/apply_coupon/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert data['message'] == 'invalid coupon code'

def test_post_apply_coupon_too_old(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    coupon = Coupon.objects.create(
        code="test_code",
        discount=10,
        data_start=timezone.now() - timedelta(days=3),
        data_end=timezone.now() - timedelta(days=1)
    )
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
    )
    body = {
        "code": coupon.code,
    }
    response = client.post(f'/api/orders/{order.id}/apply_coupon/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert data['message'] == 'this coupon has expired'

def test_post_apply_coupon_not_exist_order(existing_user, cart, coupon):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "code": coupon.code,
    }
    response = client.post(f'/api/orders/{coupon.id}/apply_coupon/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_404_NOT_FOUND
    assert data['message'] == 'This order not exists'

def test_post_apply_coupon_order_with_wrong_status(existing_user, cart, coupon):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order = Order.objects.create(
        user = existing_user,
        cart = cart,
        status=Order.Status.PAID,
    )
    body = {
        "code": coupon.code,
    }
    response = client.post(f'/api/orders/{order.id}/apply_coupon/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert data['message'] == 'This order is already paid'

#------------------------------------tests endpoint that change order status to paid-----------------------

@pytest.mark.parametrize(
    "coupon_code, expected_status, expected_price",[
        ("exist",status.HTTP_200_OK,90),
        ("without",status.HTTP_200_OK,100),
    ]
)
def test_post_paid_order_correct(coupon_code, expected_status, expected_price, existing_user, cart, coupon, product):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {'product_name':product.name, 'quantity':1},
        ]
    }
    client.put(f'/api/carts/{cart.id}/', body, format='json')

    order = Order.objects.create(
        user = existing_user,
        cart = cart,
    )

    body1 = {"code": coupon.code} if coupon_code == "exist" else None
    response = client.post(f'/api/orders/{order.id}/paid/', body1, format='json')
    order.refresh_from_db()
    data = response.json()
    assert response.status_code == expected_status
    assert order.status == Order.Status.PAID
    assert data["data"]["total_order_price"] == expected_price
    assert data["message"] == "your order has been paid"










