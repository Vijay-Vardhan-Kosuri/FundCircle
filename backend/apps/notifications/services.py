from .models import Notification, NotificationPreference


def create_notification(*, recipient, title: str, message: str, notif_type: str = "SYSTEM", reference: str = "") -> Notification:
    return Notification.objects.create(
        recipient=recipient,
        title=title,
        message=message,
        notif_type=notif_type,
        reference=reference,
    )


def get_or_create_preferences(user) -> NotificationPreference:
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    return pref
