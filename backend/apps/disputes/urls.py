from django.urls import path
from .views import DisputeListCreateView, DisputeDetailView, DisputeCommentCreateView, DisputeResolveView

urlpatterns = [
    path("disputes/", DisputeListCreateView.as_view(), name="dispute-list-create"),
    path("disputes/<uuid:pk>/", DisputeDetailView.as_view(), name="dispute-detail"),
    path("disputes/<uuid:dispute_id>/comments/", DisputeCommentCreateView.as_view(), name="dispute-comment-create"),
    path("disputes/<uuid:pk>/resolve/", DisputeResolveView.as_view(), name="dispute-resolve"),
]
