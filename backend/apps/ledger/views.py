from datetime import date, timedelta
from decimal import Decimal
from django.db.models import Sum
from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend

from apps.groups.models import SavingsGroup
from permissions.rbac import (
    RoleRequiredPermission,
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUCTION_MANAGER,
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import LedgerAccount, Transaction, LedgerEntry, ReconciliationRecord
from .serializers import (
    LedgerAccountSerializer,
    TransactionSerializer,
    LedgerEntrySerializer,
    ReconciliationRecordSerializer,
)
from .services import post_ledger_entry, reverse_ledger_entry, reconcile_group_ledger


class LedgerAccountListView(generics.ListAPIView):
    serializer_class = LedgerAccountSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["group", "account_type", "currency"]
    search_fields = ["account_code", "name"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = LedgerAccount.objects.select_related("group").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()


class TransactionListView(generics.ListAPIView):
    serializer_class = TransactionSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "txn_type", "status", "user"]
    search_fields = ["reference", "description"]
    ordering_fields = ["created_at", "amount"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Transaction.objects.select_related("group", "user").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        if role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
            return qs.filter(group__memberships__user=user).distinct()
        return qs.filter(group__memberships__user=user).distinct()


class LedgerEntryListView(generics.ListAPIView):
    serializer_class = LedgerEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "direction", "category", "member", "is_reversal"]
    search_fields = ["reference", "description"]
    ordering_fields = ["created_at", "amount"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = LedgerEntry.objects.select_related("group", "member", "posted_by", "account").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()


class LedgerAdjustmentCreateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_TREASURER}

    def post(self, request):
        group_id = request.data.get("group")
        direction = request.data.get("direction", "CREDIT").upper()
        amount = request.data.get("amount")
        description = request.data.get("description", "Manual ledger adjustment")
        category = request.data.get("category", "ADJUSTMENT").upper()
        group = SavingsGroup.objects.filter(pk=group_id).first()
        if not group:
            return response.Response({"error": {"message": "Savings group not found."}}, status=status.HTTP_404_NOT_FOUND)
        entry = post_ledger_entry(
            group=group,
            direction=direction,
            category=category,
            amount=amount,
            description=description,
            actor=request.user,
            request=request,
        )
        return response.Response(LedgerEntrySerializer(entry).data, status=status.HTTP_201_CREATED)


class LedgerEntryReverseView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_TREASURER}

    def post(self, request, pk):
        entry = LedgerEntry.objects.select_related("group", "transaction", "member").filter(pk=pk).first()
        if not entry:
            return response.Response({"error": {"message": "Ledger entry not found."}}, status=status.HTTP_404_NOT_FOUND)
        reason = request.data.get("reason", "Authorized reversal")
        reversal = reverse_ledger_entry(entry, actor=request.user, reason=reason, request=request)
        return response.Response(LedgerEntrySerializer(reversal).data, status=status.HTTP_201_CREATED)


class LedgerSummaryView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        group_id = request.query_params.get("group")
        qs = LedgerEntry.objects.all()
        user = request.user
        role = get_user_role_code(user)
        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            qs = qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()
        if group_id:
            qs = qs.filter(group_id=group_id)

        credits = qs.filter(direction="CREDIT").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        debits = qs.filter(direction="DEBIT").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        return response.Response(
            {
                "total_credits": str(credits),
                "total_debits": str(debits),
                "net_balance": str(credits - debits),
                "entry_count": qs.count(),
            }
        )


class ReconciliationListCreateView(generics.ListCreateAPIView):
    serializer_class = ReconciliationRecordSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_TREASURER}
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["group", "status"]
    queryset = ReconciliationRecord.objects.select_related("group", "reconciled_by").all()

    def create(self, request, *args, **kwargs):
        group_id = request.data.get("group")
        group = SavingsGroup.objects.filter(pk=group_id).first()
        if not group:
            return response.Response({"error": {"message": "Savings group not found."}}, status=status.HTTP_404_NOT_FOUND)
        today = date.today()
        period_start = request.data.get("period_start") or (today - timedelta(days=30)).isoformat()
        period_end = request.data.get("period_end") or today.isoformat()
        rec = reconcile_group_ledger(group, period_start=period_start, period_end=period_end, actor=request.user)
        return response.Response(ReconciliationRecordSerializer(rec).data, status=status.HTTP_201_CREATED)
