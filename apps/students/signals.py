"""Issue a certificate automatically when a course is completed."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.certificates.models import Certificate
from apps.notifications.models import Notification
from apps.notifications.services import notify
from .models import Enrollment


@receiver(post_save, sender=Enrollment)
def issue_certificate_on_completion(sender, instance, **kwargs):
    if instance.completed_at and instance.is_completed:
        cert, created = Certificate.objects.get_or_create(
            student=instance.student, course=instance.course
        )
        if created:
            notify(
                instance.student,
                title="Certificate Earned 🎓",
                message=f'Congratulations! You completed "{instance.course.title}".',
                kind=Notification.Kind.SYSTEM,
                url=cert.get_absolute_url(),
                email=True,
            )
