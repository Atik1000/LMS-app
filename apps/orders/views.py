"""Checkout & purchase flow."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.models import SiteSetting
from apps.courses.models import Course, CourseStatus
from apps.payments.services import create_payment
from apps.students.services import enroll_student
from .forms import CouponApplyForm, ManualPaymentForm
from .models import Coupon
from .services import create_order, price_breakdown


def _get_valid_coupon(code):
    if not code:
        return None
    try:
        return Coupon.objects.get(code=code.upper().strip(), is_active=True)
    except Coupon.DoesNotExist:
        return None


@login_required
def checkout(request, slug):
    """Manual-payment checkout: shows instructions + proof form + coupon."""
    course = get_object_or_404(Course, slug=slug, status=CourseStatus.PUBLISHED)

    # Already enrolled? Straight to the classroom.
    if course.is_enrolled(request.user):
        messages.info(request, "You already own this course.")
        return redirect("courses:detail", slug=slug)

    coupon = _get_valid_coupon(request.session.get(f"coupon_{course.id}"))
    price, discount, total = price_breakdown(course, coupon)
    payment_form = ManualPaymentForm()

    if request.method == "POST":
        action = request.POST.get("action")

        # --- Apply / remove coupon ---
        if action == "apply_coupon":
            code = request.POST.get("code", "").strip()
            coupon_obj = _get_valid_coupon(code)
            if coupon_obj:
                ok, msg = coupon_obj.is_valid_for(course.current_price)
                if ok:
                    request.session[f"coupon_{course.id}"] = coupon_obj.code
                    messages.success(request, msg)
                else:
                    messages.error(request, msg)
            else:
                messages.error(request, "Invalid coupon code.")
            return redirect("orders:checkout", slug=slug)

        # --- Free course: enroll instantly ---
        if course.is_free or total == 0:
            order = create_order(request.user, course, coupon, payment_method="free")
            order.status = "paid"
            order.save(update_fields=["status"])
            enroll_student(request.user, course, order=order)
            request.session.pop(f"coupon_{course.id}", None)
            messages.success(request, "Enrolled successfully! Start learning.")
            return redirect("courses:detail", slug=slug)

        # --- Manual paid checkout ---
        payment_form = ManualPaymentForm(request.POST, request.FILES)
        if payment_form.is_valid():
            order = create_order(request.user, course, coupon, payment_method="manual")
            create_payment(
                order,
                gateway="manual",
                payment_number=payment_form.cleaned_data["payment_number"],
                transaction_id=payment_form.cleaned_data["transaction_id"],
                screenshot=payment_form.cleaned_data.get("screenshot"),
            )
            request.session.pop(f"coupon_{course.id}", None)
            messages.success(
                request,
                "Payment submitted! Your enrollment will activate once an admin verifies it.",
            )
            return redirect("orders:success", order_number=order.order_number)

    context = {
        "course": course,
        "coupon": coupon,
        "price": price,
        "discount": discount,
        "total": total,
        "payment_form": payment_form,
        "coupon_form": CouponApplyForm(),
        "site": SiteSetting.load(),
    }
    return render(request, "orders/checkout.html", context)


@login_required
def order_success(request, order_number):
    from .models import Order

    order = get_object_or_404(Order, order_number=order_number, student=request.user)
    return render(request, "orders/success.html", {"order": order})
