from django.urls import path
from .views import (
    PayoutListCreateView,
    PayoutDetailView,
    PayoutApproveView,
    PayoutRejectView,
    PayoutProcessView,
    PayoutReverseView,
)

urlpatterns = [
    path("payouts/", PayoutListCreateView.as_view(), name="payout-list-create"),
    path("payouts/<uuid:pk>/", PayoutDetailView.as_view(), name="payout-detail"),
    path("payouts/<uuid:pk>/approve/", PayoutApproveView.as_view(), name="payout-approve"),
    path("payouts/<uuid:pk>/reject/", PayoutRejectView.as_view(), name="payout-reject"),
    path("payouts/<uuid:pk>/process/", PayoutProcessView.as_view(), name="payout-process"),
    path("payouts/<uuid:pk>/reverse/", PayoutReverseView.as_view(), name="payout-reverse"),
]
