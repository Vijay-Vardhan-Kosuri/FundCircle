from rest_framework import generics, views, response, permissions
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from permissions.rbac import RoleRequiredPermission, ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR
from .models import AuditLog, SystemSetting
from .serializers import AuditLogSerializer, SystemSettingSerializer
from .services import record_audit_log, verify_audit_chain


class AuditLogListView(generics.ListAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["action", "entity_type", "result", "actor_role"]
    search_fields = ["actor_email", "entity_id", "reference", "description"]
    ordering_fields = ["created_at", "action", "entity_type"]
    queryset = AuditLog.objects.select_related("actor").all()


class AuditLogDetailView(generics.RetrieveAPIView):
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    queryset = AuditLog.objects.select_related("actor").all()


class AuditChainVerifyView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_AUDITOR}

    def get(self, request):
        limit = int(request.query_params.get("limit", 500))
        limit = max(1, min(limit, 5000))
        result = verify_audit_chain(limit=limit)
        return response.Response(result)


class SystemSettingListCreateView(generics.ListCreateAPIView):
    serializer_class = SystemSettingSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["category", "is_public"]
    search_fields = ["key", "description"]
    queryset = SystemSetting.objects.all()

    def perform_create(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="SystemSetting",
            entity_id=str(setting.id),
            reference=setting.key,
            description=f"Created system setting {setting.key}",
            request=self.request,
        )


class SystemSettingDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SystemSettingSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN}
    queryset = SystemSetting.objects.all()

    def perform_update(self, serializer):
        setting = serializer.save(updated_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="UPDATE",
            entity_type="SystemSetting",
            entity_id=str(setting.id),
            reference=setting.key,
            description=f"Updated system setting {setting.key}",
            request=self.request,
        )
