from decimal import Decimal
from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import ContributionPlan, PaymentSchedule, Contribution, ContributionReceipt


class ContributionPlanSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = ContributionPlan
        fields = ["id", "group", "group_name", "name", "amount", "frequency", "grace_period_days", "allow_partial", "is_active", "description", "created_at"]


class PaymentScheduleSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    contributions_count = serializers.SerializerMethodField()

    class Meta:
        model = PaymentSchedule
        fields = [
            "id",
            "group",
            "group_name",
            "plan",
            "cycle_number",
            "title",
            "due_date",
            "grace_end_date",
            "expected_amount",
            "status",
            "reminder_sent",
            "contributions_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def get_contributions_count(self, obj):
        return obj.contributions.filter(status="VERIFIED").count()


class ContributionReceiptSerializer(serializers.ModelSerializer):
    contribution_reference = serializers.CharField(source="contribution.reference", read_only=True)
    issued_to_name = serializers.SerializerMethodField()

    class Meta:
        model = ContributionReceipt
        fields = ["id", "receipt_number", "contribution", "contribution_reference", "issued_to", "issued_to_name", "amount", "currency", "issued_at", "notes"]

    def get_issued_to_name(self, obj):
        return obj.issued_to.get_full_name()


class ContributionSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    member_detail = UserSummarySerializer(source="member", read_only=True)
    verified_by_name = serializers.SerializerMethodField()
    receipt = ContributionReceiptSerializer(read_only=True)

    class Meta:
        model = Contribution
        fields = [
            "id",
            "reference",
            "payment_reference",
            "idempotency_key",
            "group",
            "group_name",
            "member",
            "member_detail",
            "schedule",
            "amount",
            "currency",
            "payment_method",
            "payment_date",
            "proof_note",
            "status",
            "verified_by",
            "verified_by_name",
            "verified_at",
            "rejection_reason",
            "ledger_entry",
            "receipt",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "reference",
            "status",
            "verified_by",
            "verified_at",
            "rejection_reason",
            "ledger_entry",
            "created_at",
            "updated_at",
        ]
        extra_kwargs = {"member": {"required": False}}

    def validate_amount(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Contribution amount must be greater than zero.")
        return value

    def get_verified_by_name(self, obj):
        return obj.verified_by.get_full_name() if obj.verified_by else ""
