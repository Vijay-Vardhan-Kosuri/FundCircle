from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.groups.models import SavingsGroup, GroupMembership
from apps.organizations.models import Organization, OrganizationMembership
from core.references import generate_member_code


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def make_user(db):
    def _make(email, role="GROUP_MEMBER", password="TestPassword@123", status="ACTIVE", is_active=True, **kwargs):
        user = User.objects.create_user(
            email=email,
            password=password,
            role=role,
            status=status,
            is_active=is_active,
            first_name=kwargs.get("first_name", role.title()),
            last_name=kwargs.get("last_name", "User"),
            is_verified=kwargs.get("is_verified", True),
            member_id=kwargs.get("member_id", generate_member_code("FC")),
        )
        return user

    return _make


@pytest.fixture
def super_admin(make_user):
    return make_user("super@test.io", role="SUPER_ADMIN")


@pytest.fixture
def org_admin(make_user):
    return make_user("orgadmin@test.io", role="ORG_ADMIN")


@pytest.fixture
def group_manager(make_user):
    return make_user("manager@test.io", role="GROUP_MANAGER")


@pytest.fixture
def treasurer(make_user):
    return make_user("treasurer@test.io", role="TREASURER")


@pytest.fixture
def auction_manager(make_user):
    return make_user("auctionmgr@test.io", role="AUCTION_MANAGER")


@pytest.fixture
def member_user(make_user):
    return make_user("member1@test.io", role="GROUP_MEMBER")


@pytest.fixture
def member_two(make_user):
    return make_user("member2@test.io", role="GROUP_MEMBER")


@pytest.fixture
def auditor(make_user):
    return make_user("auditor@test.io", role="AUDITOR")


@pytest.fixture
def auth_client():
    def _auth(user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return _auth


@pytest.fixture
def sample_org(db, org_admin):
    org = Organization.objects.create(
        name="Test Cooperative",
        slug="test-cooperative",
        org_type="COOPERATIVE",
        status="VERIFIED",
        created_by=org_admin,
    )
    OrganizationMembership.objects.create(organization=org, user=org_admin, role="ORG_ADMIN", status="ACTIVE")
    return org


@pytest.fixture
def sample_group(db, sample_org, group_manager, treasurer, member_user, member_two):
    group = SavingsGroup.objects.create(
        organization=sample_org,
        name="Test Savings Circle",
        category="AUCTION",
        frequency="MONTHLY",
        contribution_amount=Decimal("500.00"),
        currency="USD",
        max_members=15,
        grace_period_days=5,
        auction_enabled=True,
        reverse_auction=True,
        start_date=date.today() - timedelta(days=30),
        status="ACTIVE",
        created_by=group_manager,
        manager=group_manager,
        treasurer=treasurer,
    )
    for u, r in [
        (group_manager, "MANAGER"),
        (treasurer, "TREASURER"),
        (member_user, "MEMBER"),
        (member_two, "MEMBER"),
    ]:
        GroupMembership.objects.create(group=group, user=u, role=r, status="ACTIVE", member_number=generate_member_code("TM"))
    return group
