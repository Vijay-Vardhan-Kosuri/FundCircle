import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, CheckCircle, Send, XCircle, RotateCcw } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDateTime, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { PaginatedResponse, Payout, SavingsGroup, User } from "../../types";

export const PayoutsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState({
    group: "",
    recipient: "",
    amount: "500.00",
    payment_method: "BANK_TRANSFER",
    destination_masked: "****1234",
    reason: "",
  });

  const canRequest = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "TREASURER"]);
  const canProcess = hasRole(user?.role, ["SUPER_ADMIN", "TREASURER"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["payouts", statusFilter, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Payout>>("/payouts/", { params: { status: statusFilter || undefined, page } })).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: createOpen,
  });

  const { data: users } = useQuery({
    queryKey: ["users-select"],
    queryFn: async () => (await api.get<PaginatedResponse<User>>("/users/")).data.results,
    enabled: createOpen,
  });

  const createMut = useMutation({
    mutationFn: () => api.post("/payouts/", form),
    onSuccess: () => {
      showToast("Payout request created. Requires a separate approver (maker-checker).", "success");
      qc.invalidateQueries({ queryKey: ["payouts"] });
      setCreateOpen(false);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const actionMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api.post(`/payouts/${id}/${action}/`),
    onSuccess: (_r, v) => {
      showToast(`Payout ${v.action} completed.`, "success");
      qc.invalidateQueries({ queryKey: ["payouts"] });
      qc.invalidateQueries({ queryKey: ["ledger-entries"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Payout Management</h2>
          <p className="text-sm text-ink-secondary">Maker-checker approval workflow ensures independent verification before funds are disbursed.</p>
        </div>
        {canRequest && (
          <button type="button" className="fc-btn-primary" onClick={() => setCreateOpen(true)}>
            <Plus className="w-4 h-4" /> Request Payout
          </button>
        )}
      </div>

      <div className="fc-card p-4 flex gap-3 items-center">
        <select className="fc-input w-auto" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
          <option value="">All Statuses</option>
          <option value="PENDING_APPROVAL">Pending Approval</option>
          <option value="APPROVED">Approved</option>
          <option value="COMPLETED">Completed</option>
          <option value="REJECTED">Rejected</option>
          <option value="REVERSED">Reversed</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No payout requests" description="Approved auction winners or group disbursements will appear here." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Group</th>
                    <th>Recipient</th>
                    <th>Amount</th>
                    <th>Requested By</th>
                    <th>Approved By</th>
                    <th>Status</th>
                    {canRequest && <th className="text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((p) => (
                    <tr key={p.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-mono text-xs font-semibold text-forest-800">{p.reference}</p>
                        <p className="text-[11px] text-ink-muted">{p.external_reference || formatDateTime(p.created_at)}</p>
                      </td>
                      <td>{p.group_name}</td>
                      <td>{p.recipient_detail?.full_name}</td>
                      <td className="font-semibold">{formatCurrency(p.amount, p.currency)}</td>
                      <td className="text-xs">{p.requested_by_name || "—"}</td>
                      <td className="text-xs">{p.approved_by_name || "—"}</td>
                      <td><StatusBadge status={p.status} /></td>
                      {canRequest && (
                        <td className="text-right">
                          <div className="inline-flex gap-1.5">
                            {p.status === "PENDING_APPROVAL" && (
                              <>
                                <button
                                  type="button"
                                  className="fc-btn-secondary px-2.5 py-1 text-xs"
                                  onClick={() => actionMut.mutate({ id: p.id, action: "approve" })}
                                  title={p.requested_by === user?.id ? "Maker-checker: cannot approve your own request" : "Approve payout"}
                                >
                                  <CheckCircle className="w-3.5 h-3.5 text-forest-700" /> Approve
                                </button>
                                <button
                                  type="button"
                                  className="fc-btn-secondary px-2.5 py-1 text-xs text-red-700"
                                  onClick={() => actionMut.mutate({ id: p.id, action: "reject" })}
                                >
                                  <XCircle className="w-3.5 h-3.5" /> Reject
                                </button>
                              </>
                            )}
                            {p.status === "APPROVED" && canProcess && (
                              <button type="button" className="fc-btn-primary px-2.5 py-1 text-xs" onClick={() => actionMut.mutate({ id: p.id, action: "process" })}>
                                <Send className="w-3.5 h-3.5" /> Disburse
                              </button>
                            )}
                            {p.status === "COMPLETED" && canProcess && (
                              <button type="button" className="fc-btn-secondary px-2.5 py-1 text-xs text-purple-700" onClick={() => actionMut.mutate({ id: p.id, action: "reverse" })}>
                                <RotateCcw className="w-3.5 h-3.5" /> Reverse
                              </button>
                            )}
                          </div>
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination currentPage={data.current_page} totalPages={data.total_pages} totalCount={data.count} onPageChange={setPage} />
          </>
        )}
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Payout Request">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); createMut.mutate(); }}>
          <div>
            <label className="fc-label">Savings Group</label>
            <select className="fc-input" required value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })}>
              <option value="">Select group...</option>
              {groups?.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
            </select>
          </div>
          <div>
            <label className="fc-label">Recipient</label>
            <select className="fc-input" required value={form.recipient} onChange={(e) => setForm({ ...form, recipient: e.target.value })}>
              <option value="">Select recipient...</option>
              {users?.map((u) => <option key={u.id} value={u.id}>{u.full_name} ({u.email})</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Amount</label>
              <input type="number" step="0.01" min="0.01" className="fc-input" required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Destination (masked)</label>
              <input className="fc-input" value={form.destination_masked} onChange={(e) => setForm({ ...form, destination_masked: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Reason / Description</label>
            <textarea className="fc-input" rows={2} required value={form.reason} onChange={(e) => setForm({ ...form, reason: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={createMut.isPending}>Submit Request</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
