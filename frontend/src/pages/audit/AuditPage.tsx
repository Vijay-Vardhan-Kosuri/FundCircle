import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ShieldCheck, Search } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useToast } from "../../contexts/ToastContext";
import { formatDateTime } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { AuditLog, PaginatedResponse } from "../../types";

export const AuditPage: React.FC = () => {
  const { showToast } = useToast();
  const [search, setSearch] = useState("");
  const [action, setAction] = useState("");
  const [page, setPage] = useState(1);
  const [verifying, setVerifying] = useState(false);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["audit-logs", search, action, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<AuditLog>>("/audit/logs/", { params: { search, action: action || undefined, page } })).data,
  });

  const handleVerifyChain = async () => {
    setVerifying(true);
    try {
      const res = await api.get<{ checked: number; valid: boolean; broken_entries: unknown[] }>("/audit/verify-chain/");
      if (res.data.valid) {
        showToast(`Audit hash chain verified! ${res.data.checked} entries intact.`, "success");
      } else {
        showToast(`Tamper alert: ${res.data.broken_entries.length} broken entries detected!`, "error");
      }
    } catch (err) {
      showToast(extractErrorMessage(err), "error");
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Audit & Compliance Logs</h2>
          <p className="text-sm text-ink-secondary">Tamper-evident SHA-256 hash-chained records of logins, role changes, and financial operations.</p>
        </div>
        <button type="button" className="fc-btn-primary" onClick={handleVerifyChain} disabled={verifying}>
          <ShieldCheck className="w-4 h-4" /> {verifying ? "Verifying..." : "Verify Hash Chain"}
        </button>
      </div>

      <div className="fc-card p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input className="fc-input pl-9" placeholder="Search actor, reference, description..." value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
        </div>
        <select className="fc-input w-auto" value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }}>
          <option value="">All Actions</option>
          <option value="LOGIN">Login</option>
          <option value="CREATE">Create</option>
          <option value="VERIFY">Verify</option>
          <option value="REJECT">Reject</option>
          <option value="APPROVE">Approve</option>
          <option value="REVERSE">Reverse</option>
          <option value="ROLE_CHANGE">Role Change</option>
          <option value="PAYOUT">Payout</option>
          <option value="EXPORT">Export</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No audit logs found" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Action</th>
                    <th>Entity</th>
                    <th>Actor</th>
                    <th>Description</th>
                    <th>Hash</th>
                    <th>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((l) => (
                    <tr key={l.id} className="hover:bg-forest-50/40">
                      <td><StatusBadge status={l.action} /></td>
                      <td className="text-xs font-medium">{l.entity_type}</td>
                      <td>
                        <p className="text-xs font-semibold">{l.actor_name}</p>
                        <p className="text-[11px] text-ink-muted">{l.actor_role || "SYSTEM"}</p>
                      </td>
                      <td className="text-xs max-w-md">{l.description}</td>
                      <td className="font-mono text-[10px] text-ink-muted">{l.entry_hash.slice(0, 12)}…</td>
                      <td className="text-xs whitespace-nowrap">{formatDateTime(l.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination currentPage={data.current_page} totalPages={data.total_pages} totalCount={data.count} onPageChange={setPage} />
          </>
        )}
      </div>
    </div>
  );
};
