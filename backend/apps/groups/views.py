from datetime import timedelta
from django.db.models import Q
from django.utils import timezone
from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend

from apps.audit.services import record_audit_log
from core.references import generate_member_code
from permissions.rbac import (
    RoleRequiredPermission,
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUCTION_MANAGER,
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import SavingsGroup, GroupMembership, GroupInvitation, GroupAnnouncement
from .serializers import (
    SavingsGroupSerializer,
    GroupMembershipSerializer,
    GroupInvitationSerializer,
    GroupAnnouncementSerializer,
)


def _user_groups_queryset(user):
    role = get_user_role_code(user)
    qs = SavingsGroup.objects.select_related("organization", "manager", "treasurer").all()
    if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
        return qs
    return qs.filter(
        Q(memberships__user=user, memberships__status__in=["ACTIVE", "PENDING"])
        | Q(manager=user)
        | Q(treasurer=user)
        | Q(created_by=user)
    ).distinct()


class SavingsGroupListCreateView(generics.ListCreateAPIView):
    serializer_class = SavingsGroupSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["organization", "category", "frequency", "status", "auction_enabled"]
    search_fields = ["name", "code", "description"]
    ordering_fields = ["created_at", "name", "contribution_amount", "status"]

    def get_queryset(self):
        return _user_groups_queryset(self.request.user)

    def perform_create(self, serializer):
        group = serializer.save(
            created_by=self.request.user,
            manager=serializer.validated_data.get("manager") or self.request.user,
        )
        GroupMembership.objects.get_or_create(
            group=group,
            user=self.request.user,
            defaults={"role": "MANAGER", "status": "ACTIVE", "member_number": generate_member_code("GRP")},
        )
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="SavingsGroup",
            entity_id=str(group.id),
            reference=group.code,
            description=f"Created savings group {group.name}",
            request=self.request,
        )


class SavingsGroupDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = SavingsGroupSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}

    def get_queryset(self):
        return _user_groups_queryset(self.request.user)


class GroupMemberListCreateView(generics.ListCreateAPIView):
    serializer_class = GroupMembershipSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["group", "role", "status"]
    search_fields = ["user__email", "user__first_name", "user__last_name", "member_number"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = GroupMembership.objects.select_related("group", "user").all()
        group_id = self.kwargs.get("group_id")
        if group_id:
            qs = qs.filter(group_id=group_id)
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        allowed_groups = _user_groups_queryset(user)
        return qs.filter(group__in=allowed_groups)

    def perform_create(self, serializer):
        group_id = self.kwargs.get("group_id") or serializer.validated_data["group"].id
        group = SavingsGroup.objects.get(pk=group_id)
        if group.memberships.filter(status="ACTIVE").count() >= group.max_members:
            from core.exceptions import DomainError
            raise DomainError("Group has reached its maximum member limit.")
        membership = serializer.save(
            group=group,
            member_number=generate_member_code("MBR"),
        )
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="GroupMembership",
            entity_id=str(membership.id),
            reference=group.code,
            description=f"Added member {membership.user.email} to group {group.name}",
            request=self.request,
        )


class GroupMemberActionView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}

    def post(self, request, pk, action):
        membership = GroupMembership.objects.select_related("group", "user").filter(pk=pk).first()
        if not membership:
            return response.Response({"error": {"message": "Membership not found."}}, status=status.HTTP_404_NOT_FOUND)
        action = action.lower()
        if action == "approve":
            membership.status = "ACTIVE"
        elif action == "reject":
            membership.status = "REJECTED"
        elif action == "suspend":
            membership.status = "SUSPENDED"
        elif action == "exit":
            membership.status = "EXITED"
            membership.exited_at = timezone.now()
            membership.exit_reason = request.data.get("reason", "")
        else:
            return response.Response({"error": {"message": "Invalid action."}}, status=status.HTTP_400_BAD_REQUEST)
        membership.save()
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="GroupMembership",
            entity_id=str(membership.id),
            reference=membership.group.code,
            description=f"Membership {action} for {membership.user.email} in {membership.group.name}",
            request=request,
        )
        return response.Response(GroupMembershipSerializer(membership).data)


class GroupInvitationListCreateView(generics.ListCreateAPIView):
    serializer_class = GroupInvitationSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}

    def get_queryset(self):
        return GroupInvitation.objects.select_related("group", "invited_by").filter(
            group_id=self.kwargs["group_id"]
        )

    def perform_create(self, serializer):
        serializer.save(
            group_id=self.kwargs["group_id"],
            invited_by=self.request.user,
            expires_at=serializer.validated_data.get("expires_at") or (timezone.now() + timedelta(days=7)),
        )


class GroupAnnouncementListCreateView(generics.ListCreateAPIView):
    serializer_class = GroupAnnouncementSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}

    def get_queryset(self):
        qs = GroupAnnouncement.objects.select_related("group", "created_by").all()
        group_id = self.kwargs.get("group_id")
        if group_id:
            return qs.filter(group_id=group_id)
        return qs.filter(group__in=_user_groups_queryset(self.request.user))

    def perform_create(self, serializer):
        group_id = self.kwargs.get("group_id") or serializer.validated_data["group"].id
        ann = serializer.save(group_id=group_id, created_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="GroupAnnouncement",
            entity_id=str(ann.id),
            description=f"Posted announcement '{ann.title}'",
            request=self.request,
        )
