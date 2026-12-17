from django.urls import path
from .views import ReportCatalogView, ReportExportView

urlpatterns = [
    path("reports/", ReportCatalogView.as_view(), name="report-catalog"),
    path("reports/export/<str:report_type>/", ReportExportView.as_view(), name="report-export"),
]
