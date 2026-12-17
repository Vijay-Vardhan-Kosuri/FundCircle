from django.urls import path
from .views import (
    SavingsGroupListCreateView,
    SavingsGroupDetailView,
    GroupMemberListCreateView,
    GroupMemberActionView,
    GroupInvitationListCreateView,
    GroupAnnouncementListCreateView,
)

urlpatterns = [
    path("groups/", SavingsGroupListCreateView.as_view(), name="group-list-create"),
    path("groups/<uuid:pk>/", SavingsGroupDetailView.as_view(), name="group-detail"),
    path("groups/<uuid:group_id>/members/", GroupMemberListCreateView.as_view(), name="group-member-list"),
    path("members/", GroupMemberListCreateView.as_view(), name="all-members-list"),
    path("members/<uuid:pk>/<str:action>/", GroupMemberActionView.as_view(), name="group-member-action"),
    path("groups/<uuid:group_id>/invitations/", GroupInvitationListCreateView.as_view(), name="group-invitations"),
    path("groups/<uuid:group_id>/announcements/", GroupAnnouncementListCreateView.as_view(), name="group-announcements"),
    path("announcements/", GroupAnnouncementListCreateView.as_view(), name="all-announcements"),
]
