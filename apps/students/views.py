"""Student portal views."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.views.generic import ListView, TemplateView

from apps.common.mixins import StudentRequiredMixin
from apps.courses.models import Course
from apps.orders.models import Order
from .models import Enrollment, Wishlist


class StudentDashboardView(StudentRequiredMixin, TemplateView):
    template_name = "students/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        enrollments = (
            Enrollment.objects.filter(student=user)
            .select_related("course", "last_lesson")
            .order_by("-created_at")
        )
        ctx["enrollments"] = enrollments
        ctx["in_progress"] = [e for e in enrollments if not e.is_completed][:4]
        ctx["completed_courses"] = [e for e in enrollments if e.is_completed]
        ctx["stats"] = {
            "enrolled": enrollments.count(),
            "completed": sum(1 for e in enrollments if e.is_completed),
            "certificates": user.certificates.count(),
            "wishlist": user.wishlist.count(),
        }
        ctx["certificates"] = user.certificates.select_related("course")[:5]
        return ctx


class MyCoursesView(StudentRequiredMixin, ListView):
    template_name = "students/my_courses.html"
    context_object_name = "enrollments"
    paginate_by = 9

    def get_queryset(self):
        return (
            Enrollment.objects.filter(student=self.request.user)
            .select_related("course", "last_lesson")
            .order_by("-created_at")
        )


class WishlistView(StudentRequiredMixin, ListView):
    template_name = "students/wishlist.html"
    context_object_name = "wishlist_items"
    paginate_by = 12

    def get_queryset(self):
        return Wishlist.objects.filter(student=self.request.user).select_related("course")


class MyOrdersView(StudentRequiredMixin, ListView):
    template_name = "students/orders.html"
    context_object_name = "orders"
    paginate_by = 15

    def get_queryset(self):
        return (
            Order.objects.filter(student=self.request.user)
            .select_related("course")
            .prefetch_related("payments")
        )


class MyCertificatesView(StudentRequiredMixin, ListView):
    template_name = "students/certificates.html"
    context_object_name = "certificates"

    def get_queryset(self):
        return self.request.user.certificates.select_related("course", "course__instructor")


@login_required
@require_POST
def toggle_wishlist(request, slug):
    course = get_object_or_404(Course, slug=slug)
    item = Wishlist.objects.filter(student=request.user, course=course).first()
    if item:
        item.delete()
        added = False
    else:
        Wishlist.objects.create(student=request.user, course=course)
        added = True

    if request.headers.get("HX-Request") or request.headers.get("x-requested-with"):
        return JsonResponse({"added": added})
    messages.success(request, "Added to wishlist." if added else "Removed from wishlist.")
    return redirect("courses:detail", slug=slug)
