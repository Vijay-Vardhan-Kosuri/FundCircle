from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import Dispute, DisputeComment


class DisputeCommentSerializer(serializers.ModelSerializer):
    author_detail = UserSummarySerializer(source="author", read_only=True)

    class Meta:
        model = DisputeComment
        fields = ["id", "dispute", "author", "author_detail", "message", "is_internal", "created_at"]
        read_only_fields = ["id", "dispute", "author", "created_at"]


class DisputeSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True, default="")
    raised_by_detail = UserSummarySerializer(source="raised_by", read_only=True)
    assigned_to_detail = UserSummarySerializer(source="assigned_to", read_only=True)
    comments = DisputeCommentSerializer(many=True, read_only=True)

    class Meta:
        model = Dispute
        fields = [
            "id",
            "reference",
            "group",
            "group_name",
            "raised_by",
            "raised_by_detail",
            "assigned_to",
            "assigned_to_detail",
            "category",
            "priority",
            "status",
            "subject",
            "description",
            "transaction_reference",
            "resolution_notes",
            "resolved_at",
            "comments",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "reference", "raised_by", "resolved_at", "created_at", "updated_at"]
