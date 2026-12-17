from datetime import timedelta
from dateutil.relativedelta import relativedelta
from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_log
from apps.ledger.services import post_ledger_entry
from core.exceptions import DomainError, DuplicateOperationError
from core.references import generate_reference
from .models import Contribution, ContributionReceipt, PaymentSchedule


def _advance_date(current_date, frequency: str):
    if frequency == "WEEKLY":
        return current_date + timedelta(weeks=1)
    if frequency == "BIWEEKLY":
        return current_date + timedelta(weeks=2)
    if frequency == "QUARTERLY":
        return current_date + relativedelta(months=3)
    return current_date + relativedelta(months=1)


def generate_payment_schedules(group, *, start_date=None, cycles: int = 6, actor=None):
    base_date = start_date or group.start_date
    existing_cycles = set(group.payment_schedules.values_list("cycle_number", flat=True))
    last_cycle = max(existing_cycles) if existing_cycles else 0
    created = []
    current_date = base_date
    for i in range(1, cycles + 1):
        cycle_num = last_cycle + i
        if PaymentSchedule.objects.filter(group=group, cycle_number=cycle_num).exists():
            continue
        grace_end = current_date + timedelta(days=group.grace_period_days)
        today = timezone.now().date()
        status = "OVERDUE" if grace_end < today else ("DUE" if current_date <= today else "UPCOMING")
        sched = PaymentSchedule.objects.create(
            group=group,
            cycle_number=cycle_num,
            title=f"{group.name} - Cycle {cycle_num}",
            due_date=current_date,
            grace_end_date=grace_end,
            expected_amount=group.contribution_amount,
            status=status,
        )
        created.append(sched)
        current_date = _advance_date(current_date, group.frequency)
    if actor and created:
        record_audit_log(
            actor=actor,
            action="CREATE",
            entity_type="PaymentSchedule",
            entity_id=str(group.id),
            reference=group.code,
            description=f"Generated {len(created)} recurring payment schedules for {group.name}",
        )
    return created


@transaction.atomic
def verify_contribution(contribution: Contribution, *, actor, request=None) -> Contribution:
    contribution = Contribution.objects.select_for_update().select_related("group", "member").get(pk=contribution.pk)
    if contribution.status == "VERIFIED":
        raise DuplicateOperationError("This contribution has already been verified.")
    if contribution.status == "REJECTED":
        raise DomainError("Rejected contributions cannot be verified directly. Submit a new contribution.")

    entry = post_ledger_entry(
        group=contribution.group,
        direction="CREDIT",
        category="CONTRIBUTION",
        amount=contribution.amount,
        description=f"Verified contribution {contribution.reference} ({contribution.payment_reference}) from {contribution.member.get_full_name()}",
        actor=actor,
        member=contribution.member,
        reference=contribution.reference,
        idempotency_key=f"contrib-verify-{contribution.id}",
        request=request,
    )

    contribution.status = "VERIFIED"
    contribution.verified_by = actor
    contribution.verified_at = timezone.now()
    contribution.ledger_entry = entry
    contribution.save(update_fields=["status", "verified_by", "verified_at", "ledger_entry", "updated_at"])

    ContributionReceipt.objects.get_or_create(
        contribution=contribution,
        defaults={
            "receipt_number": generate_reference("RCP"),
            "issued_to": contribution.member,
            "amount": contribution.amount,
            "currency": contribution.currency,
            "notes": f"Verified by {actor.get_full_name()}",
        },
    )

    record_audit_log(
        actor=actor,
        action="VERIFY",
        entity_type="Contribution",
        entity_id=str(contribution.id),
        reference=contribution.reference,
        description=f"Verified contribution {contribution.reference} ({contribution.amount} {contribution.currency})",
        metadata={"payment_reference": contribution.payment_reference},
        request=request,
    )
    return contribution


@transaction.atomic
def reject_contribution(contribution: Contribution, *, actor, reason: str, request=None) -> Contribution:
    contribution = Contribution.objects.select_for_update().get(pk=contribution.pk)
    if contribution.status == "VERIFIED":
        raise DomainError("Cannot reject an already verified contribution. Use a ledger reversal instead.")
    contribution.status = "REJECTED"
    contribution.verified_by = actor
    contribution.verified_at = timezone.now()
    contribution.rejection_reason = reason or "Verification rejected."
    contribution.save(update_fields=["status", "verified_by", "verified_at", "rejection_reason", "updated_at"])

    record_audit_log(
        actor=actor,
        action="REJECT",
        entity_type="Contribution",
        entity_id=str(contribution.id),
        reference=contribution.reference,
        description=f"Rejected contribution {contribution.reference}: {contribution.rejection_reason}",
        request=request,
    )
    return contribution
