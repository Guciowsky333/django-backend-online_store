import pytest
from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.test import APIClient
from rest_framework.reverse import reverse
from store.models import Product, Order, OrderItem, Coupon, Cart, Account
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone



#<------------------------------------------- all fixture objects ---------------------------------------------->
#fictitious user to test
@pytest.fixture
def test_user(db):
    return User.objects.create_user(
        username='test',
        password='test'
    )

#fictitious logged user to test
@pytest.fixture
def existing_user(db):
    return User.objects.create_user(
        username = "user",
        password = "test"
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

#fictitious coupon to test
@pytest.fixture
def coupon(db):
    return Coupon.objects.create(
        code = "testcode",
        discount = 10,
        data_end = timezone.now() + timedelta(days=1),
    )

#fictitious account to test
@pytest.fixture
def account(db, existing_user):
    return Account.objects.create(
        user = existing_user,
        points = 100
    )

#fictitious order to test
@pytest.fixture
def order(db, existing_user, cart):
    return Order.objects.create(
        cart = cart,
        user = existing_user,
    )

#<------------------------------------------------ tests -------------------------------------------------->
@pytest.mark.parametrize(
    "auth, expected_status",[
        ('user', status.HTTP_200_OK),
        ('annonymo', status.HTTP_401_UNAUTHORIZED),
    ]
)

#test endpoint and tokenu JWT
def test_order_endpoint(test_user, auth, expected_status):
    if auth == 'user':
        client = APIClient()
        client.force_authenticate(user=test_user)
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



def test_RegisterAPIView_created_Account(existing_user):
    client = APIClient()
    body = {
        'username': 'testuser',
        'password': '12345',
        'password2': '12345',
    }
    response = client.post('/api/register/', body, format='json')
    user = User.objects.get(username='testuser')
    assert Account.objects.filter(user=user).exists()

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


def test_post_CartView_user_with_existing_no_paid_order(existing_user, product, cart, order):
    client = APIClient()
    client.force_authenticate(user=existing_user)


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





# -------------------------------------- tests endpoint patch CartView -------------------------------------------
def test_patch_CartView_quantity_in_store_and_cart(existing_user,product, product1):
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

    cart = Cart.objects.get(user=existing_user,)
    body1 = {
        "items":[
            {"product_name":product.name,"quantity":15},
            {"product_name":product1.name,"quantity":5}
        ]
    }
    response = client.patch(f'/api/carts/{cart.id}/', body1, format='json')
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




def test_patch_CartView_nonexistent_product(existing_user, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {"product_name":'nonexistent_product',"quantity":10},
        ]

    }
    response = client.patch(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data['message'] == 'product nonexistent_product not found'





#we use user not existing_user and cart that is creating by existing_user
def test_patch_CartView_nonexistent_cart(test_user, product, cart):
    client = APIClient()
    client.force_authenticate(user=test_user)
    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    response = client.patch(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_404_NOT_FOUND
    data = response.json()
    assert data['message'] == 'cart not found'



#add order to cart and changing order status to PAID
def test_patch_CartView_with_paid_order(existing_user, product, cart, order):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    order.status = Order.Status.PAID
    order.save()

    body = {
        "items":[
            {'product_name':product.name, 'quantity':10},
        ]
    }
    response = client.patch(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data['message'] == 'Your cart is already paid'


def test_patch_CartView_with_uncorrect_quantity(existing_user, product, product1, cart):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        "items":[
            {'product_name':product.name, 'quantity':'ss'}
        ]
    }
    response = client.patch(f'/api/carts/{cart.id}/', body, format='json')
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    data = response.json()
    assert data['message'] == f'quantity {body["items"][0]["quantity"]} must be number'


def test_patch_CartView_delete_order_item(existing_user, product):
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
    response = client.patch(f'/api/carts/{cart.id}/', body1, format='json')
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

def test_delete_CartView_with_paid_order(existing_user, cart, order):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    order.status = Order.Status.PAID
    order.save()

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

def test_post_OrderViewSet_with_wrong_user(test_user,cart):
    client = APIClient()
    client.force_authenticate(user=test_user)
    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert data['message'] == 'You are not the owner this cart'


def test_post_OrderViewSet_with_existing_order(existing_user, cart, order):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    body = {
        "cart_id":f'{cart.id}',
    }
    response = client.post('/api/orders/', body, format='json')
    data = response.json()
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert data["message"] == "This cart already has exist order"


#------------------------------------tests endpoint that change order status to paid-----------------------

@pytest.mark.parametrize(
    "coupon_code, expected_status, expected_price",[
        ("exist",status.HTTP_200_OK,90),
        ("without",status.HTTP_200_OK,100),
    ]
)
def test_post_paid_order_with_coupon(coupon_code, expected_status, expected_price, existing_user, cart, coupon, product, order):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    account = Account.objects.create(
        user = existing_user,
    )
    body = {
        "items":[
            {'product_name':product.name, 'quantity':1},
        ]
    }
    client.patch(f'/api/carts/{cart.id}/', body, format='json')

    body2 = {"code": coupon.code} if coupon_code == "exist" else None
    response = client.post(f'/api/orders/{order.id}/paid/', body2, format='json')

    account.refresh_from_db()
    order.refresh_from_db()

    data = response.json()

    assert response.status_code == expected_status
    assert order.status == Order.Status.PAID
    assert order.final_price == expected_price
    assert data["message"] == "your order has been paid"


@pytest.mark.parametrize(
    'points, expected_price, expected_status', [
        (100, 0, status.HTTP_200_OK),  # <---- points are the same as order price so order price should be 0
        ('30', 70, status.HTTP_200_OK),  # <---- user use 30 points so order price should be lower than 30
        (101, None, status.HTTP_400_BAD_REQUEST),  # <---- user doesn't have that many points
        (-1, None, status.HTTP_400_BAD_REQUEST),  # <---- points are lower than 0
        ("a", None, status.HTTP_400_BAD_REQUEST),  # <---- points are not be number
    ]
)
def test_post_paid_order_with_points(points, expected_price, expected_status, existing_user, cart, product, order,
                                     account):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    body = {
        "items": [
            {'product_name': product.name, 'quantity': 1},
        ]
    }
    client.patch(f'/api/carts/{cart.id}/', body, format='json')

    body1 = {
        "points": points,
    }
    response = client.post(f'/api/orders/{order.id}/paid/', body1, format='json')
    account.refresh_from_db()
    order.refresh_from_db()
    data = response.json()
    assert response.status_code == expected_status
    if expected_status == 200:
        assert order.final_price == expected_price


def test_check_spent_money_in_account_after_two_order(existing_user, product, account):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    cart1 = Cart.objects.create(
        user=existing_user,
    )

    cart2 = Cart.objects.create(
        user=existing_user,
    )

    body1 = {
        "items": [
            {'product_name': product.name, 'quantity': 1},  # <--- price = 100
        ]
    }

    body2 = {
        "items": [
            {'product_name': product.name, 'quantity': 2},  # <--- price = 200
        ]
    }
    client.patch(f'/api/carts/{cart1.id}/', body1, format='json')
    client.patch(f'/api/carts/{cart2.id}/', body2, format='json')

    cart1.refresh_from_db()
    cart2.refresh_from_db()

    order1 = Order.objects.create(
        user=existing_user,
        cart=cart1,
    )

    order2 = Order.objects.create(
        user=existing_user,
        cart=cart2,
    )

    client.post(f'/api/orders/{order1.id}/paid/')
    client.post(f'/api/orders/{order2.id}/paid/')

    order1.refresh_from_db()
    order2.refresh_from_db()
    account.refresh_from_db()

    assert (account.money_spent == (product.price * Decimal(body1["items"][0]['quantity']))
            + (product.price * Decimal(body2["items"][0]['quantity'])))


#----------------------------------------- tests endpoint calculate -----------------------------------------------------------
@pytest.mark.parametrize(
    'points, code, expected_price, expected_status',[
        (50, 'code', 40, status.HTTP_200_OK),     #<--- use both code adn points correct
        (50, None , 50, status.HTTP_200_OK),      #<--- use only points
        (None, 'code', 90, status.HTTP_200_OK),   #<--- use only coupon

        ('not_number','code', None, status.HTTP_400_BAD_REQUEST ),   #<--- user typed points that aren't be number
        (-1, 'code',None, status.HTTP_400_BAD_REQUEST ),             #<--- user typed negative points
        (101, 'code', None, status.HTTP_400_BAD_REQUEST ),           #<--- user typed too much points
        (50, 'expired_coupon', None, status.HTTP_400_BAD_REQUEST ),  #<--- user typed expired coupon

    ]
)

def test_post_calculate(points, code, expected_price, expected_status, existing_user, account, order, cart, product, coupon):
    client = APIClient()
    client.force_authenticate(user=existing_user)


    #creating order with one product inside equal 100 zl
    body = {
        "items":[
            {'product_name':product.name, 'quantity':1},
        ]
    }
    client.patch(f"/api/carts/{cart.id}/", body, format="json")

    #if user didn't type points we use 0 points
    if not points:
        points = 0


    body2 = {
        "points": points,
    }
    if code:
        if code == 'expired_coupon':
            coupon.data_start = timezone.now() - timezone.timedelta(days=3)
            coupon.data_end = timezone.now() - timezone.timedelta(days=1)
            coupon.save()
        body2['code'] = coupon.code
    response = client.post(f'/api/orders/{order.id}/calculate/', body2, format='json')



    data = response.json()
    assert response.status_code == expected_status

    if response.status_code == 200:
        assert data["data"]["final_price"] == expected_price

#------------------------------------- tests endpoint shipped ------------------------------------------
@pytest.mark.parametrize(
    'order_status, user, expected_order_status, expected_status',[
        (Order.Status.PAID, 'existing_user', Order.Status.SHIPPED, status.HTTP_200_OK),     #<--- correct status 200
        (Order.Status.PENDING, 'existing_user', None , status.HTTP_400_BAD_REQUEST),     #<--- order status is pending
    ]
)
def test_post_shipped_order_status(order_status, user, expected_order_status, expected_status, order, existing_user, test_user):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    order.status = order_status
    order.save()

    response = client.post(f'/api/orders/{order.id}/shipped/')
    order.refresh_from_db()
    data = response.json()
    assert response.status_code == expected_status
    if response.status_code == 200:
        assert order.status == expected_order_status


@pytest.mark.parametrize(
    'order_status, user, order_id, expected_status',[
        (Order.Status.PAID, 'owner', 'wrong', status.HTTP_404_NOT_FOUND),    #<--- user use not exist order
        (Order.Status.PAID, 'not_owner', 'correct', status.HTTP_403_FORBIDDEN),    #<--- user use exist order but he is not owner
    ]
)
def test_post_shipped_wrong_orderID_and_user(order_status, user, order_id, expected_status, order, existing_user, test_user):
    client = APIClient()
    order.status = order_status
    order.save()
    if user == 'not_owner':
        #using test_user but owner of our order is existing_user
        client.force_authenticate(user=test_user)
        response = client.post(f'/api/orders/{order.id}/shipped/')
        assert response.status_code == expected_status
    if user == 'owner':
        #using wrong id of order
        client.force_authenticate(user=existing_user)
        response = client.post(f'/api/orders/3/shipped/')
        assert response.status_code == expected_status





#--------------------------------------------- tests endpoints to chang account --------------------------------------
@pytest.mark.parametrize(
    'old_password, new_password, new_password_again, expected_status, expected_response',[
        ('test', 'test1', 'test1',status.HTTP_200_OK, 'Your password has been changed'),

        ('' , '' , '' , status.HTTP_400_BAD_REQUEST, 'You have to typed all 3 fields'),

        ('wrong_password', 'test1', 'test1',
         status.HTTP_401_UNAUTHORIZED, 'Your old password is not correct'),

        ('test', 'test', 'test',
         status.HTTP_400_BAD_REQUEST, 'Your new password is the same as your old password'),

        ('test', 'test1', 'test',
         status.HTTP_400_BAD_REQUEST, 'Fields new_password and new_password_again must be the same'),

        ('test', '12', '12',
         status.HTTP_400_BAD_REQUEST, 'Password must be at least 3 characters'),
    ]

)



def test_endpoints_change_password(old_password, new_password, new_password_again, expected_status, expected_response, existing_user, account):
    client = APIClient()
    client.force_authenticate(user=existing_user)

    body = {
        'old_password':old_password,
        'new_password':new_password,
        'new_password_again':new_password_again,
    }

    response = client.post(f'/api/accounts/{account.id}/change_password/', body, format='json')
    data = response.json()

    existing_user.refresh_from_db()
    assert response.status_code == expected_status
    assert data['message'] == expected_response

    if response.status_code == 200:
        assert existing_user.check_password(new_password)

@pytest.mark.parametrize(
    'new_username, expected_status, expected_response', [
        ('user1', status.HTTP_200_OK,'Your username has been changed'),
        ('', status.HTTP_400_BAD_REQUEST,'You have to typed field new_username'),
        ('user', status.HTTP_400_BAD_REQUEST,'You already have the same username'),
    ]
)

def test_endpoints_change_username(new_username, expected_status, expected_response, existing_user, account):
    client = APIClient()
    client.force_authenticate(user=existing_user)
    body = {
        'new_username':new_username,
    }
    response = client.post(f'/api/accounts/{account.id}/change_username/', body, format='json')
    data = response.json()

    existing_user.refresh_from_db()
    assert response.status_code == expected_status
    assert data['message'] == expected_response

    if response.status_code == 200:
        assert existing_user.username == new_username


