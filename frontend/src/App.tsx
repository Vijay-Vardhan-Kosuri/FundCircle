import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { ToastProvider } from "./contexts/ToastContext";
import { AppLayout } from "./layouts/AppLayout";
import { LoginPage } from "./pages/auth/LoginPage";
import { RegisterPage } from "./pages/auth/RegisterPage";
import { ForgotPasswordPage } from "./pages/auth/ForgotPasswordPage";
import { DashboardPage } from "./pages/dashboards/DashboardPage";
import { OrganizationsPage } from "./pages/organizations/OrganizationsPage";
import { GroupsPage } from "./pages/groups/GroupsPage";
import { MembersPage } from "./pages/members/MembersPage";
import { ContributionsPage } from "./pages/contributions/ContributionsPage";
import { SchedulesPage } from "./pages/schedules/SchedulesPage";
import { LedgerPage } from "./pages/ledger/LedgerPage";
import { AuctionsPage } from "./pages/auctions/AuctionsPage";
import { PayoutsPage } from "./pages/payouts/PayoutsPage";
import { ReportsPage } from "./pages/reports/ReportsPage";
import { DisputesPage } from "./pages/disputes/DisputesPage";
import { NotificationsPage } from "./pages/notifications/NotificationsPage";
import { UsersRbacPage } from "./pages/users/UsersRbacPage";
import { AuditPage } from "./pages/audit/AuditPage";
import { SettingsPage } from "./pages/settings/SettingsPage";
import { LoadingState } from "./components/ui/Feedback";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface">
        <LoadingState label="Checking session..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<Navigate to="/dashboard" replace />} />
                <Route path="dashboard" element={<DashboardPage />} />
                <Route path="organizations" element={<OrganizationsPage />} />
                <Route path="groups" element={<GroupsPage />} />
                <Route path="members" element={<MembersPage />} />
                <Route path="contributions" element={<ContributionsPage />} />
                <Route path="schedules" element={<SchedulesPage />} />
                <Route path="ledger" element={<LedgerPage />} />
                <Route path="auctions" element={<AuctionsPage />} />
                <Route path="payouts" element={<PayoutsPage />} />
                <Route path="reports" element={<ReportsPage />} />
                <Route path="disputes" element={<DisputesPage />} />
                <Route path="notifications" element={<NotificationsPage />} />
                <Route path="users" element={<UsersRbacPage />} />
                <Route path="audit" element={<AuditPage />} />
                <Route path="settings" element={<SettingsPage />} />
              </Route>
              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </QueryClientProvider>
  );
};

export default App;
