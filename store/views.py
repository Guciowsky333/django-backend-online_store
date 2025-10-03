from django.shortcuts import render
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView

from .models import Product, Order, OrderItem, Coupon, Cart
from .serializers import OrderSerializer, OrderItemSerializer, ProductSerializer, RegisterSerializer, CartSerializer
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from decimal import Decimal
from django.db.models import Q
from django.db import transaction

# Create your views here.

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def _validate_coupon(self, order, code):
        try:
            coupon = Coupon.objects.get(code=code)
        except Coupon.DoesNotExist:
            return Response({'message': 'invalid coupon code'}, status=status.HTTP_404_NOT_FOUND)
        if timezone.now() > coupon.data_end:
            return Response({
                'message': 'this coupon has expired',
            }, status=status.HTTP_400_BAD_REQUEST)

        discount = order.cart.total_order_price * (Decimal(coupon.discount) / Decimal('100.00'))
        price_after_discount = order.cart.total_order_price - discount
        return price_after_discount, coupon


    def create(self, request):
        user = request.user
        cart_id = request.data.get('cart_id')
        try:
            cart = Cart.objects.get(id=cart_id)
        except Cart.DoesNotExist:
            return Response({"message": "Cart not found"}, status=status.HTTP_404_NOT_FOUND)
        if cart.user != user:
            return Response({"message": "You are not the owner this cart"}, status=status.HTTP_403_FORBIDDEN)
        if hasattr(cart, 'order'):
            return Response({"message": "This cart already has exist order"}, status=status.HTTP_400_BAD_REQUEST)
        order=Order.objects.create(
            user=user,
            cart=cart,
            status=Order.Status.PENDING,
        )
        serializer = self.serializer_class(order)
        return Response({
            "message":"Order created successfully",
            "data": serializer.data
        },status=status.HTTP_201_CREATED)



    @action(detail=True, methods=['post'])
    def paid(self, request, pk=None):
        order = Order.objects.filter(pk=pk).first()
        if not order:
            return Response({"message": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
        if order.user != request.user:
            return Response({
                "message": "You are not the owner this order"
            }, status=status.HTTP_403_FORBIDDEN)
        code = request.data.get('code')
        if code:
            result = self._validate_coupon(order, code)
            if isinstance(result, Response):
                return result
            price_after_discount = result[0]
            order.status = Order.Status.PAID
            order.total_order_price = price_after_discount
            order.save()
        else:
            order.status = Order.Status.PAID
            order.save()
        serializer = self.serializer_class(order)
        return Response({
            "message":"your order has been paid",
            "data": serializer.data},status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'])
    def shipped(self, request, pk=None):
        order = Order.objects.filter(pk=pk).first()
        if not order:
            return Response({"message": "Order not found"}, status=status.HTTP_404_NOT_FOUND)
        if order.user != request.user:
            return Response({
                "message": "You are not the owner this order"
            }, status=status.HTTP_403_FORBIDDEN)
        order.status = Order.Status.SHIPPED
        order.save()
        return Response({'message':f'{order.status}'})

    @action(detail=True, methods=['post'])
    def apply_coupon(self, request, pk=None):
        code = request.data.get('code')
        #checking if order is already paid
        order = Order.objects.filter(pk=pk).first()
        if not order:
            return Response({'message':'This order not exists'}, status.HTTP_404_NOT_FOUND)
        if order.user != request.user:
            return Response({
                "message": "You are not the owner this order"
            }, status=status.HTTP_403_FORBIDDEN)


        if order.status != Order.Status.PENDING:
            return Response({
                'message':'This order is already paid'
            }, status=status.HTTP_400_BAD_REQUEST)


        result = self._validate_coupon(order, code)
        if isinstance(result, Response):
            return result
        price_after_discount, coupon = result

        #order serializer
        order_serializer = OrderSerializer(order)
        data = order_serializer.data

        #adding price after discount to our data
        data['discount_percent'] = f'{coupon.discount}%'
        data['price_after_discount'] = price_after_discount
        return Response({
            "message":'Coupon applied successfully',
            "data": data
        },status=status.HTTP_200_OK)






class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend]
    permission_classes = [IsAuthenticated]
    filterset_fields = {
        'price': ['gte', 'lte'],
    }

class RegisterAPIView(APIView):
    permission_classes = [AllowAny]
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message":"account created successfully"}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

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
        return {p.name:p for p in products}

    def _validate_items(self, items, allow_zero: bool = False) -> list[tuple[Product, int]] | Response:
        products_map = self._mapping_items(items)
        products_tuples = []

        for item in items:

            # checking if all products exists in store
            if item["product_name"]not in products_map:
                return Response({'message': f'product {item["product_name"]} not found'},
                            status=status.HTTP_404_NOT_FOUND)

            #checking if quantity order porducts is a number
            try:
                quantity = int(item['quantity'])
            except ValueError:
                return Response({'message': f'quantity {item["quantity"]} must be number'},
                                status=status.HTTP_400_BAD_REQUEST)

            #checking if quantity order porducts is lower than zero
            if quantity < 0:
                return Response({'message': 'quantity must be greater than 0'}, status=status.HTTP_400_BAD_REQUEST)

            if quantity == 0 and not allow_zero:
                return Response({'message': 'quantity cannot be zero'}, status=status.HTTP_400_BAD_REQUEST)

            #taking product and checking that in store is enought quantity of this product
            product = products_map[item["product_name"]]
            if not allow_zero and quantity > product.quantity:
                return Response({"message": f"We dont have enough quantity of this product {product.name}"},
                                status=status.HTTP_400_BAD_REQUEST)

            products_tuples.append((product, quantity))
        return products_tuples



    def _validate_cart(self, cart):
        if not cart:
            return Response({'message': 'cart not found'}, status=status.HTTP_404_NOT_FOUND)
        if hasattr(cart, 'order') and cart.order.status != Order.Status.PENDING:
            return Response({'message': 'Your cart is already paid'}, status=status.HTTP_400_BAD_REQUEST)
        return cart




    def create(self, request):
        user = self.request.user

        #if user already have active cart
        if Cart.objects.filter(user=user,order__isnull=True).exists():
            return Response({'message':'You already have active cart'}
                            , status=status.HTTP_400_BAD_REQUEST)

        #if user have no paid order with cart
        if Cart.objects.filter(user=user, order__status=Order.Status.PENDING).exists():
            return Response({'message':'You must pay for your pending order before creating a new cart'}
                            , status=status.HTTP_400_BAD_REQUEST)

        #taking products and their quantity
        items = request.data.get('items', [])
        result = self._validate_items(items)
        if isinstance(result, Response):
            return result
        products_tuples = result

        cart = Cart.objects.create(user=user)
        with transaction.atomic():
            for item in products_tuples:
                #creating all order item with order products
                OrderItem.objects.create(
                    cart=cart,
                    product=item[0],
                    quantity=item[1]
                )

                #deleting quantity of ordered products in store
                item[0].quantity -= item[1]
                item[0].save()
        serializer = self.serializer_class(cart)
        return Response({
            "message":"cart created successfully",
            "cart": serializer.data
        }, status=status.HTTP_201_CREATED)

    def update(self, request, pk=None):
        user = self.request.user
        cart = Cart.objects.filter(user=user, pk=pk).first()
        validated_cart = self._validate_cart(cart)
        if isinstance(validated_cart, Response):
            return validated_cart
        cart = validated_cart

        #taking data
        items = request.data.get('items', [])
        result = self._validate_items(items, allow_zero=True)
        if isinstance(result, Response):
            return result
        products_tuples = result

        with transaction.atomic():
            for item in products_tuples:
                order_item = OrderItem.objects.filter(cart=cart, product=item[0]).first()

                #checking if the order item with this product already exists
                if order_item and item[1] == 0:
                    #if quantity is 0 we delete order item with this product
                    order_item.delete()
                    continue
                elif order_item and item[1] > 0:

                    #if we add more quantity of product we check if in store is enough quantity of this product
                    if order_item.quantity < item[1]:
                        difference = item[1] - order_item.quantity
                        if difference > item[0].quantity:
                            return Response({"message": f"We dont have enough quantity of this prodcukt {item[0].name}"},
                                            status=status.HTTP_400_BAD_REQUEST)

                    #we return back order item quantity to the product in store
                    item[0].quantity += order_item.quantity
                    item[0].save()

                    #overriding order item quantity to the new one
                    order_item.quantity = item[1]
                    order_item.save()
                    #we subtrack new quantity of order item from the product in store
                    item[0].quantity -= order_item.quantity
                    item[0].save()

                # if no we create new one with this products
                else:
                    if item[1] == 0:
                        return Response({
                            'message':'you can not order 0 quantity of product'
                        },status=status.HTTP_400_BAD_REQUEST)
                    #checking if in store is enough quantity of this product
                    if item[1] > item[0].quantity:
                        return Response({"message": f"We dont have enough quantity of this prodcukt {item[0].name}"},
                                        status=status.HTTP_400_BAD_REQUEST)
                    OrderItem.objects.create(
                        cart=cart,
                        product=item[0],
                        quantity=item[1]
                    )
                    item[0].quantity -= item[1]
                    item[0].save()

        serializer = self.serializer_class(cart)
        return Response({
            "message":"cart updated successfully",
            "cart": serializer.data
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        user = self.request.user
        cart = Cart.objects.filter(user=user, pk=pk).first()
        validated_cart = self._validate_cart(cart)
        if isinstance(validated_cart, Response):
            return validated_cart
        cart = validated_cart

        #if cart exist and doesn't have already paid order we delete this cart
        cart.delete()
        return Response({'message':'cart deleted successfully'},status=status.HTTP_200_OK)







