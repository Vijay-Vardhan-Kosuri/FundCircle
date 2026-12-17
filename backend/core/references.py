import secrets
from django.utils import timezone


def generate_reference(prefix: str = "TXN") -> str:
    stamp = timezone.now().strftime("%Y%m%d%H%M%S")
    token = secrets.token_hex(4).upper()
    return f"{prefix}-{stamp}-{token}"


def generate_invite_code() -> str:
    return f"FC-{secrets.token_urlsafe(6).upper()[:8]}"


def generate_member_code(prefix: str = "MBR") -> str:
    return f"{prefix}-{secrets.randbelow(900000) + 100000}"


def generate_txn_ref() -> str:
    return generate_reference("TXN")


def generate_ctr_ref() -> str:
    return generate_reference("CTR")


def generate_rcp_ref() -> str:
    return generate_reference("RCP")


def generate_auc_ref() -> str:
    return generate_reference("AUC")


def generate_pay_ref() -> str:
    return generate_reference("PAY")


def generate_prcp_ref() -> str:
    return generate_reference("PRCP")


def generate_dsp_ref() -> str:
    return generate_reference("DSP")
