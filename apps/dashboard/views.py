"""Admin/instructor dashboard: analytics, CRUD, payment review, reports."""
from django.contrib import messages
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.generic import (
    CreateView,
    DeleteView,
    ListView,
    TemplateView,
    UpdateView,
)

from apps.accounts.models import Role, User
from apps.common.mixins import AdminRequiredMixin, StaffAreaMixin
from apps.courses.models import Category, Course, CourseStatus, Lesson, Section
from apps.orders.models import Coupon, Order, OrderStatus
from apps.payments.models import Payment, PaymentStatus
from apps.payments.services import approve_payment, reject_payment
from apps.students.models import Enrollment, Review
from .forms import (
    CategoryForm,
    CouponForm,
    CourseForm,
    LessonForm,
    SectionForm,
    SiteSettingForm,
)


# ---------------------------------------------------------------------------
# Helpers — scope querysets so instructors see only their own data
# ---------------------------------------------------------------------------
def scoped_courses(user):
    qs = Course.objects.all()
    if not user.is_admin:
        qs = qs.filter(instructor=user)
    return qs


# ---------------------------------------------------------------------------
# Dashboard home + charts
# ---------------------------------------------------------------------------
class DashboardHomeView(StaffAreaMixin, TemplateView):
    template_name = "dashboard/home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        courses = scoped_courses(user)
        paid_orders = Order.objects.filter(status=OrderStatus.PAID, course__in=courses)

        ctx["total_students"] = User.objects.filter(role=Role.STUDENT).count()
        ctx["total_courses"] = courses.count()
        ctx["total_orders"] = paid_orders.count()
        ctx["total_revenue"] = paid_orders.aggregate(s=Sum("total"))["s"] or 0
        ctx["active_students"] = (
            Enrollment.objects.filter(course__in=courses, status="active")
            .values("student").distinct().count()
        )
        ctx["pending_payments"] = Payment.objects.filter(
            status=PaymentStatus.PENDING, order__course__in=courses
        ).count()

        ctx["recent_purchases"] = (
            paid_orders.select_related("student", "course").order_by("-created_at")[:6]
        )
        ctx["recent_enrollments"] = (
            Enrollment.objects.filter(course__in=courses)
            .select_related("student", "course").order_by("-created_at")[:6]
        )

        # --- Charts (last 6 months) ---
        ctx["revenue_chart"] = self._monthly_series(
            paid_orders, "created_at", "total", agg="sum"
        )
        ctx["registration_chart"] = self._monthly_series(
            User.objects.filter(role=Role.STUDENT), "date_joined", None, agg="count"
        )
        ctx["sales_chart"] = self._course_sales(paid_orders)
        return ctx

    @staticmethod
    def _monthly_series(qs, date_field, value_field, agg="count"):
        six_months_ago = timezone.now() - timezone.timedelta(days=180)
        qs = qs.filter(**{f"{date_field}__gte": six_months_ago})
        aggregate = Sum(value_field) if agg == "sum" else Count("id")
        rows = (
            qs.annotate(month=TruncMonth(date_field))
            .values("month")
            .annotate(value=aggregate)
            .order_by("month")
        )
        labels = [r["month"].strftime("%b %Y") for r in rows if r["month"]]
        data = [float(r["value"] or 0) for r in rows if r["month"]]
        return {"labels": labels, "data": data}

    @staticmethod
    def _course_sales(paid_orders):
        rows = (
            paid_orders.values("course__title")
            .annotate(count=Count("id"))
            .order_by("-count")[:6]
        )
        return {
            "labels": [r["course__title"][:24] for r in rows],
            "data": [r["count"] for r in rows],
        }


# ---------------------------------------------------------------------------
# Course CRUD
# ---------------------------------------------------------------------------
class CourseListDashView(StaffAreaMixin, ListView):
    template_name = "dashboard/courses/list.html"
    context_object_name = "courses"
    paginate_by = 12

    def get_queryset(self):
        qs = scoped_courses(self.request.user).select_related("category", "instructor")
        if status := self.request.GET.get("status"):
            qs = qs.filter(status=status)
        if q := self.request.GET.get("q"):
            qs = qs.filter(title__icontains=q)
        return qs


