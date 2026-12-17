from django.conf import settings
from django.db import models
from core.models import BaseModel


class Organization(BaseModel):
    ORG_TYPE_CHOICES = [
        ("COMMUNITY", "Community Association"),
        ("EMPLOYEE", "Employee Group"),
        ("COOPERATIVE", "Savings Cooperative"),
        ("FAMILY", "Family Circle"),
        ("NONPROFIT", "Non-Profit Organization"),
        ("CORPORATE", "Corporate"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "Pending Verification"),
        ("VERIFIED", "Verified"),
        ("SUSPENDED", "Suspended"),
        ("INACTIVE", "Inactive"),
    ]

    name = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True)
    description = models.TextField(blank=True, default="")
    org_type = models.CharField(max_length=30, choices=ORG_TYPE_CHOICES, default="COMMUNITY")
    registration_number = models.CharField(max_length=80, blank=True, default="")
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, default="United States")
    currency = models.CharField(max_length=10, default="USD")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING", db_index=True)
    settings_json = models.JSONField(default=dict, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_organizations"
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="verified_organizations"
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class OrganizationMembership(BaseModel):
    ROLE_CHOICES = [
        ("ORG_ADMIN", "Organization Admin"),
        ("GROUP_MANAGER", "Group Manager"),
        ("TREASURER", "Treasurer"),
        ("AUDITOR", "Auditor"),
        ("MEMBER", "Member"),
    ]
    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("INVITED", "Invited"),
        ("SUSPENDED", "Suspended"),
        ("REMOVED", "Removed"),
    ]

    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="organization_memberships")
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default="MEMBER")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="ACTIVE")
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("organization", "user")
        ordering = ["-joined_at"]

    def __str__(self):
        return f"{self.user.email} @ {self.organization.name} ({self.role})"
