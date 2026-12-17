# FundCircle RBAC Permission Matrix

| Capability | Super Admin | Org Admin | Group Manager | Treasurer | Auction Manager | Group Member | Auditor |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| Manage Users & Roles | ✓ | Suspend/View | — | — | — | — | View |
| Verify Organizations | ✓ | — | — | — | — | — | View |
| Create/Manage Organizations | ✓ | ✓ | View | View | — | — | View |
| Create/Manage Groups | ✓ | ✓ | ✓ | View | View | View Joined | View |
| Approve/Suspend Members | ✓ | ✓ | ✓ | View | — | — | View |
| Submit Contributions | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ (own) | — |
| Verify/Reject Contributions | ✓ | ✓ | ✓ | ✓ | — | — | — |
| View Ledger | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ (authorized) | ✓ |
| Reverse Ledger Entry | ✓ | — | — | ✓ | — | — | — |
| Create/Close Auctions | ✓ | ✓ | ✓ | — | ✓ | — | — |
| Place Auction Bids | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ (eligible) | — |
| Approve Auction Results | ✓ | ✓ | ✓ | — | — | — | — |
| Request Payout | ✓ | ✓ | ✓ | ✓ | — | — | — |
| Approve Payout (Maker-Checker) | ✓* | ✓* | ✓* | ✓* | — | — | — |
| Process/Disburse Payout | ✓ | — | — | ✓ | — | — | — |
| View Audit Logs & Verify Chain | ✓ | ✓ | — | — | — | — | ✓ |
| Export Reports (CSV/XLSX/PDF) | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ (own) | ✓ |

`*` Requester cannot approve their own payout request (strict maker-checker enforcement on the backend).
