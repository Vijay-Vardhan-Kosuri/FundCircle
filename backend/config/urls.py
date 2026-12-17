from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView


def api_root(_request):
    return JsonResponse(
        {
            "service": "FundCircle API",
            "version": "1.0.0",
            "status": "running",
            "endpoints": {
                "health": "/api/health/",
                "api_v1": "/api/v1/",
                "swagger_docs": "/api/docs/",
                "redoc": "/api/redoc/",
                "openapi_schema": "/api/schema/",
                "admin": "/admin/",
            },
        }
    )


def health_check(_request):
    return JsonResponse({"status": "ok", "service": "FundCircle API", "version": "1.0.0"})


api_v1_patterns = [
    path("", include("apps.accounts.urls")),
    path("", include("apps.organizations.urls")),
    path("", include("apps.groups.urls")),
    path("", include("apps.contributions.urls")),
    path("", include("apps.ledger.urls")),
    path("", include("apps.auctions.urls")),
    path("", include("apps.payouts.urls")),
    path("", include("apps.notifications.urls")),
    path("", include("apps.disputes.urls")),
    path("", include("apps.audit.urls")),
    path("", include("apps.analytics.urls")),
    path("", include("apps.reports.urls")),
]

urlpatterns = [
    path("", api_root, name="api-root"),
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/v1/", include(api_v1_patterns)),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
]
