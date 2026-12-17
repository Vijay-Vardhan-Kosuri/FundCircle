from rest_framework import serializers
from .models import LedgerAccount, Transaction, LedgerEntry, ReconciliationRecord


class LedgerAccountSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = LedgerAccount
        fields = ["id", "group", "group_name", "user", "account_code", "name", "account_type", "currency", "balance", "is_active", "created_at", "updated_at"]
        read_only_fields = fields


class TransactionSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True, default="")

    class Meta:
        model = Transaction
        fields = [
            "id",
            "reference",
            "idempotency_key",
            "group",
            "group_name",
            "user",
            "user_email",
            "txn_type",
            "amount",
            "currency",
            "status",
            "description",
            "metadata",
            "reversal_of",
            "created_by",
            "created_at",
        ]
        read_only_fields = fields


class LedgerEntrySerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    member_name = serializers.SerializerMethodField()
    posted_by_name = serializers.SerializerMethodField()
    has_reversal = serializers.SerializerMethodField()

    class Meta:
        model = LedgerEntry
        fields = [
            "id",
            "account",
            "group",
            "group_name",
            "transaction",
            "member",
            "member_name",
            "direction",
            "category",
            "amount",
            "opening_balance",
            "closing_balance",
            "reference",
            "description",
            "is_reversal",
            "reversed_entry",
            "has_reversal",
            "posted_by",
            "posted_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_member_name(self, obj):
        return obj.member.get_full_name() if obj.member else ""

    def get_posted_by_name(self, obj):
        return obj.posted_by.get_full_name() if obj.posted_by else "System"

    def get_has_reversal(self, obj):
        return obj.reversal_entries.exists()


class ReconciliationRecordSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    reconciled_by_name = serializers.SerializerMethodField()

    class Meta:
        model = ReconciliationRecord
        fields = [
            "id",
            "group",
            "group_name",
            "period_start",
            "period_end",
            "expected_balance",
            "actual_balance",
            "variance",
            "status",
            "notes",
            "reconciled_by",
            "reconciled_by_name",
            "created_at",
        ]
        read_only_fields = fields

    def get_reconciled_by_name(self, obj):
        return obj.reconciled_by.get_full_name() if obj.reconciled_by else ""
