from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "gateway", "amount", "status", "transaction_id", "created_at")
    list_filter = ("status", "gateway")
    search_fields = ("order__order_number", "transaction_id", "payment_number")
