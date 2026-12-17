import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, CalendarClock, Megaphone } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDate, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { Organization, PaginatedResponse, SavingsGroup } from "../../types";

export const GroupsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const [announceGroup, setAnnounceGroup] = useState<SavingsGroup | null>(null);
  const [announceForm, setAnnounceForm] = useState({ title: "", content: "", is_pinned: false });
  const [form, setForm] = useState({
    name: "",
    organization: "",
    category: "ROTATING",
    frequency: "MONTHLY",
    contribution_amount: "500.00",
    currency: "USD",
    max_members: 20,
    grace_period_days: 5,
    auction_enabled: true,
    reverse_auction: true,
    start_date: new Date().toISOString().slice(0, 10),
    description: "",
  });

  const canManage = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["groups", search, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<SavingsGroup>>("/groups/", { params: { search, page } })).data,
  });

  const { data: orgs } = useQuery({
    queryKey: ["organizations-select"],
    queryFn: async () => (await api.get<PaginatedResponse<Organization>>("/organizations/")).data.results,
    enabled: createOpen,
  });

  const createMut = useMutation({
    mutationFn: () =>
      api.post("/groups/", {
        ...form,
        organization: form.organization || null,
      }),
    onSuccess: () => {
      showToast("Savings group created successfully.", "success");
      qc.invalidateQueries({ queryKey: ["groups"] });
      setCreateOpen(false);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const genSchedMut = useMutation({
    mutationFn: (groupId: string) => api.post("/schedules/generate/", { group: groupId, cycles: 6 }),
    onSuccess: (res) => {
      showToast(`Generated ${res.data.created_count} payment schedules.`, "success");
      qc.invalidateQueries({ queryKey: ["schedules"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const announceMut = useMutation({
    mutationFn: () => api.post(`/groups/${announceGroup?.id}/announcements/`, announceForm),
    onSuccess: () => {
      showToast("Announcement posted to group.", "success");
      setAnnounceGroup(null);
      setAnnounceForm({ title: "", content: "", is_pinned: false });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Savings Groups</h2>
          <p className="text-sm text-ink-secondary">Configure rotating pools, contribution schedules, and auction rules.</p>
        </div>
        {canManage && (
          <button type="button" className="fc-btn-primary" onClick={() => setCreateOpen(true)}>
            <Plus className="w-4 h-4" /> Create Savings Group
          </button>
        )}
      </div>

      <div className="fc-card p-4">
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            className="fc-input pl-9"
            placeholder="Search by group name or code..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No savings groups yet" description="Create a savings group to invite members and collect contributions." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Group</th>
                    <th>Category / Frequency</th>
                    <th>Contribution</th>
                    <th>Total Collected</th>
                    <th>Members</th>
                    <th>Start Date</th>
                    <th>Status</th>
                    {canManage && <th className="text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((g) => (
                    <tr key={g.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-semibold text-ink-primary">{g.name}</p>
                        <p className="text-xs font-mono text-ink-muted">{g.code} {g.organization_name ? `· ${g.organization_name}` : ""}</p>
                      </td>
                      <td className="text-xs">
                        <span className="font-medium">{g.category.replace(/_/g, " ")}</span>
                        <br />
                        <span className="text-ink-muted">{g.frequency}</span>
                      </td>
                      <td className="font-medium">{formatCurrency(g.contribution_amount, g.currency)}</td>
                      <td className="font-semibold text-forest-800">{formatCurrency(g.total_collected, g.currency)}</td>
                      <td>{g.member_count} / {g.max_members}</td>
                      <td>{formatDate(g.start_date)}</td>
                      <td><StatusBadge status={g.status} /></td>
                      {canManage && (
                        <td className="text-right">
                          <div className="inline-flex gap-1.5">
                            <button
                              type="button"
                              className="fc-btn-secondary px-2.5 py-1 text-xs"
                              onClick={() => genSchedMut.mutate(g.id)}
                              title="Generate 6 recurring schedules"
                            >
                              <CalendarClock className="w-3.5 h-3.5" /> Schedules
                            </button>
                            <button
                              type="button"
                              className="fc-btn-secondary px-2.5 py-1 text-xs"
                              onClick={() => setAnnounceGroup(g)}
                            >
                              <Megaphone className="w-3.5 h-3.5" /> Announce
                            </button>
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

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Savings Group">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); createMut.mutate(); }}>
          <div>
            <label className="fc-label">Group Name</label>
            <input className="fc-input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div>
            <label className="fc-label">Organization (optional)</label>
            <select className="fc-input" value={form.organization} onChange={(e) => setForm({ ...form, organization: e.target.value })}>
              <option value="">— Standalone Group —</option>
              {orgs?.map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Category</label>
              <select className="fc-input" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                <option value="ROTATING">Rotating Savings (ROSCA)</option>
                <option value="AUCTION">Auction-Based Chit Fund</option>
                <option value="FIXED_GOAL">Fixed Goal Savings</option>
                <option value="EMERGENCY">Emergency Mutual Fund</option>
                <option value="INVESTMENT">Collective Investment</option>
              </select>
            </div>
            <div>
              <label className="fc-label">Frequency</label>
              <select className="fc-input" value={form.frequency} onChange={(e) => setForm({ ...form, frequency: e.target.value })}>
                <option value="WEEKLY">Weekly</option>
                <option value="BIWEEKLY">Bi-Weekly</option>
                <option value="MONTHLY">Monthly</option>
                <option value="QUARTERLY">Quarterly</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="fc-label">Amount</label>
              <input type="number" step="0.01" min="1" className="fc-input" required value={form.contribution_amount} onChange={(e) => setForm({ ...form, contribution_amount: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Max Members</label>
              <input type="number" min="2" className="fc-input" value={form.max_members} onChange={(e) => setForm({ ...form, max_members: Number(e.target.value) })} />
            </div>
            <div>
              <label className="fc-label">Start Date</label>
              <input type="date" className="fc-input" required value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} />
            </div>
          </div>
          <div className="flex items-center gap-5 text-sm">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.auction_enabled} onChange={(e) => setForm({ ...form, auction_enabled: e.target.checked })} />
              Enable Auctions
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.reverse_auction} onChange={(e) => setForm({ ...form, reverse_auction: e.target.checked })} />
              Reverse Bidding
            </label>
          </div>
          <div>
            <label className="fc-label">Description</label>
            <textarea className="fc-input" rows={2} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={createMut.isPending}>
              {createMut.isPending ? "Creating..." : "Create Group"}
            </button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(announceGroup)} onClose={() => setAnnounceGroup(null)} title={`Post Announcement — ${announceGroup?.name}`}>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); announceMut.mutate(); }}>
          <div>
            <label className="fc-label">Title</label>
            <input className="fc-input" required value={announceForm.title} onChange={(e) => setAnnounceForm({ ...announceForm, title: e.target.value })} />
          </div>
          <div>
            <label className="fc-label">Message</label>
            <textarea className="fc-input" rows={4} required value={announceForm.content} onChange={(e) => setAnnounceForm({ ...announceForm, content: e.target.value })} />
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={announceForm.is_pinned} onChange={(e) => setAnnounceForm({ ...announceForm, is_pinned: e.target.checked })} />
            Pin announcement to top
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setAnnounceGroup(null)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={announceMut.isPending}>Post Announcement</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
