from django.urls import path
from .views import (
    LedgerAccountListView,
    TransactionListView,
    LedgerEntryListView,
    LedgerAdjustmentCreateView,
    LedgerEntryReverseView,
    LedgerSummaryView,
    ReconciliationListCreateView,
)

urlpatterns = [
    path("ledger/accounts/", LedgerAccountListView.as_view(), name="ledger-accounts"),
    path("ledger/transactions/", TransactionListView.as_view(), name="ledger-transactions"),
    path("ledger/entries/", LedgerEntryListView.as_view(), name="ledger-entries"),
    path("ledger/entries/<uuid:pk>/reverse/", LedgerEntryReverseView.as_view(), name="ledger-entry-reverse"),
    path("ledger/adjustments/", LedgerAdjustmentCreateView.as_view(), name="ledger-adjustment-create"),
    path("ledger/summary/", LedgerSummaryView.as_view(), name="ledger-summary"),
    path("ledger/reconciliations/", ReconciliationListCreateView.as_view(), name="ledger-reconciliations"),
]
