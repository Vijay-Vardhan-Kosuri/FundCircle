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
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import Payout
from .serializers import PayoutSerializer
from .services import approve_payout, reject_payout, process_payout, reverse_payout


class PayoutListCreateView(generics.ListCreateAPIView):
    serializer_class = PayoutSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "status", "recipient"]
    search_fields = ["reference", "external_reference", "recipient__email", "group__name"]
    ordering_fields = ["created_at", "amount", "status"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Payout.objects.select_related("group", "recipient", "requested_by", "approved_by", "receipt").prefetch_related("approvals")
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        if role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            return qs.filter(group__memberships__user=user).distinct()
        return qs.filter(recipient=user)

    def perform_create(self, serializer):
        payout = serializer.save(requested_by=self.request.user, status="PENDING_APPROVAL")
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="Payout",
            entity_id=str(payout.id),
            reference=payout.reference,
            description=f"Requested payout {payout.reference} ({payout.amount} {payout.currency}) for {payout.recipient.email}",
            request=self.request,
        )


class PayoutDetailView(generics.RetrieveAPIView):
    serializer_class = PayoutSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Payout.objects.select_related("group", "recipient", "requested_by", "approved_by", "receipt").prefetch_related("approvals")


class PayoutApproveView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}

    def post(self, request, pk):
        payout = Payout.objects.select_related("recipient", "group").filter(pk=pk).first()
        if not payout:
            return response.Response({"error": {"message": "Payout not found."}}, status=status.HTTP_404_NOT_FOUND)
        updated = approve_payout(payout, approver=request.user, comments=request.data.get("comments", ""), request=request)
        return response.Response(PayoutSerializer(updated).data)


class PayoutRejectView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}

    def post(self, request, pk):
        payout = Payout.objects.select_related("recipient", "group").filter(pk=pk).first()
        if not payout:
            return response.Response({"error": {"message": "Payout not found."}}, status=status.HTTP_404_NOT_FOUND)
        updated = reject_payout(payout, approver=request.user, comments=request.data.get("comments", ""), request=request)
        return response.Response(PayoutSerializer(updated).data)


class PayoutProcessView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_TREASURER}

    def post(self, request, pk):
        payout = Payout.objects.select_related("recipient", "group").filter(pk=pk).first()
        if not payout:
            return response.Response({"error": {"message": "Payout not found."}}, status=status.HTTP_404_NOT_FOUND)
        updated = process_payout(
            payout,
            actor=request.user,
            external_reference=request.data.get("external_reference", ""),
            request=request,
        )
        create_notification(
            recipient=updated.recipient,
            title="Payout Completed",
            message=f"Your payout {updated.reference} of {updated.amount} {updated.currency} has been disbursed.",
            notif_type="PAYOUT",
            reference=updated.reference,
        )
        return response.Response(PayoutSerializer(updated).data)


class PayoutReverseView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_TREASURER}

    def post(self, request, pk):
        payout = Payout.objects.filter(pk=pk).first()
        if not payout:
            return response.Response({"error": {"message": "Payout not found."}}, status=status.HTTP_404_NOT_FOUND)
        updated = reverse_payout(payout, actor=request.user, reason=request.data.get("reason", ""), request=request)
        return response.Response(PayoutSerializer(updated).data)
