import secrets
from datetime import timedelta
from django.contrib.auth import authenticate
from django.utils import timezone
from rest_framework import generics, permissions, response, status, views, filters
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django_filters.rest_framework import DjangoFilterBackend

from apps.audit.services import record_audit_log
from core.references import generate_member_code
from permissions.rbac import (
    RoleRequiredPermission,
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import (
    User,
    UserProfile,
    Role,
    Permission,
    RoleAssignmentHistory,
    LoginActivity,
    PasswordResetToken,
    EmailVerificationToken,
    MFADevice,
)
from .serializers import (
    UserSerializer,
    RegisterSerializer,
    LoginSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    ResetPasswordSerializer,
    VerifyEmailSerializer,
    UpdateProfileSerializer,
    AdminRoleUpdateSerializer,
    AdminSuspendSerializer,
    RoleSerializer,
    PermissionSerializer,
    RoleAssignmentHistorySerializer,
    LoginActivitySerializer,
)


def _get_ip(request):
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    return xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")


def _issue_tokens(user: User) -> dict:
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["email"] = user.email
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


class RegisterView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        token_val = secrets.token_urlsafe(32)
        EmailVerificationToken.objects.create(
            user=user,
            token=token_val,
            expires_at=timezone.now() + timedelta(hours=24),
        )
        record_audit_log(
            actor=user,
            action="CREATE",
            entity_type="User",
            entity_id=str(user.id),
            reference=user.email,
            description=f"User registered: {user.email}",
            request=request,
        )
        tokens = _issue_tokens(user)
        return response.Response(
            {
                "user": UserSerializer(user).data,
                "tokens": tokens,
                "verification_token": token_val,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        password = serializer.validated_data["password"]
        ip = _get_ip(request)
        ua = (request.META.get("HTTP_USER_AGENT") or "")[:255]

        user_candidate = User.objects.filter(email__iexact=email).first()
        user = authenticate(request=request, username=email, password=password)
        if not user:
            LoginActivity.objects.create(
                user=user_candidate,
                email=email,
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason="Invalid credentials",
            )
            return response.Response(
                {"error": {"code": "invalid_credentials", "message": "Invalid email or password."}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active or user.status != "ACTIVE":
            LoginActivity.objects.create(
                user=user,
                email=email,
                ip_address=ip,
                user_agent=ua,
                success=False,
                failure_reason=f"Account status: {user.status}",
            )
            return response.Response(
                {"error": {"code": "account_suspended", "message": f"Account is {user.status.lower()}."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        user.last_login_ip = ip
        user.last_login = timezone.now()
        user.save(update_fields=["last_login_ip", "last_login"])

        LoginActivity.objects.create(
            user=user,
            email=email,
            ip_address=ip,
            user_agent=ua,
            success=True,
        )
        record_audit_log(
            actor=user,
            action="LOGIN",
            entity_type="User",
            entity_id=str(user.id),
            reference=user.email,
            description=f"User logged in: {user.email}",
            request=request,
        )
        tokens = _issue_tokens(user)
        return response.Response({"user": UserSerializer(user).data, "tokens": tokens})


class LogoutView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass
        record_audit_log(
            actor=request.user,
            action="LOGOUT",
            entity_type="User",
            entity_id=str(request.user.id),
            reference=request.user.email,
            description=f"User logged out: {request.user.email}",
            request=request,
        )
        return response.Response({"detail": "Successfully logged out."})


class MeView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        UserProfile.objects.get_or_create(user=request.user)
        return response.Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = UpdateProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="User",
            entity_id=str(user.id),
            reference=user.email,
            description=f"User updated profile: {user.email}",
            request=request,
        )
        return response.Response(UserSerializer(user).data)


class ChangePasswordView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return response.Response(
                {"error": {"code": "invalid_password", "message": "Current password is incorrect."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        record_audit_log(
            actor=user,
            action="SECURITY",
            entity_type="User",
            entity_id=str(user.id),
            reference=user.email,
            description="User changed password.",
            request=request,
        )
        return response.Response({"detail": "Password changed successfully."})


class ForgotPasswordView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower().strip()
        user = User.objects.filter(email__iexact=email).first()
        token_val = None
        if user:
            token_val = secrets.token_urlsafe(32)
            PasswordResetToken.objects.create(
                user=user,
                token=token_val,
                expires_at=timezone.now() + timedelta(hours=2),
            )
        return response.Response(
            {
                "detail": "If an account with that email exists, a reset instruction has been generated.",
                "reset_token": token_val if token_val else None,
            }
        )


class ResetPasswordView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = (
            PasswordResetToken.objects.select_related("user")
            .filter(token=serializer.validated_data["token"], used=False)
            .first()
        )
        if not token_obj or token_obj.expires_at < timezone.now():
            return response.Response(
                {"error": {"code": "invalid_token", "message": "Reset token is invalid or expired."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        token_obj.used = True
        token_obj.save(update_fields=["used"])
        return response.Response({"detail": "Password has been reset successfully."})


class VerifyEmailView(views.APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_obj = (
            EmailVerificationToken.objects.select_related("user")
            .filter(token=serializer.validated_data["token"], used=False)
            .first()
        )
        if not token_obj or token_obj.expires_at < timezone.now():
            return response.Response(
                {"error": {"code": "invalid_token", "message": "Verification token is invalid or expired."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token_obj.user
        user.is_verified = True
        user.save(update_fields=["is_verified"])
        token_obj.used = True
        token_obj.save(update_fields=["used"])
        return response.Response({"detail": "Email verified successfully."})


class MFAToggleView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        enable = bool(request.data.get("enable", not user.mfa_enabled))
        if enable:
            secret = secrets.token_hex(16).upper()
            codes = [secrets.token_hex(4).upper() for _ in range(6)]
            MFADevice.objects.update_or_create(
                user=user,
                defaults={"secret": secret, "is_confirmed": True, "backup_codes": codes},
            )
            user.mfa_enabled = True
            user.save(update_fields=["mfa_enabled"])
            record_audit_log(
                actor=user,
                action="SECURITY",
                entity_type="MFADevice",
                entity_id=str(user.id),
                description="Enabled multi-factor authentication.",
                request=request,
            )
            return response.Response({"mfa_enabled": True, "backup_codes": codes, "secret": secret})
        else:
            MFADevice.objects.filter(user=user).delete()
            user.mfa_enabled = False
            user.save(update_fields=["mfa_enabled"])
            record_audit_log(
                actor=user,
                action="SECURITY",
                entity_type="MFADevice",
                entity_id=str(user.id),
                description="Disabled multi-factor authentication.",
                request=request,
            )
            return response.Response({"mfa_enabled": False})


class LoginActivityListView(generics.ListAPIView):
    serializer_class = LoginActivitySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if get_user_role_code(user) in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return LoginActivity.objects.all()
        return LoginActivity.objects.filter(user=user)


class UserListCreateView(generics.ListCreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["role", "status", "is_verified", "is_active"]
    search_fields = ["email", "first_name", "last_name", "member_id", "phone"]
    ordering_fields = ["created_at", "email", "role", "status"]
    queryset = User.objects.select_related("profile").all()

    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        email = data.get("email", "").strip().lower()
        password = data.get("password") or "TempPass@123!"
        role = data.get("role", "GROUP_MEMBER")
        # Only Super Admin can create Super Admin or Org Admin accounts
        if role in {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN} and get_user_role_code(request.user) != ROLE_SUPER_ADMIN:
            return response.Response(
                {"error": {"code": "forbidden", "message": "Only Super Admin can assign elevated admin roles."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not email:
            return response.Response(
                {"error": {"code": "validation_error", "message": "Email is required."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if User.objects.filter(email__iexact=email).exists():
            return response.Response(
                {"error": {"code": "duplicate_email", "message": "A user with this email already exists."}},
                status=status.HTTP_409_CONFLICT,
            )
        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            phone=data.get("phone", ""),
            role=role,
            status="ACTIVE",
            is_verified=bool(data.get("is_verified", True)),
            member_id=generate_member_code("FC"),
        )
        record_audit_log(
            actor=request.user,
            action="CREATE",
            entity_type="User",
            entity_id=str(user.id),
            reference=user.email,
            description=f"Admin created user {user.email} with role {role}",
            request=request,
        )
        return response.Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class UserDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}
    queryset = User.objects.select_related("profile").all()


class UserChangeRoleView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN}

    def post(self, request, pk):
        target = User.objects.filter(pk=pk).first()
        if not target:
            return response.Response({"error": {"message": "User not found."}}, status=status.HTTP_404_NOT_FOUND)
        if target.id == request.user.id:
            return response.Response(
                {"error": {"code": "self_escalation", "message": "You cannot change your own role."}},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = AdminRoleUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        prev_role = target.role
        new_role = serializer.validated_data["role"]
        reason = serializer.validated_data["reason"]

        target.role = new_role
        target.save(update_fields=["role"])
        RoleAssignmentHistory.objects.create(
            user=target,
            previous_role=prev_role,
            new_role=new_role,
            changed_by=request.user,
            reason=reason,
        )
        record_audit_log(
            actor=request.user,
            action="ROLE_CHANGE",
            entity_type="User",
            entity_id=str(target.id),
            reference=target.email,
            description=f"Changed role for {target.email}: {prev_role} -> {new_role}",
            metadata={"previous_role": prev_role, "new_role": new_role, "reason": reason},
            request=request,
        )
        return response.Response(UserSerializer(target).data)


class UserSuspendView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}

    def post(self, request, pk):
        target = User.objects.filter(pk=pk).first()
        if not target:
            return response.Response({"error": {"message": "User not found."}}, status=status.HTTP_404_NOT_FOUND)
        if target.id == request.user.id:
            return response.Response(
                {"error": {"message": "You cannot suspend your own account."}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = AdminSuspendSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target.status = "SUSPENDED"
        target.is_active = False
        target.suspended_reason = serializer.validated_data["reason"]
        target.suspended_at = timezone.now()
        target.save(update_fields=["status", "is_active", "suspended_reason", "suspended_at"])
        record_audit_log(
            actor=request.user,
            action="SUSPEND",
            entity_type="User",
            entity_id=str(target.id),
            reference=target.email,
            description=f"Suspended user {target.email}: {target.suspended_reason}",
            request=request,
        )
        return response.Response(UserSerializer(target).data)


class UserActivateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}

    def post(self, request, pk):
        target = User.objects.filter(pk=pk).first()
        if not target:
            return response.Response({"error": {"message": "User not found."}}, status=status.HTTP_404_NOT_FOUND)
        target.status = "ACTIVE"
        target.is_active = True
        target.suspended_reason = ""
        target.suspended_at = None
        target.save(update_fields=["status", "is_active", "suspended_reason", "suspended_at"])
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="User",
            entity_id=str(target.id),
            reference=target.email,
            description=f"Reactivated user {target.email}",
            request=request,
        )
        return response.Response(UserSerializer(target).data)


class RoleListView(generics.ListAPIView):
    serializer_class = RoleSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Role.objects.prefetch_related("role_permissions__permission").all()


class PermissionListView(generics.ListAPIView):
    serializer_class = PermissionSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    queryset = Permission.objects.all()


class RoleHistoryListView(generics.ListAPIView):
    serializer_class = RoleAssignmentHistorySerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    queryset = RoleAssignmentHistory.objects.select_related("user", "changed_by").all()
