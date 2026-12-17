import logging
from .models import AuditLog

logger = logging.getLogger("fundcircle.audit")


def _extract_request_meta(request):
    if request is None:
        return None, ""
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR")
    ua = (request.META.get("HTTP_USER_AGENT") or "")[:255]
    return ip, ua


def record_audit_log(
    *,
    action: str,
    entity_type: str,
    description: str,
    actor=None,
    entity_id: str = "",
    reference: str = "",
    metadata: dict | None = None,
    result: str = "SUCCESS",
    request=None,
) -> AuditLog:
    ip_address, user_agent = _extract_request_meta(request)
    last_entry = AuditLog.objects.order_by("-created_at").only("entry_hash").first()
    previous_hash = last_entry.entry_hash if last_entry else "GENESIS"
    actor_email = getattr(actor, "email", "") if actor and getattr(actor, "is_authenticated", False) else ""
    actor_role = getattr(actor, "role", "") if actor and getattr(actor, "is_authenticated", False) else ""
    actor_obj = actor if actor and getattr(actor, "is_authenticated", False) else None

    log = AuditLog(
        actor=actor_obj,
        actor_email=actor_email,
        actor_role=actor_role,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id else "",
        reference=reference or "",
        description=description,
        metadata=metadata or {},
        ip_address=ip_address,
        user_agent=user_agent,
        result=result,
        previous_hash=previous_hash,
    )
    log.entry_hash = log.compute_hash()
    log.save()
    return log


def verify_audit_chain(limit: int = 200) -> dict:
    logs = list(AuditLog.objects.order_by("created_at")[:limit])
    broken = []
    expected_prev = "GENESIS"
    for entry in logs:
        if entry.previous_hash != expected_prev:
            broken.append({"id": str(entry.id), "reason": "previous_hash_mismatch"})
        recomputed = entry.compute_hash()
        if entry.entry_hash != recomputed:
            broken.append({"id": str(entry.id), "reason": "entry_hash_mismatch"})
        expected_prev = entry.entry_hash
    return {
        "checked": len(logs),
        "valid": len(broken) == 0,
        "broken_entries": broken,
    }
