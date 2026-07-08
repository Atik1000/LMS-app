"""Public course catalogue + protected lesson watching."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView

from apps.students.models import Enrollment, LessonProgress, Review
from apps.students.services import update_lesson_progress
from .models import Category, Course, CourseStatus, Lesson


class CourseListView(ListView):
    """Public, filterable course catalogue."""

    model = Course
    template_name = "courses/course_list.html"
    context_object_name = "courses"
    paginate_by = 9

    def get_queryset(self):
        qs = Course.objects.published().with_stats().select_related("instructor", "category")
        params = self.request.GET

        if category := params.get("category"):
            qs = qs.filter(category__slug=category)
        if level := params.get("level"):
            qs = qs.filter(level=level)
        if q := params.get("q"):
            qs = qs.filter(
                Q(title__icontains=q) | Q(subtitle__icontains=q) | Q(tags__icontains=q)
            )
        sort = params.get("sort", "newest")
        ordering = {
            "newest": "-created_at",
            "price_low": "current_price",  # handled below (property) → fallback price
            "price_high": "-price",
            "popular": "-student_count",
        }
        if sort == "price_low":
            qs = qs.order_by("price")
        else:
            qs = qs.order_by(ordering.get(sort, "-created_at"))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["categories"] = Category.objects.filter(is_active=True)
        ctx["current_category"] = self.request.GET.get("category", "")
        ctx["current_level"] = self.request.GET.get("level", "")
        ctx["current_sort"] = self.request.GET.get("sort", "newest")
        ctx["query"] = self.request.GET.get("q", "")
        return ctx


class CourseDetailView(DetailView):
    model = Course
    template_name = "courses/course_detail.html"
    context_object_name = "course"

    def get_queryset(self):
        # Non-staff can only view published courses.
        user = self.request.user
        base = Course.objects.select_related("instructor", "category").prefetch_related(
            "sections__lessons"
        )
        if user.is_authenticated and (user.is_admin or user.is_instructor):
            return base
        return base.filter(status=CourseStatus.PUBLISHED)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        course = self.object
        user = self.request.user
        ctx["sections"] = course.sections.prefetch_related("lessons").all()
        ctx["is_enrolled"] = course.is_enrolled(user)
        ctx["reviews"] = course.reviews.filter(is_approved=True).select_related("student")[:10]
        if user.is_authenticated:
            ctx["in_wishlist"] = course.wishlisted_by.filter(student=user).exists()
            ctx["user_review"] = course.reviews.filter(student=user).first()
        return ctx


def _get_accessible_lesson(request, slug, lesson_id):
    """Fetch a lesson and enforce the access policy — the single guard point."""
    lesson = get_object_or_404(
        Lesson.objects.select_related("section__course"),
        pk=lesson_id,
        section__course__slug=slug,
    )
    if not lesson.can_access(request.user):
        # Distinguish "must log in / buy" from truly hidden.
        raise PermissionDenied
    return lesson


@login_required
def watch_lesson(request, slug, lesson_id):
    """Protected lesson player. Enrollment is verified on every request."""
    course = get_object_or_404(Course, slug=slug)
    lesson = get_object_or_404(
        Lesson.objects.select_related("section__course"),
        pk=lesson_id,
        section__course=course,
    )

    is_enrolled = course.is_enrolled(request.user)
    can_view = lesson.can_access(request.user)

    if not can_view:
        # Not a preview and not enrolled → send to buy page (never leak the video).
        messages.warning(request, "Purchase this course to access this lesson.")
        return redirect("courses:detail", slug=slug)

    enrollment = None
    completed_ids = set()
    if is_enrolled:
        enrollment = Enrollment.objects.filter(student=request.user, course=course).first()
        if enrollment:
            # Track "continue watching".
            enrollment.last_lesson = lesson
            enrollment.save(update_fields=["last_lesson"])
            completed_ids = set(
                enrollment.course_progress.filter(is_completed=True).values_list(
                    "lesson_id", flat=True
                )
            )

    context = {
        "course": course,
        "lesson": lesson,
        "sections": course.sections.prefetch_related("lessons").all(),
        "is_enrolled": is_enrolled,
        "enrollment": enrollment,
        "completed_ids": completed_ids,
    }
    return render(request, "courses/watch.html", context)


@login_required
@require_POST
def toggle_lesson_complete(request, slug, lesson_id):
    """Mark a lesson complete/incomplete (AJAX). Requires enrollment."""
    course = get_object_or_404(Course, slug=slug)
    lesson = get_object_or_404(Lesson, pk=lesson_id, section__course=course)
    enrollment = get_object_or_404(Enrollment, student=request.user, course=course)

    progress, _ = LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)
    if progress.is_completed:
        progress.is_completed = False
        progress.completed_at = None
        progress.save(update_fields=["is_completed", "completed_at"])
    else:
        update_lesson_progress(enrollment, lesson, watch_percent=100, completed=True)

    enrollment.refresh_from_db()
    return JsonResponse(
        {
            "completed": not progress.is_completed if progress.is_completed else True,
            "progress_percent": enrollment.progress_percent,
            "course_completed": enrollment.is_completed,
        }
    )


@login_required
@require_POST
def submit_review(request, slug):
    course = get_object_or_404(Course, slug=slug)
    if not course.is_enrolled(request.user):
        messages.error(request, "Only enrolled students can review this course.")
        return redirect("courses:detail", slug=slug)

    rating = int(request.POST.get("rating", 5))
    comment = request.POST.get("comment", "").strip()
    Review.objects.update_or_create(
        course=course,
        student=request.user,
        defaults={"rating": max(1, min(rating, 5)), "comment": comment, "is_approved": False},
    )
    messages.success(request, "Thanks for your review! It will appear once approved.")
    return redirect("courses:detail", slug=slug)
