from django.conf import settings
from django.db import models
from core.models import BaseModel
from core.references import generate_dsp_ref


class Dispute(BaseModel):
    CATEGORIES = [
        ("PAYMENT", "Payment Verification"),
        ("CONTRIBUTION", "Contribution Discrepancy"),
        ("AUCTION", "Auction Dispute"),
        ("PAYOUT", "Payout Issue"),
        ("MEMBERSHIP", "Membership Issue"),
        ("OTHER", "Other"),
    ]
    PRIORITIES = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High"), ("URGENT", "Urgent")]
    STATUS_CHOICES = [
        ("OPEN", "Open"),
        ("UNDER_REVIEW", "Under Review"),
        ("ESCALATED", "Escalated"),
        ("RESOLVED", "Resolved"),
        ("CLOSED", "Closed"),
    ]

    reference = models.CharField(max_length=64, unique=True, default=generate_dsp_ref, db_index=True)
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="disputes", null=True, blank=True)
    raised_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="raised_disputes")
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_disputes"
    )
    category = models.CharField(max_length=25, choices=CATEGORIES, default="PAYMENT")
    priority = models.CharField(max_length=15, choices=PRIORITIES, default="MEDIUM")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="OPEN", db_index=True)
    subject = models.CharField(max_length=200)
    description = models.TextField()
    transaction_reference = models.CharField(max_length=100, blank=True, default="")
    resolution_notes = models.TextField(blank=True, default="")
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} - {self.subject} [{self.status}]"


class DisputeComment(BaseModel):
    dispute = models.ForeignKey(Dispute, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    message = models.TextField()
    is_internal = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]
