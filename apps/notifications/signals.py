"""Signals that raise notifications on domain events."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.courses.models import Course, CourseStatus
from .models import Notification
from .services import notify


@receiver(post_save, sender=Course)
def notify_course_published(sender, instance, created, **kwargs):
    """Notify the instructor when their course becomes published."""
    if instance.status == CourseStatus.PUBLISHED and not created:
        # Avoid duplicate spam: only notify if no existing 'published' notice for this course url.
        url = instance.get_absolute_url()
        already = Notification.objects.filter(
            recipient=instance.instructor, kind=Notification.Kind.COURSE, url=url
        ).exists()
        if not already:
            notify(
                instance.instructor,
                title="Course Published",
                message=f'Your course "{instance.title}" is now live.',
                kind=Notification.Kind.COURSE,
                url=url,
                email=True,
            )
