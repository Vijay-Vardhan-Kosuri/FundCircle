from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_log
from apps.ledger.services import post_ledger_entry, reverse_ledger_entry
from core.exceptions import AuthorizationError, DomainError, DuplicateOperationError
from core.references import generate_reference
from .models import Payout, PayoutApproval, PayoutReceipt


@transaction.atomic
def approve_payout(payout: Payout, *, approver, comments: str = "", request=None) -> Payout:
    payout = Payout.objects.select_for_update().get(pk=payout.pk)
    if payout.status != "PENDING_APPROVAL":
        raise DomainError(f"Payout cannot be approved from status {payout.status}.")
    # Maker-checker enforcement: requester cannot approve their own payout
    if payout.requested_by_id and payout.requested_by_id == approver.id:
        raise AuthorizationError("Maker-checker violation: you cannot approve a payout you requested.")

    PayoutApproval.objects.create(payout=payout, approver=approver, decision="APPROVED", comments=comments)
    payout.status = "APPROVED"
    payout.approved_by = approver
    payout.approved_at = timezone.now()
    payout.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])

    record_audit_log(
        actor=approver,
        action="APPROVE",
        entity_type="Payout",
        entity_id=str(payout.id),
        reference=payout.reference,
        description=f"Approved payout {payout.reference} ({payout.amount} {payout.currency})",
        request=request,
    )
    return payout


@transaction.atomic
def reject_payout(payout: Payout, *, approver, comments: str = "", request=None) -> Payout:
    payout = Payout.objects.select_for_update().get(pk=payout.pk)
    if payout.status != "PENDING_APPROVAL":
        raise DomainError(f"Payout cannot be rejected from status {payout.status}.")
    PayoutApproval.objects.create(payout=payout, approver=approver, decision="REJECTED", comments=comments)
    payout.status = "REJECTED"
    payout.failure_reason = comments or "Rejected by approver."
    payout.save(update_fields=["status", "failure_reason", "updated_at"])

    record_audit_log(
        actor=approver,
        action="REJECT",
        entity_type="Payout",
        entity_id=str(payout.id),
        reference=payout.reference,
        description=f"Rejected payout {payout.reference}: {payout.failure_reason}",
        request=request,
    )
    return payout


@transaction.atomic
def process_payout(payout: Payout, *, actor, external_reference: str = "", request=None) -> Payout:
    payout = Payout.objects.select_for_update().select_related("group", "recipient").get(pk=payout.pk)
    if payout.status == "COMPLETED":
        raise DuplicateOperationError("Payout has already been processed.")
    if payout.status != "APPROVED":
        raise DomainError("Payout must be approved before processing.")

    entry = post_ledger_entry(
        group=payout.group,
        direction="DEBIT",
        category="PAYOUT",
        amount=payout.amount,
        description=f"Disbursed payout {payout.reference} to {payout.recipient.get_full_name()}",
        actor=actor,
        member=payout.recipient,
        reference=payout.reference,
        idempotency_key=f"payout-process-{payout.id}",
        request=request,
    )

    payout.status = "COMPLETED"
    payout.external_reference = external_reference or generate_reference("EXT")
    payout.processed_at = timezone.now()
    payout.ledger_entry = entry
    payout.save(update_fields=["status", "external_reference", "processed_at", "ledger_entry", "updated_at"])

    PayoutReceipt.objects.get_or_create(
        payout=payout,
        defaults={
            "receipt_number": generate_reference("PRCP"),
            "issued_to": payout.recipient,
            "amount": payout.amount,
            "currency": payout.currency,
        },
    )

    record_audit_log(
        actor=actor,
        action="PAYOUT",
        entity_type="Payout",
        entity_id=str(payout.id),
        reference=payout.reference,
        description=f"Completed payout {payout.reference} ({payout.amount} {payout.currency})",
        metadata={"external_reference": payout.external_reference},
        request=request,
    )
    return payout


@transaction.atomic
def reverse_payout(payout: Payout, *, actor, reason: str = "", request=None) -> Payout:
    payout = Payout.objects.select_for_update().select_related("ledger_entry").get(pk=payout.pk)
    if payout.status != "COMPLETED" or not payout.ledger_entry:
        raise DomainError("Only completed payouts with a ledger entry can be reversed.")
    reverse_ledger_entry(payout.ledger_entry, actor=actor, reason=reason or f"Reversal of payout {payout.reference}", request=request)
    payout.status = "REVERSED"
    payout.failure_reason = reason
    payout.save(update_fields=["status", "failure_reason", "updated_at"])
    return payout
