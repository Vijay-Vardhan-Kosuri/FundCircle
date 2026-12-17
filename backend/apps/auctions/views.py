from rest_framework import generics, permissions, response, status, views, filters
from django_filters.rest_framework import DjangoFilterBackend

from apps.audit.services import record_audit_log
from apps.notifications.services import create_notification
from permissions.rbac import (
    RoleRequiredPermission,
    ROLE_SUPER_ADMIN,
    ROLE_ORG_ADMIN,
    ROLE_GROUP_MANAGER,
    ROLE_TREASURER,
    ROLE_AUCTION_MANAGER,
    ROLE_GROUP_MEMBER,
    ROLE_AUDITOR,
    get_user_role_code,
)
from .models import Auction, Bid
from .serializers import AuctionSerializer, BidSerializer, AuctionResultSerializer
from .services import place_bid, close_and_determine_winner, approve_auction_result


class AuctionListCreateView(generics.ListCreateAPIView):
    serializer_class = AuctionSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER}
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["group", "status", "auction_type"]
    search_fields = ["reference", "title", "group__name"]
    ordering_fields = ["start_time", "pool_amount", "created_at"]

    def get_queryset(self):
        user = self.request.user
        role = get_user_role_code(user)
        qs = Auction.objects.select_related("group", "result").all()
        if role in {ROLE_SUPER_ADMIN, ROLE_AUDITOR}:
            return qs
        return qs.filter(group__memberships__user=user, group__memberships__status="ACTIVE").distinct()

    def perform_create(self, serializer):
        auction = serializer.save(created_by=self.request.user)
        record_audit_log(
            actor=self.request.user,
            action="CREATE",
            entity_type="Auction",
            entity_id=str(auction.id),
            reference=auction.reference,
            description=f"Created auction '{auction.title}' for {auction.group.name}",
            request=self.request,
        )


class AuctionDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = AuctionSerializer
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    read_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_TREASURER, ROLE_AUCTION_MANAGER, ROLE_GROUP_MEMBER, ROLE_AUDITOR}
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER}

    def get_queryset(self):
        return Auction.objects.select_related("group", "result").all()


class AuctionPublishView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER}

    def post(self, request, pk):
        auction = Auction.objects.filter(pk=pk).first()
        if not auction:
            return response.Response({"error": {"message": "Auction not found."}}, status=status.HTTP_404_NOT_FOUND)
        auction.status = "OPEN"
        auction.save(update_fields=["status", "updated_at"])
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="Auction",
            entity_id=str(auction.id),
            reference=auction.reference,
            description=f"Published and opened auction {auction.reference}",
            request=request,
        )
        return response.Response(AuctionSerializer(auction).data)


class AuctionCancelView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER}

    def post(self, request, pk):
        auction = Auction.objects.filter(pk=pk).first()
        if not auction:
            return response.Response({"error": {"message": "Auction not found."}}, status=status.HTTP_404_NOT_FOUND)
        auction.status = "CANCELLED"
        auction.cancelled_reason = request.data.get("reason", "Cancelled by manager.")
        auction.save(update_fields=["status", "cancelled_reason", "updated_at"])
        record_audit_log(
            actor=request.user,
            action="UPDATE",
            entity_type="Auction",
            entity_id=str(auction.id),
            reference=auction.reference,
            description=f"Cancelled auction {auction.reference}: {auction.cancelled_reason}",
            request=request,
        )
        return response.Response(AuctionSerializer(auction).data)


class AuctionBidListCreateView(generics.ListCreateAPIView):
    serializer_class = BidSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Bid.objects.select_related("bidder", "auction").filter(auction_id=self.kwargs["auction_id"]).order_by("-created_at")

    def create(self, request, *args, **kwargs):
        if get_user_role_code(request.user) == ROLE_AUDITOR:
            return response.Response({"error": {"message": "Auditors cannot place bids."}}, status=status.HTTP_403_FORBIDDEN)
        auction = Auction.objects.select_related("group").filter(pk=self.kwargs["auction_id"]).first()
        if not auction:
            return response.Response({"error": {"message": "Auction not found."}}, status=status.HTTP_404_NOT_FOUND)
        amount = request.data.get("amount")
        notes = request.data.get("notes", "")
        bid = place_bid(auction, bidder=request.user, amount=amount, notes=notes, request=request)
        return response.Response(BidSerializer(bid).data, status=status.HTTP_201_CREATED)


class AuctionCloseView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER, ROLE_AUCTION_MANAGER}

    def post(self, request, pk):
        auction = Auction.objects.filter(pk=pk).first()
        if not auction:
            return response.Response({"error": {"message": "Auction not found."}}, status=status.HTTP_404_NOT_FOUND)
        result = close_and_determine_winner(auction, actor=request.user, request=request)
        return response.Response(AuctionResultSerializer(result).data)


class AuctionApproveResultView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, RoleRequiredPermission]
    allowed_roles = {ROLE_SUPER_ADMIN, ROLE_ORG_ADMIN, ROLE_GROUP_MANAGER}

    def post(self, request, pk):
        auction = Auction.objects.select_related("result", "result__winner").filter(pk=pk).first()
        if not auction or not hasattr(auction, "result"):
            return response.Response({"error": {"message": "Auction result not found."}}, status=status.HTTP_404_NOT_FOUND)
        result = approve_auction_result(auction.result, actor=request.user, request=request)
        if result.winner:
            create_notification(
                recipient=result.winner,
                title="Auction Result Approved",
                message=f"You won auction {auction.reference}! Approved payout amount: {result.payout_amount} {auction.group.currency}.",
                notif_type="AUCTION",
                reference=auction.reference,
            )
        return response.Response(AuctionResultSerializer(result).data)
