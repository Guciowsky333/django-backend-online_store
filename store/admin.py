from django.contrib import admin
from .models import Product, Order, OrderItem, Coupon, Cart, Account
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Coupon)
admin.site.register(Cart)
admin.site.register(Account)

# Register your models here.
