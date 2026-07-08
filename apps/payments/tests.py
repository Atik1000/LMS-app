"""Tests for the payment → enrollment pipeline and coupon logic."""
from decimal import Decimal

from django.test import TestCase

from apps.accounts.models import Role, User
from apps.courses.models import Course, CourseStatus
from apps.orders.models import Coupon, OrderStatus
from apps.orders.services import create_order, price_breakdown
from apps.payments.models import PaymentStatus
from apps.payments.services import approve_payment, create_payment, reject_payment
from apps.students.models import Enrollment


class CouponTests(TestCase):
    def test_percentage_discount(self):
        coupon = Coupon.objects.create(
            code="save20", discount_type=Coupon.DiscountType.PERCENT, value=Decimal("20")
        )
        self.assertEqual(coupon.code, "SAVE20")  # upper-cased on save
        self.assertEqual(coupon.compute_discount(Decimal("1000")), Decimal("200.00"))

    def test_fixed_discount_capped_at_amount(self):
        coupon = Coupon.objects.create(
            code="flat", discount_type=Coupon.DiscountType.FIXED, value=Decimal("2000")
        )
        self.assertEqual(coupon.compute_discount(Decimal("500")), Decimal("500.00"))

    def test_minimum_purchase_rule(self):
        coupon = Coupon.objects.create(
            code="min", discount_type=Coupon.DiscountType.PERCENT, value=Decimal("10"),
            minimum_purchase=Decimal("1000"),
        )
        ok, _ = coupon.is_valid_for(Decimal("500"))
        self.assertFalse(ok)


class PaymentPipelineTests(TestCase):
    def setUp(self):
        self.instructor = User.objects.create_user(
            "teacher", "t@x.com", "pass12345", role=Role.INSTRUCTOR
        )
        self.student = User.objects.create_user(
            "stud", "s@x.com", "pass12345", role=Role.STUDENT
        )
        self.admin = User.objects.create_superuser("admin", "a@x.com", "pass12345")
        self.course = Course.objects.create(
            title="Paid", instructor=self.instructor,
            status=CourseStatus.PUBLISHED, price=Decimal("1000"),
        )

    def test_price_breakdown_with_coupon(self):
        coupon = Coupon.objects.create(
            code="c", discount_type=Coupon.DiscountType.PERCENT, value=Decimal("25")
        )
        price, discount, total = price_breakdown(self.course, coupon)
        self.assertEqual(total, Decimal("750.00"))

    def test_approval_creates_enrollment(self):
        order = create_order(self.student, self.course)
        self.assertEqual(order.status, OrderStatus.PENDING)
        payment = create_payment(order, "manual", transaction_id="TXN1")
        self.assertEqual(payment.status, PaymentStatus.PENDING)

        approve_payment(payment, self.admin)
        order.refresh_from_db()
        payment.refresh_from_db()

        self.assertEqual(order.status, OrderStatus.PAID)
        self.assertEqual(payment.status, PaymentStatus.APPROVED)
        self.assertTrue(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_rejection_marks_order_failed_no_enrollment(self):
        order = create_order(self.student, self.course)
        payment = create_payment(order, "manual", transaction_id="TXN2")
        reject_payment(payment, self.admin, note="Invalid txn")
        order.refresh_from_db()

        self.assertEqual(order.status, OrderStatus.FAILED)
        self.assertFalse(
            Enrollment.objects.filter(student=self.student, course=self.course).exists()
        )

    def test_coupon_usage_incremented_on_approval(self):
        coupon = Coupon.objects.create(
            code="once", discount_type=Coupon.DiscountType.PERCENT, value=Decimal("10")
        )
        order = create_order(self.student, self.course, coupon=coupon)
        payment = create_payment(order, "manual", transaction_id="TXN3")
        approve_payment(payment, self.admin)
        coupon.refresh_from_db()
        self.assertEqual(coupon.used_count, 1)
