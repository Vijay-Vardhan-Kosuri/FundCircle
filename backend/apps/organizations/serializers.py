from django.utils.text import slugify
from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import Organization, OrganizationMembership


class OrganizationSerializer(serializers.ModelSerializer):
    member_count = serializers.SerializerMethodField()
    group_count = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "org_type",
            "registration_number",
            "email",
            "phone",
            "address",
            "city",
            "country",
            "currency",
            "status",
            "settings_json",
            "created_by",
            "created_by_name",
            "verified_by",
            "verified_at",
            "member_count",
            "group_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "slug", "status", "created_by", "verified_by", "verified_at", "created_at", "updated_at"]

    def get_member_count(self, obj):
        return obj.memberships.filter(status="ACTIVE").count()

    def get_group_count(self, obj):
        return obj.savings_groups.count()

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else ""

    def create(self, validated_data):
        base_slug = slugify(validated_data["name"]) or "org"
        slug = base_slug
        counter = 1
        while Organization.objects.filter(slug=slug).exists():
            slug = f"{base_slug}-{counter}"
            counter += 1
        validated_data["slug"] = slug
        return super().create(validated_data)


class OrganizationMembershipSerializer(serializers.ModelSerializer):
    user_detail = UserSummarySerializer(source="user", read_only=True)
    organization_name = serializers.CharField(source="organization.name", read_only=True)

    class Meta:
        model = OrganizationMembership
        fields = [
            "id",
            "organization",
            "organization_name",
            "user",
            "user_detail",
            "role",
            "status",
            "joined_at",
        ]
        read_only_fields = ["id", "joined_at"]
