from decimal import Decimal
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from rest_framework import permissions, response, views

from apps.accounts.models import User
from apps.auctions.models import Auction
from apps.audit.models import AuditLog
from apps.contributions.models import Contribution, PaymentSchedule
from apps.disputes.models import Dispute
from apps.groups.models import SavingsGroup, GroupMembership
from apps.ledger.models import LedgerEntry
from apps.organizations.models import Organization
from apps.payouts.models import Payout
from permissions.rbac import (
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUCTION_MANAGER,
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
    get_user_role_code,
)


class DashboardSummaryView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        role = get_user_role_code(user)

        contrib_qs = Contribution.objects.all()
        payout_qs = Payout.objects.all()
        group_qs = SavingsGroup.objects.all()
        auction_qs = Auction.objects.all()
        dispute_qs = Dispute.objects.all()
        schedule_qs = PaymentSchedule.objects.all()

        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            member_groups = SavingsGroup.objects.filter(memberships__user=user).distinct()
            group_qs = member_groups
            if role == ROLE_GROUP_MEMBER:
                contrib_qs = contrib_qs.filter(member=user)
                payout_qs = payout_qs.filter(recipient=user)
                dispute_qs = dispute_qs.filter(raised_by=user)
            else:
                contrib_qs = contrib_qs.filter(group__in=member_groups)
                payout_qs = payout_qs.filter(group__in=member_groups)
                dispute_qs = dispute_qs.filter(group__in=member_groups)
            auction_qs = auction_qs.filter(group__in=member_groups)
            schedule_qs = schedule_qs.filter(group__in=member_groups)

        verified_contributions = contrib_qs.filter(status="VERIFIED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        pending_contributions = contrib_qs.filter(status="PENDING").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        completed_payouts = payout_qs.filter(status="COMPLETED").aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
        pending_payouts_count = payout_qs.filter(status="PENDING_APPROVAL").count()

        # Monthly trends
        monthly_contrib = (
            contrib_qs.filter(status="VERIFIED")
            .annotate(month=TruncMonth("payment_date"))
            .values("month")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("month")[:12]
        )
        monthly_payout = (
            payout_qs.filter(status="COMPLETED")
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("month")[:12]
        )

        trend_map = {}
        for row in monthly_contrib:
            key = row["month"].strftime("%Y-%m") if row["month"] else "Unknown"
            trend_map.setdefault(key, {"month": key, "contributions": 0.0, "payouts": 0.0})
            trend_map[key]["contributions"] = float(row["total"] or 0)
        for row in monthly_payout:
            key = row["month"].strftime("%Y-%m") if row["month"] else "Unknown"
            trend_map.setdefault(key, {"month": key, "contributions": 0.0, "payouts": 0.0})
            trend_map[key]["payouts"] = float(row["total"] or 0)

        trends = [trend_map[k] for k in sorted(trend_map.keys())]

        category_breakdown = list(
            group_qs.values("category").annotate(count=Count("id")).order_by("-count")
        )

        recent_contributions = [
            {
                "id": str(c.id),
                "reference": c.reference,
                "group_name": c.group.name,
                "member_name": c.member.get_full_name(),
                "amount": str(c.amount),
                "currency": c.currency,
                "status": c.status,
                "payment_date": str(c.payment_date),
            }
            for c in contrib_qs.select_related("group", "member").order_by("-created_at")[:6]
        ]

        upcoming_schedules = [
            {
                "id": str(s.id),
                "title": s.title,
                "group_name": s.group.name,
                "due_date": str(s.due_date),
                "expected_amount": str(s.expected_amount),
                "currency": s.group.currency,
                "status": s.status,
            }
            for s in schedule_qs.select_related("group").filter(status__in=["UPCOMING", "DUE", "OVERDUE"]).order_by("due_date")[:6]
        ]

        payload = {
            "role": role,
            "kpis": {
                "total_users": User.objects.count() if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR} else GroupMembership.objects.filter(group__in=group_qs).values("user").distinct().count(),
                "total_organizations": Organization.objects.count() if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR} else Organization.objects.filter(memberships__user=user).distinct().count(),
                "total_groups": group_qs.count(),
                "active_groups": group_qs.filter(status="ACTIVE").count(),
                "suspended_users": User.objects.filter(status="SUSPENDED").count() if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR} else 0,
                "total_contributions": str(verified_contributions),
                "pending_contributions_amount": str(pending_contributions),
                "pending_contributions_count": contrib_qs.filter(status="PENDING").count(),
                "overdue_schedules_count": schedule_qs.filter(status="OVERDUE").count(),
                "total_payouts": str(completed_payouts),
                "pending_payouts_count": pending_payouts_count,
                "active_auctions_count": auction_qs.filter(status__in=["OPEN", "PUBLISHED"]).count(),
                "open_disputes_count": dispute_qs.filter(status__in=["OPEN", "UNDER_REVIEW", "ESCALATED"]).count(),
                "ledger_entries_count": LedgerEntry.objects.count() if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR} else LedgerEntry.objects.filter(group__in=group_qs).count(),
                "audit_logs_count": AuditLog.objects.count() if role in {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR} else 0,
            },
            "trends": trends,
            "group_categories": category_breakdown,
            "recent_contributions": recent_contributions,
            "upcoming_schedules": upcoming_schedules,
        }
        return response.Response(payload)
