"""Live class views — instructor management + guarded student join."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from apps.common.mixins import StaffAreaMixin
from django.views.generic import CreateView, ListView, UpdateView
from django.urls import reverse_lazy

from .forms import LiveClassForm
from .models import LiveClass, LiveClassStatus
from .services import schedule_live_class, start_live_class


# --------------------------------------------------------------------------
# Instructor / admin management (dashboard)
# --------------------------------------------------------------------------
def _scoped(user):
    qs = LiveClass.objects.select_related("course", "instructor")
    return qs if user.is_admin else qs.filter(instructor=user)


class LiveClassListView(StaffAreaMixin, ListView):
    template_name = "live/dashboard_list.html"
    context_object_name = "classes"
    paginate_by = 20

    def get_queryset(self):
        return _scoped(self.request.user)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        now = timezone.now()
        qs = _scoped(self.request.user)
        ctx["upcoming"] = qs.filter(scheduled_at__gte=now).exclude(status=LiveClassStatus.CANCELLED)
        ctx["past"] = qs.filter(scheduled_at__lt=now)
        return ctx


class LiveClassCreateView(StaffAreaMixin, CreateView):
    model = LiveClass
    form_class = LiveClassForm
    template_name = "live/dashboard_form.html"
    success_url = reverse_lazy("live:manage")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instructor"] = self.request.user
        return kwargs

    def form_valid(self, form):
        live = form.save(commit=False)
        live.instructor = self.request.user
        # Generate link + notify enrolled students.
        schedule_live_class(live)
        count = live.course.enrollments.filter(status="active").count()
        messages.success(
            self.request,
            f'Live class scheduled and {count} enrolled student(s) notified. '
            f"Meet link: {live.meeting_link}",
        )
        return redirect(self.success_url)


class LiveClassUpdateView(StaffAreaMixin, UpdateView):
    model = LiveClass
    form_class = LiveClassForm
    template_name = "live/dashboard_form.html"
    success_url = reverse_lazy("live:manage")

    def get_queryset(self):
        return _scoped(self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instructor"] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Live class updated.")
        return super().form_valid(form)


@login_required
def start_class(request, pk):
    live = get_object_or_404(_scoped(request.user), pk=pk)
    start_live_class(live)
    messages.success(request, "Class is live — students have been notified. Opening Meet…")
    return redirect(live.meeting_link)


@login_required
def end_class(request, pk):
    live = get_object_or_404(_scoped(request.user), pk=pk)
    live.status = LiveClassStatus.ENDED
    live.save(update_fields=["status"])
    messages.info(request, "Live class marked as ended.")
    return redirect("live:manage")


@login_required
def cancel_class(request, pk):
    live = get_object_or_404(_scoped(request.user), pk=pk)
    live.status = LiveClassStatus.CANCELLED
    live.save(update_fields=["status"])
    from .services import notify_enrolled_students
    notify_enrolled_students(
        live, subject=f"Live Class Cancelled: {live.title}",
        body=f'The live class "{live.title}" has been cancelled.',
    )
    messages.warning(request, "Live class cancelled and students notified.")
    return redirect("live:manage")


# --------------------------------------------------------------------------
# Student-facing (enrollment-guarded)
# --------------------------------------------------------------------------
class MyLiveClassesView(ListView):
    template_name = "live/student_list.html"
    context_object_name = "classes"
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("accounts:login")
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        # Only classes for courses the student is actively enrolled in.
        course_ids = self.request.user.enrollments.filter(status="active").values_list(
            "course_id", flat=True
        )
        return (
            LiveClass.objects.filter(course_id__in=course_ids)
            .exclude(status=LiveClassStatus.CANCELLED)
            .select_related("course", "instructor")
        )


@login_required
def join_class(request, pk):
    """Join a live class — verifies enrollment on every request."""
    live = get_object_or_404(LiveClass.objects.select_related("course"), pk=pk)
    user = request.user

    is_owner = live.instructor_id == user.id or user.is_admin
    is_enrolled = live.course.is_enrolled(user)

    if not (is_owner or is_enrolled):
        messages.error(request, "You must be enrolled in this course to join the live class.")
        return redirect("courses:detail", slug=live.course.slug)

    if live.status == LiveClassStatus.CANCELLED:
        messages.warning(request, "This live class was cancelled.")
        return redirect("live:my_classes")

    return render(request, "live/join.html", {"live": live, "is_owner": is_owner})
