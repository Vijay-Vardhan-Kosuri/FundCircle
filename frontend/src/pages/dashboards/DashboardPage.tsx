import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Users,
  PiggyBank,
  Wallet,
  ArrowUpRight,
  Gavel,
  MessageSquareWarning,
  ShieldCheck,
  Building2,
  CalendarClock,
  BookOpen,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { formatCurrency, formatDate, ROLE_LABELS } from "../../utils/format";
import { LoadingState, ErrorState, StatCard } from "../../components/ui/Feedback";
import { StatusBadge } from "../../components/ui/StatusBadge";
import type { DashboardData } from "../../types";

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: async () => (await api.get<DashboardData>("/analytics/dashboard/")).data,
  });

  if (isLoading) return <LoadingState label="Loading dashboard metrics..." />;
  if (error || !data) return <ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} />;

  const k = data.kpis;
  const roleLabel = user?.role ? ROLE_LABELS[user.role] : data.role;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">{roleLabel} Dashboard</h2>
          <p className="text-sm text-ink-secondary">
            Live financial summary, contribution compliance, and operational alerts.
          </p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          <Link to="/contributions" className="fc-btn-primary">
            <Wallet className="w-4 h-4" /> Contributions
          </Link>
          <Link to="/reports" className="fc-btn-secondary">
            Export Reports
          </Link>
        </div>
      </div>

      {/* Role-aware KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Verified Contributions"
          value={formatCurrency(k.total_contributions)}
          sublabel={`${k.pending_contributions_count} pending verification`}
          icon={<Wallet className="w-5 h-5" />}
          accent="forest"
        />
        <StatCard
          label="Completed Payouts"
          value={formatCurrency(k.total_payouts)}
          sublabel={`${k.pending_payouts_count} awaiting approval`}
          icon={<ArrowUpRight className="w-5 h-5" />}
          accent="amber"
        />
        <StatCard
          label="Active Savings Groups"
          value={k.active_groups}
          sublabel={`${k.total_groups} total groups`}
          icon={<PiggyBank className="w-5 h-5" />}
          accent="forest"
        />
        <StatCard
          label="Active Auctions"
          value={k.active_auctions_count}
          sublabel={`${k.open_disputes_count} open disputes`}
          icon={<Gavel className="w-5 h-5" />}
          accent="amber"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {(data.role === "SUPER_ADMIN" || data.role === "AUDITOR") && (
          <StatCard
            label="Registered Users"
            value={k.total_users}
            sublabel={`${k.suspended_users} suspended`}
            icon={<Users className="w-5 h-5" />}
            accent="slate"
          />
        )}
        {(data.role === "SUPER_ADMIN" || data.role === "ORG_ADMIN" || data.role === "AUDITOR") && (
          <StatCard
            label="Organizations"
            value={k.total_organizations}
            sublabel="Verified & pending"
            icon={<Building2 className="w-5 h-5" />}
            accent="slate"
          />
        )}
        <StatCard
          label="Ledger Entries"
          value={k.ledger_entries_count}
          sublabel="Immutable posted entries"
          icon={<BookOpen className="w-5 h-5" />}
          accent="forest"
        />
        <StatCard
          label="Overdue Schedules"
          value={k.overdue_schedules_count}
          sublabel="Require follow-up"
          icon={<CalendarClock className="w-5 h-5" />}
          accent={k.overdue_schedules_count > 0 ? "rose" : "slate"}
        />
        {k.audit_logs_count > 0 && (
          <StatCard
            label="Audit Events"
            value={k.audit_logs_count}
            sublabel="Hash-chained log records"
            icon={<ShieldCheck className="w-5 h-5" />}
            accent="slate"
          />
        )}
        <StatCard
          label="Open Disputes"
          value={k.open_disputes_count}
          sublabel="Support & escalations"
          icon={<MessageSquareWarning className="w-5 h-5" />}
          accent={k.open_disputes_count > 0 ? "amber" : "slate"}
        />
      </div>

      {/* Charts + Schedules */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="fc-card p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-ink-primary">Contributions vs. Payouts Trend</h3>
              <p className="text-xs text-ink-muted">Verified monthly cash flow across authorized groups</p>
            </div>
          </div>
          {data.trends.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-ink-muted">
              No monthly transaction trend data yet.
            </div>
          ) : (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.trends} margin={{ top: 5, right: 16, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5EAE7" />
                  <XAxis dataKey="month" tick={{ fontSize: 12, fill: "#52605A" }} />
                  <YAxis tick={{ fontSize: 12, fill: "#52605A" }} />
                  <Tooltip
                    formatter={(val: number) => formatCurrency(val)}
                    contentStyle={{ borderRadius: 6, borderColor: "#DCE3DF", fontSize: 12 }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Bar dataKey="contributions" name="Contributions" fill="#14532D" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="payouts" name="Payouts" fill="#D97706" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="fc-card p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-ink-primary">Upcoming Payment Dates</h3>
            <Link to="/schedules" className="text-xs font-medium text-forest-700 hover:underline">
              View all
            </Link>
          </div>
          <div className="divide-y divide-borderfc">
            {data.upcoming_schedules.length === 0 ? (
              <p className="text-sm text-ink-muted py-6 text-center">No upcoming schedules.</p>
            ) : (
              data.upcoming_schedules.map((s) => (
                <div key={s.id} className="py-3 flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-ink-primary truncate">{s.title}</p>
                    <p className="text-xs text-ink-muted">{s.group_name} · Due {formatDate(s.due_date)}</p>
                  </div>
                  <div className="text-right shrink-0">
                    <p className="text-sm font-semibold text-ink-primary">{formatCurrency(s.expected_amount, s.currency)}</p>
                    <StatusBadge status={s.status} />
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Recent Contributions Table */}
      <div className="fc-card overflow-hidden">
        <div className="px-5 py-4 border-b border-borderfc flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-ink-primary">Recent Contributions</h3>
            <p className="text-xs text-ink-muted">Latest submitted and verified payments</p>
          </div>
          <Link to="/contributions" className="text-xs font-semibold text-forest-700 hover:underline">
            Manage all →
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="fc-table">
            <thead>
              <tr>
                <th>Reference</th>
                <th>Group</th>
                <th>Member</th>
                <th>Payment Date</th>
                <th>Amount</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_contributions.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-ink-muted">
                    No contributions recorded yet.
                  </td>
                </tr>
              ) : (
                data.recent_contributions.map((c) => (
                  <tr key={c.id} className="hover:bg-forest-50/40">
                    <td className="font-mono text-xs font-medium text-forest-800">{c.reference}</td>
                    <td>{c.group_name}</td>
                    <td>{c.member_name}</td>
                    <td>{formatDate(c.payment_date)}</td>
                    <td className="font-semibold">{formatCurrency(c.amount, c.currency)}</td>
                    <td><StatusBadge status={c.status} /></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
