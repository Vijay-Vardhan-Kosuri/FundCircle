from decimal import Decimal
from django.db.models import Sum
from django.utils.dateparse import parse_date
from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend

from apps.audit.services import record_audit_log
from apps.groups.models import SavingsGroup
from apps.notifications.services import create_notification
from core.exceptions import DuplicateOperationError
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
from .models import ContributionPlan, PaymentSchedule, Contribution, ContributionReceipt
from .serializers import (
    ContributionPlanSerializer,
    PaymentScheduleSerializer,
    ContributionSerializer,
    ContributionReceiptSerializer,
)
from .services import generate_payment_schedules, verify_contribution, reject_contribution


class ContributionPlanListCreateView(generics.ListCreateAPIView):
    serializer_class = ContributionPlanSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["group", "frequency", "is_active"]
    queryset = ContributionPlan.objects.select_related("group").all()


class PaymentScheduleListCreateView(generics.ListCreateAPIView):
    serializer_class = PaymentScheduleSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "status"]
    search_fields = ["title", "group__name"]
    ordering_fields = ["due_date", "cycle_number", "expected_amount"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = PaymentSchedule.objects.select_related("group").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()


class GenerateSchedulesView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}

    def post(self, request):
        group_id = request.data.get("group")
        cycles = int(request.data.get("cycles", 6))
        cycles = max(1, min(cycles, 24))
        start_date_str = request.data.get("start_date")
        start_date = parse_date(start_date_str) if start_date_str else None
        group = SavingsGroup.objects.filter(pk=group_id).first()
        if not group:
            return response.Response({"error": {"message": "Savings group not found."}}, status=status.HTTP_404_NOT_FOUND)
        created = generate_payment_schedules(group, start_date=start_date, cycles=cycles, actor=request.user)
        return response.Response(
            {
                "created_count": len(created),
                "schedules": PaymentScheduleSerializer(created, many=True).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ContributionListCreateView(generics.ListCreateAPIView):
    serializer_class = ContributionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "member", "status", "payment_method", "schedule"]
    search_fields = ["reference", "payment_reference", "member__email", "member__first_name", "group__name"]
    ordering_fields = ["created_at", "payment_date", "amount", "status"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Contribution.objects.select_related("group", "member", "verified_by", "receipt").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        if role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            return qs.filter(group__memberships__user=user).distinct()
        return qs.filter(member=user)

    def perform_create(self, serializer):
        user = self.request.user
        role = get_user_role_code(user)
        if role == ROLE_AUDITOR:
            from core.exceptions import AuthorizationError
            raise AuthorizationError("Auditors cannot submit contributions.")
        member = serializer.validated_data.get("member") or user
        if role == ROLE_GROUP_MEMBER and member.id != user.id:
            from core.exceptions import AuthorizationError
            raise AuthorizationError("Members can only submit their own contributions.")

        idem = serializer.validated_data.get("idempotency_key")
        if idem and Contribution.objects.filter(idempotency_key=idem).exists():
            raise DuplicateOperationError("Duplicate contribution submission detected.")

        group = serializer.validated_data["group"]
        contribution = serializer.save(
            member=member,
            currency=serializer.validated_data.get("currency") or group.currency,
            status="PENDING",
        )
        record_audit_log(
            actor=user,
            action="CREATE",
            entity_type="Contribution",
            entity_id=str(contribution.id),
            reference=contribution.reference,
            description=f"Submitted contribution {contribution.reference} ({contribution.amount} {contribution.currency})",
            request=self.request,
        )


class ContributionDetailView(generics.RetrieveAPIView):
    serializer_class = ContributionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Contribution.objects.select_related("group", "member", "verified_by", "receipt").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        if role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            return qs.filter(group__memberships__user=user).distinct()
        return qs.filter(member=user)


class ContributionVerifyView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_TREASURER, ROLE_GROUP_MANAGER}

    def post(self, request, pk):
        contribution = Contribution.objects.select_related("group", "member").filter(pk=pk).first()
        if not contribution:
            return response.Response({"error": {"message": "Contribution not found."}}, status=status.HTTP_404_NOT_FOUND)
        verified = verify_contribution(contribution, actor=request.user, request=request)
        create_notification(
            recipient=verified.member,
            title="Contribution Verified",
            message=f"Your contribution {verified.reference} of {verified.amount} {verified.currency} for {verified.group.name} has been verified.",
            notif_type="CONTRIBUTION",
            reference=verified.reference,
        )
        return response.Response(ContributionSerializer(verified).data)


class ContributionRejectView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_TREASURER, ROLE_GROUP_MANAGER}

    def post(self, request, pk):
        contribution = Contribution.objects.select_related("group", "member").filter(pk=pk).first()
        if not contribution:
            return response.Response({"error": {"message": "Contribution not found."}}, status=status.HTTP_404_NOT_FOUND)
        reason = request.data.get("reason", "Payment reference could not be verified.")
        rejected = reject_contribution(contribution, actor=request.user, reason=reason, request=request)
        create_notification(
            recipient=rejected.member,
            title="Contribution Rejected",
            message=f"Your contribution {rejected.reference} was rejected: {rejected.rejection_reason}",
            notif_type="CONTRIBUTION",
            reference=rejected.reference,
        )
        return response.Response(ContributionSerializer(rejected).data)


class ContributionSummaryView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        role = get_user_role_code(user)
        qs = Contribution.objects.all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            pass
        elif role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            qs = qs.filter(group__memberships__user=user).distinct()
        else:
            qs = qs.filter(member=user)

        group_id = request.query_params.get("group")
        if group_id:
            qs = qs.filter(group_id=group_id)

        return response.Response(
            {
                "verified_total": str(qs.filter(status="VERIFIED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")),
                "pending_total": str(qs.filter(status="PENDING").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")),
                "rejected_total": str(qs.filter(status="REJECTED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")),
                "verified_count": qs.filter(status="VERIFIED").count(),
                "pending_count": qs.filter(status="PENDING").count(),
                "rejected_count": qs.filter(status="REJECTED").count(),
            }
        )


class ContributionReceiptListView(generics.ListAPIView):
    serializer_class = ContributionReceiptSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = ContributionReceipt.objects.select_related("contribution", "issued_to").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR, ROLE_TREASURER}:
            return qs
        return qs.filter(issued_to=user)
