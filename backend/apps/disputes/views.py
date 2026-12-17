from django.utils import timezone
from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend

from apps.audit.services import record_audit_log
from apps.notifications.services import create_notification
from permissions.rbac import (
    RoleRequiredPermission,
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import Dispute, DisputeComment
from .serializers import DisputeSerializer, DisputeCommentSerializer


class DisputeListCreateView(generics.ListCreateAPIView):
    serializer_class = DisputeSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "category", "priority", "group"]
    search_fields = ["reference", "subject", "description", "transaction_reference"]
    ordering_fields = ["created_at", "priority", "status"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Dispute.objects.select_related("group", "raised_by", "assigned_to").prefetch_related("comments__author")
        if role in {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}:
            return qs
        if role in {ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            return qs.filter(group__memberships__user=user).distinct()
        return qs.filter(raised_by=user)

    def perform_create(self, serializer):
        dispute = serializer.save(raised_by=self.request.user, status="OPEN")
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="Dispute",
            entity_id=str(dispute.id),
            reference=dispute.reference,
            description=f"Raised dispute {dispute.reference}: {dispute.subject}",
            request=self.request,
        )


class DisputeDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = DisputeSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Dispute.objects.select_related("group", "raised_by", "assigned_to").prefetch_related("comments__author")


class DisputeCommentCreateView(generics.CreateAPIView):
    serializer_class = DisputeCommentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        dispute = Dispute.objects.get(pk=self.kwargs["dispute_id"])
        comment = serializer.save(dispute=dispute, author=self.request.user)
        if dispute.raised_by_id != self.request.user.id and not comment.is_internal:
            create_notification(
                recipient=dispute.raised_by,
                title=f"Update on Dispute {dispute.reference}",
                message=comment.message[:200],
                notif_type="DISPUTE",
                reference=dispute.reference,
            )


class DisputeResolveView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}

    def post(self, request, pk):
        dispute = Dispute.objects.select_related("raised_by").filter(pk=pk).first()
        if not dispute:
            return response.Response({"error": {"message": "Dispute not found."}}, status=status.HTTP_404_NOT_FOUND)
        new_status = request.data.get("status", "RESOLVED").upper()
        notes = request.data.get("resolution_notes", "")
        dispute.status = new_status
        dispute.resolution_notes = notes
        if new_status in {"RESOLVED", "CLOSED"}:
            dispute.resolved_at = timezone.now()
        dispute.assigned_to = dispute.assigned_to or request.user
        dispute.save()

        create_notification(
            recipient=dispute.raised_by,
            title=f"Dispute {new_status.title()}: {dispute.reference}",
            message=notes or f"Your dispute {dispute.reference} has been updated to {new_status}.",
            notif_type="DISPUTE",
            reference=dispute.reference,
        )
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="Dispute",
            entity_id=str(dispute.id),
            reference=dispute.reference,
            description=f"Updated dispute {dispute.reference} to {new_status}",
            request=request,
        )
        return response.Response(DisputeSerializer(dispute).data)
