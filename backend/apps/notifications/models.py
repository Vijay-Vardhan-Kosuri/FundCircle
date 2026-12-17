from django.conf import settings
from django.db import models
from core.models import BaseModel


class Notification(BaseModel):
    NOTIF_TYPES = [
        ("CONTRIBUTION", "Contribution"),
        ("PAYMENT_REMINDER", "Payment Reminder"),
        ("AUCTION", "Auction"),
        ("PAYOUT", "Payout"),
        ("DISPUTE", "Dispute"),
        ("GROUP", "Group"),
        ("SECURITY", "Security"),
        ("SYSTEM", "System"),
    ]

    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=180)
    message = models.TextField()
    notif_type = models.CharField(max_length=25, choices=NOTIF_TYPES, default="SYSTEM", db_index=True)
    reference = models.CharField(max_length=100, blank=True, default="")
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.notif_type}] {self.title} -> {self.recipient.email}"


class NotificationPreference(BaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notification_preferences")
    email_payment_reminders = models.BooleanField(default=True)
    email_contributions = models.BooleanField(default=True)
    email_auctions = models.BooleanField(default=True)
    email_payouts = models.BooleanField(default=True)
    email_disputes = models.BooleanField(default=True)
    in_app_enabled = models.BooleanField(default=True)
