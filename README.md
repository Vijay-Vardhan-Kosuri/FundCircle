# FundCircle — Group Savings Management System

FundCircle is a full-stack group savings management platform built for organizations, cooperatives, communities, employee groups, and registered savings associations.

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, React Router, Axios, TanStack Query, Recharts, Lucide React
- **Backend**: Python, Django, Django REST Framework, SimpleJWT, Celery, Redis, drf-spectacular (OpenAPI/Swagger)
- **Database**: MySQL 8.0 (production / Docker), SQLite (isolated local dev & testing)
- **Reporting**: ReportLab (PDF), OpenPyXL (Excel), CSV
- **Testing**: Pytest, pytest-django, Vitest, React Testing Library
- **CI/CD**: GitHub Actions (`.github/workflows/`)
- **Containers**: Docker & Docker Compose

## Implemented Modules

1. **Authentication & User Management** — JWT login/logout with refresh rotation, registration, forgot/reset password, email verification, profile management, password change, MFA toggle, login activity, account suspension.
2. **RBAC & Permissions** — 7 backend-enforced roles (`SUPER_ADMIN`, `ORG_ADMIN`, `GROUP_MANAGER`, `TREASURER`, `AUCTION_MANAGER`, `GROUP_MEMBER`, `AUDITOR`), role assignment history, self-escalation prevention, read-only auditor enforcement.
3. **Organizations** — Registration, verification/suspension workflow, membership tracking.
4. **Savings Groups & Members** — Group CRUD, categories, contribution frequency, max members, announcements, invitations, member approval/suspension/exit workflow.
5. **Contributions & Payment Schedules** — Recurring schedule generation, payment reference submission, idempotency checks, treasurer verification/rejection, receipt issuance.
6. **Financial Ledger** — Decimal-only calculations, immutable posted entries, reversal entries (never silently mutating history), opening/closing balances, automated reconciliation.
7. **Auctions & Bidding** — Forward and reverse auction modes, eligibility validation, duplicate bid prevention, winner determination, result approval.
8. **Payouts** — Maker-checker approval workflow (requester cannot approve their own payout), disbursement with ledger debit, reversals, receipts.
9. **Dashboard & Analytics** — Role-aware KPIs, monthly contribution vs. payout bar chart, upcoming payment dates, recent activity.
10. **Notifications** — In-app notification center, unread badge, mark read/all read, preferences, Celery reminder task.
11. **Reports & Exports** — CSV, Excel (`.xlsx`), and PDF exports for contributions, ledger, payouts, auctions, and audit logs.
12. **Disputes & Support** — Ticket creation, comments, notifications, resolution workflow.
13. **Audit & Compliance** — Tamper-evident SHA-256 hash-chained audit logs with live integrity verification endpoint.

## Quick Start (Local Development)

### 1. Backend Setup

```bash
cd backend
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_fundcircle
python manage.py runserver 8000
```

- API Health: `http://localhost:8000/api/health/`
- Swagger Docs: `http://localhost:8000/api/docs/`
- ReDoc: `http://localhost:8000/api/redoc/`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

### 3. Demo Accounts (seeded by `seed_fundcircle`)

| Role | Email | Password |
|---|---|---|
| Super Admin | `admin@fundcircle.io` | `AdminPass@123` |
| Organization Admin | `orgadmin@fundcircle.io` | `AdminPass@123` |
| Group Manager | `manager@fundcircle.io` | `AdminPass@123` |
| Treasurer | `treasurer@fundcircle.io` | `AdminPass@123` |
| Auction Manager | `auction@fundcircle.io` | `AdminPass@123` |
| Auditor | `auditor@fundcircle.io` | `AdminPass@123` |
| Group Member | `member1@fundcircle.io` | `MemberPass@123` |

### 4. Running Tests

```bash
# Backend
cd backend && pytest -v

# Frontend
cd frontend && npm run test
```

## Docker Compose

```bash
docker compose up --build
```
