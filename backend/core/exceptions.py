import logging
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("fundcircle.api")


class DomainError(Exception):
    def __init__(self, message: str, code: str = "domain_error", http_status: int = status.HTTP_400_BAD_REQUEST):
        super().__init__(message)
        self.message = message
        self.code = code
        self.http_status = http_status


class InsufficientFundsError(DomainError):
    def __init__(self, message: str = "Insufficient funds for this operation."):
        super().__init__(message, code="insufficient_funds", http_status=status.HTTP_400_BAD_REQUEST)


class DuplicateOperationError(DomainError):
    def __init__(self, message: str = "Duplicate operation detected."):
        super().__init__(message, code="duplicate_operation", http_status=status.HTTP_409_CONFLICT)


class AuthorizationError(DomainError):
    def __init__(self, message: str = "You do not have permission to perform this action."):
        super().__init__(message, code="forbidden", http_status=status.HTTP_403_FORBIDDEN)


def custom_exception_handler(exc, context):
    if isinstance(exc, DomainError):
        return Response(
            {"error": {"code": exc.code, "message": exc.message, "details": {}}},
            status=exc.http_status,
        )

    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "Request failed."
        if isinstance(detail, dict):
            if "detail" in detail:
                message = str(detail["detail"])
            else:
                first_key = next(iter(detail), None)
                if first_key:
                    val = detail[first_key]
                    message = f"{first_key}: {val[0] if isinstance(val, list) else val}"
        elif isinstance(detail, list) and detail:
            message = str(detail[0])

        response.data = {
            "error": {
                "code": getattr(exc, "default_code", "api_error"),
                "message": message,
                "details": detail,
            }
        }
        return response

    logger.exception("Unhandled API exception: %s", exc)
    return Response(
        {"error": {"code": "internal_error", "message": "An unexpected server error occurred.", "details": {}}},
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
