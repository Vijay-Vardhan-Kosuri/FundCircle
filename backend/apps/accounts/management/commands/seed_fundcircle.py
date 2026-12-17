from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User, Role, Permission, RolePermission
from apps.auctions.models import Auction, AuctionParticipant
from apps.auctions.services import place_bid, close_and_determine_winner
from apps.audit.models import SystemSetting
from apps.audit.services import record_audit_log
from apps.contributions.models import Contribution, PaymentSchedule
from apps.contributions.services import generate_payment_schedules, verify_contribution, reject_contribution
from apps.disputes.models import Dispute, DisputeComment
from apps.groups.models import SavingsGroup, GroupMembership, GroupAnnouncement
from apps.ledger.services import reconcile_group_ledger
from apps.notifications.services import create_notification
from apps.organizations.models import Organization, OrganizationMembership
from apps.payouts.models import Payout
from apps.payouts.services import approve_payout, process_payout
from core.references import generate_member_code


SEED_USERS = [
    ("admin@fundcircle.io", "AdminPass@123", "Amina", "Okafor", "SUPER_ADMIN", "+1-555-0101"),
    ("orgadmin@fundcircle.io", "AdminPass@123", "David", "Chen", "ORG_ADMIN", "+1-555-0102"),
    ("manager@fundcircle.io", "AdminPass@123", "Priya", "Nair", "GROUP_MANAGER", "+1-555-0103"),
    ("treasurer@fundcircle.io", "AdminPass@123", "Samuel", "Mensah", "TREASURER", "+1-555-0104"),
    ("auction@fundcircle.io", "AdminPass@123", "Elena", "Rostova", "AUCTION_MANAGER", "+1-555-0105"),
    ("auditor@fundcircle.io", "AdminPass@123", "Marcus", "Bennett", "AUDITOR", "+1-555-0106"),
    ("member1@fundcircle.io", "MemberPass@123", "Lina", "Alvarez", "GROUP_MEMBER", "+1-555-0201"),
    ("member2@fundcircle.io", "MemberPass@123", "Kofi", "Boateng", "GROUP_MEMBER", "+1-555-0202"),
    ("member3@fundcircle.io", "MemberPass@123", "Mei", "Tanaka", "GROUP_MEMBER", "+1-555-0203"),
    ("member4@fundcircle.io", "MemberPass@123", "Rohan", "Kulkarni", "GROUP_MEMBER", "+1-555-0204"),
    ("member5@fundcircle.io", "MemberPass@123", "Grace", "Kim", "GROUP_MEMBER", "+1-555-0205"),
]

ROLE_DEFS = [
    ("SUPER_ADMIN", "Super Admin", "Highest-level platform authority across all organizations and groups."),
    ("ORG_ADMIN", "Organization Admin", "Manages organizations, savings groups, and escalated disputes."),
    ("GROUP_MANAGER", "Group Manager", "Creates and manages savings groups, members, schedules, and announcements."),
    ("TREASURER", "Treasurer", "Verifies contributions, reconciles ledgers, and processes approved payouts."),
    ("AUCTION_MANAGER", "Auction Manager", "Publishes auctions, manages eligible participants, and closes bidding."),
    ("GROUP_MEMBER", "Group Member", "Submits contributions, views ledgers, bids in auctions, and raises disputes."),
    ("AUDITOR", "Auditor", "Read-only compliance access to financial records and tamper-evident audit logs."),
]

PERM_DEFS = [
    ("users.manage", "Manage Users", "accounts"),
    ("roles.assign", "Assign Roles", "rbac"),
    ("orgs.manage", "Manage Organizations", "organizations"),
    ("groups.manage", "Manage Groups", "groups"),
    ("contributions.verify", "Verify Contributions", "contributions"),
    ("ledger.view", "View Ledger", "ledger"),
    ("ledger.reverse", "Reverse Ledger Entry", "ledger"),
    ("auctions.manage", "Manage Auctions", "auctions"),
    ("auctions.bid", "Place Bids", "auctions"),
    ("payouts.approve", "Approve Payouts", "payouts"),
    ("payouts.process", "Process Payouts", "payouts"),
    ("reports.export", "Export Reports", "reports"),
    ("disputes.resolve", "Resolve Disputes", "disputes"),
    ("audit.view", "View Audit Logs", "audit"),
]


