"""Reusable abstract base models shared across the project."""
from django.db import models
from django.utils.text import slugify
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Adds self-updating ``created_at`` / ``updated_at`` fields."""

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ["-created_at"]


class SoftDeleteQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_deleted=False)

    def delete(self):
        return self.update(is_deleted=True, deleted_at=timezone.now())


class SoftDeleteModel(models.Model):
    """Soft-deletable model — rows are flagged rather than removed."""

    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteQuerySet.as_manager()

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at"])


def unique_slugify(instance, value, slug_field_name="slug"):
    """Generate a unique slug for ``instance`` based on ``value``."""
    base = slugify(value)[:200] or "item"
    ModelClass = instance.__class__
    slug = base
    counter = 1
    qs = ModelClass.objects.all()
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    while qs.filter(**{slug_field_name: slug}).exists():
        counter += 1
        slug = f"{base}-{counter}"
    return slug
