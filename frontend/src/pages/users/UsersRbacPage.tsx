import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Search, UserCheck, Ban, Shield } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { ROLE_LABELS, formatDate } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { PaginatedResponse, User, UserRole } from "../../types";

const ALL_ROLES: UserRole[] = [
  "SUPER_ADMIN",
  "ORG_ADMIN",
  "GROUP_MANAGER",
  "TREASURER",
  "AUCTION_MANAGER",
  "GROUP_MEMBER",
  "AUDITOR",
];

export const UsersRbacPage: React.FC = () => {
  const { user: currentUser } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [roleTarget, setRoleTarget] = useState<User | null>(null);
  const [newRole, setNewRole] = useState<UserRole>("GROUP_MEMBER");
  const [reason, setReason] = useState("");

  const isSuperAdmin = currentUser?.role === "SUPER_ADMIN";

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["users-admin", search, page],
    queryFn: async () => (await api.get<PaginatedResponse<User>>("/users/", { params: { search, page } })).data,
  });

  const roleMut = useMutation({
    mutationFn: () => api.post(`/users/${roleTarget?.id}/role/`, { role: newRole, reason }),
    onSuccess: () => {
      showToast("User role updated and logged in audit trail.", "success");
      qc.invalidateQueries({ queryKey: ["users-admin"] });
      setRoleTarget(null);
      setReason("");
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const suspendMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "suspend" | "activate" }) =>
      api.post(`/users/${id}/${action}/`, { reason: "Updated via Users & RBAC console." }),
    onSuccess: (_r, v) => {
      showToast(`User account ${v.action === "suspend" ? "suspended" : "reactivated"}.`, "success");
      qc.invalidateQueries({ queryKey: ["users-admin"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink-primary">Users & RBAC</h2>
        <p className="text-sm text-ink-secondary">Manage user accounts, role assignments, and account suspension status.</p>
      </div>

      <div className="fc-card p-4">
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            className="fc-input pl-9"
            placeholder="Search by name, email, or member ID..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
          />
        </div>
      </div>

      <div className="fc-card overflow-hidden">
        {isLoading ? (
          <LoadingState />
        ) : error ? (
          <div className="p-4"><ErrorState message={extractErrorMessage(error)} onRetry={() => refetch()} /></div>
        ) : !data?.results.length ? (
          <EmptyState title="No users found" />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>User</th>
                    <th>Role</th>
                    <th>Status</th>
                    <th>Verified</th>
                    <th>Joined</th>
                    <th className="text-right">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((u) => (
                    <tr key={u.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-semibold text-ink-primary">{u.full_name}</p>
                        <p className="text-xs text-ink-muted">{u.email} · {u.member_id || "—"}</p>
                      </td>
                      <td className="text-xs font-semibold text-forest-800">{ROLE_LABELS[u.role]}</td>
                      <td><StatusBadge status={u.status} /></td>
                      <td>{u.is_verified ? "Yes" : "No"}</td>
                      <td className="text-xs">{formatDate(u.created_at)}</td>
                      <td className="text-right">
                        {u.id !== currentUser?.id ? (
                          <div className="inline-flex gap-1.5">
                            {isSuperAdmin && (
                              <button
                                type="button"
                                className="fc-btn-secondary px-2 py-1 text-xs"
                                onClick={() => {
                                  setRoleTarget(u);
                                  setNewRole(u.role);
                                }}
                              >
                                <Shield className="w-3.5 h-3.5" /> Role
                              </button>
                            )}
                            {u.status === "ACTIVE" ? (
                              <button
                                type="button"
                                className="fc-btn-secondary px-2 py-1 text-xs text-red-700"
                                onClick={() => suspendMut.mutate({ id: u.id, action: "suspend" })}
                              >
                                <Ban className="w-3.5 h-3.5" /> Suspend
                              </button>
                            ) : (
                              <button
                                type="button"
                                className="fc-btn-secondary px-2 py-1 text-xs text-forest-700"
                                onClick={() => suspendMut.mutate({ id: u.id, action: "activate" })}
                              >
                                <UserCheck className="w-3.5 h-3.5" /> Activate
                              </button>
                            )}
                          </div>
                        ) : (
                          <span className="text-xs text-ink-muted">Current user</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination currentPage={data.current_page} totalPages={data.total_pages} totalCount={data.count} onPageChange={setPage} />
          </>
        )}
      </div>

      <Modal open={Boolean(roleTarget)} onClose={() => setRoleTarget(null)} title={`Change Role — ${roleTarget?.full_name}`}>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); roleMut.mutate(); }}>
          <div>
            <label className="fc-label">Assign Role</label>
            <select className="fc-input" value={newRole} onChange={(e) => setNewRole(e.target.value as UserRole)}>
              {ALL_ROLES.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
            </select>
          </div>
          <div>
            <label className="fc-label">Audit Reason</label>
            <input className="fc-input" required placeholder="Reason for role change..." value={reason} onChange={(e) => setReason(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setRoleTarget(null)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={roleMut.isPending}>Update Role</button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
