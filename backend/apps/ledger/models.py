from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from core.models import BaseModel
from core.references import generate_txn_ref


class LedgerAccount(BaseModel):
    ACCOUNT_TYPES = [
        ("GROUP_POOL", "Group Pool Account"),
        ("MEMBER_CONTRIBUTION", "Member Contribution Account"),
        ("PAYOUT_CLEARING", "Payout Clearing Account"),
        ("FEES", "Fees & Charges Account"),
        ("RESERVE", "Reserve Account"),
    ]

    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="ledger_accounts")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="ledger_accounts"
    )
    account_code = models.CharField(max_length=64, unique=True)
    name = models.CharField(max_length=150)
    account_type = models.CharField(max_length=30, choices=ACCOUNT_TYPES, default="GROUP_POOL")
    currency = models.CharField(max_length=10, default="USD")
    balance = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal("0.00"))
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["account_code"]
        indexes = [models.Index(fields=["group", "account_type"])]

    def __str__(self):
        return f"{self.account_code} - {self.name} ({self.balance} {self.currency})"


class Transaction(BaseModel):
    TXN_TYPES = [
        ("CONTRIBUTION", "Contribution"),
        ("PAYOUT", "Payout"),
        ("ADJUSTMENT", "Adjustment"),
        ("REFUND", "Refund"),
        ("REVERSAL", "Reversal"),
        ("FEE", "Fee"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("POSTED", "Posted"),
        ("FAILED", "Failed"),
        ("REVERSED", "Reversed"),
    ]

    reference = models.CharField(max_length=64, unique=True, default=generate_txn_ref, db_index=True)
    idempotency_key = models.CharField(max_length=100, unique=True, null=True, blank=True)
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="transactions")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions"
    )
    txn_type = models.CharField(max_length=25, choices=TXN_TYPES, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default="USD")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="POSTED", db_index=True)
    description = models.TextField(blank=True, default="")
    metadata = models.JSONField(default=dict, blank=True)
    reversal_of = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="reversals"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_transactions"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["group", "txn_type", "status"])]

    def __str__(self):
        return f"{self.reference} [{self.txn_type}] {self.amount} {self.currency}"


class LedgerEntry(BaseModel):
    DIRECTION_CHOICES = [
        ("CREDIT", "Credit"),
        ("DEBIT", "Debit"),
    ]
    CATEGORY_CHOICES = [
        ("CONTRIBUTION", "Contribution"),
        ("PAYOUT", "Payout"),
        ("ADJUSTMENT", "Adjustment"),
        ("REFUND", "Refund"),
        ("REVERSAL", "Reversal"),
        ("FEE", "Fee"),
    ]

    account = models.ForeignKey(LedgerAccount, on_delete=models.PROTECT, related_name="entries")
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.PROTECT, related_name="ledger_entries")
    transaction = models.ForeignKey(Transaction, on_delete=models.PROTECT, related_name="ledger_entries")
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="ledger_entries"
    )
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES, db_index=True)
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    opening_balance = models.DecimalField(max_digits=16, decimal_places=2)
    closing_balance = models.DecimalField(max_digits=16, decimal_places=2)
    reference = models.CharField(max_length=64, db_index=True)
    description = models.TextField()
    is_reversal = models.BooleanField(default=False)
    reversed_entry = models.ForeignKey(
        "self", on_delete=models.PROTECT, null=True, blank=True, related_name="reversal_entries"
    )
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="posted_ledger_entries"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["group", "direction", "created_at"]),
            models.Index(fields=["member", "created_at"]),
        ]

    def save(self, *args, **kwargs):
        if self.pk and LedgerEntry.objects.filter(pk=self.pk).exists():
            raise ValidationError("Posted ledger entries are immutable. Use a reversal entry instead.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Posted ledger entries cannot be deleted.")

    def __str__(self):
        return f"{self.reference} {self.direction} {self.amount}"


class ReconciliationRecord(BaseModel):
    STATUS_CHOICES = [
        ("MATCHED", "Matched"),
        ("DISCREPANCY", "Discrepancy"),
        ("RESOLVED", "Resolved"),
    ]

    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="reconciliations")
    period_start = models.DateField()
    period_end = models.DateField()
    expected_balance = models.DecimalField(max_digits=16, decimal_places=2)
    actual_balance = models.DecimalField(max_digits=16, decimal_places=2)
    variance = models.DecimalField(max_digits=16, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="MATCHED")
    notes = models.TextField(blank=True, default="")
    reconciled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="reconciliations"
    )

    class Meta:
        ordering = ["-created_at"]
