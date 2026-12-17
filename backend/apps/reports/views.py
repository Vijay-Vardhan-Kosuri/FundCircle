import csv
import io
from django.http import HttpResponse
from rest_framework import permissions, response, status, views
import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from apps.auctions.models import Auction
from apps.audit.models import AuditLog
from apps.audit.services import record_audit_log
from apps.contributions.models import Contribution
from apps.ledger.models import LedgerEntry
from apps.payouts.models import Payout
from permissions.rbac import (
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUDITOR,
    get_user_role_code,
)


def _fetch_report_data(report_type: str, user, group_id=None, status_filter=None):
    role = get_user_role_code(user)
    if report_type == "contributions":
        qs = Contribution.objects.select_related("group", "member").all()
        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            if role in {ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}:
                qs = qs.filter(group__memberships__user=user).distinct()
            else:
                qs = qs.filter(member=user)
        if group_id:
            qs = qs.filter(group_id=group_id)
        if status_filter:
            qs = qs.filter(status=status_filter)
        headers = ["Reference", "Group", "Member", "Amount", "Currency", "Method", "Date", "Status"]
        rows = [
            [c.reference, c.group.name, c.member.get_full_name(), str(c.amount), c.currency, c.payment_method, str(c.payment_date), c.status]
            for c in qs[:500]
        ]
        return "FundCircle Contributions Report", headers, rows

    if report_type == "ledger":
        qs = LedgerEntry.objects.select_related("group", "member").all()
        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            qs = qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()
        if group_id:
            qs = qs.filter(group_id=group_id)
        headers = ["Reference", "Group", "Direction", "Category", "Amount", "Opening", "Closing", "Date"]
        rows = [
            [e.reference, e.group.name, e.direction, e.category, str(e.amount), str(e.opening_balance), str(e.closing_balance), e.created_at.strftime("%Y-%m-%d %H:%M")]
            for e in qs[:500]
        ]
        return "FundCircle Financial Ledger Report", headers, rows

    if report_type == "payouts":
        qs = Payout.objects.select_related("group", "recipient").all()
        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            qs = qs.filter(group__memberships__user=user).distinct()
        if group_id:
            qs = qs.filter(group_id=group_id)
        if status_filter:
            qs = qs.filter(status=status_filter)
        headers = ["Reference", "Group", "Recipient", "Amount", "Currency", "Status", "External Ref", "Date"]
        rows = [
            [p.reference, p.group.name, p.recipient.get_full_name(), str(p.amount), p.currency, p.status, p.external_reference, p.created_at.strftime("%Y-%m-%d")]
            for p in qs[:500]
        ]
        return "FundCircle Payouts Report", headers, rows

    if report_type == "auctions":
        qs = Auction.objects.select_related("group").all()
        if role not in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            qs = qs.filter(group__memberships__user=user).distinct()
        if group_id:
            qs = qs.filter(group_id=group_id)
        headers = ["Reference", "Group", "Title", "Type", "Pool Amount", "Min Bid", "Status", "Start Time"]
        rows = [
            [a.reference, a.group.name, a.title, a.auction_type, str(a.pool_amount), str(a.min_bid), a.status, a.start_time.strftime("%Y-%m-%d %H:%M")]
            for a in qs[:500]
        ]
        return "FundCircle Auctions Report", headers, rows

    if report_type == "audit" and role in {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}:
        qs = AuditLog.objects.all()
        headers = ["Action", "Entity", "Actor", "Role", "Reference", "Result", "Timestamp"]
        rows = [
            [l.action, l.entity_type, l.actor_email, l.actor_role, l.reference, l.result, l.created_at.strftime("%Y-%m-%d %H:%M")]
            for l in qs[:500]
        ]
        return "FundCircle Audit Compliance Report", headers, rows

    return None, None, None


class ReportCatalogView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        catalog = [
            {"id": "contributions", "name": "Group Contribution Report", "description": "All submitted, verified, and rejected contributions."},
            {"id": "ledger", "name": "Financial Ledger Report", "description": "Immutable credit/debit ledger entries with running balances."},
            {"id": "payouts", "name": "Payout Report", "description": "Maker-checker payout requests, approvals, and disbursements."},
            {"id": "auctions", "name": "Auction Report", "description": "Auction events, pool amounts, and bidding statuses."},
        ]
        if get_user_role_code(request.user) in {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_AUDITOR}:
            catalog.append({"id": "audit", "name": "Audit & Compliance Report", "description": "System-wide tamper-evident audit logs."})
        return response.Response({"reports": catalog, "formats": ["csv", "xlsx", "pdf"]})


class ReportExportView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, report_type):
        fmt = request.query_params.get("format", "csv").lower()
        group_id = request.query_params.get("group")
        status_filter = request.query_params.get("status")

        title, headers, rows = _fetch_report_data(report_type, request.user, group_id, status_filter)
        if title is None:
            return response.Response(
                {"error": {"message": "Report type not found or unauthorized."}},
                status=status.HTTP_403_FORBIDDEN,
            )

        record_audit_log(
            actor=request.user,
            action="EXPORT",
            entity_type="Report",
            reference=f"{report_type}.{fmt}",
            description=f"Exported {title} as {fmt.upper()} ({len(rows)} rows)",
            request=request,
        )

        if fmt == "json":
            return response.Response({"title": title, "headers": headers, "rows": rows, "count": len(rows)})

        if fmt == "xlsx":
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = report_type[:30]
            ws.append(headers)
            for row in rows:
                ws.append(row)
            buf = io.BytesIO()
            wb.save(buf)
            buf.seek(0)
            resp = HttpResponse(
                buf.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            resp["Content-Disposition"] = f'attachment; filename="fundcircle-{report_type}.xlsx"'
            return resp

        if fmt == "pdf":
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=landscape(letter))
            styles = getSampleStyleSheet()
            elements = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
            table_data = [headers] + (rows if rows else [["No data"] + [""] * (len(headers) - 1)])
            tbl = Table(table_data, repeatRows=1)
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14532D")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7F5")]),
                    ]
                )
            )
            elements.append(tbl)
            doc.build(elements)
            buf.seek(0)
            resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
            resp["Content-Disposition"] = f'attachment; filename="fundcircle-{report_type}.pdf"'
            return resp

        # Default CSV
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = f'attachment; filename="fundcircle-{report_type}.csv"'
        writer = csv.writer(resp)
        writer.writerow(headers)
        for row in rows:
            writer.writerow(row)
        return resp
