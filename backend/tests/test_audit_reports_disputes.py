import pytest
from apps.audit.services import record_audit_log, verify_audit_chain


@pytest.mark.django_db
def test_audit_hash_chain_integrity(auth_client, super_admin, member_user):
    record_audit_log(actor=super_admin, action="CREATE", entity_type="Test", description="Entry 1")
    record_audit_log(actor=super_admin, action="UPDATE", entity_type="Test", description="Entry 2")
    result = verify_audit_chain()
    assert result["valid"] is True
    assert result["checked"] >= 2

    # Member cannot access audit logs
    assert auth_client(member_user).get("/api/v1/audit/logs/").status_code == 403


@pytest.mark.django_db
def test_reports_export_csv_xlsx_pdf(auth_client, super_admin):
    client = auth_client(super_admin)
    for fmt, ctype in [
        ("csv", "text/csv"),
        ("xlsx", "spreadsheetml"),
        ("pdf", "application/pdf"),
    ]:
        res = client.get(f"/api/v1/reports/export/contributions/?format={fmt}")
        assert res.status_code == 200
        assert ctype in res["Content-Type"]


@pytest.mark.django_db
def test_dispute_lifecycle(auth_client, member_user, group_manager, sample_group):
    mc = auth_client(member_user)
    created = mc.post(
        "/api/v1/disputes/",
        {
            "group": str(sample_group.id),
            "category": "PAYMENT",
            "priority": "HIGH",
            "subject": "Missing receipt",
            "description": "My transfer completed yesterday.",
        },
        format="json",
    )
    assert created.status_code == 201
    did = created.data["id"]

    gc = auth_client(group_manager)
    resolved = gc.post(f"/api/v1/disputes/{did}/resolve/", {"status": "RESOLVED", "resolution_notes": "Receipt issued."}, format="json")
    assert resolved.status_code == 200
    assert resolved.data["status"] == "RESOLVED"


@pytest.mark.django_db
def test_dashboard_and_health_endpoints(api_client, auth_client, super_admin):
    assert api_client.get("/api/health/").status_code == 200
    dash = auth_client(super_admin).get("/api/v1/analytics/dashboard/")
    assert dash.status_code == 200
    assert "kpis" in dash.data
    assert "trends" in dash.data
