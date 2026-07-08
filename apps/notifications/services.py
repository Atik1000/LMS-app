"""Notification service — single entry point for creating notifications + email."""
from django.conf import settings
from django.core.mail import send_mail

from .models import Notification


def notify(recipient, title, message="", kind=Notification.Kind.SYSTEM, url="", email=False):
    """Create an in-app notification and optionally send an email."""
    notification = Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        kind=kind,
        url=url,
    )
    if email and recipient.email:
        try:
            send_mail(
                subject=title,
                message=message or title,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[recipient.email],
                fail_silently=True,
            )
        except Exception:  # pragma: no cover - email must never break the flow
            pass
    return notification
