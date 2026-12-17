from decimal import Decimal
from django.conf import settings
from django.db import models
from core.models import BaseModel
from core.references import generate_auc_ref


class Auction(BaseModel):
    AUCTION_TYPES = [
        ("FORWARD", "Forward Bidding (Highest Wins)"),
        ("REVERSE", "Reverse Bidding (Lowest Payout Wins)"),
    ]
    STATUS_CHOICES = [
        ("DRAFT", "Draft"),
        ("PUBLISHED", "Published"),
        ("OPEN", "Open for Bidding"),
        ("CLOSED", "Closed"),
        ("PENDING_APPROVAL", "Pending Result Approval"),
        ("APPROVED", "Approved"),
        ("CANCELLED", "Cancelled"),
    ]

    reference = models.CharField(max_length=64, unique=True, default=generate_auc_ref, db_index=True)
    group = models.ForeignKey("groups.SavingsGroup", on_delete=models.CASCADE, related_name="auctions")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True, default="")
    auction_type = models.CharField(max_length=15, choices=AUCTION_TYPES, default="REVERSE")
    pool_amount = models.DecimalField(max_digits=14, decimal_places=2)
    min_bid = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    max_bid = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    bid_increment = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("10.00"))
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    rules = models.TextField(blank=True, default="")
    status = models.CharField(max_length=25, choices=STATUS_CHOICES, default="DRAFT", db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="created_auctions"
    )
    cancelled_reason = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-start_time"]

    def __str__(self):
        return f"{self.reference} - {self.title} [{self.status}]"


class AuctionParticipant(BaseModel):
    auction = models.ForeignKey(Auction, on_delete=models.CASCADE, related_name="participants")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="auction_participations")
    is_eligible = models.BooleanField(default=True)
    ineligibility_reason = models.CharField(max_length=200, blank=True, default="")
    registered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("auction", "user")


class Bid(BaseModel):
    auction = models.ForeignKey(Auction, on_delete=models.CASCADE, related_name="bids")
    bidder = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="auction_bids")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    notes = models.CharField(max_length=255, blank=True, default="")
    is_winning = models.BooleanField(default=False)

    class Meta:
        unique_together = ("auction", "bidder", "amount")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.auction.reference}: {self.bidder.email} bid {self.amount}"


class AuctionResult(BaseModel):
    APPROVAL_STATUS = [
        ("PENDING", "Pending Approval"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    ]

    auction = models.OneToOneField(Auction, on_delete=models.CASCADE, related_name="result")
    winner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="won_auctions"
    )
    winning_bid = models.ForeignKey(Bid, on_delete=models.SET_NULL, null=True, blank=True, related_name="auction_result")
    winning_amount = models.DecimalField(max_digits=14, decimal_places=2)
    payout_amount = models.DecimalField(max_digits=14, decimal_places=2)
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    approval_status = models.CharField(max_length=20, choices=APPROVAL_STATUS, default="PENDING")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="submitted_auction_results"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_auction_results"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")

    def __str__(self):
        return f"Result for {self.auction.reference}: {self.winning_amount}"
