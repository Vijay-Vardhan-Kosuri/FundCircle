from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import (
    User,
    UserProfile,
    Role,
    Permission,
    RoleAssignmentHistory,
    LoginActivity,
    ROLE_CHOICES,
)


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = [
            "avatar",
            "bio",
            "address",
            "city",
            "country",
            "date_of_birth",
            "national_id_masked",
            "emergency_contact",
            "preferred_currency",
        ]


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "full_name",
            "phone",
            "role",
            "status",
            "is_active",
            "is_verified",
            "mfa_enabled",
            "member_id",
            "last_login",
            "suspended_reason",
            "suspended_at",
            "profile",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "role",
            "status",
            "is_active",
            "is_verified",
            "mfa_enabled",
            "member_id",
            "last_login",
            "suspended_reason",
            "suspended_at",
            "created_at",
            "updated_at",
        ]

    def get_full_name(self, obj):
        return obj.get_full_name()


class UserSummarySerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "full_name", "role", "status", "member_id"]

    def get_full_name(self, obj):
        return obj.get_full_name()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "phone", "password", "password_confirm"]

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    def create(self, validated_data):
        from core.references import generate_member_code

        validated_data.pop("password_confirm")
        password = validated_data.pop("password")
        # Public registration always assigns lowest-privilege role GROUP_MEMBER
        user = User.objects.create_user(
            password=password,
            role="GROUP_MEMBER",
            status="ACTIVE",
            is_verified=False,
            member_id=generate_member_code("FC"),
            **validated_data,
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "New passwords do not match."})
        validate_password(attrs["new_password"])
        return attrs


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField()


class UpdateProfileSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(required=False)

    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone", "profile"]

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        instance.save()
        if profile_data is not None:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            for attr, val in profile_data.items():
                setattr(profile, attr, val)
            profile.save()
        return instance


class AdminRoleUpdateSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=ROLE_CHOICES)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class AdminSuspendSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="Suspended by administrator.")


class RoleSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ["id", "code", "name", "description", "is_system", "permissions"]

    def get_permissions(self, obj):
        return [rp.permission.code for rp in obj.role_permissions.select_related("permission").all()]


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "name", "module", "description"]


class RoleAssignmentHistorySerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    changed_by_email = serializers.EmailField(source="changed_by.email", read_only=True, default="")

    class Meta:
        model = RoleAssignmentHistory
        fields = ["id", "user", "user_email", "previous_role", "new_role", "changed_by", "changed_by_email", "reason", "created_at"]


class LoginActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoginActivity
        fields = ["id", "email", "ip_address", "user_agent", "success", "failure_reason", "created_at"]
