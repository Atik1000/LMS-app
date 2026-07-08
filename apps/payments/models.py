"""Payment models with a gateway-agnostic design."""
from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel
from apps.orders.models import Order


class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class PaymentMethod(models.TextChoices):
    MANUAL = "manual", "Manual / Offline"
    BKASH = "bkash", "bKash"
    NAGAD = "nagad", "Nagad"
    SSLCOMMERZ = "sslcommerz", "SSLCommerz"


class Payment(TimeStampedModel):
    """A payment attempt against an order.

    The ``gateway`` field selects which :class:`BaseGateway` implementation
    processes it, so new providers plug in without schema changes.
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    gateway = models.CharField(
        max_length=20, choices=PaymentMethod.choices, default=PaymentMethod.MANUAL
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    # Manual-payment evidence supplied by the student
    payment_number = models.CharField(max_length=40, blank=True, help_text="Sender account/number")
    transaction_id = models.CharField(max_length=120, blank=True)
    screenshot = models.ImageField(upload_to="payments/proofs/", blank=True, null=True)

    # Gateway payloads for automated providers (JSON blob)
    gateway_reference = models.CharField(max_length=200, blank=True)
    gateway_response = models.JSONField(default=dict, blank=True)

    status = models.CharField(
        max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING, db_index=True
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_payments",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    admin_note = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment #{self.pk} — {self.order.order_number} ({self.status})"

    @property
    def is_approved(self):
        return self.status == PaymentStatus.APPROVED
