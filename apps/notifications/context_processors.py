"""Expose unread notifications to all templates."""


def notifications(request):
    if not request.user.is_authenticated:
        return {"unread_notifications": [], "unread_notification_count": 0}
    qs = request.user.notifications.filter(is_read=False)
    return {
        "unread_notifications": qs[:8],
        "unread_notification_count": qs.count(),
    }
