from decimal import Decimal
from django.db import transaction
from django.db.models import Sum
from apps.audit.services import record_audit_log
from core.exceptions import DomainError, DuplicateOperationError, InsufficientFundsError
from core.money import ensure_positive, to_decimal, ZERO
from core.references import generate_reference
from .models import LedgerAccount, Transaction, LedgerEntry, ReconciliationRecord


def get_or_create_group_pool_account(group) -> LedgerAccount:
    code = f"POOL-{group.code}"
    account, _ = LedgerAccount.objects.get_or_create(
        account_code=code,
        defaults={
            "group": group,
            "name": f"{group.name} Pool Account",
            "account_type": "GROUP_POOL",
            "currency": group.currency,
            "balance": ZERO,
        },
    )
    return account


@transaction.atomic
def post_ledger_entry(
    *,
    group,
    direction: str,
    category: str,
    amount,
    description: str,
    actor=None,
    member=None,
    reference: str | None = None,
    idempotency_key: str | None = None,
    metadata: dict | None = None,
    allow_negative: bool = False,
    reversal_of_txn=None,
    reversed_entry=None,
    request=None,
) -> LedgerEntry:
    amt = ensure_positive(to_decimal(amount), "Ledger amount")
    if idempotency_key and Transaction.objects.filter(idempotency_key=idempotency_key).exists():
        raise DuplicateOperationError(f"Duplicate transaction for idempotency key '{idempotency_key}'.")

    account = get_or_create_group_pool_account(group)
    account = LedgerAccount.objects.select_for_update().get(pk=account.pk)

    opening = to_decimal(account.balance)
    if direction == "CREDIT":
        closing = opening + amt
    elif direction == "DEBIT":
        closing = opening - amt
        if not allow_negative and closing < ZERO:
            raise InsufficientFundsError(
                f"Insufficient group pool balance ({opening} {group.currency}) for debit of {amt} {group.currency}."
            )
    else:
        raise DomainError(f"Invalid ledger direction: {direction}")

    ref = reference or generate_reference("TXN")
    if Transaction.objects.filter(reference=ref).exists():
        ref = generate_reference("TXN")

    txn = Transaction.objects.create(
        reference=ref,
        idempotency_key=idempotency_key,
        group=group,
        user=member,
        txn_type=category,
        amount=amt,
        currency=group.currency,
        status="POSTED",
        description=description,
        metadata=metadata or {},
        reversal_of=reversal_of_txn,
        created_by=actor,
    )

    entry = LedgerEntry.objects.create(
        account=account,
        group=group,
        transaction=txn,
        member=member,
        direction=direction,
        category=category,
        amount=amt,
        opening_balance=opening,
        closing_balance=closing,
        reference=ref,
        description=description,
        is_reversal=reversed_entry is not None,
        reversed_entry=reversed_entry,
        posted_by=actor,
    )

    account.balance = closing
    account.save(update_fields=["balance", "updated_at"])

    record_audit_log(
        actor=actor,
        action="REVERSE" if reversed_entry else "CREATE",
        entity_type="LedgerEntry",
        entity_id=str(entry.id),
        reference=ref,
        description=f"Posted {direction} {category} {amt} {group.currency} for {group.name}: {description}",
        metadata={"opening_balance": str(opening), "closing_balance": str(closing)},
        request=request,
    )
    return entry


@transaction.atomic
def reverse_ledger_entry(entry: LedgerEntry, *, actor, reason: str = "", request=None) -> LedgerEntry:
    # Always reload authoritative persisted entry so tampered in-memory fields are ignored
    entry = LedgerEntry.objects.select_for_update().select_related("group", "transaction", "member").get(pk=entry.pk)
    if entry.is_reversal:
        raise DomainError("Cannot reverse a reversal entry.")
    if entry.reversal_entries.exists():
        raise DuplicateOperationError("This ledger entry has already been reversed.")

    opposite_direction = "DEBIT" if entry.direction == "CREDIT" else "CREDIT"
    reversal = post_ledger_entry(
        group=entry.group,
        direction=opposite_direction,
        category="REVERSAL",
        amount=entry.amount,
        description=f"Reversal of {entry.reference}: {reason or 'Authorized reversal'}",
        actor=actor,
        member=entry.member,
        allow_negative=True,
        reversal_of_txn=entry.transaction,
        reversed_entry=entry,
        request=request,
    )
    orig_txn = entry.transaction
    orig_txn.status = "REVERSED"
    orig_txn.save(update_fields=["status", "updated_at"])
    return reversal


def reconcile_group_ledger(group, *, period_start, period_end, actor) -> ReconciliationRecord:
    account = get_or_create_group_pool_account(group)
    credits = (
        LedgerEntry.objects.filter(account=account, direction="CREDIT").aggregate(s=Sum("amount"))["s"] or ZERO
    )
    debits = (
        LedgerEntry.objects.filter(account=account, direction="DEBIT").aggregate(s=Sum("amount"))["s"] or ZERO
    )
    expected = to_decimal(credits - debits)
    actual = to_decimal(account.balance)
    variance = to_decimal(actual - expected)
    status = "MATCHED" if variance == ZERO else "DISCREPANCY"
    return ReconciliationRecord.objects.create(
        group=group,
        period_start=period_start,
        period_end=period_end,
        expected_balance=expected,
        actual_balance=actual,
        variance=variance,
        status=status,
        notes="Automated ledger reconciliation check." if status == "MATCHED" else f"Variance detected: {variance}",
        reconciled_by=actor,
    )
