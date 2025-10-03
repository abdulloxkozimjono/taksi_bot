from django.urls import path
from .views import (
    OrderCreateAPI, PromoCheckAPI,
    RatingCreateAPI, ComplaintCreateAPI,
    PaymentCreateAPI, DriverProfileAPI
)

urlpatterns = [
    path("order/create/", OrderCreateAPI.as_view(), name="order-create"),
    path("promo/check/", PromoCheckAPI.as_view(), name="promo-check"),
    path("rating/create/", RatingCreateAPI.as_view(), name="rating-create"),
    path("complaint/create/", ComplaintCreateAPI.as_view(), name="complaint-create"),
    path("payment/create/", PaymentCreateAPI.as_view(), name="payment-create"),
    path("driver/profile/", DriverProfileAPI.as_view(), name="driver-profile"),
]
