from rest_framework.permissions import BasePermission, SAFE_METHODS

ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_ORG_ADMIN = "ORG_ADMIN"
ROLE_GROUP_MANAGER = "GROUP_MANAGER"
ROLE_TREASURER = "TREASURER"
ROLE_AUCTION_MANAGER = "AUCTION_MANAGER"
ROLE_GROUP_MEMBER = "GROUP_MEMBER"
ROLE_AUDITOR = "AUDITOR"

ALL_ROLES = [
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUCTION_MANAGER,
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
]

ADMIN_ROLES = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}
FINANCIAL_STAFF_ROLES = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER}
READ_ONLY_AUDIT_ROLES = {ROLE_AUDITOR}


def get_user_role_code(user) -> str:
    if not user or not user.is_authenticated:
        return ""
    if getattr(user, "is_superuser", False):
        return ROLE_SUPER_ADMIN
    return getattr(user, "role", ROLE_GROUP_MEMBER) or ROLE_GROUP_MEMBER


def has_any_role(user, roles) -> bool:
    if not user or not user.is_authenticated:
        return False
    if getattr(user, "is_superuser", False):
        return True
    return get_user_role_code(user) in set(roles)


class IsNotSuspended(BasePermission):
    message = "Your account has been suspended or deactivated."

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return True
        return user.is_active and getattr(user, "status", "ACTIVE") == "ACTIVE"


class IsSuperAdmin(BasePermission):
    def has_permission(self, request, view):
        return has_any_role(request.user, [ROLE_SUPER_ADMIN])


class IsOrgAdminOrAbove(BasePermission):
    def has_permission(self, request, view):
        return has_any_role(request.user, [ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN])


class IsGroupManagerOrAbove(BasePermission):
    def has_permission(self, request, view):
        return has_any_role(request.user, [ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER])


class IsTreasurerOrAbove(BasePermission):
    def has_permission(self, request, view):
        return has_any_role(request.user, [ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_TREASURER])


class IsAuctionManagerOrAbove(BasePermission):
    def has_permission(self, request, view):
        return has_any_role(request.user, [ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER])


class IsAuditorReadOnly(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        role = get_user_role_code(request.user)
        if role == ROLE_AUDITOR:
            return request.method in SAFE_METHODS
        return True


class RoleRequiredPermission(BasePermission):
    """View sets `allowed_roles` and optionally `read_roles`."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_superuser", False):
            return True
        role = get_user_role_code(user)
        if request.method in SAFE_METHODS:
            read_roles = getattr(view, "read_roles", None)
            if read_roles is not None:
                return role in read_roles
        allowed = getattr(view, "allowed_roles", None)
        if allowed is not None:
            return role in allowed
        return True


class ReadOnlyForAuditor(BasePermission):
    message = "Auditors have read-only access and cannot modify records."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return get_user_role_code(request.user) != ROLE_AUDITOR
