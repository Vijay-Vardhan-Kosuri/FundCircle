from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseModel
from core.references import generate_ctr_ref, generate_rcp_ref


class ContributionPlan(BaseModel):
    FREQUENCY_CHOICES = [
        ("WEEKLY", "Weekly"),
        ("BIWEEKLY", "Bi-Weekly"),
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("CUSTOM", "Custom"),
    ]

    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="contribution_plans")
    name = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default="MONTHLY")
    grace_period_days = models.PositiveIntegerField(default=5)
    allow_partial = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.group.name} - {self.name} ({self.amount})"


class PaymentSchedule(BaseModel):
    STATUS_CHOICES = [
        ("UPCOMING", "Upcoming"),
        ("DUE", "Due"),
        ("OVERDUE", "Overdue"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="payment_schedules")
    plan = models.ForeignKey(
        ContributionPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name="schedules"
    )
    cycle_number = models.PositiveIntegerField()
    title = models.CharField(max_length=140)
    due_date = models.DateField(db_index=True)
    grace_end_date = models.DateField()
    expected_amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="UPCOMING", db_index=True)
    reminder_sent = models.BooleanField(default=False)

    class Meta:
        unique_together = ("group", "cycle_number")
        ordering = ["due_date", "cycle_number"]

    def __str__(self):
        return f"{self.group.name} Cycle #{self.cycle_number} (due {self.due_date})"


class Contribution(BaseModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending Verification"),
        ("VERIFIED", "Verified"),
        ("REJECTED", "Rejected"),
        ("FAILED", "Failed"),
        ("OVERDUE", "Overdue"),
        ("PARTIAL", "Partial"),
    ]
    PAYMENT_METHODS = [
        ("BANK_TRANSFER", "Bank Transfer"),
        ("MOBILE_MONEY", "Mobile Money"),
        ("CASH", "Cash"),
        ("CARD", "Card"),
        ("UPI", "UPI / Instant Transfer"),
        ("CHEQUE", "Cheque"),
    ]

    reference = models.CharField(max_length=64, unique=True, default=generate_ctr_ref, db_index=True)
    payment_reference = models.CharField(max_length=100, unique=True, db_index=True)
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="contributions")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contributions")
    schedule = models.ForeignKey(
        PaymentSchedule, on_delete=models.SET_NULL, null=True, blank=True, related_name="contributions"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")
    payment_method = models.CharField(max_length=25, choices=PAYMENT_METHODS, default="BANK_TRANSFER")
    payment_date = models.DateField()
    proof_note = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING", db_index=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="verified_contributions"
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True, default="")
    ledger_entry = models.OneToOneField(
        "ledger.LedgerEntry", on_delete=models.SET_NULL, null=True, blank=True, related_name="contribution_record"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["group", "status", "payment_date"]),
            models.Index(fields=["member", "status"]),
        ]

    def __str__(self):
        return f"{self.reference} - {self.member.email} ({self.amount} {self.currency}) [{self.status}]"


class ContributionReceipt(BaseModel):
    receipt_number = models.CharField(max_length=64, unique=True, default=generate_rcp_ref)
    contribution = models.OneToOneField(Contribution, on_delete=models.CASCADE, related_name="receipt")
    issued_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="contribution_receipts")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")
    issued_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-issued_at"]
