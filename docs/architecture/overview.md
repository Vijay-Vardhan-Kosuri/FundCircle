# FundCircle System Architecture

```
[ React + TypeScript + Vite SPA ]  <--->  [ Nginx / Vite Proxy ]
                |
         HTTPS / REST JSON (JWT Bearer)
                |
[ Django 6 + DRF API Gateway (/api/v1/) ]
   |-- accounts        (Auth, JWT, MFA, Users, RBAC)
   |-- organizations   (Organizations, Memberships)
   |-- groups          (Savings Groups, Invitations, Announcements)
   |-- contributions   (Plans, Schedules, Contributions, Receipts)
   |-- ledger          (Immutable Double-Check Ledger, Reconciliations)
   |-- auctions        (Forward/Reverse Auctions, Bids, Results)
   |-- payouts         (Maker-Checker Payouts, Approvals, Receipts)
   |-- notifications   (In-App Alerts, Celery Reminder Tasks)
   |-- disputes        (Support Tickets, Comments, Resolution)
   |-- audit           (SHA-256 Hash-Chained AuditLog, Settings)
   |-- analytics       (Role-Aware Dashboard Aggregations)
   |-- reports         (CSV, Excel, PDF Streaming Exports)
                |
    +-----------+-----------+
    |                       |
[ MySQL / SQLite ]    [ Redis + Celery Worker/Beat ]
```

## Key Financial Integrity Controls
- All monetary values use `DecimalField(max_digits=14/16, decimal_places=2)` and `core.money.to_decimal`.
- Posted `LedgerEntry` rows raise `ValidationError` on update or delete; corrections use reversal entries.
- Verification and payout disbursement execute inside `transaction.atomic()` with `select_for_update()` locking.
- `idempotency_key` prevents duplicate submissions and double-posting.
- `AuditLog` chains each entry hash (`SHA-256`) to `previous_hash` for tamper evidence.
