from datetime import date
from decimal import Decimal
import pytest
from django.core.exceptions import ValidationError
from apps.contributions.models import Contribution
from apps.ledger.models import LedgerEntry
from apps.ledger.services import post_ledger_entry, reverse_ledger_entry


@pytest.mark.django_db
def test_contribution_verify_posts_ledger_and_receipt(auth_client, member_user, treasurer, sample_group):
    m_client = auth_client(member_user)
    sub = m_client.post(
        "/api/v1/contributions/",
        {
            "group": str(sample_group.id),
            "amount": "500.00",
            "payment_reference": "REF-VERIFY-001",
            "payment_method": "BANK_TRANSFER",
            "payment_date": str(date.today()),
            "idempotency_key": "idem-verify-001",
        },
        format="json",
    )
    assert sub.status_code == 201
    cid = sub.data["id"]

    # Duplicate idempotency key rejected
    dup = m_client.post(
        "/api/v1/contributions/",
        {
            "group": str(sample_group.id),
            "amount": "500.00",
            "payment_reference": "REF-VERIFY-002",
            "payment_method": "BANK_TRANSFER",
            "payment_date": str(date.today()),
            "idempotency_key": "idem-verify-001",
        },
        format="json",
    )
    assert dup.status_code in (400, 409)

    # Treasurer verifies
    t_client = auth_client(treasurer)
    ver = t_client.post(f"/api/v1/contributions/{cid}/verify/")
    assert ver.status_code == 200
    assert ver.data["status"] == "VERIFIED"
    assert ver.data["receipt"] is not None
    assert LedgerEntry.objects.filter(group=sample_group, direction="CREDIT", amount=Decimal("500.00")).count() == 1


@pytest.mark.django_db
def test_rejected_contribution_does_not_update_ledger(auth_client, member_user, treasurer, sample_group):
    c = Contribution.objects.create(
        payment_reference="REF-REJ-001",
        group=sample_group,
        member=member_user,
        amount=Decimal("250.00"),
        currency="USD",
        payment_date=date.today(),
        status="PENDING",
    )
    t_client = auth_client(treasurer)
    res = t_client.post(f"/api/v1/contributions/{c.id}/reject/", {"reason": "Invalid ref"}, format="json")
    assert res.status_code == 200
    assert res.data["status"] == "REJECTED"
    assert LedgerEntry.objects.filter(group=sample_group).count() == 0


@pytest.mark.django_db
def test_posted_ledger_entry_is_immutable_and_reversal_works(sample_group, treasurer, member_user):
    entry = post_ledger_entry(
        group=sample_group,
        direction="CREDIT",
        category="CONTRIBUTION",
        amount=Decimal("400.00"),
        description="Initial credit",
        actor=treasurer,
        member=member_user,
    )
    entry.amount = Decimal("999.00")
    with pytest.raises(ValidationError):
        entry.save()

    reversal = reverse_ledger_entry(entry, actor=treasurer, reason="Data entry error")
    assert reversal.direction == "DEBIT"
    assert reversal.amount == Decimal("400.00")
    assert reversal.is_reversal is True
    assert reversal.closing_balance == Decimal("0.00")
