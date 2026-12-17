from django.urls import path
from .views import (
    OrganizationListCreateView,
    OrganizationDetailView,
    OrganizationVerifyView,
    OrganizationMemberListCreateView,
)

urlpatterns = [
    path("organizations/", OrganizationListCreateView.as_view(), name="organization-list-create"),
    path("organizations/<uuid:pk>/", OrganizationDetailView.as_view(), name="organization-detail"),
    path("organizations/<uuid:pk>/verify/", OrganizationVerifyView.as_view(), name="organization-verify"),
    path("organizations/<uuid:org_id>/members/", OrganizationMemberListCreateView.as_view(), name="organization-members"),
]
