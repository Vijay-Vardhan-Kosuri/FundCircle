from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

TWO_PLACES = Decimal("0.01")
ZERO = Decimal("0.00")


def to_decimal(value, default: Decimal = ZERO) -> Decimal:
    if value is None or value == "":
        return default
    if isinstance(value, float):
        value = str(value)
    try:
        return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(f"Invalid monetary value: {value}") from exc


def ensure_positive(amount: Decimal, label: str = "Amount") -> Decimal:
    val = to_decimal(amount)
    if val <= ZERO:
        raise ValueError(f"{label} must be greater than zero.")
    return val


def ensure_non_negative(amount: Decimal, label: str = "Amount") -> Decimal:
    val = to_decimal(amount)
    if val < ZERO:
        raise ValueError(f"{label} cannot be negative.")
    return val
