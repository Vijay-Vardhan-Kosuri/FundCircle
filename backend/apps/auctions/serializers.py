from rest_framework import serializers
from apps.accounts.serializers import UserSummarySerializer
from .models import Auction, AuctionParticipant, Bid, AuctionResult


class AuctionParticipantSerializer(serializers.ModelSerializer):
    user_detail = UserSummarySerializer(source="user", read_only=True)

    class Meta:
        model = AuctionParticipant
        fields = ["id", "auction", "user", "user_detail", "is_eligible", "ineligibility_reason", "registered_at"]


class BidSerializer(serializers.ModelSerializer):
    bidder_detail = UserSummarySerializer(source="bidder", read_only=True)
    auction_reference = serializers.CharField(source="auction.reference", read_only=True)

    class Meta:
        model = Bid
        fields = ["id", "auction", "auction_reference", "bidder", "bidder_detail", "amount", "notes", "is_winning", "created_at"]
        read_only_fields = ["id", "bidder", "is_winning", "created_at"]


class AuctionResultSerializer(serializers.ModelSerializer):
    winner_detail = UserSummarySerializer(source="winner", read_only=True)
    approved_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AuctionResult
        fields = [
            "id",
            "auction",
            "winner",
            "winner_detail",
            "winning_bid",
            "winning_amount",
            "payout_amount",
            "discount_amount",
            "approval_status",
            "submitted_by",
            "approved_by",
            "approved_by_name",
            "approved_at",
            "notes",
        ]
        read_only_fields = fields

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() if obj.approved_by else ""


class AuctionSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)
    bid_count = serializers.SerializerMethodField()
    highest_bid = serializers.SerializerMethodField()
    lowest_bid = serializers.SerializerMethodField()
    result = AuctionResultSerializer(read_only=True)

    class Meta:
        model = Auction
        fields = [
            "id",
            "reference",
            "group",
            "group_name",
            "title",
            "description",
            "auction_type",
            "pool_amount",
            "min_bid",
            "max_bid",
            "bid_increment",
            "start_time",
            "end_time",
            "rules",
            "status",
            "created_by",
            "cancelled_reason",
            "bid_count",
            "highest_bid",
            "lowest_bid",
            "result",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "reference", "created_by", "cancelled_reason", "created_at", "updated_at"]

    def get_bid_count(self, obj):
        return obj.bids.count()

    def get_highest_bid(self, obj):
        top = obj.bids.order_by("-amount").first()
        return str(top.amount) if top else None

    def get_lowest_bid(self, obj):
        low = obj.bids.order_by("amount").first()
        return str(low.amount) if low else None
