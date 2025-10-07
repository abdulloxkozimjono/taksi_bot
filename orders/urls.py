from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import DriverViewSet, OrderViewSet, RatingViewSet, ComplaintViewSet

router = DefaultRouter()
router.register(r"drivers", DriverViewSet, basename="drivers")
router.register(r"orders", OrderViewSet, basename="orders")
router.register(r"ratings", RatingViewSet, basename="ratings")
router.register(r"complaints", ComplaintViewSet, basename="complaints")

urlpatterns = [
path("", include(router.urls)),
]
