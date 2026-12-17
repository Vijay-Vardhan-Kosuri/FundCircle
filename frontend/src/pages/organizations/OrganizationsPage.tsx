import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, CheckCircle, Ban } from "lucide-react";
import { api, extractErrorMessage } from "../../api/client";
import { useAuth } from "../../contexts/AuthContext";
import { useToast } from "../../contexts/ToastContext";
import { hasRole } from "../../utils/format";
import { StatusBadge } from "../../components/ui/StatusBadge";
import { Modal } from "../../components/ui/Modal";
import { LoadingState, EmptyState, ErrorState, Pagination } from "../../components/ui/Feedback";
import type { Organization, PaginatedResponse } from "../../types";

export const OrganizationsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [createOpen, setCreateOpen] = useState(false);
  const [form, setForm] = useState({
    name: "",
    org_type: "COMMUNITY",
    registration_number: "",
    email: "",
    phone: "",
    city: "",
    country: "United States",
    currency: "USD",
    description: "",
  });

  const canCreate = hasRole(user?.role, ["SUPER_ADMIN", "ORG_ADMIN"]);
  const canVerify = hasRole(user?.role, ["SUPER_ADMIN"]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ["organizations", search, page],
    queryFn: async () =>
      (await api.get<PaginatedResponse<Organization>>("/organizations/", { params: { search, page } })).data,
  });

  const createMut = useMutation({
    mutationFn: () => api.post("/organizations/", form),
    onSuccess: () => {
      showToast("Organization created successfully.", "success");
      qc.invalidateQueries({ queryKey: ["organizations"] });
      setCreateOpen(false);
      setForm({ name: "", org_type: "COMMUNITY", registration_number: "", email: "", phone: "", city: "", country: "United States", currency: "USD", description: "" });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  const verifyMut = useMutation({
    mutationFn: ({ id, action }: { id: string; action: "verify" | "suspend" }) =>
      api.post(`/organizations/${id}/verify/`, { action }),
    onSuccess: (_res, vars) => {
      showToast(`Organization ${vars.action === "verify" ? "verified" : "suspended"}.`, "success");
      qc.invalidateQueries({ queryKey: ["organizations"] });
    },
    onError: (err) => showToast(extractErrorMessage(err), "error"),
  });

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink-primary">Organizations</h2>
          <p className="text-sm text-ink-secondary">Registered cooperatives, communities, and workplace savings associations.</p>
        </div>
        {canCreate && (
          <button type="button" className="fc-btn-primary" onClick={() => setCreateOpen(true)}>
            <Plus className="w-4 h-4" /> Register Organization
          </button>
        )}
      </div>

      <div className="fc-card p-4">
        <div className="relative max-w-sm">
          <Search className="w-4 h-4 text-ink-muted absolute left-3 top-2.5" />
          <input
            className="fc-input pl-9"
            placeholder="Search by name, city, or reg. number..."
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
          <EmptyState title="No organizations found" description="Register an organization to begin organizing savings groups." />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="fc-table">
                <thead>
                  <tr>
                    <th>Organization</th>
                    <th>Type</th>
                    <th>Location</th>
                    <th>Members</th>
                    <th>Groups</th>
                    <th>Status</th>
                    {canVerify && <th className="text-right">Actions</th>}
                  </tr>
                </thead>
                <tbody>
                  {data.results.map((org) => (
                    <tr key={org.id} className="hover:bg-forest-50/40">
                      <td>
                        <p className="font-semibold text-ink-primary">{org.name}</p>
                        <p className="text-xs text-ink-muted font-mono">{org.registration_number || org.slug}</p>
                      </td>
                      <td className="text-xs uppercase">{org.org_type}</td>
                      <td>{[org.city, org.country].filter(Boolean).join(", ") || "—"}</td>
                      <td>{org.member_count}</td>
                      <td>{org.group_count}</td>
                      <td><StatusBadge status={org.status} /></td>
                      {canVerify && (
                        <td className="text-right">
                          <div className="inline-flex items-center gap-1.5">
                            {org.status !== "VERIFIED" && (
                              <button
                                type="button"
                                className="fc-btn-secondary px-2.5 py-1 text-xs"
                                onClick={() => verifyMut.mutate({ id: org.id, action: "verify" })}
                              >
                                <CheckCircle className="w-3.5 h-3.5 text-forest-700" /> Verify
                              </button>
                            )}
                            {org.status !== "SUSPENDED" && (
                              <button
                                type="button"
                                className="fc-btn-secondary px-2.5 py-1 text-xs text-red-700"
                                onClick={() => verifyMut.mutate({ id: org.id, action: "suspend" })}
                              >
                                <Ban className="w-3.5 h-3.5" /> Suspend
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
            <Pagination
              currentPage={data.current_page}
              totalPages={data.total_pages}
              totalCount={data.count}
              onPageChange={setPage}
            />
          </>
        )}
      </div>

      <Modal open={createOpen} onClose={() => setCreateOpen(false)} title="Register Organization">
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            createMut.mutate();
          }}
        >
          <div>
            <label className="fc-label">Organization Name</label>
            <input className="fc-input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Type</label>
              <select className="fc-input" value={form.org_type} onChange={(e) => setForm({ ...form, org_type: e.target.value })}>
                <option value="COMMUNITY">Community</option>
                <option value="COOPERATIVE">Cooperative</option>
                <option value="EMPLOYEE">Employee Group</option>
                <option value="FAMILY">Family Circle</option>
                <option value="NONPROFIT">Non-Profit</option>
              </select>
            </div>
            <div>
              <label className="fc-label">Currency</label>
              <input className="fc-input" value={form.currency} onChange={(e) => setForm({ ...form, currency: e.target.value.toUpperCase() })} maxLength={5} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Registration No.</label>
              <input className="fc-input" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">City</label>
              <input className="fc-input" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="fc-label">Email</label>
              <input type="email" className="fc-input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <label className="fc-label">Phone</label>
              <input className="fc-input" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="fc-label">Description</label>
            <textarea className="fc-input" rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="fc-btn-secondary" onClick={() => setCreateOpen(false)}>Cancel</button>
            <button type="submit" className="fc-btn-primary" disabled={createMut.isPending}>
              {createMut.isPending ? "Saving..." : "Create Organization"}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
