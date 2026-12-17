from django.urls import path
from .views import (
    AuditLogListView,
    AuditLogDetailView,
    AuditChainVerifyView,
    SystemSettingListCreateView,
    SystemSettingDetailView,
)

urlpatterns = [
    path("audit/logs/", AuditLogListView.as_view(), name="audit-log-list"),
    path("audit/logs/<uuid:pk>/", AuditLogDetailView.as_view(), name="audit-log-detail"),
    path("audit/verify-chain/", AuditChainVerifyView.as_view(), name="audit-chain-verify"),
    path("settings/", SystemSettingListCreateView.as_view(), name="system-setting-list"),
    path("settings/<uuid:pk>/", SystemSettingDetailView.as_view(), name="system-setting-detail"),
]
