from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from .models import Order, PromoCode, Rating, Complaint, Payment, DriverProfile
from .serializers import (
    OrderSerializer, OrderCreateSerializer,
    PromoSerializer, RatingSerializer,
    ComplaintSerializer, PaymentSerializer,
    DriverProfileSerializer
)

BOT_API_KEY = "taksibot"

class BotAuthMixin:
    def check_key(self, request):
        key = request.headers.get("X-BOT-KEY")
        return key == BOT_API_KEY

class OrderCreateAPI(BotAuthMixin, APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        if not self.check_key(request):
            return Response({"detail":"Invalid bot key"}, status=403)

        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save(user=request.user if request.user.is_authenticated else None)
        return Response(OrderSerializer(order).data)

class PromoCheckAPI(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        code = request.data.get("code")
        promo = PromoCode.objects.filter(code=code, active=True).first()
        if not promo:
            return Response({"discount":0})
        return Response(PromoSerializer(promo).data)

class RatingCreateAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RatingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data)

class ComplaintCreateAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ComplaintSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)
        return Response(serializer.data)

class PaymentCreateAPI(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user, success=True)
        return Response(serializer.data)

class DriverProfileAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = get_object_or_404(DriverProfile, user=request.user)
        return Response(DriverProfileSerializer(profile).data)
