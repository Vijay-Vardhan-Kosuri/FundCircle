from django.urls import path
from .views import (
    AuctionListCreateView,
    AuctionDetailView,
    AuctionPublishView,
    AuctionCancelView,
    AuctionBidListCreateView,
    AuctionCloseView,
    AuctionApproveResultView,
)

urlpatterns = [
    path("auctions/", AuctionListCreateView.as_view(), name="auction-list-create"),
    path("auctions/<uuid:pk>/", AuctionDetailView.as_view(), name="auction-detail"),
    path("auctions/<uuid:pk>/publish/", AuctionPublishView.as_view(), name="auction-publish"),
    path("auctions/<uuid:pk>/cancel/", AuctionCancelView.as_view(), name="auction-cancel"),
    path("auctions/<uuid:auction_id>/bids/", AuctionBidListCreateView.as_view(), name="auction-bids"),
    path("auctions/<uuid:pk>/close/", AuctionCloseView.as_view(), name="auction-close"),
    path("auctions/<uuid:pk>/approve-result/", AuctionApproveResultView.as_view(), name="auction-approve-result"),
]
