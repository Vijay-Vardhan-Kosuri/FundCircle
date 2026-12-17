from datetime import timedelta
from decimal import Decimal
import pytest
from django.utils import timezone
from apps.auctions.models import Auction
from apps.ledger.services import post_ledger_entry
from apps.payouts.models import Payout


@pytest.mark.django_db
def test_auction_bid_duplicate_and_close_flow(auth_client, auction_manager, group_manager, member_user, member_two, sample_group):
    auc = Auction.objects.create(
        group=sample_group,
        title="Test Reverse Auction",
        auction_type="REVERSE",
        pool_amount=Decimal("2000.00"),
        min_bid=Decimal("1500.00"),
        max_bid=Decimal("2000.00"),
        start_time=timezone.now() - timedelta(hours=1),
        end_time=timezone.now() + timedelta(days=1),
        status="OPEN",
        created_by=auction_manager,
    )
    m1 = auth_client(member_user)
    m2 = auth_client(member_two)

    b1 = m1.post(f"/api/v1/auctions/{auc.id}/bids/", {"amount": "1900.00"}, format="json")
    assert b1.status_code == 201

    dup = m1.post(f"/api/v1/auctions/{auc.id}/bids/", {"amount": "1900.00"}, format="json")
    assert dup.status_code == 409

    b2 = m2.post(f"/api/v1/auctions/{auc.id}/bids/", {"amount": "1750.00"}, format="json")
    assert b2.status_code == 201

    am = auth_client(auction_manager)
    closed = am.post(f"/api/v1/auctions/{auc.id}/close/")
    assert closed.status_code == 200
    assert closed.data["winning_amount"] == "1750.00"

    gm = auth_client(group_manager)
    approved = gm.post(f"/api/v1/auctions/{auc.id}/approve-result/")
    assert approved.status_code == 200
    assert approved.data["approval_status"] == "APPROVED"


@pytest.mark.django_db
def test_payout_maker_checker_enforced(auth_client, group_manager, treasurer, member_user, sample_group):
    post_ledger_entry(
        group=sample_group,
        direction="CREDIT",
        category="CONTRIBUTION",
        amount=Decimal("2000.00"),
        description="Seed balance",
        actor=treasurer,
        member=member_user,
    )
    gm = auth_client(group_manager)
    req = gm.post(
        "/api/v1/payouts/",
        {"group": str(sample_group.id), "recipient": str(member_user.id), "amount": "500.00", "reason": "Cycle payout"},
        format="json",
    )
    assert req.status_code == 201
    pid = req.data["id"]

    # Same user (maker) CANNOT approve own payout
    self_approve = gm.post(f"/api/v1/payouts/{pid}/approve/")
    assert self_approve.status_code == 403

    # Separate checker (treasurer) approves and processes
    tr = auth_client(treasurer)
    ok_approve = tr.post(f"/api/v1/payouts/{pid}/approve/", {"comments": "Verified"}, format="json")
    assert ok_approve.status_code == 200
    assert ok_approve.data["status"] == "APPROVED"

    proc = tr.post(f"/api/v1/payouts/{pid}/process/")
    assert proc.status_code == 200
    assert proc.data["status"] == "COMPLETED"
    assert Payout.objects.get(pk=pid).ledger_entry is not None
