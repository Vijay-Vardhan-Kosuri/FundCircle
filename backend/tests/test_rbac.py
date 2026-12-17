import pytest


@pytest.mark.django_db
def test_member_cannot_access_admin_users_endpoint(auth_client, member_user):
    client = auth_client(member_user)
    res = client.get("/api/v1/users/")
    assert res.status_code == 403


@pytest.mark.django_db
def test_member_cannot_escalate_own_role(auth_client, member_user):
    client = auth_client(member_user)
    res = client.post(f"/api/v1/users/{member_user.id}/role/", {"role": "SUPER_ADMIN"}, format="json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_super_admin_cannot_change_own_role(auth_client, super_admin):
    client = auth_client(super_admin)
    res = client.post(f"/api/v1/users/{super_admin.id}/role/", {"role": "GROUP_MEMBER"}, format="json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_super_admin_can_change_member_role_with_history(auth_client, super_admin, member_user):
    client = auth_client(super_admin)
    res = client.post(
        f"/api/v1/users/{member_user.id}/role/",
        {"role": "TREASURER", "reason": "Promoted to group treasurer"},
        format="json",
    )
    assert res.status_code == 200
    assert res.data["role"] == "TREASURER"
    hist = client.get("/api/v1/rbac/role-history/")
    assert hist.status_code == 200
    assert hist.data["count"] >= 1


@pytest.mark.django_db
def test_auditor_is_read_only_on_financial_endpoints(auth_client, auditor, sample_group):
    client = auth_client(auditor)
    assert client.get("/api/v1/ledger/entries/").status_code == 200
    assert client.get("/api/v1/audit/logs/").status_code == 200
    res = client.post(
        "/api/v1/ledger/adjustments/",
        {"group": str(sample_group.id), "direction": "CREDIT", "amount": "100.00", "description": "Unauthorized"},
        format="json",
    )
    assert res.status_code == 403
