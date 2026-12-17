from rest_framework import serializers
from .models import Notification, NotificationPreference


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ["id", "title", "message", "notif_type", "reference", "is_read", "read_at", "created_at"]
        read_only_fields = ["id", "title", "message", "notif_type", "reference", "created_at"]


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            "id",
            "email_payment_reminders",
            "email_contributions",
            "email_auctions",
            "email_payouts",
            "email_disputes",
            "in_app_enabled",
        ]
