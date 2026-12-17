from django.utils import timezone
from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend
from apps.audit.services import record_audit_log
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
from .models import Organization, OrganizationMembership
from .serializers import OrganizationSerializer, OrganizationMembershipSerializer


class OrganizationListCreateView(generics.ListCreateAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["org_type", "status", "country", "currency"]
    search_fields = ["name", "registration_number", "city", "email"]
    ordering_fields = ["name", "created_at", "status"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Organization.objects.select_related("created_by", "verified_by").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(memberships__user=user, memberships__status="ACTIVE").distinct()

    def perform_create(self, serializer):
        org = serializer.save(created_by=self.request.user, status="PENDING")
        OrganizationMembership.objects.get_or_create(
            organization=org,
            user=self.request.user,
            defaults={"role": "ORG_ADMIN", "status": "ACTIVE"},
        )
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="Organization",
            entity_id=str(org.id),
            reference=org.slug,
            description=f"Created organization {org.name}",
            request=self.request,
        )


class OrganizationDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = OrganizationSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Organization.objects.select_related("created_by", "verified_by").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(memberships__user=user, memberships__status="ACTIVE").distinct()


class OrganizationVerifyView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN}

    def post(self, request, pk):
        org = Organization.objects.filter(pk=pk).first()
        if not org:
            return response.Response({"error": {"message": "Organization not found."}}, status=status.HTTP_404_NOT_FOUND)
        action = request.data.get("action", "verify").lower()
        if action == "suspend":
            org.status = "SUSPENDED"
        else:
            org.status = "VERIFIED"
            org.verified_by = request.user
            org.verified_at = timezone.now()
        org.save()
        record_audit_log(
            actor=request.user,
            action="VERIFY" if action != "suspend" else "SUSPEND",
            entity_type="Organization",
            entity_id=str(org.id),
            reference=org.slug,
            description=f"Organization {org.name} status set to {org.status}",
            request=request,
        )
        return response.Response(OrganizationSerializer(org).data)


class OrganizationMemberListCreateView(generics.ListCreateAPIView):
    serializer_class = OrganizationMembershipSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN}

    def get_queryset(self):
        return OrganizationMembership.objects.select_related("user", "organization").filter(
            organization_id=self.kwargs["org_id"]
        )

    def perform_create(self, serializer):
        membership = serializer.save(organization_id=self.kwargs["org_id"])
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="OrganizationMembership",
            entity_id=str(membership.id),
            description=f"Added user {membership.user_id} to org {membership.organization_id} as {membership.role}",
            request=self.request,
        )
