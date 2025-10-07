from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Driver, Order, Rating, Complaint
from .serializers import DriverSerializer, OrderSerializer, RatingSerializer, ComplaintSerializer

class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.all().order_by("-created_at")
    serializer_class = DriverSerializer


@action(detail=True, methods=["post"])
def approve(self, request, pk=None):
    driver = self.get_object()
    driver.is_approved = True
    driver.save()
    return Response({"status": "approved"})


class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all().order_by("-created_at")
    serializer_class = OrderSerializer


def get_queryset(self):
    qs = super().get_queryset()
    # filter by status/from/to optionally
    status_q = self.request.query_params.get("status")
    from_r = self.request.query_params.get("from")
    to_r = self.request.query_params.get("to")
    if status_q:
        qs = qs.filter(status=status_q)
    if from_r:
        qs = qs.filter(from_region=from_r)
    if to_r:
        qs = qs.filter(to_region=to_r)
    return qs

@action(detail=True, methods=["post"])
def accept(self, request, pk=None):
    """
    Driver accepts order.
    Body: {"driver_telegram": 12345}
    """
    order = self.get_object()
    if order.status != "pending":
        return Response({"detail": "Order not available"}, status=status.HTTP_400_BAD_REQUEST)
    driver_telegram = request.data.get("driver_telegram")
    driver = get_object_or_404(Driver, telegram_id=driver_telegram, is_approved=True)
    order.driver = driver
    order.status = "matched"
    order.save()
    serializer = self.get_serializer(order)
    return Response(serializer.data)

@action(detail=True, methods=["post"])
def start_trip(self, request, pk=None):
    """Mark trip as on_trip. Called when everyone boarded and driver started."""
    order = self.get_object()
    order.status = "on_trip"
    order.save()
    return Response({"status": "on_trip"})

@action(detail=True, methods=["post"])
def complete(self, request, pk=None):
    order = self.get_object()
    order.status = "completed"
    order.save()
    return Response({"status": "completed"})


class RatingViewSet(viewsets.ModelViewSet):
    queryset = Rating.objects.all().order_by("-created_at")
    serializer_class = RatingSerializer

class ComplaintViewSet(viewsets.ModelViewSet):
    queryset = Complaint.objects.all().order_by("-created_at")
    serializer_class = ComplaintSerializer
