from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import DriverProfile, Order, PromoCode, Rating, Complaint, Payment

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id","username","first_name","last_name","email","is_driver","balance")

class DriverProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = DriverProfile
        fields = "__all__"

class OrderSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    driver = UserSerializer(read_only=True)
    class Meta:
        model = Order
        fields = "__all__"
        read_only_fields = ("status","created_at","updated_at","price")

class OrderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ("order_type","region","address_from","location_lat","location_lon","destination_lat","destination_lon","cargo_type","cargo_weight","paid")

class PromoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = "__all__"

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = "__all__"

class RatingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rating
        fields = "__all__"

class ComplaintSerializer(serializers.ModelSerializer):
    class Meta:
        model = Complaint
        fields = "__all__"
