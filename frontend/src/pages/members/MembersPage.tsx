import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search, Check, Ban, UserMinus } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { formatCurrency, formatDate, hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { GroupMembership, PaginatedResponse } from "../../types";

export const MembersPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const canManage = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["group-members", search, statusFilter, page],
    queryFn: async () =>
      (
        await api.get<PaginatedResponse<GroupMembership>>("/members/", {
          params: { search, status: statusFilter || undefined, page },
        })
      ).data,
  });

  const actionMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) =>
      api.post(`/members/${id}/${action}/`),
    onSuccess: (_r, v) => {
      showToast(`Member status updated (${v.action}).`, "success");
      qc.invalidateQueries({ queryKey: ["group-members"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink-primary">Member Management</h2>
        <p className="text-sm text-ink-secondary">View group memberships, contribution history, outstanding balances, and approvals.</p>
      </div>

      <div className="fc-card p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px] max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            className="fc-input pl-9"
            placeholder="Search by name, email, or member ID..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
        </div>
        <select
          className="fc-input w-auto"
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
        >
          <option value="">All Statuses</option>
          <option value="ACTIVE">Active</option>
          <option value="PENDING">Pending</option>
          <option value="SUSPENDED">Suspended</option>
          <option value="EXITED">Exited</option>
        </select>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No members found" description="No group memberships match your current filter." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Member</th>
                    <th>Group</th>
                    <th>Group Role</th>
                    <th>Joined</th>
                    <th>Contributed</th>
                    <th>Outstanding</th>
                    <th>Status</th>
                    {canManage && <th className="text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((m) => (
                    <tr key={m.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-semibold text-ink-primary">{m.user_detail?.full_name}</p>
                        <p className="text-xs text-ink-muted">{m.user_detail?.email} · {m.member_number}</p>
                      </td>
                      <td>{m.group_name}</td>
                      <td className="text-xs font-medium">{m.role.replace(/_/g, " ")}</td>
                      <td>{formatDate(m.joined_at)}</td>
                      <td className="font-semibold text-forest-800">{formatCurrency(m.total_contributed)}</td>
                      <td className="font-medium text-amberfc-700">{formatCurrency(m.outstanding_balance)}</td>
                      <td><StatusBadge status={m.status} /></td>
                      {canManage && (
                        <td className="text-right">
                          <div className="inline-flex gap-1">
                            {m.status === "PENDING" && (
                              <button type="button" className="fc-btn-secondary px-2 py-1 text-xs" onClick={() => actionMut.mutate({ id: m.id, action: "approve" })}>
                                <Check className="w-3.5 h-3.5 text-forest-700" /> Approve
                              </button>
                            )}
                            {m.status === "ACTIVE" && (
                              <button type="button" className="fc-btn-secondary px-2 py-1 text-xs text-amberfc-700" onClick={() => actionMut.mutate({ id: m.id, action: "suspend" })}>
                                <Ban className="w-3.5 h-3.5" /> Suspend
                              </button>
                            )}
                            {m.status === "SUSPENDED" && (
                              <button type="button" className="fc-btn-secondary px-2 py-1 text-xs" onClick={() => actionMut.mutate({ id: m.id, action: "approve" })}>
                                <Check className="w-3.5 h-3.5 text-forest-700" /> Activate
                              </button>
                            )}
                            {m.status !== "EXITED" && (
                              <button type="button" className="fc-btn-secondary px-2 py-1 text-xs text-red-700" onClick={() => actionMut.mutate({ id: m.id, action: "exit" })}>
                                <UserMinus className="w-3.5 h-3.5" /> Exit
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
    </div>
  );
};
