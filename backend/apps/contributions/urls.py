from django.urls import path
from .views import (
    ContributionPlanListCreateView,
    PaymentScheduleListCreateView,
    GenerateSchedulesView,
    ContributionListCreateView,
    ContributionDetailView,
    ContributionVerifyView,
    ContributionRejectView,
    ContributionSummaryView,
    ContributionReceiptListView,
)

urlpatterns = [
    path("contribution-plans/", ContributionPlanListCreateView.as_view(), name="contribution-plan-list"),
    path("schedules/", PaymentScheduleListCreateView.as_view(), name="schedule-list-create"),
    path("schedules/generate/", GenerateSchedulesView.as_view(), name="schedule-generate"),
    path("contributions/", ContributionListCreateView.as_view(), name="contribution-list-create"),
    path("contributions/summary/", ContributionSummaryView.as_view(), name="contribution-summary"),
    path("contributions/<uuid:pk>/", ContributionDetailView.as_view(), name="contribution-detail"),
    path("contributions/<uuid:pk>/verify/", ContributionVerifyView.as_view(), name="contribution-verify"),
    path("contributions/<uuid:pk>/reject/", ContributionRejectView.as_view(), name="contribution-reject"),
    path("receipts/", ContributionReceiptListView.as_view(), name="contribution-receipts"),
]
