import hashlib
import json
from django.conf import settings
from django.db import models
from core.models import BaseModel


class AuditLog(BaseModel):
    ACTION_CHOICES = [
        ("CREATE", "Create"),
        ("UPDATE", "Update"),
        ("DELETE", "Delete"),
        ("LOGIN", "Login"),
        ("LOGOUT", "Logout"),
        ("ROLE_CHANGE", "Role Change"),
        ("PERMISSION_CHANGE", "Permission Change"),
        ("VERIFY", "Verify"),
        ("REJECT", "Reject"),
        ("APPROVE", "Approve"),
        ("REVERSE", "Reverse"),
        ("SUSPEND", "Suspend"),
        ("EXPORT", "Export"),
        ("AUCTION_BID", "Auction Bid"),
        ("PAYOUT", "Payout"),
        ("SECURITY", "Security"),
    ]

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor_email = models.EmailField(blank=True, default="")
    actor_role = models.CharField(max_length=40, blank=True, default="")
    action = models.CharField(max_length=32, choices=ACTION_CHOICES, db_index=True)
    entity_type = models.CharField(max_length=80, db_index=True)
    entity_id = models.CharField(max_length=100, blank=True, default="", db_index=True)
    reference = models.CharField(max_length=100, blank=True, default="", db_index=True)
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True, default="")
    result = models.CharField(max_length=20, default="SUCCESS")
    previous_hash = models.CharField(max_length=64, blank=True, default="")
    entry_hash = models.CharField(max_length=64, editable=False, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["entity_type", "entity_id"]),
            models.Index(fields=["action", "created_at"]),
        ]

    def compute_hash(self) -> str:
        payload = {
            "actor_email": self.actor_email,
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "reference": self.reference,
            "description": self.description,
            "result": self.result,
            "previous_hash": self.previous_hash,
            "metadata": self.metadata or {},
        }
        raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def save(self, *args, **kwargs):
        if not self.entry_hash:
            self.entry_hash = self.compute_hash()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.action}] {self.entity_type} ({self.entity_id})"


class SystemSetting(BaseModel):
    CATEGORY_CHOICES = [
        ("GENERAL", "General"),
        ("SECURITY", "Security"),
        ("FINANCIAL", "Financial"),
        ("NOTIFICATIONS", "Notifications"),
        ("AUCTIONS", "Auctions"),
    ]

    key = models.CharField(max_length=100, unique=True, db_index=True)
    value = models.JSONField(default=dict)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, default="GENERAL")
    is_public = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_settings",
    )

    class Meta:
        ordering = ["category", "key"]

    def __str__(self):
        return f"{self.category}:{self.key}"
