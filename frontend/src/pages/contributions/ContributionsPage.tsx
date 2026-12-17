import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, CheckCircle, XCircle } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDate, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { Contribution, PaginatedResponse, SavingsGroup } from "../../types";

export const ContributionsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [submitOpen, setSubmitOpen] = useState(false);
  const [rejectItem, setRejectItem] = useState<Contribution | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [form, setForm] = useState({
    group: "",
    amount: "500.00",
    payment_reference: "",
    payment_method: "BANK_TRANSFER",
    payment_date: new Date().toISOString().slice(0, 10),
    proof_note: "",
  });

  const canVerify = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "TREASURER", "GROUP_MANAGER"]);
  const canSubmit = user?.role !== "AUDITOR";

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["contributions", search, statusFilter, page],
    queryFn: async () =>
      (
        await api.get<PaginatedResponse<Contribution>>("/contributions/", {
          params: { search, status: statusFilter || undefined, page },
        })
      ).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: submitOpen,
  });

  const submitMut = useMutation({
    mutationFn: () =>
      api.post("/contributions/", {
        ...form,
        idempotency_key: `ui-${form.payment_reference}-${Date.now()}`,
      }),
    onSuccess: () => {
      showToast("Contribution submitted for treasurer verification.", "success");
      qc.invalidateQueries({ queryKey: ["contributions"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
      setSubmitOpen(false);
      setForm({ group: "", amount: "500.00", payment_reference: "", payment_method: "BANK_TRANSFER", payment_date: new Date().toISOString().slice(0, 10), proof_note: "" });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const verifyMut = useMutation({
    mutationFn: (id: string) => api.post(`/contributions/${id}/verify/`),
    onSuccess: () => {
      showToast("Contribution verified and posted to ledger!", "success");
      qc.invalidateQueries({ queryKey: ["contributions"] });
      qc.invalidateQueries({ queryKey: ["ledger-entries"] });
      qc.invalidateQueries({ queryKey: ["dashboard-summary"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const rejectMut = useMutation({
    mutationFn: () => api.post(`/contributions/${rejectItem?.id}/reject/`, { reason: rejectReason }),
    onSuccess: () => {
      showToast("Contribution rejected. Ledger was not modified.", "info");
      qc.invalidateQueries({ queryKey: ["contributions"] });
      setRejectItem(null);
      setRejectReason("");
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Contributions</h2>
          <p className="text-sm text-ink-secondary">Submit payment references, verify transfers, and issue contribution receipts.</p>
        </div>
        {canSubmit && (
          <button type="button" className="fc-btn-primary" onClick={() => setSubmitOpen(true)}>
            <Plus className="w-4 h-4" /> Submit Contribution
          </button>
        )}
      </div>

      <div className="fc-card p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            className="fc-input pl-9"
            placeholder="Search reference, payment ref, member..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
        <select className="fc-input w-auto" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
          <option value="">All Statuses</option>
          <option value="PENDING">Pending Verification</option>
          <option value="VERIFIED">Verified</option>
          <option value="REJECTED">Rejected</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No contributions found" description="Submit a contribution payment reference to begin tracking." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Group</th>
                    <th>Member</th>
                    <th>Amount</th>
                    <th>Method</th>
                    <th>Date</th>
                    <th>Status</th>
                    <th>Receipt</th>
                    {canVerify && <th className="text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((c) => (
                    <tr key={c.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-mono text-xs font-semibold text-forest-800">{c.reference}</p>
                        <p className="text-[11px] font-mono text-ink-muted">{c.payment_reference}</p>
                      </td>
                      <td>{c.group_name}</td>
                      <td>{c.member_detail?.full_name}</td>
                      <td className="font-semibold">{formatCurrency(c.amount, c.currency)}</td>
                      <td className="text-xs">{c.payment_method.replace(/_/g, " ")}</td>
                      <td>{formatDate(c.payment_date)}</td>
                      <td><StatusBadge status={c.status} /></td>
                      <td className="font-mono text-xs text-ink-secondary">{c.receipt?.receipt_number || "—"}</td>
                      {canVerify && (
                        <td className="text-right">
                          {c.status === "PENDING" ? (
                            <div className="inline-flex gap-1.5">
                              <button
                                type="button"
                                className="fc-btn-secondary px-2.5 py-1 text-xs"
                                onClick={() => verifyMut.mutate(c.id)}
                                disabled={verifyMut.isPending}
                              >
                                <CheckCircle className="w-3.5 h-3.5 text-forest-700" /> Verify
                              </button>
                              <button
                                type="button"
                                className="fc-btn-secondary px-2.5 py-1 text-xs text-red-700"
                                onClick={() => setRejectItem(c)}
                              >
                                <XCircle className="w-3.5 h-3.5" /> Reject
                              </button>
                            </div>
                          ) : (
                            <span className="text-xs text-ink-muted">{c.verified_by_name || "Processed"}</span>
                          )}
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

      <Modal open={submitOpen} onClose={() => setSubmitOpen(false)} title="Submit Contribution">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); submitMut.mutate(); }}>
          <div>
            <label className="fc-label">Savings Group</label>
            <select className="fc-input" required value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })}>
              <option value="">Select savings group...</option>
              {groups?.map((g) => <option key={g.id} value={g.id}>{g.name} ({formatCurrency(g.contribution_amount, g.currency)})</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Amount</label>
              <input type="number" step="0.01" min="0.01" className="fc-input" required value={form.amount} onChange={(e) => setForm({ ...form, amount: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Payment Date</label>
              <input type="date" className="fc-input" required value={form.payment_date} onChange={(e) => setForm({ ...form, payment_date: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Payment Method</label>
              <select className="fc-input" value={form.payment_method} onChange={(e) => setForm({ ...form, payment_method: e.target.value })}>
                <option value="BANK_TRANSFER">Bank Transfer</option>
                <option value="UPI">UPI / Instant Transfer</option>
                <option value="MOBILE_MONEY">Mobile Money</option>
                <option value="CARD">Card</option>
                <option value="CASH">Cash</option>
                <option value="CHEQUE">Cheque</option>
              </select>
            </div>
            <div>
              <label className="fc-label">Payment Reference</label>
              <input className="fc-input font-mono text-xs" required placeholder="e.g. BNK-2026-9941" value={form.payment_reference} onChange={(e) => setForm({ ...form, payment_reference: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Proof / Notes</label>
            <textarea className="fc-input" rows={2} value={form.proof_note} onChange={(e) => setForm({ ...form, proof_note: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setSubmitOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={submitMut.isPending}>
              {submitMut.isPending ? "Submitting..." : "Submit Payment"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(rejectItem)} onClose={() => setRejectItem(null)} title={`Reject Contribution — ${rejectItem?.reference}`}>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); rejectMut.mutate(); }}>
          <div>
            <label className="fc-label">Rejection Reason</label>
            <textarea className="fc-input" rows={3} required placeholder="Explain why this payment reference cannot be verified..." value={rejectReason} onChange={(e) => setRejectReason(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setRejectItem(null)}>Cancel</button>
            <button type="submit" className="fc-btn-danger" disabled={rejectMut.isPending}>Confirm Reject</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
