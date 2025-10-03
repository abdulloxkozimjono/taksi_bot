from django.db import models
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    is_driver = models.BooleanField(default=False)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0)

class DriverProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name="driver_profile")
    car_model = models.CharField(max_length=100)
    car_number = models.CharField(max_length=20)
    license_number = models.CharField(max_length=50)
    experience_years = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} - {self.car_model}"

class Order(models.Model):
    ORDER_TYPES = (
        ("taxi","Taxi"),
        ("cargo","Cargo"),
        ("passenger","Passenger"),
    )
    STATUS = (
        ("pending","Pending"),
        ("accepted","Accepted"),
        ("in_progress","In Progress"),
        ("completed","Completed"),
        ("cancelled","Cancelled"),
    )
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="orders")
    driver = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name="driver_orders")
    order_type = models.CharField(max_length=20, choices=ORDER_TYPES)
    region = models.CharField(max_length=100)
    address_from = models.CharField(max_length=255)
    location_lat = models.FloatField(null=True, blank=True)
    location_lon = models.FloatField(null=True, blank=True)
    destination_lat = models.FloatField(null=True, blank=True)
    destination_lon = models.FloatField(null=True, blank=True)
    cargo_type = models.CharField(max_length=100, blank=True, null=True)
    cargo_weight = models.FloatField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    paid = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class PromoCode(models.Model):
    code = models.CharField(max_length=20, unique=True)
    discount = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

class Payment(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="payments")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    success = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

class Rating(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="rating")
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="ratings")
    driver = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="driver_ratings")
    score = models.IntegerField(default=5)
    feedback = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Complaint(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="complaints")
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name="complaints")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
