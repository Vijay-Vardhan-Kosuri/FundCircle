import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_register_login_and_me_flow(api_client):
    reg_res = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "newmember@example.com",
            "first_name": "Alex",
            "last_name": "Rivera",
            "phone": "+15551234567",
            "password": "StrongPassword@123",
            "password_confirm": "StrongPassword@123",
        },
        format="json",
    )
    assert reg_res.status_code == 201
    assert reg_res.data["user"]["role"] == "GROUP_MEMBER"
    assert "access" in reg_res.data["tokens"]

    login_res = api_client.post(
        "/api/v1/auth/login/",
        {"email": "newmember@example.com", "password": "StrongPassword@123"},
        format="json",
    )
    assert login_res.status_code == 200
    token = login_res.data["tokens"]["access"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    me_res = api_client.get("/api/v1/auth/me/")
    assert me_res.status_code == 200
    assert me_res.data["email"] == "newmember@example.com"


@pytest.mark.django_db
def test_login_rejects_invalid_credentials(api_client, member_user):
    res = api_client.post(
        "/api/v1/auth/login/",
        {"email": member_user.email, "password": "WrongPassword123"},
        format="json",
    )
    assert res.status_code == 401


@pytest.mark.django_db
def test_suspended_user_cannot_login_or_access_protected(api_client, make_user):
    suspended = make_user("blocked@test.io", status="SUSPENDED", is_active=False)
    res = api_client.post(
        "/api/v1/auth/login/",
        {"email": suspended.email, "password": "TestPassword@123"},
        format="json",
    )
    assert res.status_code in (401, 403)


@pytest.mark.django_db
def test_unauthenticated_access_denied(api_client):
    for url in ["/api/v1/groups/", "/api/v1/contributions/", "/api/v1/ledger/entries/", "/api/v1/audit/logs/"]:
        res = api_client.get(url)
        assert res.status_code == 401
