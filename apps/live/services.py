"""Live class orchestration: link generation + student notifications."""
from django.db import transaction

from apps.notifications.models import Notification
from apps.notifications.services import notify
from apps.students.models import Enrollment
from .models import LiveClass, LiveClassStatus
from .providers import get_provider


def generate_meeting_link(live_class: LiveClass) -> LiveClass:
    """Populate ``meeting_link`` / ``meeting_code`` from the selected provider."""
    if not live_class.meeting_link:
        meeting = get_provider(live_class.provider).create(live_class)
        live_class.meeting_link = meeting.link
        live_class.meeting_code = meeting.code
    return live_class


def notify_enrolled_students(live_class: LiveClass, subject: str, body: str):
    """Send an in-app + email notification to every active enrollee of the course."""
    student_ids = (
        Enrollment.objects.filter(course=live_class.course, status="active")
        .values_list("student_id", flat=True)
        .distinct()
    )
    from apps.accounts.models import User

    recipients = User.objects.filter(id__in=student_ids)
    for student in recipients:
        notify(
            student,
            title=subject,
            message=body,
            kind=Notification.Kind.SYSTEM,
            url=live_class.get_absolute_url(),
            email=True,
        )
    return recipients.count()


@transaction.atomic
def schedule_live_class(live_class: LiveClass) -> LiveClass:
    """Finalize a new live class: generate its link and notify students."""
    generate_meeting_link(live_class)
    live_class.save()

    when = live_class.scheduled_at.strftime("%b %d, %Y at %I:%M %p")
    notify_enrolled_students(
        live_class,
        subject=f"📡 Live Class Scheduled: {live_class.title}",
        body=(
            f'Your instructor scheduled a live class for "{live_class.course.title}" '
            f"on {when}. Join link: {live_class.meeting_link}"
        ),
    )
    return live_class


@transaction.atomic
def start_live_class(live_class: LiveClass) -> LiveClass:
    """Mark a class as live now and ping students that it has begun."""
    generate_meeting_link(live_class)
    live_class.status = LiveClassStatus.LIVE
    live_class.save(update_fields=["status", "meeting_link", "meeting_code"])

    notify_enrolled_students(
        live_class,
        subject=f"🔴 Live Now: {live_class.title}",
        body=(
            f'"{live_class.title}" for {live_class.course.title} is starting now. '
            f"Join here: {live_class.meeting_link}"
        ),
    )
    return live_class
