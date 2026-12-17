import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, MessageSquare, CheckCircle } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatDateTime, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState } from "../../components/ui/Feedback";
import type { Dispute, PaginatedResponse, SavingsGroup } from "../../types";

export const DisputesPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [selected, setSelected] = useState<Dispute | null>(null);
  const [commentMsg, setCommentMsg] = useState("");
  const [resolutionNotes, setResolutionNotes] = useState("");
  const [form, setForm] = useState({
    group: "",
    category: "PAYMENT",
    priority: "MEDIUM",
    subject: "",
    description: "",
    transaction_reference: "",
  });

  const canResolve = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "TREASURER"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["disputes"],
    queryFn: async () => (await api.get<PaginatedResponse<Dispute>>("/disputes/")).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: createOpen,
  });

  const createMut = useMutation({
    mutationFn: () => api.post("/disputes/", { ...form, group: form.group || null }),
    onSuccess: () => {
      showToast("Dispute ticket raised.", "success");
      qc.invalidateQueries({ queryKey: ["disputes"] });
      setCreateOpen(false);
      setForm({ group: "", category: "PAYMENT", priority: "MEDIUM", subject: "", description: "", transaction_reference: "" });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const commentMut = useMutation({
    mutationFn: () => api.post(`/disputes/${selected?.id}/comments/`, { message: commentMsg }),
    onSuccess: () => {
      showToast("Response posted.", "success");
      setCommentMsg("");
      qc.invalidateQueries({ queryKey: ["disputes"] });
      setSelected(null);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const resolveMut = useMutation({
    mutationFn: () => api.post(`/disputes/${selected?.id}/resolve/`, { status: "RESOLVED", resolution_notes: resolutionNotes }),
    onSuccess: () => {
      showToast("Dispute marked as resolved.", "success");
      qc.invalidateQueries({ queryKey: ["disputes"] });
      setSelected(null);
      setResolutionNotes("");
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Disputes & Support</h2>
          <p className="text-sm text-ink-secondary">Track payment verification issues, auction questions, and escalations.</p>
        </div>
        <button type="button" className="fc-btn-primary" onClick={() => setCreateOpen(true)}>
          <Plus className="w-4 h-4" /> Raise Dispute
        </button>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No disputes recorded" description="Everything looks clear. Raise a ticket if you spot a discrepancy." />
        ) : (
          <div className="overflow-x-auto">
            <table className="fc-table">
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Subject</th>
                  <th>Category</th>
                  <th>Priority</th>
                  <th>Raised By</th>
                  <th>Status</th>
                  <th className="text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                {data.results.map((d) => (
                  <tr key={d.id} className="hover:bg-forest-50/40">
                    <td className="font-mono text-xs font-semibold text-forest-800">{d.reference}</td>
                    <td>
                      <p className="font-medium text-ink-primary">{d.subject}</p>
                      <p className="text-xs text-ink-muted">{d.group_name || "General"} · {d.transaction_reference || "No ref"}</p>
                    </td>
                    <td className="text-xs">{d.category}</td>
                    <td><StatusBadge status={d.priority} /></td>
                    <td className="text-xs">{d.raised_by_detail?.full_name}</td>
                    <td><StatusBadge status={d.status} /></td>
                    <td className="text-right">
                      <button type="button" className="fc-btn-secondary px-2.5 py-1 text-xs" onClick={() => setSelected(d)}>
                        <MessageSquare className="w-3.5 h-3.5" /> Review
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Raise a Dispute">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); createMut.mutate(); }}>
          <div>
            <label className="fc-label">Subject</label>
            <input className="fc-input" required value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Category</label>
              <select className="fc-input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                <option value="PAYMENT">Payment Verification</option>
                <option value="CONTRIBUTION">Contribution</option>
                <option value="AUCTION">Auction</option>
                <option value="PAYOUT">Payout</option>
                <option value="MEMBERSHIP">Membership</option>
                <option value="OTHER">Other</option>
              </select>
            </div>
            <div>
              <label className="fc-label">Priority</label>
              <select className="fc-input" value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="URGENT">Urgent</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Group (optional)</label>
              <select className="fc-input" value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })}>
                <option value="">General</option>
                {groups?.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
              </select>
            </div>
            <div>
              <label className="fc-label">Transaction Ref</label>
              <input className="fc-input font-mono text-xs" value={form.transaction_reference} onChange={(e) => setForm({ ...form, transaction_reference: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Description</label>
            <textarea className="fc-input" rows={3} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={createMut.isPending}>Submit Dispute</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(selected)} onClose={() => setSelected(null)} title={`Dispute ${selected?.reference}`} maxWidth="max-w-xl">
        {selected && (
          <div className="space-y-4">
            <div className="p-3 rounded-md bg-forest-50 border border-borderfc">
              <p className="text-sm font-semibold">{selected.subject}</p>
              <p className="text-sm text-ink-secondary mt-1">{selected.description}</p>
              <p className="text-xs text-ink-muted mt-2">Raised by {selected.raised_by_detail?.full_name} · {formatDateTime(selected.created_at)}</p>
            </div>

            <div className="space-y-2 max-h-48 overflow-y-auto">
              {selected.comments.map((c) => (
                <div key={c.id} className="p-3 rounded border border-borderfc bg-white text-sm">
                  <div className="flex justify-between text-xs text-ink-muted mb-1">
                    <span className="font-semibold text-ink-primary">{c.author_detail?.full_name}</span>
                    <span>{formatDateTime(c.created_at)}</span>
                  </div>
                  <p>{c.message}</p>
                </div>
              ))}
            </div>

            <form className="space-y-2" onSubmit={(e) => { e.preventDefault(); commentMut.mutate(); }}>
              <label className="fc-label">Add Response</label>
              <textarea className="fc-input" rows={2} required value={commentMsg} onChange={(e) => setCommentMsg(e.target.value)} />
              <button type="submit" className="fc-btn-secondary text-xs" disabled={commentMut.isPending}>Post Reply</button>
            </form>

            {canResolve && selected.status !== "RESOLVED" && (
              <div className="pt-3 border-t border-borderfc space-y-2">
                <label className="fc-label">Resolution Notes</label>
                <input className="fc-input" placeholder="Summarize resolution..." value={resolutionNotes} onChange={(e) => setResolutionNotes(e.target.value)} />
                <button type="button" className="fc-btn-primary text-xs" onClick={() => resolveMut.mutate()}>
                  <CheckCircle className="w-3.5 h-3.5" /> Mark Resolved
                </button>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};
