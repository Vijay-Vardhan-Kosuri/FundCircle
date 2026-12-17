import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Gavel, CheckCircle, XCircle, Play } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDateTime, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState } from "../../components/ui/Feedback";
import type { Auction, Bid, PaginatedResponse, SavingsGroup } from "../../types";

export const AuctionsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [createOpen, setCreateOpen] = useState(false);
  const [bidAuction, setBidAuction] = useState<Auction | null>(null);
  const [bidAmount, setBidAmount] = useState("");
  const [bidNotes, setBidNotes] = useState("");
  const [form, setForm] = useState({
    group: "",
    title: "",
    auction_type: "REVERSE",
    pool_amount: "2500.00",
    min_bid: "1800.00",
    max_bid: "2500.00",
    bid_increment: "25.00",
    start_time: new Date().toISOString().slice(0, 16),
    end_time: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 16),
    rules: "",
  });

  const canManage = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "AUCTION_MANAGER"]);
  const canApprove = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER"]);
  const canBid = user?.role !== "AUDITOR";

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["auctions"],
    queryFn: async () => (await api.get<PaginatedResponse<Auction>>("/auctions/")).data,
  });

  const { data: groups } = useQuery({
    queryKey: ["groups-select"],
    queryFn: async () => (await api.get<PaginatedResponse<SavingsGroup>>("/groups/")).data.results,
    enabled: createOpen,
  });

  const { data: bids } = useQuery({
    queryKey: ["auction-bids", bidAuction?.id],
    queryFn: async () => (await api.get<PaginatedResponse<Bid>>(`/auctions/${bidAuction?.id}/bids/`)).data.results,
    enabled: Boolean(bidAuction),
  });

  const createMut = useMutation({
    mutationFn: () => api.post("/auctions/", form),
    onSuccess: () => {
      showToast("Auction event created.", "success");
      qc.invalidateQueries({ queryKey: ["auctions"] });
      setCreateOpen(false);
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const auctionActionMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api.post(`/auctions/${id}/${action}/`),
    onSuccess: (_r, v) => {
      showToast(`Auction action '${v.action}' completed.`, "success");
      qc.invalidateQueries({ queryKey: ["auctions"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const placeBidMut = useMutation({
    mutationFn: () => api.post(`/auctions/${bidAuction?.id}/bids/`, { amount: bidAmount, notes: bidNotes }),
    onSuccess: () => {
      showToast("Bid submitted successfully!", "success");
      qc.invalidateQueries({ queryKey: ["auction-bids", bidAuction?.id] });
      qc.invalidateQueries({ queryKey: ["auctions"] });
      setBidAmount("");
      setBidNotes("");
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Auctions & Bidding</h2>
          <p className="text-sm text-ink-secondary">Configurable forward and reverse savings pool auctions with transparent bid history.</p>
        </div>
        {canManage && (
          <button type="button" className="fc-btn-primary" onClick={() => setCreateOpen(true)}>
            <Plus className="w-4 h-4" /> Create Auction
          </button>
        )}
      </div>

      {isLoading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} />
      ) : !data?.results.length ? (
        <div className="fc-card"><EmptyState title="No auctions found" description="Create an auction event for an eligible savings group." /></div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {data.results.map((a) => (
            <div key={a.id} className="fc-card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-mono text-xs text-forest-800 font-semibold">{a.reference}</p>
                    <h3 className="text-base font-bold text-ink-primary mt-0.5">{a.title}</h3>
                    <p className="text-xs text-ink-muted">{a.group_name} · {a.auction_type} BIDDING</p>
                  </div>
                  <StatusBadge status={a.status} />
                </div>

                <div className="grid grid-cols-3 gap-2 mt-4 p-3 rounded-md bg-forest-50 border border-borderfc text-center">
                  <div>
                    <p className="text-[11px] uppercase text-ink-muted">Pool Amount</p>
                    <p className="text-sm font-bold text-ink-primary">{formatCurrency(a.pool_amount)}</p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase text-ink-muted">Lowest Bid</p>
                    <p className="text-sm font-bold text-forest-800">{a.lowest_bid ? formatCurrency(a.lowest_bid) : "—"}</p>
                  </div>
                  <div>
                    <p className="text-[11px] uppercase text-ink-muted">Bids</p>
                    <p className="text-sm font-bold text-ink-primary">{a.bid_count}</p>
                  </div>
                </div>

                <p className="text-xs text-ink-secondary mt-3">
                  Window: {formatDateTime(a.start_time)} → {formatDateTime(a.end_time)}
                </p>
                {a.result && (
                  <div className="mt-3 p-3 rounded-md bg-amberfc-50 border border-amber-200 text-xs">
                    <p className="font-semibold text-amberfc-700">
                      Winner: {a.result.winner_detail?.full_name} — Payout {formatCurrency(a.result.payout_amount)} ({a.result.approval_status})
                    </p>
                  </div>
                )}
              </div>

              <div className="flex flex-wrap gap-2 pt-3 border-t border-borderfc">
                <button
                  type="button"
                  className="fc-btn-primary text-xs px-3 py-1.5"
                  onClick={() => {
                    setBidAuction(a);
                    setBidAmount(a.min_bid);
                  }}
                >
                  <Gavel className="w-3.5 h-3.5" /> {a.status === "OPEN" && canBid ? "View Bids / Place Bid" : "View Bids"}
                </button>
                {canManage && a.status === "DRAFT" && (
                  <button type="button" className="fc-btn-secondary text-xs px-3 py-1.5" onClick={() => auctionActionMut.mutate({ id: a.id, action: "publish" })}>
                    <Play className="w-3.5 h-3.5" /> Publish
                  </button>
                )}
                {canManage && a.status === "OPEN" && a.bid_count > 0 && (
                  <button type="button" className="fc-btn-secondary text-xs px-3 py-1.5" onClick={() => auctionActionMut.mutate({ id: a.id, action: "close" })}>
                    <CheckCircle className="w-3.5 h-3.5 text-forest-700" /> Close & Pick Winner
                  </button>
                )}
                {canApprove && a.status === "PENDING_APPROVAL" && (
                  <button type="button" className="fc-btn-primary text-xs px-3 py-1.5" onClick={() => auctionActionMut.mutate({ id: a.id, action: "approve-result" })}>
                    <CheckCircle className="w-3.5 h-3.5" /> Approve Result
                  </button>
                )}
                {canManage && ["DRAFT", "OPEN"].includes(a.status) && (
                  <button type="button" className="fc-btn-secondary text-xs px-3 py-1.5 text-red-700" onClick={() => auctionActionMut.mutate({ id: a.id, action: "cancel" })}>
                    <XCircle className="w-3.5 h-3.5" /> Cancel
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Create Auction Event">
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); createMut.mutate(); }}>
          <div>
            <label className="fc-label">Savings Group</label>
            <select className="fc-input" required value={form.group} onChange={(e) => setForm({ ...form, group: e.target.value })}>
              <option value="">Select group...</option>
              {groups?.map((g) => <option key={g.id} value={g.id}>{g.name}</option>)}
            </select>
          </div>
          <div>
            <label className="fc-label">Auction Title</label>
            <input className="fc-input" required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Auction Type</label>
              <select className="fc-input" value={form.auction_type} onChange={(e) => setForm({ ...form, auction_type: e.target.value })}>
                <option value="REVERSE">Reverse (Lowest Payout Wins)</option>
                <option value="FORWARD">Forward (Highest Discount Wins)</option>
              </select>
            </div>
            <div>
              <label className="fc-label">Pool Amount</label>
              <input type="number" step="0.01" className="fc-input" required value={form.pool_amount} onChange={(e) => setForm({ ...form, pool_amount: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Min Bid</label>
              <input type="number" step="0.01" className="fc-input" required value={form.min_bid} onChange={(e) => setForm({ ...form, min_bid: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Max Bid</label>
              <input type="number" step="0.01" className="fc-input" value={form.max_bid} onChange={(e) => setForm({ ...form, max_bid: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Start Time</label>
              <input type="datetime-local" className="fc-input" required value={form.start_time} onChange={(e) => setForm({ ...form, start_time: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">End Time</label>
              <input type="datetime-local" className="fc-input" required value={form.end_time} onChange={(e) => setForm({ ...form, end_time: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Rules</label>
            <textarea className="fc-input" rows={2} value={form.rules} onChange={(e) => setForm({ ...form, rules: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={createMut.isPending}>Create Auction</button>
          </div>
        </form>
      </Modal>

      <Modal open={Boolean(bidAuction)} onClose={() => setBidAuction(null)} title={`Bids — ${bidAuction?.title}`} maxWidth="max-w-xl">
        <div className="space-y-4">
          {bidAuction?.status === "OPEN" && canBid && (
            <form className="p-4 rounded-md bg-forest-50 border border-borderfc space-y-3" onSubmit={(e) => { e.preventDefault(); placeBidMut.mutate(); }}>
              <p className="text-xs font-semibold uppercase text-forest-800">Place a Bid</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="fc-label">Bid Amount</label>
                  <input type="number" step="0.01" className="fc-input" required value={bidAmount} onChange={(e) => setBidAmount(e.target.value)} />
                </div>
                <div>
                  <label className="fc-label">Notes (optional)</label>
                  <input className="fc-input" value={bidNotes} onChange={(e) => setBidNotes(e.target.value)} />
                </div>
              </div>
              <button type="submit" className="fc-btn-primary text-xs" disabled={placeBidMut.isPending}>
                Submit Bid
              </button>
            </form>
          )}
          <div>
            <h4 className="text-xs font-semibold uppercase text-ink-secondary mb-2">Bid History</h4>
            {!bids?.length ? (
              <p className="text-sm text-ink-muted py-4 text-center">No bids placed yet.</p>
            ) : (
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Bidder</th>
                    <th>Amount</th>
                    <th>Time</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {bids.map((b) => (
                    <tr key={b.id}>
                      <td>{b.bidder_detail?.full_name}</td>
                      <td className="font-semibold">{formatCurrency(b.amount)}</td>
                      <td className="text-xs">{formatDateTime(b.created_at)}</td>
                      <td>{b.is_winning ? <StatusBadge status="APPROVED" /> : <span className="text-xs text-ink-muted">Submitted</span>}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </Modal>
    </div>
  );
};
