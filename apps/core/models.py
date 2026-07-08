"""Site-wide settings and public-site models."""
from django.core.cache import cache
from django.db import models

from apps.common.models import TimeStampedModel


class SiteSetting(models.Model):
    """Singleton holding global, editable site configuration."""

    CACHE_KEY = "site_settings"

    site_name = models.CharField(max_length=120, default="EduLMS")
    tagline = models.CharField(max_length=200, blank=True)
    logo = models.ImageField(upload_to="site/", blank=True, null=True)
    favicon = models.ImageField(upload_to="site/", blank=True, null=True)

    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=255, blank=True)

    # Social links
    facebook = models.URLField(blank=True)
    youtube = models.URLField(blank=True)
    whatsapp = models.CharField(max_length=40, blank=True)
    twitter = models.URLField(blank=True)
    linkedin = models.URLField(blank=True)

    footer_text = models.TextField(blank=True, default="© EduLMS. All rights reserved.")

    # SEO
    seo_title = models.CharField(max_length=70, blank=True)
    seo_description = models.CharField(max_length=160, blank=True)
    seo_keywords = models.CharField(max_length=255, blank=True)

    # Manual payment instructions (bKash/Nagad, etc.)
    payment_instructions = models.TextField(
        blank=True,
        default="Send money to bKash/Nagad: 01XXXXXXXXX (Personal). "
        "Then submit your Transaction ID below.",
    )

    class Meta:
        verbose_name = "Site Setting"
        verbose_name_plural = "Site Settings"

    def __str__(self):
        return self.site_name

    def save(self, *args, **kwargs):
        self.pk = 1  # enforce singleton
        super().save(*args, **kwargs)
        cache.delete(self.CACHE_KEY)

    @classmethod
    def load(cls):
        obj = cache.get(cls.CACHE_KEY)
        if obj is None:
            obj, _ = cls.objects.get_or_create(pk=1)
            cache.set(cls.CACHE_KEY, obj, 3600)
        return obj


class ContactMessage(TimeStampedModel):
    """Messages submitted through the public contact form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.subject} — {self.name}"


class FAQ(TimeStampedModel):
    question = models.CharField(max_length=255)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ"

    def __str__(self):
        return self.question


class Page(TimeStampedModel):
    """Simple flat page for About / Privacy / Terms content."""

    title = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    content = models.TextField()
    is_published = models.BooleanField(default=True)

    def __str__(self):
        return self.title
