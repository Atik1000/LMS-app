from django.contrib import admin

from .models import Coupon, Order


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "discount_type", "value", "used_count", "max_usage", "is_active", "expiry_date")
    list_filter = ("discount_type", "is_active")
    search_fields = ("code",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "student", "course", "total", "status", "payment_method", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("order_number", "student__email", "transaction_id")
    autocomplete_fields = ("student", "course")
