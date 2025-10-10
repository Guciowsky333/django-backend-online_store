from django.contrib import admin
from django.urls import path, include
from .views import OrderViewSet, ProductViewSet, RegisterAPIView, CartViewSet
from rest_framework.routers import DefaultRouter
router = DefaultRouter()
router.register('orders', OrderViewSet, basename='orders')
router.register('products', ProductViewSet, basename='products')
router.register('carts', CartViewSet, basename='carts')

urlpatterns = [
    path('', include(router.urls)),
    path('register/', RegisterAPIView.as_view(), name='login'),
]

