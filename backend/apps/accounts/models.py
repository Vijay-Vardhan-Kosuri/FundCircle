import uuid
from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from core.models import BaseModel


ROLE_CHOICES = [
    ("SUPER_ADMIN", "Super Admin"),
    ("ORG_ADMIN", "Organization Admin"),
    ("GROUP_MANAGER", "Group Manager"),
    ("TREASURER", "Treasurer"),
    ("AUCTION_MANAGER", "Auction Manager"),
    ("GROUP_MEMBER", "Group Member"),
    ("AUDITOR", "Auditor"),
]

USER_STATUS_CHOICES = [
    ("ACTIVE", "Active"),
    ("SUSPENDED", "Suspended"),
    ("DEACTIVATED", "Deactivated"),
    ("PENDING", "Pending Verification"),
]


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        email = self.normalize_email(email)
        extra_fields.setdefault("role", "GROUP_MEMBER")
        extra_fields.setdefault("status", "ACTIVE")
        user = self.model(email=email, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        UserProfile.objects.get_or_create(user=user)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_verified", True)
        extra_fields.setdefault("role", "SUPER_ADMIN")
        extra_fields.setdefault("status", "ACTIVE")
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=100, blank=True, default="")
    last_name = models.CharField(max_length=100, blank=True, default="")
    phone = models.CharField(max_length=32, blank=True, default="")
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default="GROUP_MEMBER", db_index=True)
    status = models.CharField(max_length=20, choices=USER_STATUS_CHOICES, default="ACTIVE", db_index=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    mfa_enabled = models.BooleanField(default=False)
    member_id = models.CharField(max_length=40, unique=True, null=True, blank=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    suspended_reason = models.TextField(blank=True, default="")
    suspended_at = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["role", "status"]),
        ]

    def get_full_name(self) -> str:
        full = f"{self.first_name} {self.last_name}".strip()
        return full or self.email

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}>"


class UserProfile(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    bio = models.TextField(blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=100, blank=True, default="")
    country = models.CharField(max_length=100, blank=True, default="")
    date_of_birth = models.DateField(null=True, blank=True)
    national_id_masked = models.CharField(max_length=64, blank=True, default="")
    emergency_contact = models.CharField(max_length=120, blank=True, default="")
    preferred_currency = models.CharField(max_length=10, default="USD")

    def __str__(self):
        return f"Profile of {self.user.email}"


class Role(BaseModel):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField(blank=True, default="")
    is_system = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Permission(BaseModel):
    code = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    module = models.CharField(max_length=50, db_index=True)
    description = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["module", "code"]

    def __str__(self):
        return self.code


class RolePermission(BaseModel):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE, related_name="permission_roles")

    class Meta:
        unique_together = ("role", "permission")

    def __str__(self):
        return f"{self.role.code} -> {self.permission.code}"


class RoleAssignmentHistory(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="role_history")
    previous_role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    new_role = models.CharField(max_length=30, choices=ROLE_CHOICES)
    changed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="role_changes_made"
    )
    reason = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.email}: {self.previous_role} -> {self.new_role}"


class LoginActivity(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="login_activities")
    email = models.EmailField(db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True, default="")
    success = models.BooleanField(default=True)
    failure_reason = models.CharField(max_length=120, blank=True, default="")

    class Meta:
        ordering = ["-created_at"]


class PasswordResetToken(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="password_reset_tokens")
    token = models.CharField(max_length=128, unique=True, default=uuid.uuid4)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)


class EmailVerificationToken(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_verification_tokens")
    token = models.CharField(max_length=128, unique=True, default=uuid.uuid4)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)


class MFADevice(BaseModel):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="mfa_device")
    secret = models.CharField(max_length=64)
    is_confirmed = models.BooleanField(default=False)
    backup_codes = models.JSONField(default=list, blank=True)
