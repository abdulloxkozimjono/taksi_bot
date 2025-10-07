from django.contrib import admin
from .models import Driver, Order, Rating, Complaint

@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "telegram_id", "is_approved", "start_region", "end_region", "created_at")
    list_filter = ("is_approved", "start_region", "end_region")
    search_fields = ("full_name", "phone", "telegram_id")
    actions = ["approve_drivers"]


def approve_drivers(self, request, queryset):
    queryset.update(is_approved=True)
approve_drivers.short_description = "Tasdiqlash (Approve selected drivers)"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "passenger_name", "passenger_phone", "from_region", "to_region", "price", "pax_count", "bag", "status", "driver", "created_at", "all_boarded")
    list_filter = ("status", "from_region", "to_region")
    search_fields = ("passenger_name", "passenger_phone", "from_region", "to_region")

@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "score", "created_at")

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "text", "created_at", "sent_to_driver")
