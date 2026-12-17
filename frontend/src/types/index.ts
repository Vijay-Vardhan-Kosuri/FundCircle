export type UserRole =
  | "SUPER_ADMIN"
  | "ORG_ADMIN"
  | "GROUP_MANAGER"
  | "TREASURER"
  | "AUCTION_MANAGER"
  | "GROUP_MEMBER"
  | "AUDITOR";

export interface UserProfile {
  avatar?: string | null;
  bio?: string;
  address?: string;
  city?: string;
  country?: string;
  date_of_birth?: string | null;
  national_id_masked?: string;
  emergency_contact?: string;
  preferred_currency?: string;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  role: UserRole;
  status: "ACTIVE" | "SUSPENDED" | "DEACTIVATED" | "PENDING";
  is_active: boolean;
  is_verified: boolean;
  mfa_enabled: boolean;
  member_id: string | null;
  last_login?: string | null;
  suspended_reason?: string;
  profile?: UserProfile;
  created_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  total_pages: number;
  current_page: number;
  page_size: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Organization {
  id: string;
  name: string;
  slug: string;
  description: string;
  org_type: string;
  registration_number: string;
  email: string;
  phone: string;
  address: string;
  city: string;
  country: string;
  currency: string;
  status: string;
  member_count: number;
  group_count: number;
  created_at: string;
}

export interface SavingsGroup {
  id: string;
  organization: string | null;
  organization_name: string;
  name: string;
  code: string;
  description: string;
  category: string;
  frequency: string;
  contribution_amount: string;
  currency: string;
  max_members: number;
  grace_period_days: number;
  allow_partial_contributions: boolean;
  auction_enabled: boolean;
  reverse_auction: boolean;
  start_date: string;
  end_date: string | null;
  status: string;
  rules_text: string;
  member_count: number;
  total_collected: string;
  created_at: string;
}

export interface GroupMembership {
  id: string;
  group: string;
  group_name: string;
  user: string;
  user_detail: User;
  role: string;
  status: string;
  member_number: string;
  joined_at: string;
  has_received_payout: boolean;
  total_contributed: string;
  outstanding_balance: string;
}

export interface PaymentSchedule {
  id: string;
  group: string;
  group_name: string;
  cycle_number: number;
  title: string;
  due_date: string;
  grace_end_date: string;
  expected_amount: string;
  status: string;
  reminder_sent: boolean;
  contributions_count: number;
}

export interface Contribution {
  id: string;
  reference: string;
  payment_reference: string;
  group: string;
  group_name: string;
  member: string;
  member_detail: User;
  schedule: string | null;
  amount: string;
  currency: string;
  payment_method: string;
  payment_date: string;
  proof_note: string;
  status: string;
  verified_by_name: string;
  verified_at: string | null;
  rejection_reason: string;
  receipt?: {
    receipt_number: string;
    issued_at: string;
  } | null;
  created_at: string;
}

export interface LedgerEntry {
  id: string;
  group: string;
  group_name: string;
  member_name: string;
  direction: "CREDIT" | "DEBIT";
  category: string;
  amount: string;
  opening_balance: string;
  closing_balance: string;
  reference: string;
  description: string;
  is_reversal: boolean;
  has_reversal: boolean;
  posted_by_name: string;
  created_at: string;
}

export interface Auction {
  id: string;
  reference: string;
  group: string;
  group_name: string;
  title: string;
  description: string;
  auction_type: "FORWARD" | "REVERSE";
  pool_amount: string;
  min_bid: string;
  max_bid: string | null;
  bid_increment: string;
  start_time: string;
  end_time: string;
  rules: string;
  status: string;
  bid_count: number;
  highest_bid: string | null;
  lowest_bid: string | null;
  result?: {
    winner_detail: User;
    winning_amount: string;
    payout_amount: string;
    discount_amount: string;
    approval_status: string;
  } | null;
}

export interface Bid {
  id: string;
  auction: string;
  bidder_detail: User;
  amount: string;
  notes: string;
  is_winning: boolean;
  created_at: string;
}

export interface Payout {
  id: string;
  reference: string;
  group: string;
  group_name: string;
  recipient: string;
  recipient_detail: User;
  amount: string;
  currency: string;
  payment_method: string;
  destination_masked: string;
  status: string;
  reason: string;
  external_reference: string;
  failure_reason: string;
  requested_by: string | null;
  requested_by_name: string;
  approved_by_name: string;
  approved_at: string | null;
  processed_at: string | null;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  notif_type: string;
  reference: string;
  is_read: boolean;
  created_at: string;
}

export interface Dispute {
  id: string;
  reference: string;
  group: string | null;
  group_name: string;
  raised_by_detail: User;
  assigned_to_detail?: User | null;
  category: string;
  priority: string;
  status: string;
  subject: string;
  description: string;
  transaction_reference: string;
  resolution_notes: string;
  comments: Array<{
    id: string;
    author_detail: User;
    message: string;
    created_at: string;
  }>;
  created_at: string;
}

export interface AuditLog {
  id: string;
  actor_email: string;
  actor_name: string;
  actor_role: string;
  action: string;
  entity_type: string;
  entity_id: string;
  reference: string;
  description: string;
  ip_address: string | null;
  result: string;
  previous_hash: string;
  entry_hash: string;
  created_at: string;
}

export interface DashboardData {
  role: UserRole;
  kpis: {
    total_users: number;
    total_organizations: number;
    total_groups: number;
    active_groups: number;
    suspended_users: number;
    total_contributions: string;
    pending_contributions_amount: string;
    pending_contributions_count: number;
    overdue_schedules_count: number;
    total_payouts: string;
    pending_payouts_count: number;
    active_auctions_count: number;
    open_disputes_count: number;
    ledger_entries_count: number;
    audit_logs_count: number;
  };
  trends: Array<{ month: string; contributions: number; payouts: number }>;
  group_categories: Array<{ category: string; count: number }>;
  recent_contributions: Array<{
    id: string;
    reference: string;
    group_name: string;
    member_name: string;
    amount: string;
    currency: string;
    status: string;
    payment_date: string;
  }>;
  upcoming_schedules: Array<{
    id: string;
    title: string;
    group_name: string;
    due_date: string;
    expected_amount: string;
    currency: string;
    status: string;
  }>;
}
