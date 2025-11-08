from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import F, Sum
from django.utils import timezone
from decimal import Decimal

# Create your models here.

class Product(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price = models.DecimalField(max_digits=6, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return self.name

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", 'Pending'
        PAID = "paid", 'Paid',
        SHIPPED = "shipped", 'Shipped'


    user = models.ForeignKey(User, on_delete=models.CASCADE)
    cart = models.OneToOneField("Cart", on_delete=models.CASCADE, related_name="order")
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=7,
        choices=Status.choices,
        default=Status.PENDING,
    )
    final_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return self.user.username

    def clean(self):
        if self.user != self.cart.user:
            raise ValidationError("User must be the same as cart user")
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)



class OrderItem(models.Model):
    cart = models.ForeignKey("Cart", on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)



    def delete(self, *args, **kwargs):
        self.product.quantity += self.quantity
        self.product.save()
        super().delete(*args, **kwargs)

    @property
    def total_price(self):
        return self.product.price * self.quantity
class Coupon(models.Model):
    code = models.CharField(max_length=10, unique=True)
    discount = models.PositiveIntegerField()
    data_start = models.DateTimeField(default=timezone.now)
    data_end = models.DateTimeField()

    def clean(self):
        if self.data_end <= self.data_start:
            raise ValidationError('Data end must be after data start ')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)


    @property
    def total_order_price(self):
        result = self.items.aggregate(
            total=Sum(
                F('quantity') * F('product__price'),
                output_field=models.DecimalField()
            )
        )
        return result['total'] or Decimal('0.00')

    def __str__(self):
        return self.user.username

    def delete(self, *args, **kwargs):
        for item in self.items.all():
            item.delete()
        super().delete(*args, **kwargs)

class Account(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='account')
    points = models.PositiveIntegerField(default=0)
    money_spent = models.DecimalField(decimal_places=2, max_digits=100, default=0)


