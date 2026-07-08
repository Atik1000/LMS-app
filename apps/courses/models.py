"""Course catalogue models: Category, Course, Section, Lesson."""
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Avg, Count
from django.urls import reverse

from apps.common.models import TimeStampedModel, unique_slugify
from apps.common.utils import extract_youtube_id, youtube_embed_url, youtube_thumbnail_url


# ---------------------------------------------------------------------------
# Choices
# ---------------------------------------------------------------------------
class CourseStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"


class CourseLevel(models.TextChoices):
    BEGINNER = "beginner", "Beginner"
    INTERMEDIATE = "intermediate", "Intermediate"
    ADVANCED = "advanced", "Advanced"
    ALL = "all", "All Levels"


class LessonType(models.TextChoices):
    VIDEO = "video", "YouTube Video"
    PDF = "pdf", "PDF"
    ASSIGNMENT = "assignment", "Assignment"
    FILE = "file", "Download File"
    QUIZ = "quiz", "Quiz"


class VideoPrivacy(models.TextChoices):
    PREVIEW = "preview", "Public Preview"
    ENROLLED = "enrolled", "Only Purchased Students"
    HIDDEN = "hidden", "Hidden"


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
class Category(TimeStampedModel):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    icon = models.CharField(max_length=60, blank=True, help_text="Bootstrap icon class, e.g. 'bi-code-slash'")
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("courses:list") + f"?category={self.slug}"

    @property
    def course_count(self):
        return self.courses.filter(status=CourseStatus.PUBLISHED).count()


# ---------------------------------------------------------------------------
# Course
# ---------------------------------------------------------------------------
class CourseQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=CourseStatus.PUBLISHED)

    def featured(self):
        return self.published().filter(is_featured=True)

    def with_stats(self):
        return self.annotate(
            avg_rating=Avg("reviews__rating", filter=models.Q(reviews__is_approved=True)),
            review_count=Count("reviews", filter=models.Q(reviews__is_approved=True), distinct=True),
            student_count=Count("enrollments", distinct=True),
        )


class Course(TimeStampedModel):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    subtitle = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)

    thumbnail = models.ImageField(upload_to="courses/thumbnails/", blank=True, null=True)
    cover_image = models.ImageField(upload_to="courses/covers/", blank=True, null=True)

    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="courses_taught"
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, related_name="courses"
    )

    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    level = models.CharField(max_length=20, choices=CourseLevel.choices, default=CourseLevel.ALL)
    language = models.CharField(max_length=40, default="English")
    duration = models.CharField(max_length=60, blank=True, help_text="e.g. '12h 30m'")

    requirements = models.TextField(blank=True, help_text="One item per line")
    outcomes = models.TextField(blank=True, help_text="What you'll learn — one item per line")
    tags = models.CharField(max_length=255, blank=True, help_text="Comma separated")

    status = models.CharField(
        max_length=20, choices=CourseStatus.choices, default=CourseStatus.DRAFT, db_index=True
    )
    is_featured = models.BooleanField(default=False)

    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=160, blank=True)

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "is_featured"])]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("courses:detail", kwargs={"slug": self.slug})

    # --- pricing ----------------------------------------------------------
    @property
    def is_free(self):
        return self.current_price == 0

    @property
    def current_price(self) -> Decimal:
        if self.discount_price is not None and self.discount_price < self.price:
            return self.discount_price
        return self.price

    @property
    def has_discount(self):
        return self.discount_price is not None and self.discount_price < self.price

    @property
    def discount_percent(self):
        if self.has_discount and self.price > 0:
            return int((1 - (self.discount_price / self.price)) * 100)
        return 0

    # --- convenience ------------------------------------------------------
    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]

    @property
    def requirement_list(self):
        return [r.strip() for r in self.requirements.splitlines() if r.strip()]

    @property
    def outcome_list(self):
        return [o.strip() for o in self.outcomes.splitlines() if o.strip()]

    @property
    def total_lessons(self):
        return Lesson.objects.filter(section__course=self).count()

    @property
    def preview_lessons(self):
        return Lesson.objects.filter(
            section__course=self, is_preview=True
        ).exclude(privacy=VideoPrivacy.HIDDEN)

    @property
    def average_rating(self):
        return self.reviews.filter(is_approved=True).aggregate(a=Avg("rating"))["a"] or 0

    @property
    def student_total(self):
        return self.enrollments.count()

    def is_enrolled(self, user):
        if not user or not user.is_authenticated:
            return False
        return self.enrollments.filter(student=user, status="active").exists()


# ---------------------------------------------------------------------------
# Section (module)
# ---------------------------------------------------------------------------
class Section(TimeStampedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="sections")
    title = models.CharField(max_length=200)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.course.title} — {self.title}"

    @property
    def lesson_count(self):
        return self.lessons.count()


# ---------------------------------------------------------------------------
# Lesson
# ---------------------------------------------------------------------------
class Lesson(TimeStampedModel):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name="lessons")
    title = models.CharField(max_length=200)
    lesson_type = models.CharField(
        max_length=20, choices=LessonType.choices, default=LessonType.VIDEO
    )
    description = models.TextField(blank=True)
    order = models.PositiveIntegerField(default=0)
    duration = models.CharField(max_length=30, blank=True, help_text="e.g. '10:32'")

    # YouTube
    youtube_url = models.URLField(blank=True)
    youtube_id = models.CharField(max_length=20, blank=True, editable=False)

    # Attachments for pdf / file / assignment lesson types
    attachment = models.FileField(upload_to="lessons/files/", blank=True, null=True)

    # Access control
    is_preview = models.BooleanField(
        default=False, help_text="Free preview lesson, viewable before purchase"
    )
    privacy = models.CharField(
        max_length=20, choices=VideoPrivacy.choices, default=VideoPrivacy.ENROLLED
    )

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Automatically extract & store the YouTube video id.
        if self.youtube_url:
            vid = extract_youtube_id(self.youtube_url)
            self.youtube_id = vid or ""
            if self.privacy == VideoPrivacy.PREVIEW:
                self.is_preview = True
        super().save(*args, **kwargs)

    @property
    def course(self):
        return self.section.course

    @property
    def embed_url(self):
        return youtube_embed_url(self.youtube_id) if self.youtube_id else ""

    @property
    def thumbnail_url(self):
        return youtube_thumbnail_url(self.youtube_id) if self.youtube_id else ""

    def get_absolute_url(self):
        return reverse(
            "courses:watch",
            kwargs={"slug": self.section.course.slug, "lesson_id": self.pk},
        )

    def can_access(self, user) -> bool:
        """Central authorization check for a lesson — never trust the frontend.

        Rules:
          * Hidden lessons: only staff/instructor/admin.
          * Public preview lessons: anyone.
          * Enrolled-only lessons: the course owner, staff, or an active enrollee.
        """
        # Staff / owner always allowed
        if user and user.is_authenticated:
            if user.is_superuser or getattr(user, "is_admin", False):
                return True
            if self.section.course.instructor_id == user.id:
                return True

        if self.privacy == VideoPrivacy.HIDDEN:
            return False
        if self.privacy == VideoPrivacy.PREVIEW or self.is_preview:
            return True
        # ENROLLED
        return self.section.course.is_enrolled(user)
