"""Service layer for enrollment and progress operations."""
from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import notify
from .models import Enrollment, EnrollmentStatus, LessonProgress


@transaction.atomic
def enroll_student(student, course, order=None, expiry_date=None) -> Enrollment:
    """Create (or reactivate) an active enrollment. Idempotent per (student, course)."""
    enrollment, created = Enrollment.objects.get_or_create(
        student=student,
        course=course,
        defaults={
            "order": order,
            "expiry_date": expiry_date,
            "status": EnrollmentStatus.ACTIVE,
            "purchase_date": timezone.now(),
        },
    )
    if not created:
        enrollment.status = EnrollmentStatus.ACTIVE
        if order:
            enrollment.order = order
        if expiry_date:
            enrollment.expiry_date = expiry_date
        enrollment.save(update_fields=["status", "order", "expiry_date"])

    if created:
        notify(
            student,
            title="Enrollment Successful",
            message=f'You are now enrolled in "{course.title}". Start learning!',
            kind=Notification.Kind.ENROLLMENT,
            url=course.get_absolute_url(),
            email=True,
        )
    return enrollment


@transaction.atomic
def update_lesson_progress(enrollment, lesson, watch_percent=None, completed=None):
    """Update per-lesson progress and remember the last watched lesson."""
    progress, _ = LessonProgress.objects.get_or_create(enrollment=enrollment, lesson=lesson)

    if watch_percent is not None:
        progress.watch_percent = max(progress.watch_percent, min(int(watch_percent), 100))
    if completed:
        progress.is_completed = True
        progress.watch_percent = 100
        progress.completed_at = timezone.now()
    progress.save()

    enrollment.last_lesson = lesson
    update_fields = ["last_lesson"]

    # Course completion check (triggers certificate signal via save).
    if enrollment.is_completed and not enrollment.completed_at:
        enrollment.completed_at = timezone.now()
        update_fields.append("completed_at")
    enrollment.save(update_fields=update_fields)
    return progress
