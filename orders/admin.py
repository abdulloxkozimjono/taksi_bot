from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, DriverProfile, Order, PromoCode, Payment, Rating, Complaint

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "email", "is_driver", "balance", "is_staff", "is_active")
    list_filter = ("is_driver", "is_staff", "is_active")
    search_fields = ("username", "email")
    ordering = ("id",)
    fieldsets = UserAdmin.fieldsets + (
        ("Extra Info", {"fields": ("is_driver", "balance")}),
    )

@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "car_model", "car_number", "license_number", "experience_years")
    search_fields = ("user__username", "car_model", "car_number")

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "driver", "order_type", "status", "price", "paid", "created_at")
    list_filter = ("order_type", "status", "paid")
    search_fields = ("user__username", "driver__username", "region", "address_from")
    ordering = ("-created_at",)

@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ("code", "discount", "active")
    list_filter = ("active",)
    search_fields = ("code",)

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "order", "amount", "success", "created_at")
    list_filter = ("success",)
    search_fields = ("user__username", "order__id")

@admin.register(Rating)
class RatingAdmin(admin.ModelAdmin):
    list_display = ("order", "user", "driver", "score", "created_at")
    list_filter = ("score",)
    search_fields = ("user__username", "driver__username")

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "user", "created_at")
    search_fields = ("user__username", "order__id", "text")
    ordering = ("-created_at",)
