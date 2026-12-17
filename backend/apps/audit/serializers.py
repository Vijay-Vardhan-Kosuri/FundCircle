from rest_framework import serializers
from .models import AuditLog, SystemSetting


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_name",
            "actor_role",
            "action",
            "entity_type",
            "entity_id",
            "reference",
            "description",
            "metadata",
            "ip_address",
            "user_agent",
            "result",
            "previous_hash",
            "entry_hash",
            "created_at",
        ]
        read_only_fields = fields

    def get_actor_name(self, obj):
        if obj.actor:
            return obj.actor.get_full_name() or obj.actor.email
        return obj.actor_email or "System"


class SystemSettingSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemSetting
        fields = ["id", "key", "value", "description", "category", "is_public", "updated_by", "updated_at", "created_at"]
        read_only_fields = ["id", "updated_by", "updated_at", "created_at"]
