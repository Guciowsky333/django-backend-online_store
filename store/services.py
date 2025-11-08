from store.models import Coupon, Order, User, Account, Cart, OrderItem
from rest_framework.exceptions import ValidationError, NotFound
from django.utils import timezone
from django.db import transaction
from decimal import Decimal
from store.validations import (validate_coupon, validate_order, validate_points_account,
validate_cart_to_order, validate_order_to_shipped, validate_cart_to_create, validate_items,
validate_cart_to_partial_update_or_delete, validate_passwords_and_account, validate_username_and_account)


# ----------------------- function for OrderViewSet ---------------------------------------------

def create_order(cart_id, user):
    cart = validate_cart_to_order(cart_id, user)
    order = Order.objects.create(
        user=user,
        cart=cart,
        status=Order.Status.PENDING,
    )
    return order



def get_price_after_discount(order, code, user):
    order = validate_order(order, user)
    coupon = validate_coupon(code)

    discount = order.cart.total_order_price * (Decimal(coupon.discount) / Decimal('100.00'))
    price_after_discount = order.cart.total_order_price - discount

    return price_after_discount, coupon


def process_calculate_order(order, points, user, code):
    # Validations
    order = validate_order(order, user)
    points, account = validate_points_account(points, user)

    # Validations code (if user specited it) and take neccessery variables
    if code:
        price_after_discount, coupon = get_price_after_discount(order, code, user)
        discount_percent = f'{coupon.discount} %'
    else:
        price_after_discount = order.cart.total_order_price
        discount_percent = '0 %'

    points_to_use = min(points, price_after_discount)
    final_price = max(price_after_discount - points_to_use, 0)
    user_points = account.points - points_to_use

    return order, discount_percent, user_points, final_price


def process_paid_order(order, points, user, code):

    # Validations
    order = validate_order(order, user)
    points, account = validate_points_account(points, user)
    if code:
        price_after_discount = get_price_after_discount(order, code, user)[0]
    else:
        price_after_discount = order.cart.total_order_price

    # Calculating necessary values
    points_to_use = min(points, price_after_discount)
    final_price = max(price_after_discount - points_to_use, 0)
    earned_points = Decimal(order.cart.total_order_price) // Decimal('100.00')

    # Updating objects
    with transaction.atomic():
        account.points -= points_to_use
        account.points += earned_points
        account.money_spent += final_price

        order.final_price = round(final_price, 2)
        order.status = Order.Status.PAID

        # Saving objects
        order.save()
        account.save()

    return order

def process_shipped_order(order, user):
    order = validate_order_to_shipped(order, user)
    order.status = Order.Status.SHIPPED
    order.save()


# ----------------------- function for RegisterAPIView ---------------------------------------------

def process_register_user(data):
    user = User.objects.create_user(
        username=data['username'],
        password=data['password'],
    )
    Account.objects.create(
        user=user,
    )
    return user

# ----------------------- function for CartViewSet ---------------------------------------------

def process_create_user_cart(user, items, products_map):
    user = validate_cart_to_create(user)
    products_tuples = validate_items(items, products_map, method='POST')
    cart = Cart.objects.create(user=user)

    with transaction.atomic():
        for item in products_tuples:
            product = item[0]
            quantity_of_order_product = item[1]
            OrderItem.objects.create(
                cart=cart,
                product=product,
                quantity=quantity_of_order_product,
            )

            # Deleting products from the store
            product.quantity -= quantity_of_order_product
            product.save()
    return cart

def process_partial_update_user_cart(cart, items, products_map, order_items_map):
    cart = validate_cart_to_partial_update_or_delete(cart)
    products_tuples = validate_items(items, products_map, method='PUT', order_items_map=order_items_map)

    with transaction.atomic():
        for product, quantity_of_order_product  in products_tuples:
            if product.id in order_items_map:
                order_item = order_items_map[product.id]

                #deleting order item from cart
                if quantity_of_order_product == 0:
                    order_item.delete()
                    # the product inventory status is reset in the delete method of the order_item model
                    continue

                # add quantity of order item
                elif order_item.quantity < quantity_of_order_product:

                    #checking difference is in validate_items
                    difference = quantity_of_order_product - order_item.quantity

                    #saving data
                    order_item.quantity = quantity_of_order_product
                    product.quantity -= difference

                    product.save()
                    order_item.save()


                #reduction in the quantity of the order item, as well as the case when the new quantity is the same as the old one
                else:
                    product.quantity += order_item.quantity
                    product.save()

                    order_item.quantity = quantity_of_order_product
                    order_item.save()

            #create new order items for this cart
            else:
                OrderItem.objects.create(
                    cart=cart,
                    product=product,
                    quantity=quantity_of_order_product,
                )
                product.quantity -= quantity_of_order_product
                product.save()

        return cart

def process_delete_user_cart(cart):
    cart = validate_cart_to_partial_update_or_delete(cart)
    cart.delete()


# ----------------------- function for AccountViewSet --------------------------------------------
def process_change_password_user_cart(account, old_password, new_password, new_password_again):
    account = validate_passwords_and_account(account, old_password, new_password, new_password_again)
    account.user.set_password(new_password)
    account.user.save()
    return

def process_change_username_user_cart(account, new_username):
    account = validate_username_and_account(account, new_username)
    account.user.username = new_username
    account.user.save()
    return