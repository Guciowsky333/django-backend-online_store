from django.contrib import admin
from .models import Product, Order, OrderItem, Coupon, Cart
admin.site.register(Product)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Coupon)
admin.site.register(Cart)

# Register your models here.
