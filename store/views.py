from django.shortcuts import render
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status, permissions
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView

from .models import Product, Order, OrderItem, Coupon, Cart, Account
from .serializers import OrderSerializer, OrderItemSerializer, ProductSerializer, RegisterSerializer, CartSerializer, \
    AccountSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from decimal import Decimal
from django.db.models import Q
from django.db import transaction
from rest_framework.filters import OrderingFilter
from store.services import (create_order, get_price_after_discount, process_paid_order,
process_calculate_order, process_shipped_order, process_register_user, process_create_user_cart,
process_partial_update_user_cart, process_delete_user_cart, process_change_password_user_cart, process_change_username_user_cart)
from store.validations import validate_order, validate_points_account, validate_coupon





# Create your views here.

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def create(self, request):
        user = request.user
        cart_id = request.data.get('cart_id')
        order = create_order(cart_id, user)
        serializer = self.serializer_class(order)
        return Response({
            "message":"Order created successfully",
            "data": serializer.data
        },status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def calculate(self, request, pk=None):
        user = request.user
        order = Order.objects.filter(pk=pk).first()
        code = request.data.get('code')
        points = request.data.get('points', 0)

        order, discount_percent, user_points, final_price = process_calculate_order(order, points, user, code)

        serializer = self.serializer_class(order)
        data = serializer.data

        data['discount_percent'] = discount_percent
        data['user_points'] = user_points
        data['final_price'] = final_price

        return Response({
            "message": "Your order after calculation",
            "data": data
        }, status=status.HTTP_200_OK)



    @action(detail=True, methods=['post'])
    def paid(self, request, pk=None):

        user = request.user
        code = request.data.get('code')
        points = request.data.get('points', 0)
        order = Order.objects.filter(pk=pk, user=user).first()

        order = process_paid_order(order, points, user, code)

        serializer = self.serializer_class(order)
        return Response({
            "message":"your order has been paid",
            "data": serializer.data
        },status=status.HTTP_200_OK)



    @action(detail=True, methods=['post'])
    def shipped(self, request, pk=None):
        user = request.user
        order = Order.objects.filter(pk=pk).first()
        process_shipped_order(order, user)

        return Response({
            "message":"Order shipped successfully",
            "status": order.status
        },status=status.HTTP_200_OK)




class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = {
        'price': ['gte', 'lte'],
    }
    ordering_fields = ['price']
    ordering = ['price']

class RegisterAPIView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        process_register_user(serializer.validated_data)
        return Response({"message":"account created successfully"}, status=status.HTTP_201_CREATED)


class CartViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = CartSerializer


    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user
                                   ).filter(
            Q(order__status=Order.Status.PENDING) | Q(order__isnull=True)
              )

    def _mapping_items(self, items) -> dict:
        #mapping all products with request into dictionary
        products_name=[item["product_name"]for item in items]
        products = Product.objects.select_for_update().filter(name__in=products_name)
        return {product.name:product for product in products}


    def _mapping_order_items(self, items, cart) -> dict:
        # mapping all products that already are in cart
        products_name = [item['product_name']for item in items]
        order_items = OrderItem.objects.filter(cart=cart, product__name__in=products_name)
        return {order_item.product.id:order_item for order_item in order_items}


    @transaction.atomic
    def create(self, request):
        user = request.user
        items = request.data.get('items')
        products_map = self._mapping_items(items)

        cart = process_create_user_cart(user, items, products_map)

        serializer = self.serializer_class(cart)
        return Response({
            "message":"cart created successfully",
            "cart": serializer.data
        }, status=status.HTTP_201_CREATED)

    @transaction.atomic
    def partial_update(self, request, pk=None):
        user = self.request.user
        cart = Cart.objects.filter(user=user, pk=pk).first()
        items = request.data.get('items')
        products_map = self._mapping_items(items)
        order_items_map = self._mapping_order_items(items, cart)

        cart_result = process_partial_update_user_cart(cart, items, products_map, order_items_map)


        serializer = self.serializer_class(cart_result)
        return Response({
            "message":"cart updated successfully",
            "cart": serializer.data
        }, status=status.HTTP_200_OK)




    def destroy(self, request, pk=None):
        user = self.request.user
        cart = Cart.objects.filter(user=user, pk=pk).first()
        process_delete_user_cart(cart)
        return Response({'message':'cart deleted successfully'},status=status.HTTP_200_OK)



class AccountViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = AccountSerializer

    def get_queryset(self):
        return Account.objects.filter(user=self.request.user)

    @action(detail=True, methods=['post'])
    def change_password(self, request, pk=None):

        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        new_password_again = request.data.get('new_password_again')
        account = Account.objects.filter(pk=pk, user=self.request.user).first()
        process_change_password_user_cart(account, old_password, new_password, new_password_again)

        return Response({
            "message":"Your password has been changed"
        },status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def change_username(self, request, pk=None):

        new_username = request.data.get('new_username')
        account = Account.objects.filter(pk=pk, user=self.request.user).first()
        process_change_username_user_cart(account, new_username)

        return Response({
            "message":"Your username has been changed"
        },status=status.HTTP_200_OK)






