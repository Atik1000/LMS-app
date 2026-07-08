"""Student-facing models: Enrollment, Progress, Wishlist, Review."""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.courses.models import Course, Lesson


class EnrollmentStatus(models.TextChoices):
    ACTIVE = "active", "Active"
    EXPIRED = "expired", "Expired"
    CANCELLED = "cancelled", "Cancelled"


class Enrollment(TimeStampedModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollments"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="enrollments")
    order = models.ForeignKey(
        "orders.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="enrollments"
    )

    purchase_date = models.DateTimeField(default=timezone.now)
    expiry_date = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20, choices=EnrollmentStatus.choices, default=EnrollmentStatus.ACTIVE
    )

    last_lesson = models.ForeignKey(
        Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("student", "course")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student} → {self.course}"

    @property
    def is_active(self):
        if self.status != EnrollmentStatus.ACTIVE:
            return False
        if self.expiry_date and self.expiry_date < timezone.now():
            return False
        return True

    @property
    def completed_lessons_count(self):
        return self.course_progress.filter(is_completed=True).count()

    @property
    def total_lessons(self):
        return self.course.total_lessons

    @property
    def progress_percent(self):
        total = self.total_lessons
        if not total:
            return 0
        return int((self.completed_lessons_count / total) * 100)

    @property
    def is_completed(self):
        return self.total_lessons > 0 and self.completed_lessons_count >= self.total_lessons

    @property
    def course_progress(self):
        return LessonProgress.objects.filter(
            enrollment=self, lesson__section__course=self.course
        )


class LessonProgress(TimeStampedModel):
    """Per-lesson watch/completion tracking for an enrollment."""

    enrollment = models.ForeignKey(
        Enrollment, on_delete=models.CASCADE, related_name="lesson_progress"
    )
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="progress")
    is_completed = models.BooleanField(default=False)
    watch_percent = models.PositiveIntegerField(
        default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("enrollment", "lesson")
        verbose_name_plural = "Lesson progress"

    def __str__(self):
        return f"{self.enrollment.student} · {self.lesson} · {self.watch_percent}%"

    def mark_completed(self):
        if not self.is_completed:
            self.is_completed = True
            self.watch_percent = 100
            self.completed_at = timezone.now()
            self.save(update_fields=["is_completed", "watch_percent", "completed_at"])


class Wishlist(TimeStampedModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist"
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="wishlisted_by")

    class Meta:
        unique_together = ("student", "course")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student} ♥ {self.course}"


class Review(TimeStampedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="reviews")
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews"
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(blank=True)
    is_approved = models.BooleanField(default=False)

    class Meta:
        unique_together = ("course", "student")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.student} · {self.course} · {self.rating}★"
