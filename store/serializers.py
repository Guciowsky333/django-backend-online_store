from rest_framework import serializers
from .models import Order, OrderItem, Product, Coupon, Cart, Account
from django.utils import timezone
from django.contrib.auth.models import User


class OrderItemSerializer(serializers.ModelSerializer):
    total_price = serializers.SerializerMethodField()
    product = serializers.StringRelatedField()
    class Meta:
        model = OrderItem
        fields =['product', 'quantity', 'total_price']
    def get_total_price(self, obj):
        return obj.total_price
    def validate(self, attrs):
        product = attrs['product']
        quantity = attrs['quantity']
        if quantity > product.quantity:
            raise serializers.ValidationError('We dont have enough quantity of this product')
        return attrs


class OrderSerializer(serializers.ModelSerializer):
    items = serializers.SerializerMethodField()
    total_order_price = serializers.SerializerMethodField()
    class Meta:
        model = Order
        fields =['id','items', 'total_order_price', 'status']
    def get_total_order_price(self, obj):
        if hasattr(obj, 'total_order_price') and obj.total_order_price is not None:
            return obj.total_order_price
        if hasattr(obj, 'cart') and obj.cart:
            return obj.cart.total_order_price
        return None
    def get_items(self, obj):
        if hasattr(obj, 'cart') and obj.cart:
            items = obj.cart.items.all()
            return OrderItemSerializer(items, many=True).data
        return None

class CartSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    total_order_price = serializers.SerializerMethodField()
    class Meta:
        model = Cart
        fields =['id', 'items', 'total_order_price']
    def get_total_order_price(self, obj):
        return obj.total_order_price



class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields =['name','price','quantity']

class RegisterSerializer(serializers.ModelSerializer):
    password2 = serializers.CharField()
    class Meta:
        model = User
        fields =['username','password', 'password2']

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("User with this username already exists")
        if len(value)<3:
            raise serializers.ValidationError("Username is too short it must be at least 3 characters")
        return value
    def validate_password2(self, value):
        if len(value) < 3:
            raise serializers.ValidationError("Password must be at least 3 characters")
        return value
    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError("Passwords must be the same")
        if data['username'] == data['password']:
            raise serializers.ValidationError("Username can't be the same as password")
        return data
    def create(self,data):
        data.pop('password2')
        user = User.objects.create_user(
            username=data['username'],
            password=data['password'],
        )
        return user

class AccountSerializer(serializers.ModelSerializer):
    username = serializers.SerializerMethodField()
    class Meta:
        model = Account
        fields =['username','id','money_spent']
    def get_username(self,obj):
        return obj.user.username








