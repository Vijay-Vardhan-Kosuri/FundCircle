from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import SavingsGroup, GroupMembership, GroupInvitation, GroupAnnouncement


class SavingsGroupSerializer(serializers.ModelSerializer):
    organization_name = serializers.CharField(source="organization.name", read_only=True, default="")
    manager_detail = UserSummarySerializer(source="manager", read_only=True)
    treasurer_detail = UserSummarySerializer(source="treasurer", read_only=True)
    member_count = serializers.SerializerMethodField()
    total_collected = serializers.SerializerMethodField()

    class Meta:
        model = SavingsGroup
        fields = [
            "id",
            "organization",
            "organization_name",
            "name",
            "code",
            "description",
            "category",
            "frequency",
            "contribution_amount",
            "currency",
            "max_members",
            "grace_period_days",
            "allow_partial_contributions",
            "auction_enabled",
            "reverse_auction",
            "start_date",
            "end_date",
            "status",
            "rules_text",
            "created_by",
            "manager",
            "manager_detail",
            "treasurer",
            "treasurer_detail",
            "member_count",
            "total_collected",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "code", "created_by", "created_at", "updated_at"]

    def validate_contribution_amount(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Contribution amount must be greater than zero.")
        return value

    def get_member_count(self, obj):
        return obj.memberships.filter(status="ACTIVE").count()

    def get_total_collected(self, obj):
        total = obj.contributions.filter(status="VERIFIED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        return str(total)


class GroupMembershipSerializer(serializers.ModelSerializer):
    user_detail = UserSummarySerializer(source="user", read_only=True)
    group_name = serializers.CharField(source="group.name", read_only=True)
    total_contributed = serializers.SerializerMethodField()
    outstanding_balance = serializers.SerializerMethodField()

    class Meta:
        model = GroupMembership
        fields = [
            "id",
            "group",
            "group_name",
            "user",
            "user_detail",
            "role",
            "status",
            "member_number",
            "joined_at",
            "exited_at",
            "exit_reason",
            "has_received_payout",
            "total_contributed",
            "outstanding_balance",
        ]
        read_only_fields = ["id", "joined_at", "exited_at"]

    def get_total_contributed(self, obj):
        total = obj.group.contributions.filter(member=obj.user, status="VERIFIED").aggregate(s=Sum("amount"))["s"]
        return str(total or Decimal("0.00"))

    def get_outstanding_balance(self, obj):
        due = obj.group.payment_schedules.filter(status__in=["UPCOMING", "DUE", "OVERDUE"]).aggregate(
            s=Sum("expected_amount")
        )["s"] or Decimal("0.00")
        paid = obj.group.contributions.filter(member=obj.user, status="VERIFIED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        bal = due - paid
        return str(bal if bal > Decimal("0.00") else Decimal("0.00"))


class GroupInvitationSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    invited_by_name = serializers.SerializerMethodField()

    class Meta:
        model = GroupInvitation
        fields = [
            "id",
            "group",
            "group_name",
            "email",
            "invited_by",
            "invited_by_name",
            "token",
            "role",
            "status",
            "expires_at",
            "created_at",
        ]
        read_only_fields = ["id", "token", "invited_by", "status", "created_at"]

    def get_invited_by_name(self, obj):
        return obj.invited_by.get_full_name() if obj.invited_by else ""


class GroupAnnouncementSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = GroupAnnouncement
        fields = ["id", "group", "group_name", "title", "content", "is_pinned", "created_by", "created_by_name", "created_at"]
        read_only_fields = ["id", "created_by", "created_at"]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name() if obj.created_by else ""
