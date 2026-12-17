from celery import shared_task
from django.utils import timezone
from apps.contributions.models import PaymentSchedule
from apps.groups.models import GroupMembership
from .services import create_notification


@shared_task
def send_upcoming_payment_reminders():
    today = timezone.now().date()
    schedules = PaymentSchedule.objects.filter(status__in=["UPCOMING", "DUE"], reminder_sent=False, due_date__gte=today)
    sent = 0
    for sched in schedules:
        memberships = GroupMembership.objects.select_related("user").filter(group=sched.group, status="ACTIVE")
        for m in memberships:
            create_notification(
                recipient=m.user,
                title="Upcoming Payment Reminder",
                message=f"Contribution of {sched.expected_amount} {sched.group.currency} for {sched.group.name} is due on {sched.due_date}.",
                notif_type="PAYMENT_REMINDER",
                reference=f"SCHED-{sched.cycle_number}",
            )
            sent += 1
        sched.reminder_sent = True
        sched.save(update_fields=["reminder_sent"])
    return {"reminders_sent": sent}
