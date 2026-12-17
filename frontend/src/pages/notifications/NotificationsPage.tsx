import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCheck, Bell } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useToast } from "../../contexts/ToastContext";
import { formatDateTime } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { LoadingState, EmptyState, ErrorState } from "../../components/ui/Feedback";
import type { NotificationItem, PaginatedResponse } from "../../types";

export const NotificationsPage: React.FC = () => {
  const { showToast } = useToast();
  const qc = useQueryClient();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["notifications"],
    queryFn: async () => (await api.get<PaginatedResponse<NotificationItem>>("/notifications/")).data,
  });

  const markReadMut = useMutation({
    mutationFn: (id: string) => api.post(`/notifications/${id}/read/`),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["unread-count"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const markAllMut = useMutation({
    mutationFn: () => api.post("/notifications/mark-all-read/"),
    onSuccess: (res) => {
      showToast(`Marked ${res.data.marked_read} notifications as read.`, "success");
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["unread-count"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Notifications</h2>
          <p className="text-sm text-ink-secondary">Payment reminders, contribution confirmations, auction updates, and payout alerts.</p>
        </div>
        <button type="button" className="fc-btn-secondary" onClick={() => markAllMut.mutate()} disabled={markAllMut.isPending}>
          <CheckCheck className="w-4 h-4" /> Mark All Read
        </button>
      </div>

      <div className="fc-card divide-y divide-borderfc overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No notifications" description="You are all caught up." />
        ) : (
          data.results.map((n) => (
            <div key={n.id} className={`p-4 flex items-start justify-between gap-4 ${n.is_read ? "bg-white" : "bg-forest-50/70"}`}>
              <div className="flex items-start gap-3">
                <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${n.is_read ? "bg-stone-100 text-stone-500" : "bg-forest-700 text-white"}`}>
                  <Bell className="w-4 h-4" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold text-ink-primary">{n.title}</p>
                    <StatusBadge status={n.notif_type} />
                  </div>
                  <p className="text-sm text-ink-secondary mt-0.5">{n.message}</p>
                  <p className="text-xs text-ink-muted mt-1">{formatDateTime(n.created_at)}</p>
                </div>
              </div>
              {!n.is_read && (
                <button type="button" className="fc-btn-secondary text-xs px-2.5 py-1 shrink-0" onClick={() => markReadMut.mutate(n.id)}>
                  Mark read
                </button>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
};
