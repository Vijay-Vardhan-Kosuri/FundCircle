from decimal import Decimal
from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import Payout, PayoutApproval, PayoutReceipt


class PayoutApprovalSerializer(serializers.ModelSerializer):
    approver_name = serializers.SerializerMethodField()

    class Meta:
        model = PayoutApproval
        fields = ["id", "approver", "approver_name", "decision", "comments", "created_at"]

    def get_approver_name(self, obj):
        return obj.approver.get_full_name() if obj.approver else ""


class PayoutReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = PayoutReceipt
        fields = ["id", "receipt_number", "amount", "currency", "issued_at"]


class PayoutSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    recipient_detail = UserSummarySerializer(source="recipient", read_only=True)
    requested_by_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    approvals = PayoutApprovalSerializer(many=True, read_only=True)
    receipt = PayoutReceiptSerializer(read_only=True)

    class Meta:
        model = Payout
        fields = [
            "id",
            "reference",
            "idempotency_key",
            "group",
            "group_name",
            "auction",
            "recipient",
            "recipient_detail",
            "amount",
            "currency",
            "payment_method",
            "destination_masked",
            "status",
            "reason",
            "external_reference",
            "failure_reason",
            "requested_by",
            "requested_by_name",
            "approved_by",
            "approved_by_name",
            "approved_at",
            "processed_at",
            "ledger_entry",
            "approvals",
            "receipt",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "reference",
            "status",
            "external_reference",
            "failure_reason",
            "requested_by",
            "approved_by",
            "approved_at",
            "processed_at",
            "ledger_entry",
            "created_at",
            "updated_at",
        ]

    def validate_amount(self, value):
        if value <= Decimal("0.00"):
            raise serializers.ValidationError("Payout amount must be greater than zero.")
        return value

    def get_requested_by_name(self, obj):
        return obj.requested_by.get_full_name() if obj.requested_by else ""

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() if obj.approved_by else ""
