from django.conf import settings
from django.db import models
from core.models import BaseModel
from core.references import generate_pay_ref, generate_prcp_ref


class Payout(BaseModel):
    STATUS_CHOICES = [
        ("PENDING_APPROVAL", "Pending Approval"),
        ("APPROVED", "Approved"),
        ("PROCESSING", "Processing"),
        ("COMPLETED", "Completed"),
        ("FAILED", "Failed"),
        ("REJECTED", "Rejected"),
        ("REVERSED", "Reversed"),
    ]

    reference = models.CharField(max_length=64, unique=True, default=generate_pay_ref, db_index=True)
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="payouts")
    auction = models.ForeignKey(
        "auctions.Auction", on_delete=models.SET_NULL, null=True, blank=True, related_name="payouts"
    )
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="payouts")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")
    payment_method = models.CharField(max_length=40, default="BANK_TRANSFER")
    destination_masked = models.CharField(max_length=100, blank=True, default="")
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default="PENDING_APPROVAL", db_index=True)
    reason = models.TextField(blank=True, default="")
    external_reference = models.CharField(max_length=100, blank=True, default="")
    failure_reason = models.TextField(blank=True, default="")
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="requested_payouts"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_payouts"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    ledger_entry = models.OneToOneField(
        "ledger.LedgerEntry", on_delete=models.SET_NULL, null=True, blank=True, related_name="payout_record"
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} - {self.recipient.email} ({self.amount} {self.currency}) [{self.status}]"


class PayoutApproval(BaseModel):
    DECISIONS = [("APPROVED", "Approved"), ("REJECTED", "Rejected")]

    payout = models.ForeignKey(Payout, on_delete=models.CASCADE, related_name="approvals")
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    decision = models.CharField(max_length=20, choices=DECISIONS)
    comments = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]


class PayoutReceipt(BaseModel):
    receipt_number = models.CharField(max_length=64, unique=True, default=generate_prcp_ref)
    payout = models.OneToOneField(Payout, on_delete=models.CASCADE, related_name="receipt")
    issued_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")
    issued_at = models.DateTimeField(auto_now_add=True)
