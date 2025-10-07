from django.db import models
from django.contrib.auth.models import User

class Driver(models.Model):
    telegram_id = models.BigIntegerField(unique=True)
    full_name = models.CharField(max_length=200)
    phone = models.CharField(max_length=32)
    car_model = models.CharField(max_length=100, blank=True)
    car_plate = models.CharField(max_length=50, blank=True)
    is_approved = models.BooleanField(default=False)  # admin yoki bot orqali tasdiqlanadi
    start_region = models.CharField(max_length=100, blank=True)
    end_region = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.phone}) - {'Approved' if self.is_approved else 'Pending'}"

class Order(models.Model):
    STATUS_CHOICES = [
    ("pending", "Kutilmoqda"),
    ("matched", "Biriktirilgan"),
    ("on_trip", "Safarda"),
    ("completed", "Tugadi"),
    ("cancelled", "Bekor"),
    ]

    passenger_telegram = models.BigIntegerField()
    passenger_name = models.CharField(max_length=200)
    passenger_phone = models.CharField(max_length=32)
    from_region = models.CharField(max_length=100)
    to_region = models.CharField(max_length=100)
    pax_count = models.PositiveSmallIntegerField(default=1)
    bag = models.BooleanField(default=False)
    price = models.PositiveIntegerField()  # so'mda (integer)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    driver = models.ForeignKey(Driver, null=True, blank=True, on_delete=models.SET_NULL, related_name="orders")
    created_at = models.DateTimeField(auto_now_add=True)
    all_boarded = models.BooleanField(default=False)  # barcha yo'lovchilar mashinaga chiqdimi

    def __str__(self):
        return f"Order {self.id}: {self.from_region} -> {self.to_region} ({self.price} so'm)"


class Rating(models.Model):
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="rating")
    score = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Complaint(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="complaints")
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    sent_to_driver = models.BooleanField(default=False)  # agar driverga yuborilgan bo'lsa True

    def __str__(self):
        return f"Complaint for order {self.order_id}"