class Command(BaseCommand):
    help = "Seed FundCircle database with realistic roles, users, organizations, groups, contributions, ledger entries, auctions, payouts, and disputes."

    def handle(self, *args, **options):
        self.stdout.write("Seeding FundCircle data...")

        # 1. Roles & Permissions
        role_objs = {}
        for code, name, desc in ROLE_DEFS:
            r, _ = Role.objects.get_or_create(code=code, defaults={"name": name, "description": desc})
            role_objs[code] = r

        perm_objs = {}
        for code, name, mod in PERM_DEFS:
            p, _ = Permission.objects.get_or_create(code=code, defaults={"name": name, "module": mod})
            perm_objs[code] = p

        role_perm_map = {
            "SUPER_ADMIN": list(perm_objs.keys()),
            "ORG_ADMIN": ["orgs.manage", "groups.manage", "ledger.view", "reports.export", "disputes.resolve", "audit.view", "payouts.approve"],
            "GROUP_MANAGER": ["groups.manage", "contributions.verify", "ledger.view", "auctions.manage", "reports.export", "disputes.resolve", "payouts.approve"],
            "TREASURER": ["contributions.verify", "ledger.view", "ledger.reverse", "payouts.approve", "payouts.process", "reports.export"],
            "AUCTION_MANAGER": ["auctions.manage", "ledger.view", "reports.export"],
            "GROUP_MEMBER": ["ledger.view", "auctions.bid", "reports.export"],
            "AUDITOR": ["ledger.view", "reports.export", "audit.view"],
        }
        for rcode, pcodes in role_perm_map.items():
            for pcode in pcodes:
                RolePermission.objects.get_or_create(role=role_objs[rcode], permission=perm_objs[pcode])

        # 2. Users
        users = {}
        for email, pwd, fn, ln, role, phone in SEED_USERS:
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "first_name": fn,
                    "last_name": ln,
                    "role": role,
                    "phone": phone,
                    "status": "ACTIVE",
                    "is_verified": True,
                    "is_staff": role == "SUPER_ADMIN",
                    "is_superuser": role == "SUPER_ADMIN",
                    "member_id": generate_member_code("FC"),
                },
            )
            if created:
                user.set_password(pwd)
                user.save()
            users[email] = user

        # 3. Organizations
        org1, _ = Organization.objects.get_or_create(
            slug="harborview-community-cooperative",
            defaults={
                "name": "Harborview Community Cooperative",
                "description": "Registered neighborhood savings and mutual aid cooperative supporting 200+ local families.",
                "org_type": "COOPERATIVE",
                "registration_number": "COOP-2024-8812",
                "email": "contact@harborviewcoop.example.com",
                "phone": "+1-555-9000",
                "city": "Portland",
                "country": "United States",
                "currency": "USD",
                "status": "VERIFIED",
                "created_by": users["orgadmin@fundcircle.io"],
                "verified_by": users["admin@fundcircle.io"],
                "verified_at": timezone.now(),
            },
        )
        org2, _ = Organization.objects.get_or_create(
            slug="meridian-employees-credit-circle",
            defaults={
                "name": "Meridian Employees Credit Circle",
                "description": "Workplace collective savings association for Meridian engineering and operations teams.",
                "org_type": "EMPLOYEE",
                "registration_number": "EMP-2025-4409",
                "email": "savings@meridiancircle.example.com",
                "phone": "+1-555-9100",
                "city": "Seattle",
                "country": "United States",
                "currency": "USD",
                "status": "VERIFIED",
                "created_by": users["orgadmin@fundcircle.io"],
                "verified_by": users["admin@fundcircle.io"],
                "verified_at": timezone.now(),
            },
        )
        for email in ["orgadmin@fundcircle.io", "manager@fundcircle.io", "treasurer@fundcircle.io", "auction@fundcircle.io", "auditor@fundcircle.io"]:
            OrganizationMembership.objects.get_or_create(
                organization=org1, user=users[email], defaults={"role": "ORG_ADMIN" if email.startswith("orgadmin") else "MEMBER", "status": "ACTIVE"}
            )
            OrganizationMembership.objects.get_or_create(
                organization=org2, user=users[email], defaults={"role": "ORG_ADMIN" if email.startswith("orgadmin") else "MEMBER", "status": "ACTIVE"}
            )

        # 4. Savings Groups
        group1, g1_created = SavingsGroup.objects.get_or_create(
            code="FC-HARBOR1",
            defaults={
                "organization": org1,
                "name": "Harborview Monthly Chit Circle",
                "description": "Monthly reverse-auction rotating savings pool for home improvement and education goals.",
                "category": "AUCTION",
                "frequency": "MONTHLY",
                "contribution_amount": Decimal("500.00"),
                "currency": "USD",
                "max_members": 15,
                "grace_period_days": 5,
                "allow_partial_contributions": False,
                "auction_enabled": True,
                "reverse_auction": True,
                "start_date": date.today() - timedelta(days=90),
                "status": "ACTIVE",
                "rules_text": "Contributions are due on the 1st of each month. Reverse auction lowest payout bid wins the monthly pool.",
                "created_by": users["manager@fundcircle.io"],
                "manager": users["manager@fundcircle.io"],
                "treasurer": users["treasurer@fundcircle.io"],
            },
        )
        group2, g2_created = SavingsGroup.objects.get_or_create(
            code="FC-MERID02",
            defaults={
                "organization": org2,
                "name": "Meridian Emergency Reserve Fund",
                "description": "Quarterly mutual aid savings fund with fixed goals and transparent ledger reporting.",
                "category": "EMERGENCY",
                "frequency": "MONTHLY",
                "contribution_amount": Decimal("300.00"),
                "currency": "USD",
                "max_members": 25,
                "grace_period_days": 7,
                "allow_partial_contributions": True,
                "auction_enabled": False,
                "reverse_auction": False,
                "start_date": date.today() - timedelta(days=60),
                "status": "ACTIVE",
                "rules_text": "Members contribute $300/month. Emergency withdrawals require maker-checker treasurer and manager approval.",
                "created_by": users["manager@fundcircle.io"],
                "manager": users["manager@fundcircle.io"],
                "treasurer": users["treasurer@fundcircle.io"],
            },
        )

        # Group memberships
        staff_and_members = [
            ("manager@fundcircle.io", "MANAGER"),
            ("treasurer@fundcircle.io", "TREASURER"),
            ("auction@fundcircle.io", "AUCTION_MANAGER"),
            ("auditor@fundcircle.io", "AUDITOR"),
            ("orgadmin@fundcircle.io", "MANAGER"),
            ("member1@fundcircle.io", "MEMBER"),
            ("member2@fundcircle.io", "MEMBER"),
            ("member3@fundcircle.io", "MEMBER"),
            ("member4@fundcircle.io", "MEMBER"),
            ("member5@fundcircle.io", "MEMBER"),
        ]
        for email, grole in staff_and_members:
            GroupMembership.objects.get_or_create(
                group=group1, user=users[email], defaults={"role": grole, "status": "ACTIVE", "member_number": generate_member_code("HV")}
            )
            GroupMembership.objects.get_or_create(
                group=group2, user=users[email], defaults={"role": grole, "status": "ACTIVE", "member_number": generate_member_code("MR")}
            )

        if g1_created:
            generate_payment_schedules(group1, start_date=date.today() - timedelta(days=60), cycles=6, actor=users["manager@fundcircle.io"])
            GroupAnnouncement.objects.create(
                group=group1,
                title="Cycle 3 Auction Open",
                content="The Cycle 3 reverse auction is now open. All active members without prior payouts are eligible to bid.",
                is_pinned=True,
                created_by=users["manager@fundcircle.io"],
            )
        if g2_created:
            generate_payment_schedules(group2, start_date=date.today() - timedelta(days=30), cycles=6, actor=users["manager@fundcircle.io"])

        # 5. Contributions & Ledger (only seed if empty)
        if not Contribution.objects.exists():
            member_emails = [
                "member1@fundcircle.io",
                "member2@fundcircle.io",
                "member3@fundcircle.io",
                "member4@fundcircle.io",
                "member5@fundcircle.io",
            ]
            sched1 = PaymentSchedule.objects.filter(group=group1).order_by("cycle_number").first()
            for idx, m_email in enumerate(member_emails):
                # Verified contribution for group1
                c = Contribution.objects.create(
                    payment_reference=f"BNK-HV-2026-00{idx+1}",
                    group=group1,
                    member=users[m_email],
                    schedule=sched1,
                    amount=Decimal("500.00"),
                    currency="USD",
                    payment_method="BANK_TRANSFER",
                    payment_date=date.today() - timedelta(days=45 - idx * 3),
                    proof_note="Wire transfer confirmed via bank feed.",
                    status="PENDING",
                )
                verify_contribution(c, actor=users["treasurer@fundcircle.io"])

                # Second month verified for first 3 members
                if idx < 3:
                    c2 = Contribution.objects.create(
                        payment_reference=f"BNK-HV-2026-10{idx+1}",
                        group=group1,
                        member=users[m_email],
                        amount=Decimal("500.00"),
                        currency="USD",
                        payment_method="UPI",
                        payment_date=date.today() - timedelta(days=15 - idx * 2),
                        proof_note="Instant transfer reference submitted.",
                        status="PENDING",
                    )
                    verify_contribution(c2, actor=users["treasurer@fundcircle.io"])

                # Group 2 contributions
                if idx < 3:
                    cg2 = Contribution.objects.create(
                        payment_reference=f"BNK-MR-2026-00{idx+1}",
                        group=group2,
                        member=users[m_email],
                        amount=Decimal("300.00"),
                        currency="USD",
                        payment_method="MOBILE_MONEY",
                        payment_date=date.today() - timedelta(days=20 - idx * 2),
                        status="PENDING",
                    )
                    verify_contribution(cg2, actor=users["treasurer@fundcircle.io"])

            # Pending contributions awaiting verification
            Contribution.objects.create(
                payment_reference="BNK-HV-PEND-201",
                group=group1,
                member=users["member4@fundcircle.io"],
                amount=Decimal("500.00"),
                currency="USD",
                payment_method="BANK_TRANSFER",
                payment_date=date.today() - timedelta(days=2),
                proof_note="Awaiting treasurer bank confirmation.",
                status="PENDING",
            )
            Contribution.objects.create(
                payment_reference="BNK-MR-PEND-202",
                group=group2,
                member=users["member5@fundcircle.io"],
                amount=Decimal("300.00"),
                currency="USD",
                payment_method="CARD",
                payment_date=date.today() - timedelta(days=1),
                status="PENDING",
            )
            # Rejected contribution example
            rej = Contribution.objects.create(
                payment_reference="BNK-HV-REJ-301",
                group=group1,
                member=users["member5@fundcircle.io"],
                amount=Decimal("500.00"),
                currency="USD",
                payment_method="CHEQUE",
                payment_date=date.today() - timedelta(days=12),
                status="PENDING",
            )
            reject_contribution(rej, actor=users["treasurer@fundcircle.io"], reason="Cheque image unclear; please resubmit reference.")

            reconcile_group_ledger(group1, period_start=date.today() - timedelta(days=60), period_end=date.today(), actor=users["treasurer@fundcircle.io"])

        # 6. Auctions & Bids
        if not Auction.objects.exists():
            open_auc = Auction.objects.create(
                group=group1,
                title="Harborview Cycle 3 Reverse Auction",
                description="Lowest requested payout wins the Cycle 3 pool; discount is retained in group reserve.",
                auction_type="REVERSE",
                pool_amount=Decimal("2500.00"),
                min_bid=Decimal("1800.00"),
                max_bid=Decimal("2500.00"),
                bid_increment=Decimal("25.00"),
                start_time=timezone.now() - timedelta(days=2),
                end_time=timezone.now() + timedelta(days=5),
                rules="Only active group members may bid. Minimum bid $1,800, maximum $2,500.",
                status="OPEN",
                created_by=users["auction@fundcircle.io"],
            )
            for m_email in ["member1@fundcircle.io", "member2@fundcircle.io", "member3@fundcircle.io"]:
                AuctionParticipant.objects.get_or_create(auction=open_auc, user=users[m_email], defaults={"is_eligible": True})
            place_bid(open_auc, bidder=users["member1@fundcircle.io"], amount=Decimal("2400.00"), notes="Opening bid")
            place_bid(open_auc, bidder=users["member2@fundcircle.io"], amount=Decimal("2325.00"), notes="Competitive bid")

            closed_auc = Auction.objects.create(
                group=group1,
                title="Harborview Cycle 2 Completed Auction",
                description="Prior cycle auction closed and awaiting final sign-off.",
                auction_type="REVERSE",
                pool_amount=Decimal("2000.00"),
                min_bid=Decimal("1500.00"),
                max_bid=Decimal("2000.00"),
                bid_increment=Decimal("25.00"),
                start_time=timezone.now() - timedelta(days=32),
                end_time=timezone.now() - timedelta(days=25),
                status="OPEN",
                created_by=users["auction@fundcircle.io"],
            )
            place_bid(closed_auc, bidder=users["member3@fundcircle.io"], amount=Decimal("1900.00"))
            place_bid(closed_auc, bidder=users["member4@fundcircle.io"], amount=Decimal("1825.00"))
            close_and_determine_winner(closed_auc, actor=users["auction@fundcircle.io"])

        # 7. Payouts (Maker-Checker workflow)
        if not Payout.objects.exists():
            p_done = Payout.objects.create(
                group=group1,
                recipient=users["member3@fundcircle.io"],
                amount=Decimal("1200.00"),
                currency="USD",
                payment_method="BANK_TRANSFER",
                destination_masked="****4821",
                reason="Cycle 1 approved rotating payout",
                requested_by=users["manager@fundcircle.io"],
            )
            approve_payout(p_done, approver=users["treasurer@fundcircle.io"], comments="Verified pool liquidity.")
            process_payout(p_done, actor=users["treasurer@fundcircle.io"], external_reference="WIRE-2026-9910")

            Payout.objects.create(
                group=group1,
                recipient=users["member4@fundcircle.io"],
                amount=Decimal("900.00"),
                currency="USD",
                payment_method="BANK_TRANSFER",
                destination_masked="****7740",
                reason="Cycle 2 winner payout request",
                requested_by=users["manager@fundcircle.io"],
            )

        # 8. Disputes & Notifications & System Settings
        if not Dispute.objects.exists():
            d = Dispute.objects.create(
                group=group1,
                raised_by=users["member5@fundcircle.io"],
                assigned_to=users["manager@fundcircle.io"],
                category="PAYMENT",
                priority="MEDIUM",
                status="UNDER_REVIEW",
                subject="Cheque verification delay for Cycle 2",
                description="My cheque deposit was rejected due to an unclear image. I have a clearer receipt reference available.",
                transaction_reference="BNK-HV-REJ-301",
            )
            DisputeComment.objects.create(
                dispute=d,
                author=users["manager@fundcircle.io"],
                message="We are reviewing your resubmitted reference with the treasurer.",
            )

        if not users["member1@fundcircle.io"].notifications.exists():
            create_notification(
                recipient=users["member1@fundcircle.io"],
                title="Welcome to FundCircle",
                message="Your account is verified and linked to Harborview Monthly Chit Circle.",
                notif_type="GROUP",
            )
            create_notification(
                recipient=users["treasurer@fundcircle.io"],
                title="2 Contributions Pending Verification",
                message="Please review pending bank transfers in the verification queue.",
                notif_type="CONTRIBUTION",
            )

        SystemSetting.objects.get_or_create(
            key="platform.name",
            defaults={"value": {"value": "FundCircle"}, "category": "GENERAL", "is_public": True, "description": "Platform display name"},
        )
        SystemSetting.objects.get_or_create(
            key="payout.maker_checker_required",
            defaults={"value": {"enabled": True}, "category": "FINANCIAL", "is_public": False, "description": "Enforce maker-checker separation on payouts"},
        )
        SystemSetting.objects.get_or_create(
            key="security.session_timeout_minutes",
            defaults={"value": {"minutes": 60}, "category": "SECURITY", "is_public": False, "description": "Default JWT access token lifetime"},
        )

        record_audit_log(
            actor=users["admin@fundcircle.io"],
            action="CREATE",
            entity_type="System",
            description="Completed FundCircle initial database seeding.",
        )

        self.stdout.write(self.style.SUCCESS("FundCircle seed completed successfully!"))
