from rest_framework import serializers
from .models import Driver, Order, Rating, Complaint

class DriverSerializer(serializers.ModelSerializer):
    class Meta:
        model = Driver
        fields = "**all**"
        read_only_fields = ("is_approved", "created_at")

class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = "**all**"
        read_only_fields = ("status", "driver", "created_at", "all_boarded")

class RatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rating
        fields = "**all**"
        read_only_fields = ("created_at",)

class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = "**all**"
        read_only_fields = ("created_at", "sent_to_driver")
