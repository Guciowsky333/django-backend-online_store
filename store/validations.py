from store.models import Coupon, Order, Account, Cart, Product
from rest_framework.exceptions import ValidationError, NotFound, PermissionDenied, AuthenticationFailed
from django.utils import timezone


def validate_cart_to_order(cart_id, user):
    cart = Cart.objects.filter(id=cart_id).first()
    if not cart:
        raise NotFound({"message": "Cart not found"})

    if cart.user != user:
        raise PermissionDenied({"message": "You are not the owner this cart"})

    if hasattr(cart, 'order'):
        raise ValidationError({"message": "This cart already has exist order"})

    return cart


def validate_coupon(code):
    coupon = Coupon.objects.filter(code=code).first()
    if not coupon:
        raise NotFound({'message': 'invalid coupon code'})
    if timezone.now() > coupon.data_end:
        raise ValidationError({'message': 'this coupon has expired'})
    return coupon

def validate_order(order, user):
    if not order:
        raise NotFound({'message': 'Order not found'})
    if order.user != user:
        raise PermissionDenied({'message': 'You are not the owner this order'})
    if order.status != Order.Status.PENDING:
        raise ValidationError({'message': 'This order is already paid'})
    return order

def validate_order_to_shipped(order, user):
    if not order:
        raise NotFound({'message': 'Order not found'})
    if order.user != user:
        raise PermissionDenied({'message': 'You are not the owner this order'})
    if order.status != Order.Status.PAID:
        raise ValidationError({'message': 'This order is already paid'})
    return order

def validate_points_account(points, user):

    account = Account.objects.filter(user=user).first()
    if not account:
        raise NotFound({'message': 'Account not found'})

    try:
        points = int(points)
    except (ValueError, TypeError):
        raise ValidationError({'message': 'Points must be a number'})

    if points < 0:
        raise ValidationError({'message': 'Points must be a non-negative number'})

    if points > account.points:
        raise ValidationError({'message': 'You don"t have that many points'})

    return points, account

#---------------------------------------------- Validations for CartViewSet ------------------------------------------

def validate_cart_to_create(user):
    if Cart.objects.filter(user=user, order__isnull=True).exists():
        raise ValidationError({'message': 'You already have active cart'})
    if Cart.objects.filter(user=user, order__status=Order.Status.PENDING).exists():
        raise ValidationError({'message': 'You must pay for your pending order before creating a new cart'})
    return user

def validate_cart_to_partial_update_or_delete(cart):
    if not cart:
        raise NotFound({'message': 'cart not found'})
    if hasattr(cart, 'order') and cart.order.status != Order.Status.PENDING:
        raise ValidationError({'message': 'Your cart is already paid'})
    return cart

def validate_items(items, products_map, method, order_items_map=None):
    products_tuples = []
    for item in items:

        # checking if all products exists in store
        if item['product_name'] not in products_map:
            raise NotFound({'message': f'product {item["product_name"]} not found'})

        # checking if quantity order porducts is a number
        try:
            quantity = int(item['quantity'])
        except (ValueError, TypeError):
            raise ValidationError({'message': f'quantity {item["quantity"]} must be number'})

        # checking if quantity order porducts is lower than zero
        if quantity < 0:
            raise ValidationError({'message': 'quantity must be greater than 0'})
        product = products_map[item['product_name']]

        if method == 'POST':
            if quantity == 0:
                raise ValidationError({'message': 'quantity cannot be zero'})
            if quantity > product.quantity:
                raise ValidationError({"message": f"We dont have enough quantity of this product {product.name}"})

        elif method == 'PUT':
            order_item = order_items_map.get(product.id) if order_items_map else None
            order_item_quantity = order_item.quantity if order_item else 0

            #if user increase quantity
            if order_item_quantity < quantity:
                difference = quantity - order_item_quantity
                if difference > product.quantity:
                    raise ValidationError({"message": f"We dont have enough quantity of this product {product.name}"})
        else:
            raise ValidationError({'message': 'method must be POST or PUT'})

        products_tuples.append((product, quantity))
    return products_tuples

#---------------------------------------------- Validations for AccountViewSet ------------------------------------------

def validate_passwords_and_account(account, old_password, new_password, new_password_again):
    if not account:
        raise NotFound({'message': 'Account not found'})

    if not old_password or not new_password or not new_password_again:
        raise ValidationError({'message': 'You have to typed all 3 fields'})

    if not account.user.check_password(old_password):
        raise AuthenticationFailed({'message': 'Your old password is not correct'})

    if old_password.lower() == new_password.lower():
        raise ValidationError({'message': 'Your new password is the same as your old password'})

    if new_password.lower() != new_password_again.lower():
        raise ValidationError({'message': 'Fields new_password and new_password_again must be the same'})

    if len(new_password) < 3:
        raise ValidationError({'message': 'Password must be at least 3 characters'})

    return account


def validate_username_and_account(account, new_username):
    if not account:
        raise NotFound({'message': 'Account not found'})

    if not new_username:
        raise ValidationError({'message': 'You have to typed field new_username'})

    if new_username.lower() == account.user.username:
        raise ValidationError({'message': 'You already have the same username'})

    if len(new_username) < 3:
        raise ValidationError({'message': 'Username is too short it must be at least 3 characters'})

    return account


