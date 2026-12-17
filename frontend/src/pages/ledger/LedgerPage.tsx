import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { RotateCcw, Download, Scale } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDateTime, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination, StatCard } from "../../components/ui/Feedback";
import type { LedgerEntry, PaginatedResponse, SavingsGroup } from "../../types";

export const LedgerPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [direction, setDirection] = useState("");
  const [page, setPage] = useState(1);
  const [reverseTarget, setReverseTarget] = useState<LedgerEntry | null>(null);
  const [reverseReason, setReverseReason] = useState("");
  const [reconOpen, setReconOpen] = useState(false);
  const [reconGroup, setReconGroup] = useState("");

  const canReverse = hasRole(user?.role, ["SUPER_ADMIN", "TREASURER"]);

  const { data: summary } = useQuery({
    queryKey: ["ledger-summary"],
    queryFn: async () => (await api.get<{ total_credits: string; total_debits: string; net_balance: string; entry_count: number }>("/ledger/summary/")).data,
  });

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["ledger-entries", direction, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<LedgerEntry>>("/ledger/entries/", { params: { direction: direction || undefined, page } })).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: reconOpen,
  });

  const reverseMut = useMutation({
    mutationFn: () => api.post(`/ledger/entries/${reverseTarget?.id}/reverse/`, { reason: reverseReason }),
    onSuccess: () => {
      showToast("Immutable reversal entry posted to ledger.", "success");
      qc.invalidateQueries({ queryKey: ["ledger-entries"] });
      qc.invalidateQueries({ queryKey: ["ledger-summary"] });
      setReverseTarget(null);
      setReverseReason("");
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const reconMut = useMutation({
    mutationFn: () => api.post("/ledger/reconciliations/", { group: reconGroup }),
    onSuccess: (res) => {
      showToast(`Reconciliation status: ${res.data.status} (variance ${res.data.variance})`, res.data.status === "MATCHED" ? "success" : "error");
      setReconOpen(false);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const downloadLedger = async (fmt: string) => {
    try {
      const res = await api.get(`/reports/export/ledger/`, { params: { format: fmt }, responseType: "blob" });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement("a");
      a.href = url;
      a.download = `fundcircle-ledger.${fmt}`;
      a.click();
      window.URL.revokeObjectURL(url);
      showToast(`Ledger exported as ${fmt.toUpperCase()}.`, "success");
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Financial Ledger</h2>
          <p className="text-sm text-ink-secondary">Immutable posted entries with opening/closing balances and reversal auditability.</p>
        </div>
        <div className="flex items-center gap-2 flex-wrap">
          {canReverse && (
            <button type="button" className="fc-btn-secondary" onClick={() => setReconOpen(true)}>
              <Scale className="w-4 h-4" /> Reconcile
            </button>
          )}
          <button type="button" className="fc-btn-secondary" onClick={() => downloadLedger("csv")}>
            <Download className="w-4 h-4" /> Export CSV
          </button>
          <button type="button" className="fc-btn-primary" onClick={() => downloadLedger("pdf")}>
            <Download className="w-4 h-4" /> Export PDF
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard label="Total Credits" value={formatCurrency(summary?.total_credits)} icon={<span className="font-bold text-sm">+</span>} accent="forest" />
        <StatCard label="Total Debits" value={formatCurrency(summary?.total_debits)} icon={<span className="font-bold text-sm">−</span>} accent="rose" />
        <StatCard label="Net Balance" value={formatCurrency(summary?.net_balance)} sublabel={`${summary?.entry_count ?? 0} posted entries`} icon={<span className="font-bold text-sm">=</span>} accent="slate" />
      </div>

      <div className="fc-card p-4 flex gap-3 items-center">
        <select className="fc-input w-auto" value={direction} onChange={(e) => { setDirection(e.target.value); setPage(1); }}>
          <option value="">All Directions</option>
          <option value="CREDIT">Credits Only</option>
          <option value="DEBIT">Debits Only</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No ledger entries yet" description="Verify a contribution or process a payout to post immutable ledger entries." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Group</th>
                    <th>Direction</th>
                    <th>Category</th>
                    <th>Amount</th>
                    <th>Opening</th>
                    <th>Closing</th>
                    <th>Posted At</th>
                    {canReverse && <th className="text-right">Action</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((e) => (
                    <tr key={e.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-mono text-xs font-semibold text-forest-800">{e.reference}</p>
                        <p className="text-xs text-ink-muted max-w-xs truncate">{e.description}</p>
                      </td>
                      <td>{e.group_name}</td>
                      <td><StatusBadge status={e.direction} /></td>
                      <td className="text-xs font-medium">{e.category}</td>
                      <td className={`font-semibold ${e.direction === "CREDIT" ? "text-forest-800" : "text-rose-700"}`}>
                        {e.direction === "CREDIT" ? "+" : "−"}{formatCurrency(e.amount)}
                      </td>
                      <td className="text-xs text-ink-secondary">{formatCurrency(e.opening_balance)}</td>
                      <td className="text-xs font-semibold">{formatCurrency(e.closing_balance)}</td>
                      <td className="text-xs whitespace-nowrap">{formatDateTime(e.created_at)}</td>
                      {canReverse && (
                        <td className="text-right">
                          {!e.is_reversal && !e.has_reversal ? (
                            <button type="button" className="fc-btn-secondary px-2 py-1 text-xs" onClick={() => setReverseTarget(e)}>
                              <RotateCcw className="w-3.5 h-3.5" /> Reverse
                            </button>
                          ) : (
                            <span className="text-xs text-ink-muted">{e.is_reversal ? "Reversal" : "Reversed"}</span>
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

      <Modal open={Boolean(reverseTarget)} onClose={() => setReverseTarget(null)} title={`Reverse Ledger Entry — ${reverseTarget?.reference}`}>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); reverseMut.mutate(); }}>
          <p className="text-sm text-ink-secondary">
            Posted entries are immutable. Submitting this creates an equal and opposite reversal entry preserving the complete history.
          </p>
          <div>
            <label className="fc-label">Reason for Reversal</label>
            <textarea className="fc-input" rows={3} required value={reverseReason} onChange={(e) => setReverseReason(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setReverseTarget(null)}>Cancel</button>
            <button type="submit" className="fc-btn-danger" disabled={reverseMut.isPending}>Post Reversal Entry</button>
          </div>
        </form>
      </Modal>

      <Modal open={reconOpen} onClose={() => setReconOpen(false)} title="Run Ledger Reconciliation">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); reconMut.mutate(); }}>
          <div>
            <label className="fc-label">Savings Group</label>
            <select className="fc-input" required value={reconGroup} onChange={(e) => setReconGroup(e.target.value)}>
              <option value="">Select group...</option>
              {groups?.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setReconOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={reconMut.isPending}>Run Check</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
