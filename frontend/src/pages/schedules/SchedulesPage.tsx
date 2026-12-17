import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { CalendarPlus } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDate, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { PaginatedResponse, PaymentSchedule, SavingsGroup } from "../../types";

export const SchedulesPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [genOpen, setGenOpen] = useState(false);
  const [genForm, setGenForm] = useState({ group: "", cycles: 6, start_date: new Date().toISOString().slice(0, 10) });

  const canManage = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "TREASURER"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["schedules", statusFilter, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<PaymentSchedule>>("/schedules/", { params: { status: statusFilter || undefined, page } })).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: genOpen,
  });

  const genMut = useMutation({
    mutationFn: () => api.post("/schedules/generate/", genForm),
    onSuccess: (res) => {
      showToast(`Generated ${res.data.created_count} recurring schedules.`, "success");
      qc.invalidateQueries({ queryKey: ["schedules"] });
      setGenOpen(false);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Payment Schedules</h2>
          <p className="text-sm text-ink-secondary">Recurring contribution due dates, grace periods, and overdue tracking.</p>
        </div>
        {canManage && (
          <button type="button" className="fc-btn-primary" onClick={() => setGenOpen(true)}>
            <CalendarPlus className="w-4 h-4" /> Generate Recurring Schedules
          </button>
        )}
      </div>

      <div className="fc-card p-4 flex gap-3 items-center">
        <select className="fc-input w-auto" value={statusFilter} onChange={(e) => { setStatusFilter(e.target.value); setPage(1); }}>
          <option value="">All Statuses</option>
          <option value="UPCOMING">Upcoming</option>
          <option value="DUE">Due</option>
          <option value="OVERDUE">Overdue</option>
          <option value="COMPLETED">Completed</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No payment schedules found" description="Generate recurring schedules for a savings group to track deadlines." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Cycle</th>
                    <th>Schedule Title</th>
                    <th>Group</th>
                    <th>Due Date</th>
                    <th>Grace End</th>
                    <th>Expected Amount</th>
                    <th>Verified Payments</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((s) => (
                    <tr key={s.id} className="hover:bg-forest-50/40">
                      <td className="font-mono font-semibold">#{s.cycle_number}</td>
                      <td className="font-medium">{s.title}</td>
                      <td>{s.group_name}</td>
                      <td>{formatDate(s.due_date)}</td>
                      <td>{formatDate(s.grace_end_date)}</td>
                      <td className="font-semibold">{formatCurrency(s.expected_amount)}</td>
                      <td>{s.contributions_count}</td>
                      <td><StatusBadge status={s.status} /></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination currentPage={data.current_page} totalPages={data.total_pages} totalCount={data.count} onPageChange={setPage} />
          </>
        )}
      </div>

      <Modal open={genOpen} onClose={() => setGenOpen(false)} title="Generate Recurring Payment Schedules">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); genMut.mutate(); }}>
          <div>
            <label className="fc-label">Savings Group</label>
            <select className="fc-input" required value={genForm.group} onChange={(e) => setGenForm({ ...genForm, group: e.target.value })}>
              <option value="">Select group...</option>
              {groups?.map((g) => <option key={g.id} value={g.id}>{g.name} ({g.frequency})</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Start Date</label>
              <input type="date" className="fc-input" required value={genForm.start_date} onChange={(e) => setGenForm({ ...genForm, start_date: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Number of Cycles</label>
              <input type="number" min={1} max={24} className="fc-input" required value={genForm.cycles} onChange={(e) => setGenForm({ ...genForm, cycles: Number(e.target.value) })} />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setGenOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={genMut.isPending}>Generate</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
