from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from apps.audit.services import record_audit_log
from apps.groups.models import GroupMembership
from core.exceptions import AuthorizationError, DomainError, DuplicateOperationError
from core.money import to_decimal
from .models import Auction, AuctionParticipant, Bid, AuctionResult


@transaction.atomic
def place_bid(auction: Auction, *, bidder, amount, notes: str = "", request=None) -> Bid:
    auction = Auction.objects.select_for_update().get(pk=auction.pk)
    if auction.status not in {"OPEN", "PUBLISHED"}:
        raise DomainError(f"Auction is not open for bidding (current status: {auction.status}).")

    # Verify group membership eligibility
    is_group_member = GroupMembership.objects.filter(
        group=auction.group, user=bidder, status="ACTIVE"
    ).exists()
    if not is_group_member:
        raise AuthorizationError("You must be an active member of this savings group to place a bid.")

    participant = AuctionParticipant.objects.filter(auction=auction, user=bidder).first()
    if participant and not participant.is_eligible:
        raise AuthorizationError(participant.ineligibility_reason or "You are not eligible to bid in this auction.")

    bid_amt = to_decimal(amount)
    if bid_amt < to_decimal(auction.min_bid):
        raise DomainError(f"Bid must be at least {auction.min_bid}.")
    if auction.max_bid is not None and bid_amt > to_decimal(auction.max_bid):
        raise DomainError(f"Bid cannot exceed {auction.max_bid}.")

    if Bid.objects.filter(auction=auction, bidder=bidder, amount=bid_amt).exists():
        raise DuplicateOperationError("Duplicate bid: you have already placed a bid for this exact amount.")

    # Auto-register eligible participant if not listed
    AuctionParticipant.objects.get_or_create(auction=auction, user=bidder, defaults={"is_eligible": True})

    if auction.status == "PUBLISHED":
        auction.status = "OPEN"
        auction.save(update_fields=["status", "updated_at"])

    bid = Bid.objects.create(auction=auction, bidder=bidder, amount=bid_amt, notes=notes)
    record_audit_log(
        actor=bidder,
        action="AUCTION_BID",
        entity_type="Bid",
        entity_id=str(bid.id),
        reference=auction.reference,
        description=f"Placed bid {bid_amt} on auction {auction.reference}",
        request=request,
    )
    return bid


@transaction.atomic
def close_and_determine_winner(auction: Auction, *, actor, request=None) -> AuctionResult:
    auction = Auction.objects.select_for_update().get(pk=auction.pk)
    if auction.status in {"CANCELLED", "APPROVED"}:
        raise DomainError(f"Auction cannot be closed from status {auction.status}.")

    bids = Bid.objects.filter(auction=auction).select_related("bidder")
    if not bids.exists():
        raise DomainError("Cannot determine a winner without any bids.")

    if auction.auction_type == "REVERSE":
        winning_bid = bids.order_by("amount", "created_at").first()
        payout_amount = to_decimal(winning_bid.amount)
        discount_amount = max(Decimal("0.00"), to_decimal(auction.pool_amount) - payout_amount)
    else:
        winning_bid = bids.order_by("-amount", "created_at").first()
        discount_amount = to_decimal(winning_bid.amount)
        payout_amount = max(Decimal("0.00"), to_decimal(auction.pool_amount) - discount_amount)

    Bid.objects.filter(auction=auction).update(is_winning=False)
    winning_bid.is_winning = True
    winning_bid.save(update_fields=["is_winning"])

    result, _ = AuctionResult.objects.update_or_create(
        auction=auction,
        defaults={
            "winner": winning_bid.bidder,
            "winning_bid": winning_bid,
            "winning_amount": winning_bid.amount,
            "payout_amount": payout_amount,
            "discount_amount": discount_amount,
            "approval_status": "PENDING",
            "submitted_by": actor,
        },
    )
    auction.status = "PENDING_APPROVAL"
    auction.save(update_fields=["status", "updated_at"])

    record_audit_log(
        actor=actor,
        action="UPDATE",
        entity_type="AuctionResult",
        entity_id=str(result.id),
        reference=auction.reference,
        description=f"Closed auction {auction.reference}; winner {winning_bid.bidder.email} with bid {winning_bid.amount}",
        request=request,
    )
    return result


@transaction.atomic
def approve_auction_result(result: AuctionResult, *, actor, request=None) -> AuctionResult:
    if result.approval_status == "APPROVED":
        raise DuplicateOperationError("Auction result is already approved.")
    result.approval_status = "APPROVED"
    result.approved_by = actor
    result.approved_at = timezone.now()
    result.save(update_fields=["approval_status", "approved_by", "approved_at", "updated_at"])

    auction = result.auction
    auction.status = "APPROVED"
    auction.save(update_fields=["status", "updated_at"])

    record_audit_log(
        actor=actor,
        action="APPROVE",
        entity_type="AuctionResult",
        entity_id=str(result.id),
        reference=auction.reference,
        description=f"Approved auction result for {auction.reference} (payout {result.payout_amount})",
        request=request,
    )
    return result
