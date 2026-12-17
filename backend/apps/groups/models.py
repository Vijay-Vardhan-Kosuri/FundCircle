from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseModel
from core.references import generate_invite_code


class SavingsGroup(BaseModel):
    CATEGORY_CHOICES = [
        ("ROTATING", "Rotating Savings (ROSCA)"),
        ("FIXED_GOAL", "Fixed Goal Savings"),
        ("AUCTION", "Auction-Based Chit Fund"),
        ("EMERGENCY", "Emergency Mutual Fund"),
        ("INVESTMENT", "Collective Investment"),
        ("COMMUNITY", "Community Project"),
    ]
    FREQUENCY_CHOICES = [
        ("WEEKLY", "Weekly"),
        ("BIWEEKLY", "Bi-Weekly"),
        ("MONTHLY", "Monthly"),
        ("QUARTERLY", "Quarterly"),
        ("CUSTOM", "Custom"),
    ]
    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("ACTIVE", "Active"),
        ("PAUSED", "Paused"),
        ("COMPLETED", "Completed"),
        ("CLOSED", "Closed"),
    ]

    organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        related_name="savings_groups",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=150, db_index=True)
    code = models.CharField(max_length=32, unique=True, default=generate_invite_code)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=25, choices=CATEGORY_CHOICES, default="ROTATING")
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default="MONTHLY")
    contribution_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    currency = models.CharField(max_length=10, default="USD")
    max_members = models.PositiveIntegerField(default=20)
    grace_period_days = models.PositiveIntegerField(default=5)
    allow_partial_contributions = models.BooleanField(default=False)
    auction_enabled = models.BooleanField(default=True)
    reverse_auction = models.BooleanField(default=False)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE", db_index=True)
    rules_text = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_groups"
    )
    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="managed_groups"
    )
    treasurer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="treasurer_groups"
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class GroupMembership(BaseModel):
    GROUP_ROLE_CHOICES = [
        ("MANAGER", "Group Manager"),
        ("TREASURER", "Treasurer"),
        ("AUCTION_MANAGER", "Auction Manager"),
        ("MEMBER", "Member"),
        ("AUDITOR", "Auditor"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "Pending Approval"),
        ("ACTIVE", "Active"),
        ("SUSPENDED", "Suspended"),
        ("EXITED", "Exited"),
        ("REJECTED", "Rejected"),
    ]

    group = models.ForeignKey(SavingsGroup, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="group_memberships")
    role = models.CharField(max_length=25, choices=GROUP_ROLE_CHOICES, default="MEMBER")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE", db_index=True)
    member_number = models.CharField(max_length=32, blank=True, default="")
    joined_at = models.DateTimeField(auto_now_add=True)
    exited_at = models.DateTimeField(null=True, blank=True)
    exit_reason = models.TextField(blank=True, default="")
    has_received_payout = models.BooleanField(default=False)

    class Meta:
        unique_together = ("group", "user")
        ordering = ["joined_at"]

    def __str__(self):
        return f"{self.user.email} in {self.group.name} ({self.role}/{self.status})"


class GroupInvitation(BaseModel):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("ACCEPTED", "Accepted"),
        ("DECLINED", "Declined"),
        ("EXPIRED", "Expired"),
    ]

    group = models.ForeignKey(SavingsGroup, on_delete=models.CASCADE, related_name="invitations")
    email = models.EmailField()
    invited_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="sent_group_invitations"
    )
    token = models.CharField(max_length=64, unique=True, default=generate_invite_code)
    role = models.CharField(max_length=25, choices=GroupMembership.GROUP_ROLE_CHOICES, default="MEMBER")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-created_at"]


class GroupAnnouncement(BaseModel):
    group = models.ForeignKey(SavingsGroup, on_delete=models.CASCADE, related_name="announcements")
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_pinned = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="group_announcements"
    )

    class Meta:
        ordering = ["-is_pinned", "-created_at"]
