"""Order creation service with coupon handling."""
from decimal import Decimal

from django.db import transaction

from .models import Coupon, Order, OrderStatus


def price_breakdown(course, coupon: Coupon | None = None):
    """Return (price, discount, total) for a course + optional coupon."""
    price = Decimal(course.current_price)
    discount = Decimal("0.00")
    if coupon:
        valid, _ = coupon.is_valid_for(price)
        if valid:
            discount = coupon.compute_discount(price)
    total = max(price - discount, Decimal("0.00"))
    return price, discount, total


@transaction.atomic
def create_order(student, course, coupon: Coupon | None = None, payment_method="manual") -> Order:
    price, discount, total = price_breakdown(course, coupon)
    order = Order.objects.create(
        student=student,
        course=course,
        price=price,
        discount=discount,
        total=total,
        coupon=coupon if discount > 0 else None,
        payment_method=payment_method,
        status=OrderStatus.PENDING,
    )
    return order
