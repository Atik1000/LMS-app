"""Order and Coupon models."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.common.utils import generate_code
from apps.courses.models import Course


class Coupon(TimeStampedModel):
    class DiscountType(models.TextChoices):
        PERCENT = "percent", "Percentage"
        FIXED = "fixed", "Fixed Amount"

    code = models.CharField(max_length=40, unique=True, db_index=True)
    discount_type = models.CharField(
        max_length=10, choices=DiscountType.choices, default=DiscountType.PERCENT
    )
    value = models.DecimalField(max_digits=10, decimal_places=2)
    max_usage = models.PositiveIntegerField(default=0, help_text="0 = unlimited")
    used_count = models.PositiveIntegerField(default=0)
    minimum_purchase = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expiry_date = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code

    def save(self, *args, **kwargs):
        self.code = self.code.upper().strip()
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return self.expiry_date is not None and self.expiry_date < timezone.now()

    @property
    def usage_exhausted(self):
        return self.max_usage > 0 and self.used_count >= self.max_usage

    def is_valid_for(self, amount: Decimal) -> tuple[bool, str]:
        if not self.is_active:
            return False, "This coupon is inactive."
        if self.is_expired:
            return False, "This coupon has expired."
        if self.usage_exhausted:
            return False, "This coupon has reached its usage limit."
        if amount < self.minimum_purchase:
            return False, f"Minimum purchase of {self.minimum_purchase} required."
        return True, "Coupon applied."

    def compute_discount(self, amount: Decimal) -> Decimal:
        if self.discount_type == self.DiscountType.PERCENT:
            discount = (amount * self.value) / Decimal(100)
        else:
            discount = self.value
        return min(discount, amount).quantize(Decimal("0.01"))


class OrderStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"
    REFUNDED = "refunded", "Refunded"


class Order(TimeStampedModel):
    order_number = models.CharField(max_length=24, unique=True, db_index=True, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="orders"
    )
    course = models.ForeignKey(Course, on_delete=models.PROTECT, related_name="orders")

    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    coupon = models.ForeignKey(
        Coupon, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders"
    )
    payment_method = models.CharField(max_length=40, default="manual")
    transaction_id = models.CharField(max_length=120, blank=True)
    status = models.CharField(
        max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING, db_index=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_number

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = generate_code(prefix="ORD-", length=10)
        super().save(*args, **kwargs)

    @property
    def is_paid(self):
        return self.status == OrderStatus.PAID
