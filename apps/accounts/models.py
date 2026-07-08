"""User, roles and profile models."""
from django.contrib.auth.models import AbstractUser, UserManager as DjangoUserManager
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import get_random_string

from apps.common.models import TimeStampedModel


class Role(models.TextChoices):
    ADMIN = "admin", "Super Admin"
    INSTRUCTOR = "instructor", "Instructor"
    STUDENT = "student", "Student"


class UserManager(DjangoUserManager):
    """Email-aware manager with role-scoped convenience querysets."""

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("role", Role.ADMIN)
        extra_fields.setdefault("is_email_verified", True)
        return super().create_superuser(username, email, password, **extra_fields)

    def students(self):
        return self.filter(role=Role.STUDENT)

    def instructors(self):
        return self.filter(role=Role.INSTRUCTOR)


class User(AbstractUser):
    """Custom user with a role field and email verification support."""

    email = models.EmailField("email address", unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT, db_index=True)
    is_email_verified = models.BooleanField(default=False)
    phone = models.CharField(max_length=30, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self):
        return self.get_full_name() or self.username

    # --- role helpers -----------------------------------------------------
    @property
    def is_admin(self):
        return self.role == Role.ADMIN or self.is_superuser

    @property
    def is_instructor(self):
        return self.role == Role.INSTRUCTOR

    @property
    def is_student(self):
        return self.role == Role.STUDENT

    @property
    def can_access_dashboard(self):
        return self.is_admin or self.is_instructor

    @property
    def display_name(self):
        return self.get_full_name() or self.username

    def get_absolute_url(self):
        return reverse("accounts:profile")


class Profile(TimeStampedModel):
    """Extended profile data kept separate from auth concerns."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    headline = models.CharField(max_length=150, blank=True)
    bio = models.TextField(blank=True)
    website = models.URLField(blank=True)
    facebook = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    country = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return f"Profile: {self.user}"


class EmailVerification(TimeStampedModel):
    """One-time token for verifying an email address."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_tokens")
    token = models.CharField(max_length=64, unique=True, db_index=True)
    is_used = models.BooleanField(default=False)
    expires_at = models.DateTimeField()

    @classmethod
    def issue(cls, user, hours=48):
        return cls.objects.create(
            user=user,
            token=get_random_string(48),
            expires_at=timezone.now() + timezone.timedelta(hours=hours),
        )

    @property
    def is_valid(self):
        return not self.is_used and self.expires_at > timezone.now()

    def __str__(self):
        return f"Verification for {self.user}"