class CourseCreateView(StaffAreaMixin, CreateView):
    model = Course
    form_class = CourseForm
    template_name = "dashboard/courses/form.html"

    def form_valid(self, form):
        form.instance.instructor = self.request.user
        messages.success(self.request, "Course created. Now add sections & lessons.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("dashboard:course_curriculum", kwargs={"pk": self.object.pk})


class CourseUpdateView(StaffAreaMixin, UpdateView):
    model = Course
    form_class = CourseForm
    template_name = "dashboard/courses/form.html"

    def get_queryset(self):
        return scoped_courses(self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Course updated.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy("dashboard:courses")


class CourseDeleteView(StaffAreaMixin, DeleteView):
    model = Course
    template_name = "dashboard/confirm_delete.html"
    success_url = reverse_lazy("dashboard:courses")

    def get_queryset(self):
        return scoped_courses(self.request.user)


class CourseCurriculumView(StaffAreaMixin, TemplateView):
    """Manage sections + lessons for a single course."""

    template_name = "dashboard/courses/curriculum.html"

    def get_course(self):
        return get_object_or_404(scoped_courses(self.request.user), pk=self.kwargs["pk"])

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        course = self.get_course()
        ctx["course"] = course
        ctx["sections"] = course.sections.prefetch_related("lessons")
        ctx["section_form"] = SectionForm()
        ctx["lesson_form"] = LessonForm(course=course)
        return ctx


# --- Section actions ---
class SectionCreateView(StaffAreaMixin, CreateView):
    model = Section
    form_class = SectionForm

    def post(self, request, pk):
        course = get_object_or_404(scoped_courses(request.user), pk=pk)
        form = SectionForm(request.POST)
        if form.is_valid():
            section = form.save(commit=False)
            section.course = course
            section.save()
            messages.success(request, "Section added.")
        return redirect("dashboard:course_curriculum", pk=pk)


class SectionDeleteView(StaffAreaMixin, DeleteView):
    model = Section

    def post(self, request, pk):
        section = get_object_or_404(Section, pk=pk)
        course_pk = section.course_id
        if section.course.instructor_id == request.user.id or request.user.is_admin:
            section.delete()
            messages.success(request, "Section deleted.")
        return redirect("dashboard:course_curriculum", pk=course_pk)


# --- Lesson actions ---
class LessonCreateView(StaffAreaMixin, CreateView):
    model = Lesson
    form_class = LessonForm

    def post(self, request, pk):
        course = get_object_or_404(scoped_courses(request.user), pk=pk)
        form = LessonForm(request.POST, request.FILES, course=course)
        if form.is_valid():
            form.save()
            messages.success(request, "Lesson added.")
        else:
            messages.error(request, "Could not add lesson. Check the fields.")
        return redirect("dashboard:course_curriculum", pk=pk)


class LessonUpdateView(StaffAreaMixin, UpdateView):
    model = Lesson
    form_class = LessonForm
    template_name = "dashboard/courses/lesson_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["course"] = self.object.section.course
        return kwargs

    def get_success_url(self):
        return reverse_lazy(
            "dashboard:course_curriculum", kwargs={"pk": self.object.section.course_id}
        )


class LessonDeleteView(StaffAreaMixin, DeleteView):
    model = Lesson

    def post(self, request, pk):
        lesson = get_object_or_404(Lesson, pk=pk)
        course_pk = lesson.section.course_id
        lesson.delete()
        messages.success(request, "Lesson deleted.")
        return redirect("dashboard:course_curriculum", pk=course_pk)


# ---------------------------------------------------------------------------
# Category CRUD
# ---------------------------------------------------------------------------
class CategoryListView(StaffAreaMixin, ListView):
    template_name = "dashboard/categories/list.html"
    context_object_name = "categories"
    queryset = Category.objects.all()
    paginate_by = 20


class CategoryCreateView(StaffAreaMixin, CreateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/categories/form.html"
    success_url = reverse_lazy("dashboard:categories")


class CategoryUpdateView(StaffAreaMixin, UpdateView):
    model = Category
    form_class = CategoryForm
    template_name = "dashboard/categories/form.html"
    success_url = reverse_lazy("dashboard:categories")


class CategoryDeleteView(AdminRequiredMixin, DeleteView):
    model = Category
    template_name = "dashboard/confirm_delete.html"
    success_url = reverse_lazy("dashboard:categories")


# ---------------------------------------------------------------------------
# Students
# ---------------------------------------------------------------------------
class StudentListView(StaffAreaMixin, ListView):
    template_name = "dashboard/students/list.html"
    context_object_name = "students"
    paginate_by = 25

    def get_queryset(self):
        qs = User.objects.filter(role=Role.STUDENT).annotate(
            enrolled=Count("enrollments", distinct=True)
        )
        if q := self.request.GET.get("q"):
            qs = qs.filter(Q(email__icontains=q) | Q(username__icontains=q))
        return qs.order_by("-date_joined")


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
class OrderListView(StaffAreaMixin, ListView):
    template_name = "dashboard/orders/list.html"
    context_object_name = "orders"
    paginate_by = 25

    def get_queryset(self):
        qs = Order.objects.select_related("student", "course")
        if not self.request.user.is_admin:
            qs = qs.filter(course__instructor=self.request.user)
        if status := self.request.GET.get("status"):
            qs = qs.filter(status=status)
        return qs


# ---------------------------------------------------------------------------
# Payments — the manual verification queue
# ---------------------------------------------------------------------------
class PaymentListView(StaffAreaMixin, ListView):
    template_name = "dashboard/payments/list.html"
    context_object_name = "payments"
    paginate_by = 25

    def get_queryset(self):
        qs = Payment.objects.select_related("order__student", "order__course")
        if not self.request.user.is_admin:
            qs = qs.filter(order__course__instructor=self.request.user)
        if status := self.request.GET.get("status", "pending"):
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["current_status"] = self.request.GET.get("status", "pending")
        return ctx


class PaymentApproveView(StaffAreaMixin, TemplateView):
    def post(self, request, pk):
        payment = get_object_or_404(Payment, pk=pk)
        if not request.user.is_admin and payment.order.course.instructor_id != request.user.id:
            messages.error(request, "Not allowed.")
            return redirect("dashboard:payments")
        approve_payment(payment, request.user)
        messages.success(request, f"Payment approved. {payment.order.student} enrolled.")
        return redirect("dashboard:payments")


class PaymentRejectView(StaffAreaMixin, TemplateView):
    def post(self, request, pk):
        payment = get_object_or_404(Payment, pk=pk)
        note = request.POST.get("note", "")
        reject_payment(payment, request.user, note=note)
        messages.warning(request, "Payment rejected.")
        return redirect("dashboard:payments")


# ---------------------------------------------------------------------------
# Coupons CRUD
# ---------------------------------------------------------------------------
class CouponListView(AdminRequiredMixin, ListView):
    template_name = "dashboard/coupons/list.html"
    context_object_name = "coupons"
    queryset = Coupon.objects.all()
    paginate_by = 25


class CouponCreateView(AdminRequiredMixin, CreateView):
    model = Coupon
    form_class = CouponForm
    template_name = "dashboard/coupons/form.html"
    success_url = reverse_lazy("dashboard:coupons")


class CouponUpdateView(AdminRequiredMixin, UpdateView):
    model = Coupon
    form_class = CouponForm
    template_name = "dashboard/coupons/form.html"
    success_url = reverse_lazy("dashboard:coupons")


class CouponDeleteView(AdminRequiredMixin, DeleteView):
    model = Coupon
    template_name = "dashboard/confirm_delete.html"
    success_url = reverse_lazy("dashboard:coupons")


# ---------------------------------------------------------------------------
# Reviews moderation
# ---------------------------------------------------------------------------
class ReviewModerationView(StaffAreaMixin, ListView):
    template_name = "dashboard/reviews.html"
    context_object_name = "reviews"
    paginate_by = 25

    def get_queryset(self):
        qs = Review.objects.select_related("student", "course")
        if not self.request.user.is_admin:
            qs = qs.filter(course__instructor=self.request.user)
        return qs


class ReviewApproveView(StaffAreaMixin, TemplateView):
    def post(self, request, pk):
        review = get_object_or_404(Review, pk=pk)
        review.is_approved = not review.is_approved
        review.save(update_fields=["is_approved"])
        return redirect("dashboard:reviews")


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------
class SettingsView(AdminRequiredMixin, UpdateView):
    form_class = SiteSettingForm
    template_name = "dashboard/settings.html"
    success_url = reverse_lazy("dashboard:settings")

    def get_object(self, queryset=None):
        from apps.core.models import SiteSetting
        return SiteSetting.load()

    def form_valid(self, form):
        messages.success(self.request, "Settings saved.")
        return super().form_valid(form)


# ---------------------------------------------------------------------------
# Reports  (rendered page; exports live in reports.py)
# ---------------------------------------------------------------------------
class ReportsView(StaffAreaMixin, TemplateView):
    template_name = "dashboard/reports.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        courses = scoped_courses(self.request.user)
        paid = Order.objects.filter(status=OrderStatus.PAID, course__in=courses)

        ctx["total_revenue"] = paid.aggregate(s=Sum("total"))["s"] or 0
        ctx["best_selling"] = (
            paid.values("course__title")
            .annotate(sales=Count("id"), revenue=Sum("total"))
            .order_by("-sales")[:10]
        )
        ctx["completion"] = self._completion_stats(courses)
        ctx["student_growth"] = User.objects.filter(role=Role.STUDENT).count()
        return ctx

    @staticmethod
    def _completion_stats(courses):
        data = []
        for course in courses[:10]:
            enrollments = course.enrollments.all()
            total = enrollments.count()
            completed = sum(1 for e in enrollments if e.is_completed)
            rate = int((completed / total) * 100) if total else 0
            data.append({"course": course.title, "total": total, "completed": completed, "rate": rate})
        return data
