"""Payment orchestration service."""
from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.orders.models import Order, OrderStatus
from apps.students.services import enroll_student
from .gateways import get_gateway
from .models import Payment, PaymentStatus


@transaction.atomic
def create_payment(order: Order, gateway: str, **evidence) -> Payment:
    """Create a Payment for an order and run the gateway's ``initiate`` hook."""
    payment = Payment.objects.create(
        order=order,
        gateway=gateway,
        amount=order.total,
        payment_number=evidence.get("payment_number", ""),
        transaction_id=evidence.get("transaction_id", ""),
        screenshot=evidence.get("screenshot"),
    )
    result = get_gateway(gateway).initiate(payment)
    payment.status = result.status
    payment.gateway_reference = result.reference
    payment.save(update_fields=["status", "gateway_reference"])
    return payment


@transaction.atomic
def approve_payment(payment: Payment, reviewer) -> Payment:
    """Approve a payment → mark order paid → auto-create enrollment."""
    result = get_gateway(payment.gateway).verify(payment, approve=True)

    payment.status = result.status
    payment.reviewed_by = reviewer
    payment.reviewed_at = timezone.now()
    payment.save(update_fields=["status", "reviewed_by", "reviewed_at"])

    order = payment.order
    order.status = OrderStatus.PAID
    order.transaction_id = payment.transaction_id
    order.payment_method = payment.gateway
    order.save(update_fields=["status", "transaction_id", "payment_method"])

    # Consume the coupon (if any) once the sale is confirmed.
    if order.coupon_id:
        order.coupon.used_count = (order.coupon.used_count or 0) + 1
        order.coupon.save(update_fields=["used_count"])

    enrollment = enroll_student(order.student, order.course, order=order)

    notify(
        order.student,
        title="Payment Approved",
        message=f"Your payment for {order.course.title} was approved.",
        kind=Notification.Kind.PAYMENT,
        url=order.course.get_absolute_url(),
        email=True,
    )
    return payment


@transaction.atomic
def reject_payment(payment: Payment, reviewer, note: str = "") -> Payment:
    get_gateway(payment.gateway).verify(payment, approve=False)
    payment.status = PaymentStatus.REJECTED
    payment.reviewed_by = reviewer
    payment.reviewed_at = timezone.now()
    payment.admin_note = note
    payment.save(update_fields=["status", "reviewed_by", "reviewed_at", "admin_note"])

    order = payment.order
    order.status = OrderStatus.FAILED
    order.save(update_fields=["status"])

    notify(
        order.student,
        title="Payment Rejected",
        message=f"Your payment for {order.course.title} was rejected. {note}",
        kind=Notification.Kind.PAYMENT,
        url="",
        email=True,
    )
    return payment
