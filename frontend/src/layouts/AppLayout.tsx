import React, { useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutDashboard,
  Building2,
  Users,
  PiggyBank,
  CalendarClock,
  Wallet,
  BookOpen,
  Gavel,
  ArrowUpRight,
  Bell,
  FileBarChart2,
  MessageSquareWarning,
  ShieldCheck,
  Settings,
  UserCog,
  LogOut,
  Menu,
  X,
  ChevronRight,
  Landmark,
} from "lucide-react";
import { useAuth } from "../contexts/AuthContext";
import { api } from "../api/client";
import { ROLE_LABELS, hasRole } from "../utils/format";
import type { UserRole } from "../types";

interface NavItem {
  label: string;
  to: string;
  icon: React.ReactNode;
  roles: UserRole[];
}

const ALL_ROLES: UserRole[] = [
  "SUPER_ADMIN",
  "ORG_ADMIN",
  "GROUP_MANAGER",
  "TREASURER",
  "AUCTION_MANAGER",
  "GROUP_MEMBER",
  "AUDITOR",
];

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/dashboard", icon: <LayoutDashboard className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Organizations", to: "/organizations", icon: <Building2 className="w-4 h-4" />, roles: ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "TREASURER", "AUDITOR"] },
  { label: "Savings Groups", to: "/groups", icon: <PiggyBank className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Members", to: "/members", icon: <Users className="w-4 h-4" />, roles: ["SUPER_ADMIN", "ORG_ADMIN", "GROUP_MANAGER", "TREASURER", "AUDITOR"] },
  { label: "Contributions", to: "/contributions", icon: <Wallet className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Payment Schedules", to: "/schedules", icon: <CalendarClock className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Financial Ledger", to: "/ledger", icon: <BookOpen className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Auctions", to: "/auctions", icon: <Gavel className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Payouts", to: "/payouts", icon: <ArrowUpRight className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Reports & Exports", to: "/reports", icon: <FileBarChart2 className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Disputes", to: "/disputes", icon: <MessageSquareWarning className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Notifications", to: "/notifications", icon: <Bell className="w-4 h-4" />, roles: ALL_ROLES },
  { label: "Users & RBAC", to: "/users", icon: <UserCog className="w-4 h-4" />, roles: ["SUPER_ADMIN", "ORG_ADMIN"] },
  { label: "Audit & Compliance", to: "/audit", icon: <ShieldCheck className="w-4 h-4" />, roles: ["SUPER_ADMIN", "ORG_ADMIN", "AUDITOR"] },
  { label: "Settings", to: "/settings", icon: <Settings className="w-4 h-4" />, roles: ALL_ROLES },
];

export const AppLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const { data: unreadData } = useQuery({
    queryKey: ["unread-count"],
    queryFn: async () => (await api.get<{ unread_count: number }>("/notifications/unread-count/")).data,
    refetchInterval: 30000,
    enabled: Boolean(user),
  });

  const unreadCount = unreadData?.unread_count ?? 0;
  const visibleNav = NAV_ITEMS.filter((item) => hasRole(user?.role, item.roles));

  const segments = location.pathname.split("/").filter(Boolean);
  const currentTitle =
    NAV_ITEMS.find((n) => location.pathname.startsWith(n.to))?.label || "FundCircle";

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const sidebarContent = (
    <div className="flex flex-col h-full bg-forest-900 text-forest-50 w-64">
      <div className="flex items-center justify-between px-5 h-16 border-b border-white/10">
        <Link to="/dashboard" className="flex items-center gap-2.5" onClick={() => setSidebarOpen(false)}>
          <div className="w-8 h-8 rounded-md bg-forest-600 flex items-center justify-center border border-forest-500">
            <Landmark className="w-4 h-4 text-white" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-white leading-none">FundCircle</p>
            <p className="text-[10px] uppercase tracking-wider text-forest-200/80 mt-0.5">Group Savings</p>
          </div>
        </Link>
        <button
          type="button"
          className="lg:hidden p-1 text-forest-200 hover:text-white"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        >
          <X className="w-5 h-5" />
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
        {visibleNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center justify-between gap-2.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                isActive
                  ? "bg-forest-700 text-white border border-forest-500/40"
                  : "text-forest-100/80 hover:bg-white/5 hover:text-white"
              }`
            }
          >
            <span className="flex items-center gap-2.5">
              {item.icon}
              <span>{item.label}</span>
            </span>
            {item.to === "/notifications" && unreadCount > 0 && (
              <span className="px-1.5 py-0.5 text-[10px] font-bold rounded-full bg-amberfc-500 text-white">
                {unreadCount}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="p-3 border-t border-white/10">
        <div className="px-3 py-2 mb-2 rounded-md bg-white/5">
          <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
          <p className="text-[11px] text-forest-200/80 truncate">{user?.role ? ROLE_LABELS[user.role] : ""}</p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="w-full flex items-center gap-2.5 px-3 py-2 rounded-md text-sm font-medium text-forest-100/80 hover:bg-white/10 hover:text-white transition-colors"
        >
          <LogOut className="w-4 h-4" />
          <span>Sign Out</span>
        </button>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-surface">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:flex-col lg:fixed lg:inset-y-0 lg:left-0 lg:w-64 z-30">
        {sidebarContent}
      </aside>

      {/* Mobile Sidebar */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 lg:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={() => setSidebarOpen(false)} />
          <div className="relative z-50">{sidebarContent}</div>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col lg:pl-64 min-w-0">
        <header className="sticky top-0 z-20 h-16 bg-white border-b border-borderfc flex items-center justify-between px-4 lg:px-6 gap-4">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              className="lg:hidden p-2 rounded-md text-ink-secondary hover:bg-forest-50"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="min-w-0">
              <div className="flex items-center gap-1 text-xs text-ink-muted">
                <Link to="/dashboard" className="hover:text-forest-700">FundCircle</Link>
                {segments.map((seg) => (
                  <React.Fragment key={seg}>
                    <ChevronRight className="w-3 h-3" />
                    <span className="capitalize truncate">{seg.replace(/-/g, " ")}</span>
                  </React.Fragment>
                ))}
              </div>
              <h1 className="text-base font-semibold text-ink-primary truncate">{currentTitle}</h1>
            </div>
          </div>

          <div className="flex items-center gap-3 shrink-0">
            <Link
              to="/notifications"
              className="relative p-2 rounded-md text-ink-secondary hover:bg-forest-50 border border-transparent hover:border-borderfc"
              aria-label="Notifications"
            >
              <Bell className="w-4 h-4" />
              {unreadCount > 0 && (
                <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-amberfc-500" />
              )}
            </Link>
            <Link
              to="/settings"
              className="hidden sm:flex items-center gap-2 px-2.5 py-1.5 rounded-md border border-borderfc bg-forest-50 hover:bg-forest-100 transition-colors"
            >
              <div className="w-6 h-6 rounded-full bg-forest-700 text-white text-xs font-bold flex items-center justify-center">
                {(user?.first_name?.[0] || user?.email?.[0] || "U").toUpperCase()}
              </div>
              <span className="text-xs font-medium text-ink-primary max-w-[120px] truncate">{user?.full_name}</span>
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
